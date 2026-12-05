"""NET SPEED PRO - 多线程上传测速核心

只使用明确支持接收测试数据的上传接口（默认 Cloudflare 官方测速上传端点 /__up）。
统计口径：仅计入服务器确认接收（HTTP 2xx）的请求体字节数，避免把丢弃在缓冲区的数据算成带宽。
"""
from __future__ import annotations

import asyncio
import time
from typing import Callable, Dict, List, Optional

import aiohttp

from .downloader import ThreadStat
from .probe import default_session

MIN_BODY = 256 * 1024
MAX_BODY = 8 * 1024 * 1024
SAMPLE_INTERVAL = 0.2


class UploadTest:
    def __init__(self, url: str, threads: int, duration: float, data_cap_bytes: int,
                 on_sample: Callable[[dict], None],
                 on_log: Optional[Callable[[str], None]] = None,
                 connect_timeout: int = 5, read_timeout: int = 30):
        self.url = url
        self.threads = max(1, min(32, int(threads)))
        self.duration = float(duration)
        self.cap = int(data_cap_bytes)
        self.on_sample = on_sample
        self.on_log = on_log or (lambda m: None)
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout

        self.stats: List[ThreadStat] = [
            ThreadStat(idx=i + 1, name=f"U{i + 1:02d}") for i in range(self.threads)
        ]
        self._bytes = 0
        self._inflight = 0
        self._active = 0.0
        self._t_first: Optional[float] = None
        self._max_speed = 0.0
        self._window: List[tuple] = []
        self._paused = False
        self._stop = False
        self._errors = 0
        self._requests = 0
        self._ok_requests = 0
        self._stop_reason = ""
        self.session: Optional[aiohttp.ClientSession] = None
        self._tasks: List[asyncio.Task] = []
        self._body_size = 1024 * 1024
        self._payload_cache: Dict[int, bytes] = {}

    # ------------ 控制 ------------
    def pause(self):
        self._paused = True
        for s in self.stats:
            if s.status == "上传中":
                s.status = "已暂停"

    def resume(self):
        self._paused = False
        for s in self.stats:
            if s.status == "已暂停":
                s.status = "上传中"

    def stop(self, reason: str = "用户停止"):
        self._stop = True
        self._stop_reason = reason

    # ------------ 主流程 ------------
    async def run(self) -> dict:
        self.on_log(f"上传接口：{self.url}")
        self.on_log(f"上传线程 {self.threads}，时长 {self.duration:.0f}s，上限 {self.cap / 1048576:.0f} MB")
        self.session = default_session(self.connect_timeout, self.read_timeout)
        self._tasks = [asyncio.create_task(self._worker(i)) for i in range(self.threads)]
        sampler = asyncio.create_task(self._sample_loop())
        try:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        finally:
            self._stop = True
            sampler.cancel()
            await asyncio.gather(sampler, return_exceptions=True)
            if self._tasks:
                await asyncio.gather(*self._tasks, return_exceptions=True)
            if self.session and not self.session.closed:
                await self.session.close()
            self._emit()

        active = self._active or 0.001
        return {
            "ok": self._bytes > 0,
            "avg_bps": self._bytes / active,
            "max_bps": self._max_speed,
            "bytes": self._bytes,
            "duration": self._active,
            "threads": self.threads,
            "requests": self._ok_requests,
            "errors": self._errors,
            "url": self.url,
            "stop_reason": self._stop_reason or "完成",
            "error": "" if self._bytes > 0 else (
                "上传未获得服务器确认的数据，请检查上传接口是否允许接收 POST 测试数据"),
        }

    def _payload(self, size: int) -> bytes:
        p = self._payload_cache.get(size)
        if p is None:
            p = bytes(size)
            self._payload_cache = {size: p}
        return p

    async def _worker(self, wid: int):
        st = self.stats[wid]
        fails = 0
        while not self._stop:
            if self._paused:
                st.status = "已暂停"
                while self._paused and not self._stop:
                    await asyncio.sleep(0.05)
                if self._stop:
                    st.status = "已停止"
                    return
                st.status = "上传中"
            if self._bytes >= self.cap or self._active >= self.duration:
                st.status = "已完成"
                return
            size = int(self._body_size)
            st.status = "上传中"
            t0 = time.perf_counter()
            try:
                await self._post(size)
                st.bytes += size
                self._bytes += size
                self._requests += 1
                self._ok_requests += 1
                st.segments += 1
                fails = 0
            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001
                fails += 1
                st.errors += 1
                self._errors += 1
                st.status = f"重试({fails})"
                self.on_log(f"上传线程 U{wid + 1:02d} 失败：{type(e).__name__} {e}")
                if fails >= 5:
                    st.status = "失败"
                    return
                await asyncio.sleep(min(2.0, 0.3 * fails))

    async def _post(self, size: int):
        assert self.session is not None
        async with self.session.post(self.url, data=self._payload(size),
                                     headers={"Content-Type": "application/octet-stream",
                                              "Cache-Control": "no-cache"}) as resp:
            await resp.read()
            if resp.status not in (200, 201, 202, 204):
                raise aiohttp.ClientResponseError(
                    resp.request_info, resp.history, status=resp.status,
                    message=f"HTTP {resp.status}", headers=resp.headers)

    async def _sample_loop(self):
        last_t = time.perf_counter()
        last_bytes = 0
        while not self._stop:
            await asyncio.sleep(SAMPLE_INTERVAL)
            now = time.perf_counter()
            dt = now - last_t
            last_t = now
            if dt <= 0:
                continue
            if self._paused:
                last_bytes = self._bytes
                self._emit()
                continue
            if self._bytes > 0 and self._t_first is None:
                self._t_first = now
            if self._t_first is not None:
                self._active += dt
            db = self._bytes - last_bytes
            last_bytes = self._bytes
            self._window.append((dt, db))
            while len(self._window) > 5:
                self._window.pop(0)

            # 动态请求体大小：让单个请求约 0.4~0.6 秒完成，兼顾曲线平滑与请求开销
            win_t = sum(d for d, _ in self._window)
            win_b = sum(b for _, b in self._window)
            if win_t > 0 and win_b > 0:
                per_thread = (win_b / win_t) / max(1, self.threads)
                target = int(min(MAX_BODY, max(MIN_BODY, per_thread * 0.5)))
                if abs(target - self._body_size) > self._body_size * 0.4:
                    self._body_size = target
                    self.on_log(f"上传请求体自适应为 {target / 1024:.0f} KB")

            self._emit()
            if self._active >= self.duration:
                self._stop_reason = self._stop_reason or "达到设定时长"
                self._stop = True
                return
            if self._bytes >= self.cap:
                self._stop_reason = self._stop_reason or "达到设定数据量"
                self._stop = True
                return

    def _emit(self):
        win_t = sum(d for d, _ in self._window)
        win_b = sum(b for _, b in self._window)
        speed = (win_b / win_t) if win_t > 0 else 0.0
        if speed > self._max_speed:
            self._max_speed = speed
        for s in self.stats:
            delta = s.bytes - s._last_bytes
            s._last_bytes = s.bytes
            s.speed = s.speed * 0.45 + (delta / SAMPLE_INTERVAL) * 0.55
        self.on_sample({
            "phase": "upload",
            "bytes": self._bytes,
            "target": self.cap,
            "progress": min(1.0, self._bytes / self.cap) if self.cap else 0.0,
            "speed": speed,
            "avg": self._bytes / self._active if self._active > 0 else 0.0,
            "max": self._max_speed,
            "elapsed": self._active,
            "duration": self.duration,
            "paused": self._paused,
            "active_threads": sum(1 for s in self.stats if s.speed > 1024),
            "threads": [s.as_dict() for s in self.stats],
        })


async def check_upload_endpoint(session: aiohttp.ClientSession, url: str,
                                timeout: int = 10) -> dict:
    """用极小数据量验证上传接口是否真的能接收 POST。"""
    try:
        async with session.post(url, data=b"NET-SPEED-PRO-PROBE",
                                headers={"Content-Type": "application/octet-stream"},
                                timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
            body = await resp.read()
            ok = resp.status in (200, 201, 202, 204)
            return {"ok": ok, "status": resp.status, "body": body[:200],
                    "error": "" if ok else f"接口返回 HTTP {resp.status}"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "status": 0, "body": b"", "error": f"{type(e).__name__}: {e}"}