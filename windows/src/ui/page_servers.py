"""NET SPEED PRO - 多测速服务器管理"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QFormLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from core.database import Database
from core.units import fmt_speed
from . import theme
from .widgets import Card

COLS = ["名称", "下载测速地址", "上传测速接口", "延迟", "上次下载", "备注"]


class ServerDialog(QDialog):
    def __init__(self, parent=None, data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.setWindowTitle("测速服务器")
        self.setMinimumWidth(560)
        self.setStyleSheet(f"background:{theme.PANEL};")
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)
        self.name = QLineEdit((data or {}).get("name", ""))
        self.name.setPlaceholderText("例如：网易 CDN (短链解析)")
        self.down = QLineEdit((data or {}).get("download", ""))
        self.down.setPlaceholderText("https://…（支持 HTTP Range 的文件直链）")
        self.up = QLineEdit((data or {}).get("upload", ""))
        self.up.setPlaceholderText("https://…（提供上传测速的接口，可留空）")
        self.note = QLineEdit((data or {}).get("note", ""))
        self.note.setPlaceholderText("备注")
        form.addRow("名称", self.name)
        form.addRow("下载地址", self.down)
        form.addRow("上传接口", self.up)
        form.addRow("备注", self.note)
        lay.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("保存")
        bb.button(QDialogButtonBox.Cancel).setText("取消")
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _ok(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, "提示", "请填写服务器名称")
            return
        if not self.down.text().strip().lower().startswith("http"):
            QMessageBox.warning(self, "提示", "下载地址必须是 http/https 链接")
            return
        self.accept()

    def value(self) -> Dict[str, Any]:
        return {"name": self.name.text().strip(), "download": self.down.text().strip(),
                "upload": self.up.text().strip(), "note": self.note.text().strip()}


class ServersPage(QWidget):
    request_use = Signal(dict)
    request_check = Signal(dict)
    request_auto_best = Signal()

    def __init__(self, db: Database, unit: str = "Mbps", parent=None):
        super().__init__(parent)
        self.db = db
        self.unit = unit
        self.rows: List[Dict[str, Any]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        head = QHBoxLayout()
        title = QLabel("测速服务器管理")
        title.setObjectName("H1")
        head.addWidget(title)
        head.addStretch(1)
        self.btn_add = QPushButton("新增服务器")
        self.btn_add.setObjectName("Ghost")
        self.btn_add.clicked.connect(self.add)
        self.btn_edit = QPushButton("编辑")
        self.btn_edit.setObjectName("Ghost")
        self.btn_edit.clicked.connect(self.edit)
        self.btn_del = QPushButton("删除")
        self.btn_del.setObjectName("Ghost")
        self.btn_del.clicked.connect(self.delete)
        head.addWidget(self.btn_add)
        head.addWidget(self.btn_edit)
        head.addWidget(self.btn_del)
        root.addLayout(head)

        card = Card("服务器列表", "选择一行后可检测、启用或删除")
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        for col, w in ((0, 190), (3, 90), (4, 120), (5, 220)):
            self.table.setColumnWidth(col, w)
        self.table.doubleClicked.connect(lambda _: self.use_selected())
        card.add(self.table)

        row = QHBoxLayout()
        self.btn_check = QPushButton("检测地址")
        self.btn_check.setObjectName("Ghost")
        self.btn_check.clicked.connect(self.check_selected)
        self.btn_use = QPushButton("使用此服务器")
        self.btn_use.setObjectName("Primary")
        self.btn_use.clicked.connect(self.use_selected)
        self.btn_best = QPushButton("自动选择最佳")
        self.btn_best.setObjectName("Ghost")
        self.btn_best.clicked.connect(self.request_auto_best.emit)
        row.addWidget(self.btn_check)
        row.addWidget(self.btn_use)
        row.addStretch(1)
        row.addWidget(self.btn_best)
        card.add(row)
        self.lbl_tip = QLabel("提示：只有支持 HTTP Range 的二进制文件才能发挥多线程分段的全部能力；"
                              "网页地址会被自动识别并拒绝测速。")
        self.lbl_tip.setObjectName("Muted")
        card.add(self.lbl_tip)
        root.addWidget(card, 1)

        self.refresh()

    # ---------------- 数据 ----------------
    def set_unit(self, unit: str):
        self.unit = unit
        self.refresh()

    def refresh(self):
        self.rows = self.db.list_servers()
        self.table.setRowCount(len(self.rows))
        for i, s in enumerate(self.rows):
            dl = s.get("download") or ""
            vals = [s.get("name", ""), dl if len(dl) <= 62 else dl[:59] + "…",
                    s.get("upload") or "-",
                    f"{s['last_ping']:.0f} ms" if s.get("last_ping") else "-",
                    f"{fmt_speed(s.get('last_dl') or 0, self.unit)} {self.unit}"
                    if s.get("last_dl") else "-",
                    s.get("note") or ""]
            for j, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignCenter if j in (3, 4) else Qt.AlignLeft | Qt.AlignVCenter)
                item.setForeground(QColor(theme.CYAN if j == 0 else theme.TEXT2))
                item.setToolTip(str(v))
                self.table.setItem(i, j, item)

    def _selected(self) -> Dict[str, Any]:
        idx = self.table.currentRow()
        if 0 <= idx < len(self.rows):
            return self.rows[idx]
        return {}

    # ---------------- 操作 ----------------
    def add(self):
        dlg = ServerDialog(self)
        if dlg.exec() == QDialog.Accepted:
            self.db.upsert_server(dlg.value())
            self.refresh()

    def edit(self):
        s = self._selected()
        if not s:
            QMessageBox.information(self, "提示", "请先选择一个服务器")
            return
        dlg = ServerDialog(self, s)
        if dlg.exec() == QDialog.Accepted:
            self.db.upsert_server(dlg.value())
            self.refresh()

    def delete(self):
        s = self._selected()
        if not s:
            return
        if QMessageBox.question(self, "确认", f"删除服务器“{s['name']}”？") == QMessageBox.Yes:
            self.db.delete_server(int(s["id"]))
            self.refresh()

    def use_selected(self):
        s = self._selected()
        if not s:
            QMessageBox.information(self, "提示", "请先选择一个服务器")
            return
        self.request_use.emit(s)

    def check_selected(self):
        s = self._selected()
        if not s:
            QMessageBox.information(self, "提示", "请先选择一个服务器")
            return
        self.request_check.emit(s)

    def select_by_name(self, name: str):
        for i, s in enumerate(self.rows):
            if s.get("name") == name:
                self.table.selectRow(i)
                break

    def update_stat(self, name: str, ping: float, dl: float):
        self.db.update_server_stat(name, ping, dl)
        self.refresh()