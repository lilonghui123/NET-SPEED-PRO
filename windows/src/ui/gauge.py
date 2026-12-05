"""NET SPEED PRO - 中央圆形测速仪表盘（自绘）"""
from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QConicalGradient, QFont, QLinearGradient, QPainter,
                           QPainterPath, QPen, QRadialGradient)
from PySide6.QtWidgets import QSizePolicy, QWidget

from core.units import bps_to
from . import theme

START_ANGLE = 150.0
SPAN_ANGLE = -240.0


class SpeedGauge(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 360)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.unit = "Mbps"
        self.down = 0.0          # 目标值（字节/秒）
        self.up = 0.0
        self.threads = 0
        self.ping = 0.0
        self.jitter = 0.0
        self.loss = 0.0
        self.progress = 0.0
        self.phase = "idle"
        self.status_text = "待机"
        self.peak = 0.0
        self.max_scale = 100.0

        self._shown_down = 0.0
        self._shown_up = 0.0
        self._shown_progress = 0.0
        self._phase_label = "就绪"

        self._anim = QTimer(self)
        self._anim.timeout.connect(self._tick)
        self._anim.start(33)

    # ---------------- 数据接口 ----------------
    def set_unit(self, unit: str):
        self.unit = unit
        self.peak = 0.0
        self.max_scale = self._nice_scale(100.0)
        self.update()

    def set_data(self, down: float, up: float, threads: int = 0, ping: float = 0.0,
                 jitter: float = 0.0, loss: float = 0.0, progress: float = 0.0,
                 phase: str = "download"):
        self.down = max(0.0, down)
        self.up = max(0.0, up)
        self.threads = threads
        self.ping = ping
        self.jitter = jitter
        self.loss = loss
        self.progress = max(0.0, min(1.0, progress))
        self.phase = phase
        peak_val = bps_to(max(self.down, self.up), self.unit)
        if peak_val > self.max_scale * 0.98:
            self.max_scale = self._nice_scale(peak_val * 1.25)
        if peak_val > self.peak:
            self.peak = peak_val

    def reset(self):
        self.down = self.up = 0.0
        self._shown_down = self._shown_up = 0.0
        self.progress = 0.0
        self._shown_progress = 0.0
        self.threads = 0
        self.ping = self.jitter = self.loss = 0.0
        self.peak = 0.0
        self.max_scale = 100.0
        self.status_text = "待机"
        self.phase = "idle"
        self.update()

    def set_status(self, text: str):
        self.status_text = text
        self.update()

    @staticmethod
    def _nice_scale(v: float) -> float:
        v = max(1.0, v)
        for base in (1, 2, 5, 10, 20, 25, 50, 100, 150, 200, 250, 300, 400, 500, 750,
                     1000, 1500, 2000, 2500, 3000, 4000, 5000, 7500, 10000, 20000, 50000):
            if v <= base:
                return float(base)
        return float(int(v / 1000 + 1) * 1000)

    # ---------------- 动画 ----------------
    def _tick(self):
        d = (self.down - self._shown_down)
        u = (self.up - self._shown_up)
        p = (self.progress - self._shown_progress)
        moving = False
        if abs(d) > 1:
            self._shown_down += d * 0.22
            moving = True
        if abs(u) > 1:
            self._shown_up += u * 0.22
            moving = True
        if abs(p) > 0.0005:
            self._shown_progress += p * 0.18
            moving = True
        if moving:
            self.update()

    # ---------------- 绘制 ----------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w, h = self.width(), self.height()
        side = min(w, h)
        cx, cy = w / 2.0, h / 2.0
        R = side / 2.0 - 46

        # 背景光晕
        glow = QRadialGradient(QPointF(cx, cy), R * 1.5)
        glow.setColorAt(0.0, QColor(0, 229, 255, 26 if self.phase != "idle" else 12))
        glow.setColorAt(0.55, QColor(20, 60, 110, 14))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(glow)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), R * 1.42, R * 1.42)

        # 底盘
        base = QRadialGradient(QPointF(cx, cy - R * 0.25), R * 1.25)
        base.setColorAt(0.0, QColor(16, 32, 52, 235))
        base.setColorAt(1.0, QColor(6, 12, 22, 245))
        p.setBrush(base)
        p.setPen(QPen(QColor(22, 44, 68, 255), 1.2))
        p.drawEllipse(QPointF(cx, cy), R + 12, R + 12)

        arc_rect = QRectF(cx - R, cy - R, 2 * R, 2 * R)

        # 刻度
        total_ticks = 60
        for i in range(total_ticks + 1):
            frac = i / total_ticks
            ang = math.radians(START_ANGLE + SPAN_ANGLE * frac)
            major = (i % 12 == 0)
            r1 = R - 8
            r2 = R - (24 if major else 16)
            color = QColor(120, 155, 185, 165) if major else QColor(70, 95, 120, 110)
            p.setPen(QPen(color, 2.0 if major else 1.0, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx + r1 * math.cos(ang), cy - r1 * math.sin(ang)),
                       QPointF(cx + r2 * math.cos(ang), cy - r2 * math.sin(ang)))

        # 轨道
        track_pen = QPen(QColor(18, 36, 56, 255), 15, Qt.SolidLine, Qt.RoundCap)
        p.setPen(track_pen)
        p.drawArc(arc_rect, int(START_ANGLE * 16), int(SPAN_ANGLE * 16))

        # 当前值弧
        value = bps_to(self._shown_down if self.phase in ("download", "idle") else self._shown_up,
                       self.unit)
        frac = max(0.0, min(1.0, value / self.max_scale if self.max_scale else 0.0))
        if frac > 0.001:
            grad = QConicalGradient(QPointF(cx, cy), START_ANGLE)
            if self.phase == "upload":
                grad.setColorAt(0.0, QColor(theme.BLUE))
                grad.setColorAt(0.45, QColor("#4FA0FF"))
                grad.setColorAt(1.0, QColor("#8FD0FF"))
            else:
                grad.setColorAt(0.0, QColor(theme.BLUE))
                grad.setColorAt(0.5, QColor("#00B8E8"))
                grad.setColorAt(1.0, QColor(theme.CYAN))
            pen = QPen(QColor(theme.CYAN), 15, Qt.SolidLine, Qt.RoundCap)
            pen.setBrush(grad)
            p.setPen(pen)
            span = SPAN_ANGLE * frac
            p.drawArc(arc_rect, int(START_ANGLE * 16), int(span * 16))

            # 弧端光点
            ang = math.radians(START_ANGLE + SPAN_ANGLE * frac)
            ex, ey = cx + R * math.cos(ang), cy - R * math.sin(ang)
            halo = QRadialGradient(QPointF(ex, ey), 18)
            halo.setColorAt(0, QColor(255, 255, 255, 200))
            halo.setColorAt(0.35, QColor(0, 229, 255, 130))
            halo.setColorAt(1, QColor(0, 229, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(ex, ey), 18, 18)
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(QPointF(ex, ey), 2.6, 2.6)

        # 进度外环
        pr = R + 22
        ring_rect = QRectF(cx - pr, cy - pr, 2 * pr, 2 * pr)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(18, 38, 60, 190), 3.0))
        p.drawArc(ring_rect, int(START_ANGLE * 16), int(SPAN_ANGLE * 16))
        if self._shown_progress > 0.002:
            p.setPen(QPen(QColor(45, 123, 255, 210), 3.0, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ring_rect, int(START_ANGLE * 16),
                      int(SPAN_ANGLE * self._shown_progress * 16))

        # 刻度数字
        f_scale = QFont("Segoe UI", 8)
        p.setFont(f_scale)
        p.setPen(QColor(80, 105, 130))
        for i in range(4):
            frac2 = i / 4
            ang = math.radians(START_ANGLE + SPAN_ANGLE * frac2)
            rr = R - 38
            tx = cx + rr * math.cos(ang)
            ty = cy - rr * math.sin(ang)
            val = self.max_scale * frac2
            txt = f"{val:.0f}" if self.max_scale >= 10 else f"{val:.1f}"
            p.drawText(QRectF(tx - 26, ty - 9, 52, 18), Qt.AlignCenter, txt)

        # 中央文字
        is_upload = self.phase == "upload"
        main_val = self._shown_up if is_upload else self._shown_down
        disp = bps_to(main_val, self.unit)
        label_txt = "上传速度" if is_upload else "下载速度"

        p.setPen(QColor(theme.TEXT2))
        p.setFont(QFont("Microsoft YaHei UI", 10))
        p.drawText(QRectF(cx - R, cy - R * 0.62, 2 * R, 20), Qt.AlignCenter, label_txt)

        num_font = QFont("Segoe UI", 46)
        num_font.setWeight(QFont.DemiBold)
        p.setFont(num_font)
        if disp >= 1000:
            txt = f"{disp:,.0f}"
        elif disp >= 100:
            txt = f"{disp:.0f}"
        else:
            txt = f"{disp:.2f}"
        grad_txt = QLinearGradient(QPointF(cx - 80, cy - 30), QPointF(cx + 80, cy + 20))
        if is_upload:
            grad_txt.setColorAt(0, QColor("#7FB6FF"))
            grad_txt.setColorAt(1, QColor("#4FA0FF"))
        else:
            grad_txt.setColorAt(0, QColor("#7FF6FF"))
            grad_txt.setColorAt(1, QColor(theme.CYAN))
        p.setPen(QPen(grad_txt, 1))
        p.drawText(QRectF(cx - R, cy - R * 0.40, 2 * R, R * 0.62), Qt.AlignCenter, txt)

        p.setPen(QColor(theme.MUTED))
        p.setFont(QFont("Segoe UI", 10))
        p.drawText(QRectF(cx - R, cy + R * 0.16, 2 * R, 18), Qt.AlignCenter, self.unit)

        # 上传速度（副显示）
        sub = bps_to(self._shown_down if is_upload else self._shown_up, self.unit)
        p.setPen(QColor(theme.TEXT2))
        p.setFont(QFont("Microsoft YaHei UI", 9))
        sub_label = "下载" if is_upload else "上传"
        p.drawText(QRectF(cx - R, cy + R * 0.28, 2 * R, 18), Qt.AlignCenter,
                   f"{sub_label} {sub:.2f} {self.unit}")

        # 四个迷你指标
        box_w, box_h = R * 0.50, 32.0
        gap = 5.0
        total_w = box_w * 2 + gap
        left = cx - total_w / 2
        top = cy + R * 0.44
        items = [
            ("线程", f"{self.threads}", theme.CYAN),
            ("Ping", f"{self.ping:.0f}", theme.GREEN),
            ("抖动", f"{self.jitter:.1f}", theme.AMBER),
            ("丢包", f"{self.loss:.0f}%", theme.RED if self.loss > 0 else theme.GREEN),
        ]
        for i, (k, v, color) in enumerate(items):
            col = i % 2
            row = i // 2
            x = left + col * (box_w + gap)
            y = top + row * (box_h + gap)
            p.setPen(QPen(QColor(26, 48, 72, 220), 1))
            p.setBrush(QColor(9, 20, 34, 190))
            p.drawRoundedRect(QRectF(x, y, box_w, box_h), 6, 6)
            p.setPen(QColor(theme.MUTED))
            p.setFont(QFont("Microsoft YaHei UI", 7))
            p.drawText(QRectF(x + 8, y + 4, box_w - 10, 11), Qt.AlignLeft, k)
            p.setPen(QColor(color))
            f = QFont("Segoe UI", 9)
            f.setWeight(QFont.DemiBold)
            p.setFont(f)
            p.drawText(QRectF(x + 8, y + 14, box_w - 14, 16), Qt.AlignLeft, v)

        # 进度文本
        p.setPen(QColor(theme.MUTED))
        p.setFont(QFont("Microsoft YaHei UI", 8))
        p.drawText(QRectF(cx - R, cy + R + 30, 2 * R, 16), Qt.AlignCenter,
                   f"测试进度 {self._shown_progress * 100:.0f}%   ·   {self.status_text}")