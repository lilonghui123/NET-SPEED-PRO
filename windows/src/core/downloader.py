"""NET SPEED PRO - 多线程下载测速核心

真实传输：使用 HTTP Range 请求分段拉取真实字节，统计实际到达网卡的用户态字节数与真实耗时，
不重复请求同一区间、不使用缓存回环数据、不对网页发重复请求冒充线程。
"""
from __future__ import annotations

import asyncio
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from collections import deque
from typing import Callable, Deque, Dict, List, Optional, Tuple

import aiohttp

from .probe import resolve_final_url, probe_url, default_session

READ_CHUNK = 128 * 1024          # 单次读取块
SAMPLE_INTERVAL = 0.2            # 采样间隔(秒)
MIN_SEG = 512 * 1024             # 最小分段
MAX_SEG = 8 * 1024 * 1024        # 最大分段


@dataclass
class ThreadStat:
    idx: int
    name: str
    bytes: int = 0
    speed: float = 0.0           # 平滑后瞬时速度 B/s
    status: str = "待命"
    segments: int = 0
    errors: int = 0
    _last_bytes: int = 0

    def as_dict(self) -> dict:
        return {"idx": self.idx, "name": self.name, "bytes": self.bytes,
                "speed": self.speed, "status": self.status,
                "segments": self.segments, "errors": self.errors}


