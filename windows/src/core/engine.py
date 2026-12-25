"""NET SPEED PRO - 测速调度引擎

独立线程中运行 asyncio 事件循环，GUI 通过线程安全队列接收事件，
保证界面永不卡顿，同时避免跨线程直接操作 Qt 控件。
"""
from __future__ import annotations

import asyncio
import queue
import threading
import time
from dataclasses import asdict
from typing import Any, Dict, List, Optional

from .config import Config, temp_dir
from .downloader import measure_download_round
from .probe import (ProbeInfo, default_session, host_port, measure_latency, probe_url,
                    recommend_threads)
from .uploader import UploadTest, check_upload_endpoint


class SpeedEngine:
    def __init__(self, config: Config):
        self.config = config
        self.events: "queue.Queue[dict]" = queue.Queue()
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._job: Optional[asyncio.Task] = None
        self._test = None            # 当前 DownloadTest / UploadTest
        self._stop_flag = False
        self._running = False
        self._lock = threading.Lock()
        self.last_result: Dict[str, Any] = {}

    # ---------------- 生命周期 ----------------
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run_loop, name="SpeedEngine", daemon=True)
        self._thread.start()
        for _ in range(100):
            if self.loop is not None:
                break
            time.sleep(0.02)

    def _run_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_forever()
        finally:
            try:
                self.loop.close()
            except Exception:  # noqa: BLE001
                pass

    def shutdown(self):
        self.stop()
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.loop.stop)
        if self._thread:
            self._thread.join(timeout=2.0)

    # ---------------- 事件 ----------------
    def emit(self, etype: str, **data):
        payload = {"type": etype, "ts": time.time()}
        payload.update(data)
        self.events.put(payload)

    def drain(self) -> List[dict]:
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                break
        return out

    # ---------------- 控制 ----------------
    @property
    def busy(self) -> bool:
        return self._running

    def start_test(self, kind: str = "full", threads: Optional[int] = None,
                   duration: Optional[int] = None, cap_mb: Optional[int] = None,
                   rounds: Optional[int] = None, url: Optional[str] = None,
                   upload_url: Optional[str] = None) -> bool:
        if self._running:
            self.emit("log", message="已有测速任务正在运行")
            return False
        if not self.loop:
            self.emit("error", message="测速引擎尚未初始化")
            return False
        self._stop_flag = False
        self._running = True
        params = {
            "kind": kind,
            "threads": int(threads or self.config.default_threads),
            "duration": int(duration or self.config.duration),
            "cap_mb": int(cap_mb or self.config.data_cap_mb),
            "rounds": int(rounds or self.config.rounds),
            "url": url or self.config.download_url or self.config.speed_url,
            "upload_url": upload_url or self.config.upload_url,
        }
        self._job = asyncio.run_coroutine_threadsafe(self._run_job(params), self.loop)
        return True

    def start_stress(self, direction: str = "download", cap_gb: float = 5.0,
                     duration: int = 300, threads: Optional[int] = None,
                     url: Optional[str] = None, upload_url: Optional[str] = None) -> bool:
        """压力测试：固定 GB 数据量上限 + 固定秒时长上限，先到者结束。"""
        if self._running:
            self.emit("log", message="已有任务正在运行")
            return False
        if not self.loop:
            self.emit("error", message="测速引擎尚未初始化")
            return False
        direction = "upload" if str(direction).lower() == "upload" else "download"
        cap_gb = max(0.5, min(12.0, float(cap_gb)))
        duration = max(30, min(7200, int(duration)))
        self._stop_flag = False
        self._running = True
        params = {
            "kind": "stress",
            "direction": direction,
            "cap_gb": cap_gb,
            "threads": int(threads or self.config.default_threads),
            "duration": duration,
            "cap_mb": 0,
            "rounds": 1,
            "url": url or self.config.download_url or self.config.speed_url,
            "upload_url": upload_url or self.config.upload_url,
        }
        self._job = asyncio.run_coroutine_threadsafe(self._run_job(params), self.loop)
        return True

    def pause(self):
        if self._test is not None:
            try:
                self.loop.call_soon_threadsafe(self._test.pause)  # type: ignore[union-attr]
                self.emit("status", message="已暂停")
            except Exception:  # noqa: BLE001
                pass

    def resume(self):
        if self._test is not None:
            try:
                self.loop.call_soon_threadsafe(self._test.resume)  # type: ignore[union-attr]
                self.emit("status", message="已继续")
            except Exception:  # noqa: BLE001
                pass

    def set_threads(self, n: int) -> bool:
        """测试过程中动态调整线程数。"""
        test = self._test
        if test is not None and hasattr(test, "set_threads") and self.loop:
            asyncio.run_coroutine_threadsafe(test.set_threads(n), self.loop)
            return True
        return False

    def stop(self):
        """优雅停止：先让测速对象收尾，保留已传输数据；4 秒后仍未结束才强制取消。"""
        self._stop_flag = True
        if self._test is not None:
            try:
                self.loop.call_soon_threadsafe(self._test.stop)  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                pass
        if self._job is not None and self.loop:
            job = self._job

            def _force():
                if not job.done():
                    job.cancel()

            self.loop.call_later(4.0, _force)
        if self._running:
            self.emit("status", message="正在停止…")

    def probe_async(self, url: str):
        if self.loop:
            asyncio.run_coroutine_threadsafe(self._do_probe(url), self.loop)

    async def _do_probe(self, url: str):
        session = default_session(self.config.connect_timeout, self.config.read_timeout)
        try:
            self.emit("log", message=f"正在解析并探测 {url} …")
            info = await probe_url(session, url, self.config.connect_timeout)
            self.emit("probe", info=info)
        finally:
            await session.close()

    # ---------------- 多服务器排名 ----------------
    def rank_servers(self, servers: List[Dict[str, Any]]):
        if self.loop:
            asyncio.run_coroutine_threadsafe(self._rank_servers(servers), self.loop)

    async def _rank_servers(self, servers: List[Dict[str, Any]]):
        results: List[Dict[str, Any]] = []
        cfg = self.config
        session = default_session(cfg.connect_timeout, cfg.read_timeout)
        try:
            for s in servers:
                url = s.get("download") or ""
                item = {"name": s.get("name", url), "url": url, "upload": s.get("upload") or "",
                        "ok": False, "ping": 0.0, "speed": 0.0, "error": ""}
                try:
                    info = await probe_url(session, url, cfg.connect_timeout)
                    if not info.ok:
                        item["error"] = info.error
                    elif info.kind == "page":
                        item["error"] = "地址为网页，无法测速"
                    else:
                        host, port = host_port(info.final_url)
                        lat = await measure_latency(host, port, count=4, interval=0.1)
                        item["ping"] = lat["ping"]
                        item["ok"] = True
                        self.emit("log", message=f"检测 {item['name']}：{lat['ping']:.0f} ms，"
                                                 f"开始 2 秒小样本下载…")
                        res = await measure_download_round(
                            url, 2, 2.0, 32 * 1024 * 1024, lambda _s: None,
                            on_log=lambda _m: None, connect_timeout=cfg.connect_timeout,
                            read_timeout=cfg.read_timeout, write_to_disk=False,
                            dynamic=False, probe=info)
                        item["speed"] = res.get("avg_bps", 0.0)
                        item["url"] = info.final_url or url
                except Exception as e:  # noqa: BLE001
                    item["error"] = f"{type(e).__name__}: {e}"
                results.append(item)
                self.emit("log", message=f"服务器 {item['name']}：" +
                          ("可用" if item["ok"] else f"不可用（{item['error']}）"))
        finally:
            await session.close()
        results.sort(key=lambda r: (not r["ok"], r["ping"] or 9999))
        self.emit("servers_ranked", results=results)

    # ---------------- 任务编排 ----------------
    async def _run_job(self, p: Dict[str, Any]):
        started = time.time()
        self.emit("started", params=p)
        try:
            await self._job_body(p, started)
        except asyncio.CancelledError:
            self.emit("log", message="任务已取消")
            self.emit("finished", result=self._build_result(p, started, cancelled=True))
        except Exception as e:  # noqa: BLE001
            self.emit("error", message=f"{type(e).__name__}: {e}")
            self.emit("finished", result=self._build_result(p, started, error=str(e)))
        finally:
            self._running = False
            self._test = None

    async def _job_body(self, p, started):
        cfg = self.config
        session = default_session(cfg.connect_timeout, cfg.read_timeout)
        result: Dict[str, Any] = {
            "server": p["url"], "final_url": p["url"], "ping": 0.0, "jitter": 0.0,
            "loss": 0.0, "dl_avg": 0.0, "dl_max": 0.0, "ul_avg": 0.0, "ul_max": 0.0,
            "threads": p["threads"], "handshake_ms": 0.0, "bytes_dl": 0, "bytes_ul": 0,
            "rounds": [], "notes": [],
        }
        try:
            if p.get("kind") == "stress":
                await self._stress_job(p, started, result, session)
                return
            # 1) 探测：短链解析 / 类型 / Range
            self.emit("phase", phase="probe", text="正在解析测速地址并检测服务器能力…")
            info: ProbeInfo = await probe_url(session, p["url"], cfg.connect_timeout)
            self.emit("probe", info=info)
            result["final_url"] = info.final_url
            result["server"] = info.final_url or p["url"]
            result["handshake_ms"] = round(info.elapsed_ms, 1)
            result["content_length"] = info.content_length
            result["range_supported"] = info.range_verified
            result["content_type"] = info.content_type

            if not info.ok:
                self.emit("error", message=f"测速地址不可用：{info.error}")
                result["error"] = info.error or "测速地址不可用"
                self.emit("finished", result=self._merge(result, p, started))
                return
            if info.kind == "page":
                msg = ("该地址返回网页/文本内容，无法用于下载测速。请在“设置”中填写一个直链文件地址"
                       "（例如 OVH 100MB 测试文件或 Cloudflare 测速流）。")
                self.emit("error", message=msg)
                result["error"] = msg
                self.emit("finished", result=self._merge(result, p, started))
                return
            if not info.range_verified:
                result["notes"].append("服务器不支持 Range，多线程分段降级为单连接真实下载")
                self.emit("log", message=result["notes"][-1])

            # 2) 延迟 / 抖动 / 丢包
            self.emit("phase", phase="ping", text="正在测量网络延迟、抖动与丢包率…")
            host, port = host_port(info.final_url or p["url"])
            lat = await measure_latency(host, port, count=10, interval=0.1,
                                        timeout=min(3.0, cfg.connect_timeout))
            result.update({"ping": lat["ping"], "jitter": lat["jitter"], "loss": lat["loss"]})
            self.emit("latency", **lat, host=host)

            threads = p["threads"]
            if cfg.auto_threads:
                threads = recommend_threads(info, cfg.max_threads)
                result["threads"] = threads
                self.emit("log", message=f"自动线程选择：{threads} 线程")

            # 3) 下载多轮
            if p["kind"] in ("full", "download"):
                cap = p["cap_mb"] * 1024 * 1024
                for r in range(p["rounds"]):
                    if self._stop_flag:
                        break
                    self.emit("phase", phase="download",
                              text=f"下载测速 第 {r + 1}/{p['rounds']} 轮 · {threads} 线程")
                    self.emit("round", index=r + 1, total=p["rounds"], phase="download")
                    test_holder = {}

                    def on_sample(s, rr=r):
                        self.emit("sample", **s, round=rr)

                    res = await measure_download_round(
                        p["url"], threads, p["duration"], cap, on_sample,
                        on_log=lambda m: self.emit("log", message=m),
                        connect_timeout=cfg.connect_timeout, read_timeout=cfg.read_timeout,
                        write_to_disk=cfg.write_to_disk, temp_dir=str(temp_dir()),
                        dynamic=cfg.dynamic_adjust, probe=info,
                        on_test=lambda t: setattr(self, "_test", t))
                    self._test = None
                    if not res.get("ok"):
                        self.emit("error", message=res.get("error", "下载测速失败"))
                        result["error"] = res.get("error", "下载测速失败")
                        break
                    result["rounds"].append({"phase": "download", "index": r + 1,
                                             "avg": res["avg_bps"], "max": res["max_bps"],
                                             "bytes": res["bytes"], "duration": res["duration"]})
                    result["bytes_dl"] += res["bytes"]
                    result["dl_max"] = max(result["dl_max"], res["max_bps"])
                    self.emit("log", message=(
                        f"第 {r + 1} 轮完成：平均 {res['avg_bps'] / 1e6 * 8:.2f} Mbps，"
                        f"峰值 {res['max_bps'] / 1e6 * 8:.2f} Mbps，"
                        f"传输 {res['bytes'] / 1048576:.1f} MB / {res['duration']:.1f}s"))
                    await asyncio.sleep(0.4)
                dl_runs = [x for x in result["rounds"] if x["phase"] == "download"]
                if dl_runs:
                    result["dl_avg"] = sum(x["avg"] for x in dl_runs) / len(dl_runs)

            # 4) 上传
            if p["kind"] in ("full", "upload") and cfg.test_upload and not self._stop_flag:
                self.emit("phase", phase="upload_check", text="正在验证上传测试接口…")
                chk = await check_upload_endpoint(session, p["upload_url"], cfg.connect_timeout)
                if not chk["ok"]:
                    msg = f"上传接口不可用（{chk['error']}），已跳过上传测速"
                    result["notes"].append(msg)
                    self.emit("log", message=msg)
                else:
                    up_threads = 1 if p["kind"] == "upload" else max(2, min(8, threads))
                    cap = p["cap_mb"] * 1024 * 1024
                    for r in range(p["rounds"] if p["kind"] == "full" else 1):
                        if self._stop_flag:
                            break
                        self.emit("phase", phase="upload",
                                  text=f"上传测速 第 {r + 1} 轮 · {up_threads} 线程")
                        self.emit("round", index=r + 1, total=1, phase="upload")
                        test = UploadTest(p["upload_url"], up_threads, p["duration"], cap,
                                          on_sample=lambda s: self.emit("sample", **s),
                                          on_log=lambda m: self.emit("log", message=m),
                                          connect_timeout=cfg.connect_timeout,
                                          read_timeout=max(30, cfg.read_timeout))
                        self._test = test
                        res = await test.run()
                        self._test = None
                        if res.get("ok"):
                            result["rounds"].append({"phase": "upload", "index": r + 1,
                                                     "avg": res["avg_bps"],
                                                     "max": res["max_bps"],
                                                     "bytes": res["bytes"],
                                                     "duration": res["duration"]})
                            result["bytes_ul"] += res["bytes"]
                            result["ul_max"] = max(result["ul_max"], res["max_bps"])
                            result["ul_avg"] = res["avg_bps"]
                            self.emit("log", message=(
                                f"上传完成：平均 {res['avg_bps'] / 1e6 * 8:.2f} Mbps，"
                                f"峰值 {res['max_bps'] / 1e6 * 8:.2f} Mbps，"
                                f"传输 {res['bytes'] / 1048576:.1f} MB"))
                        else:
                            msg = res.get("error") or "上传测速未获得有效数据"
                            result["notes"].append(msg)
                            self.emit("log", message=msg)
                        await asyncio.sleep(0.3)

            self.emit("finished", result=self._merge(result, p, started))
        finally:
            await session.close()
            if cfg.cleanup_temp:
                try:
                    for f in temp_dir().glob("nsp_*.tmp"):
                        f.unlink(missing_ok=True)
                except Exception:  # noqa: BLE001
                    pass

    async def _stress_job(self, p, started, result, session):
        """压力测试主体：单方向持续真实传输，数据量(GB)或时长(秒)先到即停。"""
        cfg = self.config
        direction = p.get("direction", "download")
        cap_gb = float(p.get("cap_gb", 5.0))
        cap_bytes = int(cap_gb * 1024 ** 3)
        duration = float(p.get("duration", 300))
        threads = max(1, min(cfg.max_threads, int(p.get("threads", cfg.default_threads))))
        result["stress"] = {"direction": direction, "cap_gb": cap_gb, "duration_cap": duration}
        result["threads"] = threads

        self.emit("phase", phase="probe", text="正在解析压测源并检测服务器能力…")
        info: ProbeInfo = await probe_url(session, p["url"], cfg.connect_timeout)
        self.emit("probe", info=info)
        result["final_url"] = info.final_url
        result["server"] = info.final_url or p["url"]
        result["handshake_ms"] = round(info.elapsed_ms, 1)
        result["content_length"] = info.content_length
        result["range_supported"] = info.range_verified
        result["content_type"] = info.content_type

        if not info.ok:
            msg = f"压测源不可用：{info.error}"
            self.emit("error", message=msg)
            result["error"] = msg
            self.emit("finished", result=self._merge(result, p, started))
            return
        if info.kind == "page":
            msg = "该地址返回网页/文本内容，无法用于压测，请使用直链文件地址。"
            self.emit("error", message=msg)
            result["error"] = msg
            self.emit("finished", result=self._merge(result, p, started))
            return
        if direction == "download" and not info.range_verified:
            result["notes"].append("服务器不支持 Range，压测降级为单连接真实下载")
            self.emit("log", message=result["notes"][-1])

        self.emit("phase", phase="ping", text="正在测量网络延迟、抖动与丢包率…")
        host, port = host_port(info.final_url or p["url"])
        lat = await measure_latency(host, port, count=10, interval=0.1,
                                   timeout=min(3.0, cfg.connect_timeout))
        result.update({"ping": lat["ping"], "jitter": lat["jitter"], "loss": lat["loss"]})
        self.emit("latency", **lat, host=host)

        cap_text = f"{cap_gb:g} GB"
        if direction == "upload":
            self.emit("phase", phase="upload_check", text="正在验证上传压测接口…")
            chk = await check_upload_endpoint(session, p["upload_url"], cfg.connect_timeout)
            if not chk["ok"]:
                msg = f"上传接口不可用（{chk['error']}）"
                self.emit("error", message=msg)
                result["error"] = msg
                self.emit("finished", result=self._merge(result, p, started))
                return
            self.emit("phase", phase="stress_up",
                      text=f"上传压测 · 目标 {cap_text} · 上限 {duration:.0f} 秒 · {threads} 线程")
            test = UploadTest(p["upload_url"], threads, duration, cap_bytes,
                              on_sample=lambda s: self.emit("sample", **s),
                              on_log=lambda m: self.emit("log", message=m),
                              connect_timeout=cfg.connect_timeout,
                              read_timeout=max(30, cfg.read_timeout))
            self._test = test
            res = await test.run()
            self._test = None
            if not res.get("ok"):
                msg = res.get("error") or "上传压测未获得有效数据"
                self.emit("error", message=msg)
                result["error"] = msg
            else:
                result["bytes_ul"] = res["bytes"]
                result["ul_avg"] = res["avg_bps"]
                result["ul_max"] = res["max_bps"]
                result["rounds"].append({"phase": "upload", "index": 1,
                                         "avg": res["avg_bps"], "max": res["max_bps"],
                                         "bytes": res["bytes"], "duration": res["duration"]})
                self.emit("log", message=(
                    f"上传压测完成：平均 {res['avg_bps'] / 1e6 * 8:.2f} Mbps，"
                    f"峰值 {res['max_bps'] / 1e6 * 8:.2f} Mbps，"
                    f"传输 {res['bytes'] / 1024 ** 3:.2f} GB / {res['duration']:.1f}s"))
        else:
            self.emit("phase", phase="stress_down",
                      text=f"下载压测 · 目标 {cap_text} · 上限 {duration:.0f} 秒 · {threads} 线程")
            res = await measure_download_round(
                p["url"], threads, duration, cap_bytes,
                lambda s: self.emit("sample", **s),
                on_log=lambda m: self.emit("log", message=m),
                connect_timeout=cfg.connect_timeout, read_timeout=cfg.read_timeout,
                write_to_disk=False, dynamic=cfg.dynamic_adjust, probe=info,
                on_test=lambda t: setattr(self, "_test", t), loop_on_end=True)
            self._test = None
            if not res.get("ok"):
                msg = res.get("error", "下载压测失败")
                self.emit("error", message=msg)
                result["error"] = msg
            else:
                result["bytes_dl"] = res["bytes"]
                result["dl_avg"] = res["avg_bps"]
                result["dl_max"] = res["max_bps"]
                result["rounds"].append({"phase": "download", "index": 1,
                                         "avg": res["avg_bps"], "max": res["max_bps"],
                                         "bytes": res["bytes"], "duration": res["duration"]})
                self.emit("log", message=(
                    f"下载压测完成：平均 {res['avg_bps'] / 1e6 * 8:.2f} Mbps，"
                    f"峰值 {res['max_bps'] / 1e6 * 8:.2f} Mbps，"
                    f"传输 {res['bytes'] / 1024 ** 3:.2f} GB / {res['duration']:.1f}s"))

        self.emit("finished", result=self._merge(result, p, started))

    def _merge(self, result: Dict[str, Any], p: Dict[str, Any], started: float) -> Dict[str, Any]:
        result.setdefault("threads", p["threads"])
        result.update({
            "kind": p["kind"],
            "duration": round(time.time() - started, 2),
            "test_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started)),
            "duration_setting": p["duration"],
            "cap_mb": p["cap_mb"],
            "cap_gb": p.get("cap_gb", 0),
            "stress_direction": p.get("direction", ""),
            "rounds_count": p["rounds"],
            "upload_url": p["upload_url"],
            "cancelled": bool(self._stop_flag),
            "ok": bool(result.get("dl_avg") or result.get("ul_avg") or result.get("ping")),
        })
        self.last_result = result
        return result

    def _build_result(self, p, started, cancelled=False, error=""):
        r = {"server": p.get("url", ""), "final_url": p.get("url", ""), "threads": p.get("threads", 0),
             "ping": 0.0, "jitter": 0.0, "loss": 0.0, "dl_avg": 0.0, "dl_max": 0.0,
             "ul_avg": 0.0, "ul_max": 0.0, "rounds": [], "bytes_dl": 0, "bytes_ul": 0,
             "notes": [], "cancelled": cancelled, "ok": False}
        if error:
            r["error"] = error
        return self._merge(r, p, started)