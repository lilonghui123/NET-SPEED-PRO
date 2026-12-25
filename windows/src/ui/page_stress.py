"""NET SPEED PRO - 压力测试页

与普通测速完全独立的入口：数据量上限用固定 GB 表示，时长上限用固定秒表示，
两套参数都支持预设档位与自定义输入；数据量或时长任一到达即结束。

所有数字都来自真实网络传输，不产生任何模拟数据。
"""
from __future__ import annotations

from typing import Any, Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QDoubleSpinBox, QHBoxLayout, QLabel, QPlainTextEdit,
                               QProgressBar, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from core.config import Config
from core.units import fmt_bytes, fmt_speed
from . import theme
from .widgets import Card, Tile, hline

CAP_PRESETS = [1.0, 2.0, 5.0, 10.0]
SEC_PRESETS = [(60, "1 分"), (300, "5 分"), (600, "10 分"), (1800, "30 分")]
THREAD_PRESETS = [4, 8, 16, 32, 64]

CAP_MIN, CAP_MAX = 0.5, 12.0
SEC_MIN, SEC_MAX = 30, 7200


class StressPage(QWidget):
    request_start = Signal()
    request_stop = Signal()

    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.unit = cfg.unit
        self.running = False
        self._result: Dict[str, Any] = {}
        self._cap_bytes = 0
        self._target_sec = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        top = QHBoxLayout()
        top.setSpacing(12)

        # ---------------- 左：参数 ----------------
        left = QVBoxLayout()
        left.setSpacing(12)

        # 方向
        dir_card = Card("压测方向", "单方向持续占满链路")
        drow = QHBoxLayout()
        drow.setSpacing(8)
        self.btn_down = QPushButton("↓  下载压力")
        self.btn_up = QPushButton("↑  上传压力")
        for b in (self.btn_down, self.btn_up):
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(32)
            drow.addWidget(b)
        drow.addStretch(1)
        self.btn_down.clicked.connect(lambda: self._set_direction("download"))
        self.btn_up.clicked.connect(lambda: self._set_direction("upload"))
        dir_card.add(drow)
        self.dir_hint = QLabel("")
        self.dir_hint.setStyleSheet(f"color:{theme.MUTED};font-size:11px;")
        dir_card.add(self.dir_hint)
        left.addWidget(dir_card)

        # 数据量上限
        cap_card = Card("数据量上限", f"{CAP_MIN:g}–{CAP_MAX:g} GB")
        crow = QHBoxLayout()
        crow.setSpacing(6)
        self.cap_chips = []
        for gb in CAP_PRESETS:
            b = QPushButton(f"{gb:g} GB")
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(28)
            b.clicked.connect(lambda _=False, v=gb: self._pick_cap(v))
            crow.addWidget(b)
            self.cap_chips.append((gb, b))
        self.spin_cap = QDoubleSpinBox()
        self.spin_cap.setRange(CAP_MIN, CAP_MAX)
        self.spin_cap.setSingleStep(0.5)
        self.spin_cap.setDecimals(1)
        self.spin_cap.setSuffix(" GB")
        self.spin_cap.setFixedWidth(112)
        self.spin_cap.setPrefix("自定义 ")
        self.spin_cap.valueChanged.connect(lambda _=0: self._sync_cap_chips())
        crow.addWidget(self.spin_cap)
        crow.addStretch(1)
        cap_card.add(crow)
        self.cap_hint = QLabel("达到该字节数即停止压测")
        self.cap_hint.setStyleSheet(f"color:{theme.MUTED};font-size:11px;")
        cap_card.add(self.cap_hint)
        left.addWidget(cap_card)

        # 时长上限
        sec_card = Card("时长上限", f"{SEC_MIN}–{SEC_MAX} 秒")
        srow = QHBoxLayout()
        srow.setSpacing(6)
        self.sec_chips = []
        for sec, label in SEC_PRESETS:
            b = QPushButton(label)
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(28)
            b.clicked.connect(lambda _=False, v=sec: self._pick_sec(v))
            srow.addWidget(b)
            self.sec_chips.append((sec, b))
        self.spin_sec = QSpinBox()
        self.spin_sec.setRange(SEC_MIN, SEC_MAX)
        self.spin_sec.setSingleStep(30)
        self.spin_sec.setSuffix(" 秒")
        self.spin_sec.setFixedWidth(112)
        self.spin_sec.setPrefix("自定义 ")
        self.spin_sec.valueChanged.connect(lambda _=0: self._sync_sec_chips())
        srow.addWidget(self.spin_sec)
        srow.addStretch(1)
        sec_card.add(srow)
        self.sec_hint = QLabel("达到该秒数即停止压测")
        self.sec_hint.setStyleSheet(f"color:{theme.MUTED};font-size:11px;")
        sec_card.add(self.sec_hint)
        left.addWidget(sec_card)

        # 线程
        th_card = Card("并发线程", "压测建议 16 线程以上")
        trow = QHBoxLayout()
        trow.setSpacing(6)
        self.th_chips = []
        for n in THREAD_PRESETS:
            b = QPushButton(str(n))
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(28)
            b.clicked.connect(lambda _=False, v=n: self._pick_threads(v))
            trow.addWidget(b)
            self.th_chips.append((n, b))
        self.spin_threads = QSpinBox()
        self.spin_threads.setRange(1, max(1, int(cfg.max_threads)))
        self.spin_threads.setFixedWidth(112)
        self.spin_threads.setPrefix("自定义 ")
        self.spin_threads.valueChanged.connect(lambda _=0: self._sync_thread_chips())
        trow.addWidget(self.spin_threads)
        trow.addStretch(1)
        th_card.add(trow)
        left.addWidget(th_card)

        # 操作
        ops = QHBoxLayout()
        ops.setSpacing(10)
        self.btn_start = QPushButton("▶  开始压测")
        self.btn_start.setObjectName("Primary")
        self.btn_start.setMinimumHeight(42)
        self.btn_start.setCursor(Qt.PointingHandCursor)
        self.btn_start.clicked.connect(self.request_start.emit)
        self.btn_stop = QPushButton("■  停止压测")
        self.btn_stop.setObjectName("Danger")
        self.btn_stop.setMinimumHeight(42)
        self.btn_stop.setCursor(Qt.PointingHandCursor)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.request_stop.emit)
        ops.addWidget(self.btn_start, 2)
        ops.addWidget(self.btn_stop, 1)
        left.addLayout(ops)

        self.warn = QLabel("提示：压测会长时间占满带宽，1 GB 数据量 ≈ 8 Gb 流量，请注意套餐余量。")
        self.warn.setWordWrap(True)
        self.warn.setStyleSheet(f"color:{theme.AMBER};font-size:11px;")
        left.addWidget(self.warn)
        left.addStretch(1)

        lwrap = QWidget()
        lwrap.setLayout(left)
        lwrap.setFixedWidth(520)
        top.addWidget(lwrap)

        # ---------------- 右：实时 + 结果 ----------------
        right = QVBoxLayout()
        right.setSpacing(12)

        live = Card("实时进度", "数据量 / 时长 双进度")
        self.live_status = QLabel("待机")
        self.live_status.setStyleSheet(f"color:{theme.TEXT};font-size:13px;font-weight:600;")
        live.add(self.live_status)

        self.bar_bytes = QProgressBar()
        self.bar_bytes.setRange(0, 1000)
        self.bar_bytes.setValue(0)
        self.bar_bytes.setFixedHeight(8)
        live.add(self.bar_bytes)
        self.lbl_bytes = QLabel("数据量 0 MB / 0 GB")
        self.lbl_bytes.setStyleSheet(f"color:{theme.MUTED};font-size:11px;")
        live.add(self.lbl_bytes)

        self.bar_time = QProgressBar()
        self.bar_time.setRange(0, 1000)
        self.bar_time.setValue(0)
        self.bar_time.setFixedHeight(8)
        live.add(self.bar_time)
        self.lbl_time = QLabel("时长 0 s / 0 s")
        self.lbl_time.setStyleSheet(f"color:{theme.MUTED};font-size:11px;")
        live.add(self.lbl_time)

        tiles = QHBoxLayout()
        tiles.setSpacing(10)
        self.t_cur = Tile("实时速度", "0.00", self.unit, theme.CYAN)
        self.t_avg = Tile("平均速度", "0.00", self.unit, theme.TEXT)
        self.t_max = Tile("峰值速度", "0.00", self.unit, theme.BLUE)
        self.t_bytes = Tile("已传输", "0 B", "", theme.GREEN)
        for t in (self.t_cur, self.t_avg, self.t_max, self.t_bytes):
            tiles.addWidget(t, 1)
        live.add(tiles)

        live.add(hline())
        self.result_line = QLabel("尚无压测结果")
        self.result_line.setWordWrap(True)
        self.result_line.setStyleSheet(f"color:{theme.TEXT2};font-size:12px;")
        live.add(self.result_line)
        right.addWidget(live, 0)

        log_card = Card("压测日志")
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setObjectName("Console")
        self.log.setMaximumBlockCount(400)
        self.log.setMinimumHeight(140)
        log_card.add(self.log)
        right.addWidget(log_card, 1)

        rwrap = QWidget()
        rwrap.setLayout(right)
        top.addWidget(rwrap, 1)
        root.addLayout(top, 1)

        self.sync_from_cfg()

    # ---------------- 参数 ----------------
    def sync_from_cfg(self) -> None:
        cfg = self.cfg
        cap = float(getattr(cfg, "stress_cap_gb", 5.0) or 5.0)
        sec = int(getattr(cfg, "stress_duration", 300) or 300)
        threads = int(getattr(cfg, "stress_threads", 16) or 16)
        direction = str(getattr(cfg, "stress_direction", "download") or "download")
        self.spin_cap.blockSignals(True)
        self.spin_cap.setValue(max(CAP_MIN, min(CAP_MAX, cap)))
        self.spin_cap.blockSignals(False)
        self.spin_sec.blockSignals(True)
        self.spin_sec.setValue(max(SEC_MIN, min(SEC_MAX, sec)))
        self.spin_sec.blockSignals(False)
        self.spin_threads.blockSignals(True)
        self.spin_threads.setValue(max(1, min(int(cfg.max_threads), threads)))
        self.spin_threads.blockSignals(False)
        self._set_direction(direction, quiet=True)
        self._sync_cap_chips()
        self._sync_sec_chips()
        self._sync_thread_chips()

    def _set_direction(self, direction: str, quiet: bool = False) -> None:
        up = direction == "upload"
        self.btn_down.setChecked(not up)
        self.btn_up.setChecked(up)
        self.cfg.stress_direction = "upload" if up else "download"
        self.dir_hint.setText("持续向上传接口灌数据，考验上行带宽与稳定性"
                              if up else "持续从测速源拉数据，考验下行带宽与稳定性")
        if not quiet:
            self.cfg.save()

    def _pick_cap(self, gb: float) -> None:
        self.spin_cap.setValue(gb)
        self.cfg.stress_cap_gb = gb
        self.cfg.save()

    def _pick_sec(self, sec: int) -> None:
        self.spin_sec.setValue(sec)
        self.cfg.stress_duration = int(sec)
        self.cfg.save()

    def _pick_threads(self, n: int) -> None:
        self.spin_threads.setValue(n)
        self.cfg.stress_threads = int(n)
        self.cfg.save()

    def _sync_cap_chips(self) -> None:
        v = round(self.spin_cap.value(), 1)
        for gb, b in self.cap_chips:
            b.setChecked(abs(v - gb) < 0.05)
        self.cfg.stress_cap_gb = v

    def _sync_sec_chips(self) -> None:
        v = int(self.spin_sec.value())
        for sec, b in self.sec_chips:
            b.setChecked(v == sec)
        self.cfg.stress_duration = v

    def _sync_thread_chips(self) -> None:
        v = int(self.spin_threads.value())
        for n, b in self.th_chips:
            b.setChecked(v == n)
        self.cfg.stress_threads = v

    def current_params(self) -> Dict[str, Any]:
        cap_gb = max(CAP_MIN, min(CAP_MAX, float(self.spin_cap.value())))
        sec = max(SEC_MIN, min(SEC_MAX, int(self.spin_sec.value())))
        threads = max(1, min(int(self.cfg.max_threads), int(self.spin_threads.value())))
        direction = "upload" if self.btn_up.isChecked() else "download"
        self.cfg.stress_cap_gb = cap_gb
        self.cfg.stress_duration = sec
        self.cfg.stress_threads = threads
        self.cfg.stress_direction = direction
        self.cfg.save()
        return {"direction": direction, "cap_gb": cap_gb, "duration": sec, "threads": threads}

    # ---------------- 运行态 ----------------
    def set_running(self, running: bool) -> None:
        self.running = bool(running)
        self.btn_start.setEnabled(not running)
        self.btn_stop.setEnabled(running)
        for w in (self.spin_cap, self.spin_sec, self.spin_threads,
                  self.btn_down, self.btn_up):
            w.setEnabled(not running)
        for _, b in self.cap_chips + self.sec_chips + self.th_chips:
            b.setEnabled(not running)

    def reset_display(self) -> None:
        self.bar_bytes.setValue(0)
        self.bar_time.setValue(0)
        self.lbl_bytes.setText("数据量 0 B / 0 B")
        self.lbl_time.setText("时长 0 s / 0 s")
        self.t_cur.set("0.00", self.unit)
        self.t_avg.set("0.00", self.unit)
        self.t_max.set("0.00", self.unit)
        self.t_bytes.set("0 B", "")
        self.live_status.setText("准备中…")
        self.result_line.setText("压测进行中，结束后在此显示汇总")

    def set_unit(self, unit: str) -> None:
        self.unit = unit
        self.t_cur.unit.setText(unit)
        self.t_avg.unit.setText(unit)
        self.t_max.unit.setText(unit)

    def on_phase(self, text: str) -> None:
        if text:
            self.live_status.setText(text)

    def on_log(self, message: str) -> None:
        if message:
            self.log.appendPlainText(message)

    def on_sample(self, e: Dict[str, Any]) -> None:
        if not self.running:
            return
        total = int(e.get("bytes") or 0)
        target = int(e.get("target") or 0)
        speed = float(e.get("speed") or 0.0)
        avg = float(e.get("avg") or 0.0)
        peak = float(e.get("max") or 0.0)
        elapsed = float(e.get("elapsed") or 0.0)
        limit = float(e.get("duration") or 0.0)
        self._cap_bytes = target
        self._target_sec = int(limit)

        if target > 0:
            self.bar_bytes.setValue(int(min(1.0, total / target) * 1000))
            self.lbl_bytes.setText(f"数据量 {fmt_bytes(total)} / {fmt_bytes(target)}"
                                   f"（{total / target * 100:.1f}%）")
        if limit > 0:
            self.bar_time.setValue(int(min(1.0, elapsed / limit) * 1000))
            self.lbl_time.setText(f"时长 {elapsed:.0f} s / {limit:.0f} s")

        self.t_cur.set(fmt_speed(speed, self.unit), self.unit, theme.CYAN)
        self.t_avg.set(fmt_speed(avg, self.unit), self.unit, theme.TEXT)
        self.t_max.set(fmt_speed(peak, self.unit), self.unit, theme.BLUE)
        self.t_bytes.set(fmt_bytes(total), "", theme.GREEN)
        if not e.get("paused"):
            up = self.btn_up.isChecked()
            self.live_status.setText(
                ("上传压测中" if up else "下载压测中") +
                f" · {self.t_cur.val.text()} {self.unit} · {int(e.get('active_threads') or 0)} 线程活跃")

    def on_finished(self, result: Dict[str, Any]) -> None:
        self.running = False
        self.set_running(False)
        self._result = result or {}
        if self._result.get("error"):
            self.live_status.setText("压测失败：" + str(self._result["error"]))
            self.result_line.setText(str(self._result["error"]))
            return
        up = str(self._result.get("stress_direction") or "") == "upload"
        avg = float(self._result.get("ul_avg" if up else "dl_avg") or 0.0)
        peak = float(self._result.get("ul_max" if up else "dl_max") or 0.0)
        used = int((self._result.get("bytes_ul" if up else "bytes_dl") or 0))
        dur = float(self._result.get("duration") or 0.0)
        cap_gb = float(self._result.get("cap_gb") or 0.0)
        cancelled = bool(self._result.get("cancelled"))
        verdict = "已停止" if cancelled else "已完成"
        self.live_status.setText(f"压测{verdict}")
        self.result_line.setText(
            f"{'上传' if up else '下载'}压力 {verdict} · 平均 {fmt_speed(avg, self.unit)} {self.unit}"
            f" · 峰值 {fmt_speed(peak, self.unit)} {self.unit}"
            f" · 传输 {fmt_bytes(used)}（目标 {cap_gb:g} GB）· 耗时 {dur:.0f} s"
        )
        self.on_log(self.result_line.text())
