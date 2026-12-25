"""
NET SPEED PRO V1.0 - 配置管理
配置保存在 %APPDATA%\\NetSpeedPro\\config.json，安装到任意盘符均可写。
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, List

APP_NAME = "NET SPEED PRO"
APP_VERSION = "1.2.0"


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    p = Path(base) / "NetSpeedPro"
    p.mkdir(parents=True, exist_ok=True)
    return p


def temp_dir() -> Path:
    p = Path(os.environ.get("TEMP", str(Path.home()))) / "NetSpeedPro" / "cache"
    p.mkdir(parents=True, exist_ok=True)
    return p


DEFAULT_SERVERS: List[Dict[str, Any]] = [
    {
        "name": "网易 CDN (短链解析)",
        "download": "https://url.163.com/MN2",
        "upload": "https://speed.cloudflare.com/__up",
        "note": "默认测速源，短链自动解析为最终二进制资源",
    },
    {
        "name": "OVH 100MB 测试文件",
        "download": "https://proof.ovh.net/files/100Mb.dat",
        "upload": "https://speed.cloudflare.com/__up",
        "note": "海外节点，100MB 固定文件",
    },
    {
        "name": "Cloudflare Speed",
        "download": "https://speed.cloudflare.com/__down?bytes=209715200",
        "upload": "https://speed.cloudflare.com/__up",
        "note": "按需生成 200MB 数据流",
    },
]


@dataclass
class Config:
    # ---------- 测速地址 ----------
    speed_url: str = "https://url.163.com/MN2"
    download_url: str = "https://url.163.com/MN2"
    upload_url: str = "https://speed.cloudflare.com/__up"

    # ---------- 线程 ----------
    max_threads: int = 64
    default_threads: int = 8
    auto_threads: bool = True
    dynamic_adjust: bool = True

    # ---------- 测试参数 ----------
    duration: int = 10              # 单轮下载/上传测速时长(秒)
    data_cap_mb: int = 800          # 单轮最大数据量(MB)
    rounds: int = 1                 # 多轮测速轮数
    auto_interval: int = 300        # 自动测速间隔(秒)

    # ---------- 超时 ----------
    connect_timeout: int = 5
    read_timeout: int = 15

    # ---------- 行为 ----------
    unit: str = "Mbps"
    write_to_disk: bool = True
    cleanup_temp: bool = True
    auto_loop: bool = False
    auto_start: bool = False
    start_minimized: bool = False
    tray_enabled: bool = True
    minimize_to_tray: bool = True
    test_upload: bool = True
    history_limit: int = 1000
    last_server: str = "网易 CDN (短链解析)"
    theme: str = "system"                # system=跟随系统 / light=浅色 / dark=深色

    servers: List[Dict[str, Any]] = field(default_factory=lambda: [dict(s) for s in DEFAULT_SERVERS])

    # ---------- 压力测试 ----------
    stress_cap_gb: float = 5.0       # 数据量上限(GB)，0.5–12
    stress_duration: int = 300       # 时长上限(秒)，30–7200
    stress_direction: str = "download"   # download=下载压力 / upload=上传压力
    stress_threads: int = 16

    # ---------- 仪表盘 ----------
    gauge_scale_max: int = 0                  # 0=自动跟随峰值；>0 固定刻度上限（当前速度单位）
    gauge_show_sub: bool = True               # 中央显示反方向速度
    gauge_metrics: str = "threads,ping,jitter,loss"   # 迷你指标的显示项与顺序
    gauge_metric_rows: int = 1                # 1=单行等分；2=两行 2×2

    # ---------------- 持久化 ----------------
    @staticmethod
    def path() -> Path:
        return app_data_dir() / "config.json"

    @classmethod
    def load(cls) -> "Config":
        p = cls.path()
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
                data = {k: v for k, v in raw.items() if k in known}
                cfg = cls(**data)
                if not cfg.servers:
                    cfg.servers = [dict(s) for s in DEFAULT_SERVERS]
                return cfg
            except Exception:
                pass
        return cls()

    def save(self) -> None:
        try:
            self.path().write_text(
                json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    def clamp(self) -> None:
        self.max_threads = max(1, min(128, int(self.max_threads)))
        self.default_threads = max(1, min(self.max_threads, int(self.default_threads)))
        self.duration = max(3, min(120, int(self.duration)))
        self.data_cap_mb = max(10, min(4096, int(self.data_cap_mb)))
        self.rounds = max(1, min(5, int(self.rounds)))
        self.auto_interval = max(30, min(36000, int(self.auto_interval)))
        self.connect_timeout = max(2, min(60, int(self.connect_timeout)))
        self.read_timeout = max(5, min(180, int(self.read_timeout)))
        if self.unit not in ("Mbps", "MB/s", "KB/s"):
            self.unit = "Mbps"
        self.gauge_scale_max = max(0, min(100000, int(self.gauge_scale_max)))
        if self.theme not in ("system", "light", "dark"):
            self.theme = "system"
        self.gauge_metric_rows = 2 if int(self.gauge_metric_rows) == 2 else 1
        keys = [k for k in str(self.gauge_metrics).split(",") if k in ("threads", "ping", "jitter", "loss")]
        self.gauge_metrics = ",".join(dict.fromkeys(keys))
        # 压力测试参数独立于普通测速区间
        try:
            self.stress_cap_gb = max(0.5, min(12.0, float(self.stress_cap_gb)))
        except (TypeError, ValueError):
            self.stress_cap_gb = 5.0
        self.stress_duration = max(30, min(7200, int(self.stress_duration)))
        if self.stress_direction not in ("download", "upload"):
            self.stress_direction = "download"
        self.stress_threads = max(1, min(self.max_threads, int(self.stress_threads)))