class DownloadTest:
    def __init__(self, url: str, threads: int, duration: float, data_cap_bytes: int,
                 on_sample: Callable[[dict], None], on_log: Optional[Callable[[str], None]] = None,
                 connect_timeout: int = 5, read_timeout: int = 15, write_to_disk: bool = True,
                 temp_dir: Optional[str] = None, dynamic: bool = True, file_size: int = 0,
                 range_supported: bool = True, loop_on_end: bool = False):
        self.url = url
        self.threads = max(1, threads)
        self.max_threads = max(self.threads, 64)
        self.duration = float(duration)
        self.cap = int(data_cap_bytes)
        # 压测用：数据量目标可以大于源文件体积，读到末尾后回绕重新分段
        self.loop_on_end = bool(loop_on_end)
        self.on_sample = on_sample
        self.on_log = on_log or (lambda m: None)
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.write_to_disk = write_to_disk
        self.dynamic = dynamic
        self.file_size = int(file_size or 0)
        self.range_supported = range_supported

        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self._workers: List[asyncio.Task] = []
        self._sampler: Optional[asyncio.Task] = None
        self._segments: Deque[Tuple[int, int]] = deque()
        self._seg_size = MIN_SEG
        self._cursor = 0
        self._end_limit = 0
        self._running = False
        self._paused = False
        self._stop = False

        self.stats: List[ThreadStat] = [
            ThreadStat(idx=i + 1, name=f"T{i + 1:02d}") for i in range(self.threads)
        ]
        self._bytes = 0
        self._active = 0.0
        self._t_first: Optional[float] = None
        self._max_speed = 0.0
        self._window: Deque[Tuple[float, int]] = deque()
        self._segments_done = 0
        self._errors = 0
        self._temp_files: List[str] = []
        self._temp_dir = temp_dir
        self._start_offset = 0
        self._stop_reason = ""

    # ---------------- 外部控制 ----------------
    def pause(self):
        self._paused = True
        for s in self.stats:
            if s.status in ("下载中", "等待任务"):
                s.status = "已暂停"

    def resume(self):
        self._paused = False
        for s in self.stats:
            if s.status == "已暂停":
                s.status = "下载中"

    def stop(self, reason: str = "用户停止"):
        self._stop = True
        self._stop_reason = reason

    async def set_threads(self, n: int):
        """运行中动态调整并发线程数（增加立即拉起新线程，减少取消末尾线程）。"""
        n = max(1, min(self.max_threads, int(n)))
        if n == len(self._workers):
            return
        while len(self.stats) < n:
            i = len(self.stats)
            self.stats.append(ThreadStat(idx=i + 1, name=f"T{i + 1:02d}"))
        if n > len(self._workers):
            for k in range(len(self._workers), n):
                self._workers.append(asyncio.create_task(self._worker(k)))
        else:
            while len(self._workers) > n:
                t = self._workers.pop()
                t.cancel()
        self.threads = n
        self.on_log(f"线程数已动态调整为 {n}")

    @property
    def paused(self) -> bool:
        return self._paused

    # ---------------- 分段任务 ----------------
    def _prepare_segments(self):
        total = self.cap
        if self.file_size > 0 and not self.loop_on_end:
            total = min(total, max(1024, self.file_size - 1024))
            max_start = max(0, self.file_size - total - 1024)
            self._start_offset = random.randint(0, max_start) if max_start > 0 else 0
        elif self.file_size > 0:
            # 压测：起点仍在文件内随机，但总目标量不受文件大小限制
            max_start = max(0, self.file_size - 1024)
            self._start_offset = random.randint(0, max_start) if max_start > 0 else 0
        else:
            self._start_offset = random.randint(0, 64 * 1024 * 1024)
        self._seg_size = int(min(MAX_SEG, max(MIN_SEG, total / max(1, self.threads * 6))))
        self._cursor = self._start_offset
        self._end_limit = ((self._start_offset + total)
                           if (self.file_size > 0 and not self.loop_on_end) else 0)
        self._fill_segments(total)

    def _fill_segments(self, total_bytes: int):
        """预分配分段，保证队列长度 >= 线程数 * 4，并避免越界。"""
        need = max(self.threads * 4, 8)
        while len(self._segments) < need:
            a = self._cursor
            if self.file_size > 0 and a >= self.file_size - 1:
                if self.loop_on_end:
                    self._cursor = 0
                    a = 0
                else:
                    break
            b = a + self._seg_size - 1
            if self._end_limit:
                b = min(b, self._end_limit - 1)
            if self.file_size > 0:
                b = min(b, self.file_size - 1)
            if b < a:
                break
            self._segments.append((a, b))
            self._cursor = b + 1

    def _take_segment(self) -> Optional[Tuple[int, int]]:
        if self._segments:
            return self._segments.popleft()
        # 队列耗尽：动态扩展（自动负载均衡 / 断点续取）
        if self._stop or self._bytes >= self.cap:
            return None
        if self.file_size > 0 and self._cursor >= self.file_size - 1:
            if not self.loop_on_end:
                return None
            self._cursor = 0
        self._fill_segments(self.cap)
        return self._segments.popleft() if self._segments else None

    # ---------------- 主流程 ----------------
    async def run(self) -> dict:
        self.loop = asyncio.get_running_loop()
        self._prepare_segments()
        self.on_log(f"测速源：{self.url}")
        self.on_log(f"线程数 {self.threads}，分段 {self._seg_size / 1024 / 1024:.2f} MB，"
                    f"目标数据量 {self.cap / 1024 / 1024:.0f} MB，时长 {self.duration:.0f}s")

        tmp_dir = self._temp_dir or os.path.join(
            os.environ.get("TEMP", "."), "NetSpeedPro", "cache")
        os.makedirs(tmp_dir, exist_ok=True)

        self.session = default_session(self.connect_timeout, self.read_timeout)
        self._running = True

        self._workers = []
        for wid in range(self.threads):
            self._workers.append(asyncio.create_task(self._worker(wid)))
        self._sampler = asyncio.create_task(self._sample_loop())

        try:
            await asyncio.gather(*self._workers, return_exceptions=True)
        finally:
            self._running = False
            self._stop = True
            self._cleanup_temp()
            self._emit(time.perf_counter())
            if self._sampler:
                self._sampler.cancel()
                await asyncio.gather(self._sampler, return_exceptions=True)
            for w in self._workers:
                if not w.done():
                    w.cancel()
            if self._workers:
                await asyncio.gather(*self._workers, return_exceptions=True)
            if self.session and not self.session.closed:
                await self.session.close()
            self._cleanup_temp()

        active = self._active or 0.001
        avg = self._bytes / active
        return {
            "ok": self._bytes > 0,
            "avg_bps": avg,
            "max_bps": self._max_speed,
            "bytes": self._bytes,
            "duration": self._active,
            "threads": self.threads,
            "segments": self._segments_done,
            "errors": self._errors,
            "range_supported": self.range_supported,
            "url": self.url,
            "stop_reason": self._stop_reason or "完成",
        }

    async def _worker(self, wid: int):
        st = self.stats[wid]
        failures = 0
        while True:
            if self._stop:
                st.status = "已停止"
                return
            if self._paused:
                st.status = "已暂停"
                while self._paused and not self._stop:
                    await asyncio.sleep(0.05)
                if self._stop:
                    st.status = "已停止"
                    return
                st.status = "下载中"

            seg = self._take_segment()
            if seg is None:
                if self._bytes >= self.cap:
                    st.status = "已完成"
                    return
                st.status = "等待任务"
                await asyncio.sleep(0.08)
                if self._duration_reached():
                    st.status = "已完成"
                    return
                continue

            a, b = seg
            st.status = "连接中"
            try:
                got = await self._fetch_range(wid, a, b, st)
                if got > 0:
                    st.segments += 1
                    self._segments_done += 1
                    st.status = "下载中"
                    failures = 0
                else:
                    st.status = "空闲"
                    failures += 1
            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001
                failures += 1
                st.errors += 1
                self._errors += 1
                st.status = f"重试({failures})"
                self.on_log(f"线程 T{wid + 1:02d} 请求 {a}-{b} 失败：{type(e).__name__} {e}")
                if not self._stop:
                    self._segments.appendleft(seg)
                if failures >= 6:
                    st.status = "失败"
                    self.on_log(f"线程 T{wid + 1:02d} 连续失败，退出该线程")
                    return
                await asyncio.sleep(min(1.5, 0.2 * failures))

            if self._bytes >= self.cap or self._duration_reached():
                st.status = "已完成"
                return

    async def _fetch_range(self, wid: int, a: int, b: int, st: ThreadStat) -> int:
        assert self.session is not None
        headers = {
            "Range": f"bytes={a}-{b}",
            "Cache-Control": "no-cache, no-store",
            "Pragma": "no-cache",
        }
        fh = None
        got = 0
        if self.write_to_disk:
            path = os.path.join(self._temp_dir or os.environ.get("TEMP", "."),
                                f"nsp_{uuid.uuid4().hex[:12]}.tmp")
            fh = open(path, "wb", buffering=0)
            self._temp_files.append(path)
        try:
            async with self.session.get(self.url, headers=headers) as resp:
                if resp.status not in (200, 206):
                    raise aiohttp.ClientResponseError(
                        resp.request_info, resp.history, status=resp.status,
                        message=f"HTTP {resp.status}", headers=resp.headers)
                if resp.status == 200 and a > 0:
                    # 服务器忽略 Range：退化为单流，不伪造多线程
                    self.range_supported = False
                    self.on_log("服务器忽略了 Range 请求，已自动退化为单连接测速")
                async for chunk in resp.content.iter_chunked(READ_CHUNK):
                    if self._stop:
                        break
                    while self._paused and not self._stop:
                        st.status = "已暂停"
                        await asyncio.sleep(0.05)
                    if self._stop:
                        break
                    n = len(chunk)
                    if n:
                        if self._t_first is None:
                            self._t_first = time.perf_counter()
                        if st.status != "下载中":
                            st.status = "下载中"
                        self._bytes += n
                        st.bytes += n
                        got += n
                        if fh is not None:
                            try:
                                fh.write(chunk)
                            except Exception:  # noqa: BLE001
                                pass
                    if self._bytes >= self.cap or self._duration_reached():
                        self._stop = True
                        break
        finally:
            if fh is not None:
                try:
                    fh.close()
                except Exception:  # noqa: BLE001
                    pass
        return got

    def _duration_reached(self) -> bool:
        return self._active >= self.duration

    async def _sample_loop(self):
        last_t = time.perf_counter()
        last_bytes = 0
        started = False
        while not self._stop:
            await asyncio.sleep(SAMPLE_INTERVAL)
            now = time.perf_counter()
            dt = now - last_t
            last_t = now
            if dt <= 0:
                continue
            if self._paused:
                last_bytes = self._bytes
                self._emit(now)
                continue
            if self._t_first is not None:
                if not started:
                    started = True
                    self._active = 0.0
                self._active += dt
            db = self._bytes - last_bytes
            last_bytes = self._bytes
            self._window.append((dt, db))
            while len(self._window) > 5:
                self._window.popleft()
            self._emit(now)

            if self._active >= self.duration:
                if not self._stop_reason:
                    self._stop_reason = "达到设定时长"
                self._stop = True
                return
            if self._bytes >= self.cap:
                if not self._stop_reason:
                    self._stop_reason = "达到设定数据量"
                self._stop = True
                return

    def _emit(self, now: float):
        win_t = sum(d for d, _ in self._window)
        win_b = sum(b for _, b in self._window)
        speed = (win_b / win_t) if win_t > 0 else 0.0
        if speed > self._max_speed:
            self._max_speed = speed
        for s in self.stats:
            delta = s.bytes - s._last_bytes
            s._last_bytes = s.bytes
            inst = delta / SAMPLE_INTERVAL
            s.speed = s.speed * 0.55 + inst * 0.45
            if s.status in ("下载中", "连接中") and delta == 0 and self._paused is False:
                pass
        progress = min(1.0, self._bytes / self.cap) if self.cap else 0.0
        self.on_sample({
            "phase": "download",
            "bytes": self._bytes,
            "target": self.cap,
            "progress": progress,
            "speed": speed,
            "avg": self._bytes / self._active if self._active > 0 else 0.0,
            "max": self._max_speed,
            "elapsed": self._active,
            "duration": self.duration,
            "paused": self._paused,
            "active_threads": sum(1 for s in self.stats if s.speed > 1024),
            "threads": [s.as_dict() for s in self.stats],
        })

    def _cleanup_temp(self):
        for p in self._temp_files:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:  # noqa: BLE001
                pass
        self._temp_files.clear()


