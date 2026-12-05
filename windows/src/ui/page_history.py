"""NET SPEED PRO - 历史记录与趋势"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from core.database import Database
from core.exporter import export_excel
from core.units import bps_to, fmt_bytes, fmt_speed
from . import theme
from .charts import HistoryChart
from .widgets import Card

COLS = ["时间", "测速服务器", "平均下载", "最大下载", "平均上传", "Ping", "抖动", "丢包",
        "线程", "下载量", "耗时"]


class HistoryPage(QWidget):
    request_report = Signal(dict)

    def __init__(self, db: Database, unit: str = "Mbps", parent=None):
        super().__init__(parent)
        self.db = db
        self.unit = unit
        self.rows: List[Dict[str, Any]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        head = QHBoxLayout()
        title = QLabel("历史测速记录")
        title.setObjectName("H1")
        head.addWidget(title)
        self.lbl_count = QLabel("共 0 条")
        self.lbl_count.setObjectName("Muted")
        head.addWidget(self.lbl_count)
        head.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索服务器 / 时间…")
        self.search.setFixedWidth(220)
        self.search.textChanged.connect(lambda _: self.refresh())
        head.addWidget(self.search)
        self.btn_refresh = QPushButton("刷新")
        self.btn_refresh.setObjectName("Ghost")
        self.btn_refresh.clicked.connect(self.refresh)
        head.addWidget(self.btn_refresh)
        self.btn_export = QPushButton("导出 Excel")
        self.btn_export.setObjectName("Primary")
        self.btn_export.clicked.connect(self.export)
        head.addWidget(self.btn_export)
        root.addLayout(head)

        chart_card = Card("历史趋势", "最近 30 次测速的平均速度对比")
        self.chart = HistoryChart()
        self.chart.setFixedHeight(190)
        chart_card.add(self.chart)
        root.addWidget(chart_card)

        tcard = Card("记录明细", "双击可查看完整报告")
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        for col, w in ((0, 168), (2, 96), (3, 96), (4, 96), (5, 66), (6, 66), (7, 60),
                       (8, 58), (9, 104), (10, 62)):
            self.table.setColumnWidth(col, w)
        self.table.doubleClicked.connect(self._open_selected)
        tcard.add(self.table)

        row = QHBoxLayout()
        self.btn_delete = QPushButton("删除选中")
        self.btn_delete.setObjectName("Ghost")
        self.btn_delete.clicked.connect(self.delete_selected)
        self.btn_clear = QPushButton("清空历史")
        self.btn_clear.setObjectName("Danger")
        self.btn_clear.clicked.connect(self.clear_all)
        self.btn_report = QPushButton("生成选中报告")
        self.btn_report.setObjectName("Ghost")
        self.btn_report.clicked.connect(self._open_selected)
        row.addWidget(self.btn_delete)
        row.addWidget(self.btn_report)
        row.addStretch(1)
        row.addWidget(self.btn_clear)
        tcard.add(row)
        root.addWidget(tcard, 1)

        self.refresh()

    # ---------------- 数据 ----------------
    def set_unit(self, unit: str):
        self.unit = unit
        self.refresh()

    def refresh(self):
        kw = self.search.text().strip()
        self.rows = self.db.list_results(limit=500, keyword=kw)
        self.lbl_count.setText(f"共 {self.db.count()} 条")
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            try:
                notes = json.loads(r.get("notes") or "[]")
            except Exception:  # noqa: BLE001
                notes = []
            server = r.get("final_url") or r.get("server") or ""
            short = server if len(server) <= 58 else server[:55] + "…"
            vals = [
                r.get("test_time", ""), short,
                fmt_speed(r.get("dl_avg") or 0, self.unit),
                fmt_speed(r.get("dl_max") or 0, self.unit),
                fmt_speed(r.get("ul_avg") or 0, self.unit),
                f"{r.get('ping') or 0:.1f}",
                f"{r.get('jitter') or 0:.1f}",
                f"{r.get('loss') or 0:.0f}%",
                str(r.get("threads") or 0),
                fmt_bytes(r.get("bytes_dl") or 0),
                f"{r.get('duration') or 0:.0f}s",
            ]
            for j, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignCenter if j != 1 else Qt.AlignLeft | Qt.AlignVCenter)
                item.setForeground(QColor(theme.CYAN if j in (2, 3) else theme.TEXT2))
                if notes and j == 1:
                    item.setToolTip("；".join(notes))
                self.table.setItem(i, j, item)
        self._update_chart()

    def _update_chart(self):
        data = list(reversed(self.rows[:30]))
        labels = [r.get("test_time", "") for r in data]
        dl = [bps_to(r.get("dl_avg") or 0, self.unit) for r in data]
        ul = [bps_to(r.get("ul_avg") or 0, self.unit) for r in data]
        ping = [r.get("ping") or 0 for r in data]
        self.chart.set_history(labels, dl, ul, ping)

    # ---------------- 操作 ----------------
    def export(self):
        if not self.rows:
            QMessageBox.information(self, "提示", "当前没有可导出的记录")
            return
        default = str(Path.home() / "Desktop" / "NET_SPEED_PRO_测速历史.xlsx")
        path, _ = QFileDialog.getSaveFileName(self, "导出 Excel", default, "Excel 工作簿 (*.xlsx)")
        if not path:
            return
        try:
            export_excel(self.rows, Path(path), self.unit)
            QMessageBox.information(self, "导出成功", f"已导出 {len(self.rows)} 条记录到：\n{path}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "导出失败", str(e))

    def _selected_row(self) -> Dict[str, Any]:
        idx = self.table.currentRow()
        if 0 <= idx < len(self.rows):
            return self.rows[idx]
        return {}

    def _open_selected(self):
        r = self._selected_row()
        if not r:
            QMessageBox.information(self, "提示", "请先选择一条记录")
            return
        try:
            raw = json.loads(r.get("raw") or "{}")
        except Exception:  # noqa: BLE001
            raw = {}
        self.request_report.emit(raw or r)

    def delete_selected(self):
        r = self._selected_row()
        if not r:
            return
        if QMessageBox.question(self, "确认", "确定删除选中的记录？") == QMessageBox.Yes:
            self.db.delete(int(r["id"]))
            self.refresh()

    def clear_all(self):
        if QMessageBox.question(self, "确认", "确定清空全部历史记录？此操作不可恢复。") == QMessageBox.Yes:
            self.db.clear()
            self.refresh()