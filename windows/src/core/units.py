"""NET SPEED PRO - 单位换算与格式化"""
from __future__ import annotations

UNITS = ("Mbps", "MB/s", "KB/s")


def bps_to(bps: float, unit: str = "Mbps") -> float:
    """bps: 字节/秒。返回指定单位的数值。"""
    bps = max(0.0, float(bps or 0))
    if unit == "MB/s":
        return bps / 1048576.0
    if unit == "KB/s":
        return bps / 1024.0
    return bps * 8.0 / 1e6          # Mbps


def fmt_speed(bps: float, unit: str = "Mbps", digits: int = 2) -> str:
    v = bps_to(bps, unit)
    if v >= 1000:
        return f"{v:,.0f}"
    if v >= 100:
        return f"{v:.1f}"
    return f"{v:.{digits}f}"


def fmt_bytes(n: float) -> str:
    n = float(n or 0)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.2f} {u}"
        n /= 1024.0
    return "0 B"