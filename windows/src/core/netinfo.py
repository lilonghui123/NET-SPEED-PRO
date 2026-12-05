"""NET SPEED PRO - 本机网络环境探测（网卡 / 内网 IP / 网关 / 联网状态）"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
from typing import Any, Dict, List

_CACHE: Dict[str, Any] = {}


def _no_window_kwargs() -> dict:
    if sys.platform.startswith("win"):
        return {"creationflags": 0x08000000}  # CREATE_NO_WINDOW
    return {}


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
    """读取物理/虚拟网卡信息，结果缓存 60 秒。"""
    if not refresh and "adapters" in _CACHE:
        return _CACHE["adapters"]
    out: List[Dict[str, Any]] = []
    if sys.platform.startswith("win"):
        ps = (
            "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} | "
            "Select-Object -First 6 Name,InterfaceDescription,LinkSpeed,MacAddress | ConvertTo-Json -Compress"
        )
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=8, **_no_window_kwargs())
            raw = (p.stdout or "").strip()
            if raw:
                data = json.loads(raw)
                if isinstance(data, dict):
                    data = [data]
                for d in data:
                    out.append({
                        "name": d.get("Name", ""),
                        "desc": d.get("InterfaceDescription", ""),
                        "speed": d.get("LinkSpeed", ""),
                        "mac": d.get("MacAddress", ""),
                    })
        except Exception:  # noqa: BLE001
            pass
    if not out:
        out.append({"name": "默认网络接口", "desc": "自动检测", "speed": "未知", "mac": ""})
    _CACHE["adapters"] = out
    return out


def default_gateway() -> str:
    if "gateway" in _CACHE:
        return _CACHE["gateway"]
    gw = ""
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8; (Get-NetRoute -DestinationPrefix '0.0.0.0/0' | "
                            "Sort-Object RouteMetric | Select-Object -First 1).NextHop"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=8, **_no_window_kwargs())
        gw = (p.stdout or "").strip()
    except Exception:  # noqa: BLE001
        pass
    _CACHE["gateway"] = gw
    return gw


def internet_ok(timeout: float = 1.5) -> bool:
    for host in ("223.5.5.5", "1.1.1.1", "114.114.114.114"):
        try:
            s = socket.create_connection((host, 53), timeout=timeout)
            s.close()
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


def dns_servers() -> List[str]:
    out: List[str] = []
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8; (Get-DnsClientServerAddress -AddressFamily IPv4).ServerAddresses | "
                            "Select-Object -Unique | ConvertTo-Json -Compress"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=8, **_no_window_kwargs())
        raw = (p.stdout or "").strip()
        if raw:
            data = json.loads(raw)
            out = [data] if isinstance(data, str) else list(data)
    except Exception:  # noqa: BLE001
        pass
    return [x for x in out if x]


def environment_summary(refresh: bool = False) -> Dict[str, Any]:
    ads = adapters(refresh)
    return {
        "hostname": hostname(),
        "local_ip": local_ip(),
        "gateway": default_gateway(),
        "adapters": ads,
        "primary_adapter": ads[0]["desc"] if ads else "未知",
        "link_speed": ads[0]["speed"] if ads else "未知",
        "dns": dns_servers(),
        "online": internet_ok(),
    }