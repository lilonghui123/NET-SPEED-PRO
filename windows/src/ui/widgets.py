"""NET SPEED PRO - 通用界面组件"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

from . import theme


class Card(QFrame):
    """带标题的卡片容器。"""

    def __init__(self, title: str = "", hint: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Card")
        self._outer = QVBoxLayout(self)
        self._outer.setContentsMargins(16, 13, 16, 14)
        self._outer.setSpacing(10)
        self.head = QHBoxLayout()
        self.head.setSpacing(8)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("CardTitle")
        self.hint_label = QLabel(hint)
        self.hint_label.setObjectName("CardHint")
        self.head.addWidget(self.title_label)
        self.head.addStretch(1)
        self.head.addWidget(self.hint_label)
        self._outer.addLayout(self.head)
        if not title and not hint:
            self.title_label.hide()
            self.hint_label.hide()
        self.body = QVBoxLayout()
        self.body.setSpacing(10)
        self.body.setContentsMargins(0, 0, 0, 0)
        self._outer.addLayout(self.body, 1)

    def add(self, w):
        if isinstance(w, QWidget):
            self.body.addWidget(w)
        else:
            self.body.addLayout(w)
        return w

    def set_hint(self, text: str):
        self.hint_label.setText(text)


class Tile(QFrame):
    """指标小卡：标签 + 数值 + 单位。"""

    def __init__(self, label: str, value: str = "0.00", unit: str = "",
                 color: str = theme.TEXT, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Tile")
        self.setMinimumHeight(64)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(13, 9, 13, 10)
        lay.setSpacing(2)
        self.lbl = QLabel(label)
        self.lbl.setObjectName("TileLabel")
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self.val = QLabel(value)
        self.val.setObjectName("TileValue")
        self.val.setStyleSheet(f"color:{color}; font-size:20px; font-weight:700;")
        self.unit = QLabel(unit)
        self.unit.setObjectName("TileUnit")
        self.unit.setStyleSheet(f"color:{theme.MUTED}; font-size:11px; padding-top:5px;")
        row.addWidget(self.val)
        row.addWidget(self.unit, 0, Qt.AlignBottom)
        row.addStretch(1)
        lay.addWidget(self.lbl)
        lay.addLayout(row)

    def set(self, value: str, unit: Optional[str] = None, color: Optional[str] = None):
        self.val.setText(value)
        if unit is not None:
            self.unit.setText(unit)
        if color:
            self.val.setStyleSheet(f"color:{color}; font-size:20px; font-weight:700;")


class NavButton(QPushButton):
    def __init__(self, text: str, icon_char: str = "", parent=None):
        super().__init__(f"   {icon_char}   {text}" if icon_char else text, parent)
        self.setObjectName("NavBtn")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(42)


class SectionTitle(QWidget):
    def __init__(self, title: str, sub: str = "", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        t = QLabel(title)
        t.setObjectName("H1")
        lay.addWidget(t)
        if sub:
            s = QLabel(sub)
            s.setObjectName("Muted")
            lay.addWidget(s)


class StatusPill(QWidget):
    """带呼吸点的状态胶囊。"""

    def __init__(self, text: str = "就绪", color: str = theme.GREEN, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self._text = text
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 12, 4)
        lay.setSpacing(7)
        self.dot = _Dot(self._color)
        self.label = QLabel(text)
        self.label.setStyleSheet(f"color:{color}; font-size:12px; font-weight:600;")
        lay.addWidget(self.dot)
        lay.addWidget(self.label)
        self.setStyleSheet(f"background:rgba(255,255,255,0.03);border:1px solid {theme.BORDER};"
                           f"border-radius:12px;")

    def set_state(self, text: str, color: str):
        self._color = QColor(color)
        self.dot.set_color(self._color)
        self.label.setText(text)
        self.label.setStyleSheet(f"color:{color}; font-size:12px; font-weight:600;")


class _Dot(QWidget):
    def __init__(self, color: QColor, parent=None):
        super().__init__(parent)
        self._c = color
        self.setFixedSize(9, 9)

    def set_color(self, c: QColor):
        self._c = c
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        glow = QColor(self._c)
        glow.setAlpha(70)
        p.setBrush(glow)
        p.drawEllipse(0, 0, 9, 9)
        p.setBrush(self._c)
        p.drawEllipse(2, 2, 5, 5)


class KeyValueRow(QWidget):
    def __init__(self, key: str, value: str = "-", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 3, 0, 3)
        k = QLabel(key)
        k.setStyleSheet(f"color:{theme.MUTED};font-size:12px;")
        self.v = QLabel(value)
        self.v.setStyleSheet(f"color:{theme.TEXT};font-size:12px;font-weight:600;")
        self.v.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(k)
        lay.addStretch(1)
        lay.addWidget(self.v)

    def set(self, value: str, color: Optional[str] = None):
        self.v.setText(value)
        if color:
            self.v.setStyleSheet(f"color:{color};font-size:12px;font-weight:600;")


def hline() -> QFrame:
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background:{theme.BORDER};")
    return f


def label(text: str, obj: str = "Muted", color: Optional[str] = None) -> QLabel:
    l = QLabel(text)
    l.setObjectName(obj)
    if color:
        l.setStyleSheet(f"color:{color};")
    return l