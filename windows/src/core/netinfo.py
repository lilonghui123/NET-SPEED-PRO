"""NET SPEED PRO - 本机网络环境探测（网卡 / 内网 IP / 网关 / 联网状态）

启动性能约定（v1.0.2 起）：
- 网卡 / 网关 / DNS 合并成一次 PowerShell 调用（原来是 3 次子进程，冷启动约 2.7 秒）
- 结果同时缓存进内存与磁盘，下次启动先用缓存秒开，再后台刷新
- 任何函数都不得在 GUI 线程里同步调用；界面侧请走后台线程
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional

_CACHE: Dict[str, Any] = {}
_MEM_TTL = 30.0        # 进程内硬件信息缓存（秒）
_DISK_TTL = 12 * 3600  # 磁盘缓存有效期（秒）

# 一次取回网卡 + 默认网关 + DNS，避免反复起 PowerShell
_HW_SCRIPT = (
    "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "$a=Get-NetAdapter|Where-Object {$_.Status -eq 'Up'}|"
    "Select-Object -First 6 Name,InterfaceDescription,LinkSpeed,MacAddress;"
    "$g=(Get-NetRoute -DestinationPrefix '0.0.0.0/0'|Sort-Object RouteMetric|"
    "Select-Object -First 1).NextHop;"
    "$d=(Get-DnsClientServerAddress -AddressFamily IPv4).ServerAddresses|"
    "Where-Object {$_}|Select-Object -Unique;"
    "ConvertTo-Json -Compress -Depth 4 -InputObject @{adapters=@($a);gateway=[string]$g;dns=@($d)}"
)


def _no_window_kwargs() -> dict:
    if sys.platform.startswith("win"):
        return {"creationflags": 0x08000000}  # CREATE_NO_WINDOW
    return {}


def _cache_file() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "NetSpeedPro", "netenv.json")


def _run_ps(script: str, timeout: float = 8.0) -> Optional[Any]:
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, **_no_window_kwargs())
        raw = (p.stdout or "").strip()
        if not raw:
            return None
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        return None


def _probe_hardware() -> Dict[str, Any]:
    """一次 PowerShell 调用取回网卡 / 网关 / DNS。"""
    if not sys.platform.startswith("win"):
        return {"adapters": [], "gateway": "", "dns": []}
    data = _run_ps(_HW_SCRIPT) or {}
    if not isinstance(data, dict):
        data = {}
    ads: List[Dict[str, Any]] = []
    raw_ads = data.get("adapters") or []
    if isinstance(raw_ads, dict):
        raw_ads = [raw_ads]
    for d in raw_ads:
        if not isinstance(d, dict):
            continue
        ads.append({
            "name": d.get("Name", ""),
            "desc": d.get("InterfaceDescription", ""),
            "speed": d.get("LinkSpeed", ""),
            "mac": d.get("MacAddress", ""),
        })
    dns = data.get("dns") or []
    if isinstance(dns, str):
        dns = [dns]
    gw = data.get("gateway") or ""
    return {"adapters": ads, "gateway": str(gw).strip(), "dns": [x for x in dns if x]}


def _hardware(refresh: bool = False) -> Dict[str, Any]:
    now = time.time()
    hit = _CACHE.get("hw")
    if hit and not refresh and now - hit["ts"] < _MEM_TTL:
        return hit["data"]
    data = _probe_hardware()
    _CACHE["hw"] = {"ts": now, "data": data}
    return data


def local_ip() -> str:
    """通过 UDP 路由表推断本地出口 IPv4（不会真正发包）。"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("223.5.5.5", 53))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:  # noqa: BLE001
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:  # noqa: BLE001
            return "127.0.0.1"


def hostname() -> str:
    try:
        return socket.gethostname()
    except Exception:  # noqa: BLE001
        return "未知"


def adapters(refresh: bool = False) -> List[Dict[str, Any]]:
    ads = _hardware(refresh).get("adapters") or []
    if ads:
        return ads
    return [{"name": "默认网络接口", "desc": "自动检测", "speed": "未知", "mac": ""}]


def default_gateway() -> str:
    return _hardware(False).get("gateway") or ""


def internet_ok(timeout: float = 1.0) -> bool:
    for host in ("223.5.5.5", "1.1.1.1", "114.114.114.114"):
        try:
            s = socket.create_connection((host, 53), timeout=timeout)
            s.close()
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


def dns_servers() -> List[str]:
    return _hardware(False).get("dns") or []


def _pack(hw: Dict[str, Any]) -> Dict[str, Any]:
    ads = hw.get("adapters") or []
    return {
        "hostname": hostname(),
        "local_ip": local_ip(),
        "gateway": hw.get("gateway") or "",
        "adapters": ads or [{"name": "默认网络接口", "desc": "自动检测",
                             "speed": "未知", "mac": ""}],
        "primary_adapter": (ads[0]["desc"] if ads else "未知"),
        "link_speed": (ads[0]["speed"] if ads else "未知"),
        "dns": hw.get("dns") or [],
    }


def fast_summary() -> Dict[str, Any]:
    """只用 socket + 内存/磁盘缓存拼一份摘要：无子进程、无网络请求，可于 GUI 线程调用。"""
    env = cached_summary() or {}
    if not env:
        env = _pack({"adapters": [], "gateway": "", "dns": []})
    env = dict(env)
    env["hostname"] = hostname()
    env["local_ip"] = local_ip()
    return env


def environment_summary(refresh: bool = False) -> Dict[str, Any]:
    """完整体检：一次 PowerShell 取硬件信息 + TCP 探测联网状态。耗时数百毫秒，必须放后台线程。"""
    env = _pack(_hardware(refresh))
    env["online"] = internet_ok()
    save_disk_cache(env)
    return env


def cached_summary() -> Optional[Dict[str, Any]]:
    """读取磁盘缓存（供启动瞬间填充界面），过期则返回 None。"""
    cur = _CACHE.get("disk")
    if cur is not None:
        return cur
    path = _cache_file()
    try:
        st = os.stat(path)
        if time.time() - st.st_mtime > _DISK_TTL:
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data.get("local_ip"):
            _CACHE["disk"] = data
            return data
    except Exception:  # noqa: BLE001
        return None
    return None


def save_disk_cache(env: Dict[str, Any]) -> None:
    _CACHE["disk"] = dict(env)
    try:
        path = _cache_file()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(env, f, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass