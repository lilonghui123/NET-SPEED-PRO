"""NET SPEED PRO - 服务器探测：重定向解析 / Range 支持 / 文件类型 / 延迟抖动丢包"""
from __future__ import annotations

import asyncio
import statistics
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from urllib.parse import urlparse

import aiohttp

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 NET-SPEED-PRO/1.0")

BINARY_HINTS = ("application/zip", "application/octet-stream", "application/x-", "binary",
                "video/", "application/vnd", "application/pdf", "application/gzip",
                "application/x-7z", "application/x-rar", "image/")


@dataclass
class ProbeInfo:
    ok: bool = False
    input_url: str = ""
    final_url: str = ""
    redirect_chain: List[str] = field(default_factory=list)
    status: int = 0
    content_type: str = ""
    content_length: int = 0
    accept_ranges: bool = False
    range_verified: bool = False
    server: str = ""
    kind: str = "unknown"          # binary | page | unknown
    elapsed_ms: float = 0.0
    error: str = ""
    statuses: List[int] = field(default_factory=list)

    @property
    def size_text(self) -> str:
        if self.content_length <= 0:
            return "未知"
        n = float(self.content_length)
        for u in ("B", "KB", "MB", "GB", "TB"):
            if n < 1024 or u == "TB":
                return f"{n:.2f} {u}" if u != "B" else f"{int(n)} B"
            n /= 1024
        return "未知"

    def summary(self) -> str:
        if not self.ok:
            return f"检测失败：{self.error}"
        parts = [f"状态 {self.status}", self.content_type or "未知类型", f"大小 {self.size_text}"]
        parts.append("支持 Range 分段" if self.range_verified else "不支持 Range 分段")
        if self.redirect_chain:
            parts.append(f"重定向 {len(self.redirect_chain)} 次")
        return " | ".join(parts)


def default_session(connect_timeout: float = 5, read_timeout: float = 15) -> aiohttp.ClientSession:
    timeout = aiohttp.ClientTimeout(total=read_timeout + connect_timeout,
                                    connect=connect_timeout, sock_read=read_timeout)
    connector = aiohttp.TCPConnector(limit=0, force_close=False, enable_cleanup_closed=True,
                                     ttl_dns_cache=120)
    headers = {
        "User-Agent": UA,
        "Accept": "*/*",
        "Accept-Encoding": "identity",
        "Connection": "keep-alive",
    }
    return aiohttp.ClientSession(timeout=timeout, connector=connector, headers=headers,
                                 trust_env=True)


async def probe_url(session: aiohttp.ClientSession, url: str,
                    connect_timeout: int = 5) -> ProbeInfo:
    """真实请求探测：解析重定向、判断类型、验证 HTTP Range 是否可用。"""
    info = ProbeInfo(input_url=url, final_url=url)
    started = time.perf_counter()
    try:
        headers = {"Range": "bytes=0-1", "Cache-Control": "no-cache", "Pragma": "no-cache"}
        async with session.get(url, headers=headers, allow_redirects=True,
                               timeout=aiohttp.ClientTimeout(total=connect_timeout * 3,
                                                             connect=connect_timeout)) as resp:
            info.status = resp.status
            info.final_url = str(resp.url)
            info.content_type = (resp.headers.get("Content-Type") or "").split(";")[0].strip()
            info.server = resp.headers.get("Server") or ""
            info.accept_ranges = (resp.headers.get("Accept-Ranges", "").lower() == "bytes")
            info.redirect_chain = [str(h.url) for h in resp.history]
            info.statuses = [h.status for h in resp.history] + [resp.status]

            cr = resp.headers.get("Content-Range") or ""
            if cr and "/" in cr:
                total = cr.split("/")[-1].strip()
                if total.isdigit():
                    info.content_length = int(total)
            if info.content_length <= 0:
                cl = resp.headers.get("Content-Length")
                if cl and cl.isdigit():
                    info.content_length = int(cl)

            # Range 有效性：206 + Content-Range 才认为真正支持
            info.range_verified = (resp.status == 206 and bool(cr))
            if not info.range_verified and info.accept_ranges and resp.status == 200:
                # Accept-Ranges: bytes 但服务器忽略了 Range，交给二次验证
                info.range_verified = False

            await resp.content.read(2)

            ctype = info.content_type.lower()
            if "text/html" in ctype or "text/plain" in ctype or "application/json" in ctype:
                info.kind = "page"
            elif any(h in ctype for h in BINARY_HINTS) or info.content_length > 5 * 1024 * 1024:
                info.kind = "binary"
            else:
                info.kind = "unknown"
            info.ok = resp.status in (200, 206)
    except asyncio.TimeoutError:
        info.error = "连接或读取超时，请检查网络或更换测速地址"
    except aiohttp.ClientConnectorCertificateError:
        info.error = "SSL 证书校验失败"
    except aiohttp.ClientConnectorError as e:
        info.error = f"无法连接到服务器（{e}）"
    except aiohttp.ClientError as e:
        info.error = f"HTTP 错误：{type(e).__name__}"
    except Exception as e:  # noqa: BLE001
        info.error = f"{type(e).__name__}: {e}"
    info.elapsed_ms = (time.perf_counter() - started) * 1000
    return info


async def resolve_final_url(session: aiohttp.ClientSession, url: str,
                            connect_timeout: int = 5) -> str:
    info = await probe_url(session, url, connect_timeout)
    return info.final_url or url


def host_port(url: str) -> Tuple[str, int]:
    u = urlparse(url)
    host = u.hostname or ""
    if u.port:
        return host, u.port
    return host, 443 if u.scheme == "https" else 80


async def measure_latency(host: str, port: int = 443, count: int = 10,
                          interval: float = 0.12, timeout: float = 3.0) -> dict:
    """TCP 三次握手往返时延测量，返回 ping / jitter / 丢包率。"""
    if not host:
        return {"ok": False, "ping": 0.0, "jitter": 0.0, "loss": 100.0, "samples": [],
                "error": "无法解析主机名"}
    samples: List[float] = []
    failed = 0
    for _ in range(count):
        t0 = time.perf_counter()
        writer = None
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
            rtt = (time.perf_counter() - t0) * 1000.0
            samples.append(rtt)
        except Exception:  # noqa: BLE001
            failed += 1
        finally:
            if writer is not None:
                try:
                    writer.close()
                    await asyncio.wait_for(writer.wait_closed(), timeout=1.0)
                except Exception:  # noqa: BLE001
                    pass
        await asyncio.sleep(interval)

    if not samples:
        return {"ok": False, "ping": 0.0, "jitter": 0.0, "loss": 100.0, "samples": [],
                "error": f"无法与 {host}:{port} 建立任何连接"}
    ping = statistics.median(samples)
    diffs = [abs(samples[i] - samples[i - 1]) for i in range(1, len(samples))]
    jitter = statistics.mean(diffs) if diffs else 0.0
    loss = failed / float(count) * 100.0
    return {"ok": True, "ping": round(ping, 2), "jitter": round(jitter, 2),
            "loss": round(loss, 2), "samples": [round(s, 2) for s in samples], "error": ""}


def recommend_threads(probe: ProbeInfo, max_threads: int = 64) -> int:
    """根据资源与链接特征给出初始线程建议。"""
    base = 8
    if probe.content_length and probe.content_length > 1024 ** 3:
        base = 16
    if probe.content_length and probe.content_length < 20 * 1024 ** 2:
        base = 4
    if not probe.range_verified:
        base = 1
    return max(1, min(max_threads, base))