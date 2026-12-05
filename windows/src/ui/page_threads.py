"""NET SPEED PRO - 线程管理中心"""
from __future__ import annotations

from typing import Any, Dict, List

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from core.units import bps_to, fmt_bytes, fmt_speed
from . import theme
from .charts import ThreadBars
from .widgets import Card, Tile

COLS = ["线程", "状态", "实时速度", "已传输", "完成分段", "错误", "占比"]


class ThreadsPage(QWidget):
    request_apply = Signal(int)
    request_pause = Signal(bool)
    request_stop = Signal()

    def __init__(self, unit: str = "Mbps", parent=None):
        super().__init__(parent)
        self.unit = unit
        self.paused = False
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        head = QHBoxLayout()
        title = QLabel("线程管理中心")
        title.setObjectName("H1")
        head.addWidget(title)
        head.addStretch(1)
        self.lbl_engine = QLabel("引擎：空闲")
        self.lbl_engine.setObjectName("Muted")
        head.addWidget(self.lbl_engine)
        root.addLayout(head)

        tiles = QHBoxLayout()
        tiles.setSpacing(10)
        self.t_total = Tile("线程总数", "0", "", theme.CYAN)
        self.t_active = Tile("活跃线程", "0", "", theme.GREEN)
        self.t_done = Tile("完成线程", "0", "", theme.TEXT)
        self.t_fail = Tile("失败线程", "0", "", theme.RED)
        self.t_sum = Tile("总吞吐", "0.00", unit, theme.CYAN)
        self.t_avg = Tile("平均单线程", "0.00", unit, theme.TEXT2)
        for t in (self.t_total, self.t_active, self.t_done, self.t_fail, self.t_sum, self.t_avg):
            tiles.addWidget(t)
        root.addLayout(tiles)

        bar = Card("动态调整", "测速过程中可实时增减并发线程")
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(QLabel("线程数"))
        self.spin = QSpinBox()
        self.spin.setRange(1, 128)
        self.spin.setValue(8)
        self.spin.setFixedWidth(90)
        row.addWidget(self.spin)
        self.btn_apply = QPushButton("应用")
        self.btn_apply.setObjectName("Ghost")
        self.btn_apply.clicked.connect(lambda: self.request_apply.emit(self.spin.value()))
        row.addWidget(self.btn_apply)
        self.btn_pause = QPushButton("暂停")
        self.btn_pause.setObjectName("Ghost")
        self.btn_pause.clicked.connect(self._toggle)
        row.addWidget(self.btn_pause)
        self.btn_stop = QPushButton("停止测速")
        self.btn_stop.setObjectName("Danger")
        self.btn_stop.clicked.connect(self.request_stop.emit)
        row.addWidget(self.btn_stop)
        row.addStretch(1)
        self.lbl_hint = QLabel("任务队列采用“抢占式分段”自动负载均衡：先完成的线程会立刻领取下一段，"
                               "避免个别慢线程拖慢整体。")
        self.lbl_hint.setObjectName("Muted")
        row.addWidget(self.lbl_hint)
        bar.add(row)
        root.addWidget(bar)

        body = QHBoxLayout()
        body.setSpacing(12)

        tcard = Card("线程明细", "状态 / 速度 / 数据量")
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        tcard.add(self.table)
        body.addWidget(tcard, 3)

        ccard = Card("多线程速度对比", "每根柱子代表一个线程的实时速度")
        self.bars = ThreadBars()
        ccard.add(self.bars)
        body.addWidget(ccard, 2)
        root.addLayout(body, 1)

    def _toggle(self):
        self.paused = not self.paused
        self.request_pause.emit(self.paused)
        self.btn_pause.setText("继续" if self.paused else "暂停")

    def set_unit(self, unit: str):
        self.unit = unit
        self.t_sum.set(self.t_sum.val.text(), unit)
        self.t_avg.set(self.t_avg.val.text(), unit)

    def set_engine_state(self, text: str, running: bool = False):
        self.lbl_engine.setText(f"引擎：{text}")
        self.btn_pause.setEnabled(running)
        self.btn_stop.setEnabled(running)
        if not running:
            self.btn_pause.setText("暂停")
            self.paused = False

    def reset_rows(self, n: int):
        self.table.setRowCount(n)
        for i in range(n):
            vals = [f"T{i + 1:02d}", "待命", "-", "-", "0", "0", "0%"]
            for j, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignCenter if j != 1 else Qt.AlignLeft | Qt.AlignVCenter)
                item.setForeground(QColor(theme.TEXT2))
                self.table.setItem(i, j, item)

    def update_threads(self, threads: List[Dict[str, Any]], total_speed: float = 0.0,
                       active: int = 0):
        if not threads:
            return
        if self.table.rowCount() != len(threads):
            self.reset_rows(len(threads))
        total = total_speed or sum(float(t.get("speed") or 0) for t in threads)
        done = sum(1 for t in threads if t.get("status") == "已完成")
        fail = sum(1 for t in threads if t.get("status") == "失败")
        act = active or sum(1 for t in threads if float(t.get("speed") or 0) > 1024)
        speeds = [float(t.get("speed") or 0) for t in threads]
        self.t_total.set(str(len(threads)))
        self.t_active.set(str(act), color=theme.GREEN)
        self.t_done.set(str(done))
        self.t_fail.set(str(fail), color=theme.RED if fail else theme.TEXT)
        self.t_sum.set(fmt_speed(total, self.unit), self.unit)
        self.t_avg.set(fmt_speed(total / max(1, len(threads)), self.unit), self.unit)
        self.bars.set_threads(speeds, unit_scale=1.0 if self.unit == "MB/s" else
                              (1 / 1024.0 if self.unit == "KB/s" else 8 / 1e6))

        for i, t in enumerate(threads):
            if i >= self.table.rowCount():
                break
            status = str(t.get("status") or "-")
            color = theme.TEXT2
            if "下载" in status or "上传" in status:
                color = theme.CYAN
            elif "暂停" in status:
                color = theme.AMBER
            elif "完成" in status:
                color = theme.GREEN
            elif "失败" in status or "重试" in status:
                color = theme.RED
            values = [f"T{i + 1:02d}", status,
                      f"{fmt_speed(float(t.get('speed') or 0), self.unit)} {self.unit}",
                      fmt_bytes(float(t.get('bytes') or 0)),
                      str(t.get("segments") or 0), str(t.get("errors") or 0),
                      f"{(float(t.get('speed') or 0) / total * 100 if total else 0):.1f}%"]
            for j, v in enumerate(values):
                item = self.table.item(i, j)
                if item is None:
                    item = QTableWidgetItem()
                    self.table.setItem(i, j, item)
                item.setText(v)
                item.setTextAlignment(Qt.AlignCenter if j != 1 else Qt.AlignLeft | Qt.AlignVCenter)
                item.setForeground(QColor(color if j == 1 else theme.TEXT2))