async def measure_download_round(url: str, threads: int, duration: float, cap_bytes: int,
                                 on_sample: Callable[[dict], None],
                                 on_log: Optional[Callable[[str], None]] = None,
                                 connect_timeout: int = 5, read_timeout: int = 15,
                                 write_to_disk: bool = True, temp_dir: Optional[str] = None,
                                 dynamic: bool = True, probe: Optional[object] = None,
                                 on_test: Optional[Callable[[object], None]] = None,
                                 loop_on_end: bool = False) -> dict:
    """单轮下载测速：先探测（解析短链/验证 Range），再执行真实并发分段下载。

    loop_on_end=True 用于压力测试：数据量目标不再被源文件体积截断，
    读满文件后回绕重新分段，直到达到 GB 级目标或时间上限。
    """
    log = on_log or (lambda m: None)
    session = default_session(connect_timeout, read_timeout)
    try:
        info = await probe_url(session, url, connect_timeout) if probe is None else probe
        if not info.ok:
            return {"ok": False, "error": info.error or "服务器不可用", "url": url,
                    "final_url": info.final_url, "probe": info, "avg_bps": 0.0, "max_bps": 0.0,
                    "bytes": 0, "duration": 0.0, "threads": threads}
        if info.kind == "page":
            return {"ok": False, "url": url, "final_url": info.final_url, "probe": info,
                    "error": "该地址返回的是网页/文本内容，不能作为下载测速资源。请使用直链文件地址。",
                    "avg_bps": 0.0, "max_bps": 0.0, "bytes": 0, "duration": 0.0, "threads": threads}
        if not info.range_verified:
            log("该资源不支持 HTTP Range，多线程分段不可用，将以单连接真实下载测速")
        use_threads = 1 if not info.range_verified else threads
        size = info.content_length
        if loop_on_end:
            cap = cap_bytes
        else:
            cap = min(cap_bytes, size - 1024) if size and size > 2048 else cap_bytes
        test = DownloadTest(
            url=info.final_url or url, threads=use_threads, duration=duration,
            data_cap_bytes=cap, on_sample=on_sample, on_log=log,
            connect_timeout=connect_timeout, read_timeout=read_timeout,
            write_to_disk=write_to_disk, temp_dir=temp_dir, dynamic=dynamic,
            file_size=size, range_supported=info.range_verified, loop_on_end=loop_on_end)
        if on_test:
            on_test(test)
        res = await test.run()
        res["final_url"] = info.final_url
        res["probe"] = info
        res["content_length"] = size
        res["range_supported"] = info.range_verified
        return res
    finally:
        if not session.closed:
            await session.close()