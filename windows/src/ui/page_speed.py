"""NET SPEED PRO - 主测速页"""
from __future__ import annotations

from typing import Any, Dict, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QLabel, QPlainTextEdit,
                               QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from core.config import Config
from core.units import bps_to, fmt_bytes, fmt_speed
from . import theme
from .gauge import SpeedGauge
from .widgets import Card, KeyValueRow, Tile, hline

# 注意：charts（pyqtgraph）改为首帧之后在 build_charts() 里延迟导入，
# 冷启动可少等约 0.8 秒；在此之前 speed_chart / lat_chart 为 None。

THREAD_PRESETS = [1, 2, 4, 8, 16, 32, 64]


class SpeedPage(QWidget):
    request_start = Signal()
    request_stop = Signal()
    request_pause = Signal(bool)
    request_probe = Signal()
    request_report = Signal()
    threads_changed = Signal(int)

    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.unit = cfg.unit
        self.cur_dl = 0.0
        self.cur_ul = 0.0
        self.max_dl = 0.0
        self.max_ul = 0.0
        self.avg_dl = 0.0
        self.avg_ul = 0.0
        self.ping = 0.0
        self.jitter = 0.0
        self.loss = 0.0
        self.progress = 0.0
        self.running = False
        self.paused = False
        self.last_result: Dict[str, Any] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        top = QHBoxLayout()
        top.setSpacing(12)

        # ---------- 左：仪表盘 ----------
        gcard = Card()
        gcard.setFixedWidth(540)
        gcard._outer.setContentsMargins(8, 8, 8, 8)
        self.gauge = SpeedGauge()
        self._apply_gauge_cfg()
        gcard.add(self.gauge)

        self.server_line = QLabel("测速服务器：未检测")
        self.server_line.setObjectName("Mono")
        self.server_line.setWordWrap(True)
        self.server_line.setAlignment(Qt.AlignCenter)
        self.server_line.setStyleSheet(f"color:{theme.MUTED};font-size:11px;")
        gcard.add(self.server_line)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(6)
        gcard.add(self.progress_bar)

        ctrl = QHBoxLayout()
        ctrl.setSpacing(8)
        self.btn_start = QPushButton("开始测速")
        self.btn_start.setObjectName("Primary")
        self.btn_start.setMinimumWidth(140)
        self.btn_start.setCursor(Qt.PointingHandCursor)
        self.btn_pause = QPushButton("暂停")
        self.btn_pause.setObjectName("Ghost")
        self.btn_pause.setEnabled(False)
        self.btn_pause.setCursor(Qt.PointingHandCursor)
        self.btn_stop = QPushButton("停止")
        self.btn_stop.setObjectName("Danger")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setCursor(Qt.PointingHandCursor)
        ctrl.addWidget(self.btn_start)
        ctrl.addWidget(self.btn_pause)
        ctrl.addWidget(self.btn_stop)
        ctrl.addStretch(1)
        gcard.add(ctrl)
        top.addWidget(gcard)

        # ---------- 右：配置 + 指标 ----------
        right = QVBoxLayout()
        right.setSpacing(12)

        cfg_card = Card("快速配置", "点击线程数即时生效")
        row = QHBoxLayout()
        row.setSpacing(6)
        self.chips = []
        for n in THREAD_PRESETS:
            b = QPushButton(f"{n}")
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(26)
            b.clicked.connect(lambda _=False, v=n: self._choose_threads(v))
            row.addWidget(b)
            self.chips.append((n, b))
        self.spin_threads = QSpinBox()
        self.spin_threads.setRange(1, 128)
        self.spin_threads.setValue(cfg.default_threads)
        self.spin_threads.setFixedWidth(104)
        self.spin_threads.setPrefix("自定义 ")
        self.spin_threads.valueChanged.connect(self._on_spin_threads)
        row.addWidget(self.spin_threads)
        row.addStretch(1)
        cfg_card.add(row)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        row2.addWidget(QLabel("时长"))
        self.spin_dur = QSpinBox()
        self.spin_dur.setRange(3, 120)
        self.spin_dur.setSuffix(" 秒")
        self.spin_dur.setValue(cfg.duration)
        self.spin_dur.setFixedWidth(92)
        row2.addWidget(self.spin_dur)
        row2.addWidget(QLabel("数据量上限"))
        self.spin_cap = QSpinBox()
        self.spin_cap.setRange(10, 4096)
        self.spin_cap.setSuffix(" MB")
        self.spin_cap.setValue(cfg.data_cap_mb)
        self.spin_cap.setFixedWidth(112)
        row2.addWidget(self.spin_cap)
        row2.addWidget(QLabel("轮数"))
        self.spin_rounds = QSpinBox()
        self.spin_rounds.setRange(1, 5)
        self.spin_rounds.setValue(cfg.rounds)
        self.spin_rounds.setFixedWidth(64)
        row2.addWidget(self.spin_rounds)
        row2.addStretch(1)
        self.btn_probe = QPushButton("检测地址")
        self.btn_probe.setObjectName("Ghost")
        self.btn_probe.setCursor(Qt.PointingHandCursor)
        self.btn_probe.clicked.connect(self.request_probe.emit)
        row2.addWidget(self.btn_probe)
        cfg_card.add(row2)
        right.addWidget(cfg_card)

        tiles = QGridLayout()
        tiles.setSpacing(10)
        self.t_dl = Tile("当前下载", "0.00", self.unit, theme.CYAN)
        self.t_ul = Tile("当前上传", "0.00", self.unit, theme.BLUE)
        self.t_dl_avg = Tile("平均下载", "0.00", self.unit)
        self.t_dl_max = Tile("最大下载", "0.00", self.unit)
        self.t_ul_avg = Tile("平均上传", "0.00", self.unit)
        self.t_ul_max = Tile("最大上传", "0.00", self.unit)
        self.t_ping = Tile("网络延迟", "0", "ms", theme.GREEN)
        self.t_jitter = Tile("网络抖动", "0.0", "ms", theme.AMBER)
        for i, t in enumerate([self.t_dl, self.t_ul, self.t_dl_avg, self.t_dl_max,
                               self.t_ul_avg, self.t_ul_max, self.t_ping, self.t_jitter]):
            tiles.addWidget(t, i // 4, i % 4)
        right.addLayout(tiles)

        info = Card("服务器与链路", "")
        self.kv_url = KeyValueRow("测速网址", cfg.speed_url)
        self.kv_final = KeyValueRow("最终地址", "待检测")
        self.kv_size = KeyValueRow("资源大小", "-")
        self.kv_range = KeyValueRow("Range 分段", "-")
        self.kv_type = KeyValueRow("内容类型", "-")
        self.kv_handshake = KeyValueRow("握手耗时", "-")
        self.kv_bytes = KeyValueRow("本次传输", "-")
        self.kv_loss = KeyValueRow("丢包率", "0 %")
        self.kv_local = KeyValueRow("本机 / 网卡", "-")
        self.kv_link = KeyValueRow("链路速率", "-")
        grid2 = QGridLayout()
        grid2.setHorizontalSpacing(22)
        grid2.setVerticalSpacing(2)
        pairs = [(self.kv_url, self.kv_size), (self.kv_final, self.kv_range),
                 (self.kv_type, self.kv_handshake), (self.kv_bytes, self.kv_loss),
                 (self.kv_local, self.kv_link)]
        for r, (a, b) in enumerate(pairs):
            grid2.addWidget(a, r, 0)
            grid2.addWidget(b, r, 1)
            grid2.setColumnStretch(0, 1)
            grid2.setColumnStretch(1, 1)
        info.add(grid2)
        right.addWidget(info, 1)

        top.addLayout(right, 1)
        root.addLayout(top, 3)

        # ---------- 底部曲线（首帧后再建，启动不必等 pyqtgraph） ----------
        self.speed_chart = None
        self.lat_chart = None

        charts = QHBoxLayout()
        charts.setSpacing(12)
        c1 = Card("实时速度曲线", "下载 / 上传 · 最近 60 秒")
        self._chart_slot = QVBoxLayout()
        self._chart_slot.setContentsMargins(0, 0, 0, 0)
        self._chart_ph = QLabel("曲线加载中…")
        self._chart_ph.setObjectName("Muted")
        self._chart_slot.addWidget(self._chart_ph)
        c1.body.addLayout(self._chart_slot)

        c2 = Card("延迟与抖动", "实时 Ping / Jitter")
        self._lat_slot = QVBoxLayout()
        self._lat_slot.setContentsMargins(0, 0, 0, 0)
        self._lat_ph = QLabel("曲线加载中…")
        self._lat_ph.setObjectName("Muted")
        self._lat_slot.addWidget(self._lat_ph)
        c2.body.addLayout(self._lat_slot)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(400)
        self.log.setFixedHeight(96)
        c2.add(self.log)

        charts.addWidget(c1, 2)
        charts.addWidget(c2, 1)
        root.addLayout(charts, 2)

        self._sync_chips(cfg.default_threads)
        self.gauge.set_unit(self.unit)

        self.btn_start.clicked.connect(self.request_start.emit)
        self.btn_pause.clicked.connect(self._toggle_pause)
        self.btn_stop.clicked.connect(self.request_stop.emit)

    # ---------------- 交互 ----------------
    def build_charts(self):
        """首帧之后再加载 pyqtgraph 并挂上曲线，避免拖慢窗口出现。"""
        if self.speed_chart is not None:
            return
        from .charts import LatencyChart, SpeedChart
        self.speed_chart = SpeedChart()
        self.lat_chart = LatencyChart()
        for ph, slot, chart in ((self._chart_ph, self._chart_slot, self.speed_chart),
                                (self._lat_ph, self._lat_slot, self.lat_chart)):
            slot.removeWidget(ph)
            ph.hide()
            ph.deleteLater()
            slot.addWidget(chart)

    def _choose_threads(self, n: int):
        self.spin_threads.blockSignals(True)
        self.spin_threads.setValue(n)
        self.spin_threads.blockSignals(False)
        self._sync_chips(n)
        self.threads_changed.emit(n)

    def _on_spin_threads(self, n: int):
        self._sync_chips(n)
        self.threads_changed.emit(n)

    def _sync_chips(self, n: int):
        for val, btn in self.chips:
            btn.setChecked(val == n)

    def _toggle_pause(self):
        self.paused = not self.paused
        self.request_pause.emit(self.paused)
        self.btn_pause.setText("继续" if self.paused else "暂停")

    def current_params(self) -> Dict[str, int]:
        return {"threads": self.spin_threads.value(), "duration": self.spin_dur.value(),
                "cap_mb": self.spin_cap.value(), "rounds": self.spin_rounds.value()}

    def set_unit(self, unit: str):
        self.apply_unit(unit)

    def _apply_gauge_cfg(self):
        """把设置页里的仪表盘自定义项同步给仪表盘。"""
        g = getattr(self, "gauge", None)
        if g is None:
            return
        g.apply_cfg(getattr(self.cfg, "gauge_scale_max", 0),
                    getattr(self.cfg, "gauge_show_sub", True),
                    getattr(self.cfg, "gauge_metrics", "threads,ping,jitter,loss"),
                    getattr(self.cfg, "gauge_metric_rows", 1))

    def apply_unit(self, unit: str):
        self.unit = unit
        self._apply_gauge_cfg()
        self.gauge.set_unit(unit)
        for t in (self.t_dl, self.t_ul, self.t_dl_avg, self.t_dl_max, self.t_ul_avg, self.t_ul_max):
            t.set(t.val.text(), unit)
        for t, v in ((self.t_dl, self.cur_dl), (self.t_ul, self.cur_ul),
                     (self.t_dl_avg, self.avg_dl), (self.t_dl_max, self.max_dl),
                     (self.t_ul_avg, self.avg_ul), (self.t_ul_max, self.max_ul)):
            t.set(fmt_speed(v, unit), unit)

    # ---------------- 状态 ----------------
    def set_running(self, running: bool):
        self.running = running
        self.btn_start.setEnabled(not running)
        self.btn_start.setText("测速中…" if running else "开始测速")
        self.btn_stop.setEnabled(running)
        self.btn_pause.setEnabled(running)
        self.btn_pause.setText("暂停")
        self.paused = False
        if not running:
            self.btn_pause.setText("暂停")

    def reset_display(self):
        self.cur_dl = self.cur_ul = 0.0
        self.max_dl = self.max_ul = 0.0
        self.avg_dl = self.avg_ul = 0.0
        self.ping = self.jitter = self.loss = 0.0
        self.progress = 0.0
        self.gauge.reset()
        if self.speed_chart is not None:
            self.speed_chart.clear_data()
        for t in (self.t_dl, self.t_ul, self.t_dl_avg, self.t_dl_max, self.t_ul_avg, self.t_ul_max):
            t.set("0.00", self.unit)
        self.t_ping.set("0", "ms")
        self.t_jitter.set("0.0", "ms")
        self.progress_bar.setValue(0)

    def add_log(self, text: str):
        import time as _t
        self.log.appendPlainText(f"[{_t.strftime('%H:%M:%S')}] {text}")

    # ---------------- 引擎事件 ----------------
    def set_env(self, env: Dict[str, Any]):
        ip = env.get("local_ip") or "-"
        nic = env.get("primary_adapter") or "-"
        self.kv_local.set(f"{ip} · {nic[:26]}")
        self.kv_link.set(env.get("link_speed") or "-")

    def on_probe(self, info):
        self.kv_final.set(info.final_url or "-")
        self.server_line.setText(f"测速服务器：{info.final_url or info.input_url}")
        self.kv_size.set(info.size_text)
        if info.ok:
            self.kv_range.set("支持 (HTTP 206)" if info.range_verified else "不支持",
                              theme.GREEN if info.range_verified else theme.AMBER)
            self.kv_type.set(info.content_type or "-")
            self.kv_handshake.set(f"{info.elapsed_ms:.0f} ms")
            if info.redirect_chain:
                self.add_log(f"检测到 {len(info.redirect_chain)} 次重定向 → {info.final_url}")
            self.add_log(info.summary())
        else:
            self.kv_range.set("检测失败", theme.RED)
            self.add_log(f"地址检测失败：{info.error}")
        self.btn_probe.setEnabled(True)

    def on_latency(self, data: Dict[str, Any]):
        self.ping = float(data.get("ping") or 0)
        self.jitter = float(data.get("jitter") or 0)
        self.loss = float(data.get("loss") or 0)
        self.t_ping.set(f"{self.ping:.1f}", "ms")
        self.t_jitter.set(f"{self.jitter:.1f}", "ms")
        self.kv_loss.set(f"{self.loss:.1f} %",
                         theme.GREEN if self.loss < 1 else theme.AMBER if self.loss < 5 else theme.RED)
        self.gauge.ping = self.ping
        self.gauge.jitter = self.jitter
        self.gauge.loss = self.loss
        if self.lat_chart is not None:
            self.lat_chart.push(self.ping, self.jitter)
        self.add_log(f"延迟 {self.ping:.1f} ms · 抖动 {self.jitter:.1f} ms · 丢包 {self.loss:.1f}%")

    def on_sample(self, s: Dict[str, Any]):
        phase = s.get("phase")
        speed = float(s.get("speed") or 0)
        if phase == "download":
            self.cur_dl = speed
            self.max_dl = max(self.max_dl, float(s.get("max") or 0))
            self.avg_dl = float(s.get("avg") or 0)
        else:
            self.cur_ul = speed
            self.max_ul = max(self.max_ul, float(s.get("max") or 0))
            self.avg_ul = float(s.get("avg") or 0)
        self.progress = float(s.get("progress") or 0)
        threads = s.get("threads") or []
        active = s.get("active_threads") or len(threads)
        elapsed = float(s.get("elapsed") or 0)
        dur = float(s.get("duration") or 0)

        self.gauge.set_data(self.cur_dl, self.cur_ul, threads=active,
                            ping=self.ping, jitter=self.jitter, loss=self.loss,
                            progress=self.progress, phase=phase or "download")
        self.gauge.set_status(f"{elapsed:.0f}/{dur:.0f}s")
        self.progress_bar.setValue(int(self.progress * 1000))
        self.t_dl.set(fmt_speed(self.cur_dl, self.unit), self.unit)
        self.t_ul.set(fmt_speed(self.cur_ul, self.unit), self.unit)
        self.t_dl_avg.set(fmt_speed(self.avg_dl, self.unit), self.unit)
        self.t_dl_max.set(fmt_speed(self.max_dl, self.unit), self.unit)
        self.t_ul_avg.set(fmt_speed(self.avg_ul, self.unit), self.unit)
        self.t_ul_max.set(fmt_speed(self.max_ul, self.unit), self.unit)
        self.kv_bytes.set(f"↓ {fmt_bytes(s.get('bytes') or 0)}")

        dl_unit = bps_to(self.cur_dl, self.unit) if phase == "download" else 0.0
        ul_unit = bps_to(self.cur_ul, self.unit) if phase == "upload" else 0.0
        if self.speed_chart is not None:
            self.speed_chart.push(dl_unit, ul_unit)

    def on_finished(self, result: Dict[str, Any]):
        self.last_result = result
        self.set_running(False)
        self.cur_dl = self.cur_ul = 0.0
        self.gauge.set_data(0, 0, self.cfg.default_threads, self.ping, self.jitter, self.loss,
                            1.0, "download")
        self.gauge.set_status("已完成")
        self.t_dl.set("0.00", self.unit)
        self.t_ul.set("0.00", self.unit)
        self.progress_bar.setValue(1000)
        self.server_line.setText(f"测速服务器：{result.get('final_url') or result.get('server')}")
        if result.get("error"):
            self.add_log(f"测速结束：{result['error']}")
        else:
            self.add_log(f"测速结束：平均下载 {fmt_speed(result.get('dl_avg', 0), self.unit)} "
                         f"{self.unit}，平均上传 {fmt_speed(result.get('ul_avg', 0), self.unit)} "
                         f"{self.unit}，耗时 {result.get('duration', 0)} s")