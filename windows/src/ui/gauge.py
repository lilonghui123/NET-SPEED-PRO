"""NET SPEED PRO - 中央圆形测速仪表盘（自绘）"""
from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QConicalGradient, QFont, QFontMetricsF, QLinearGradient,
                           QPainter, QPainterPath, QPen, QRadialGradient)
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

        # 仪表盘自由配置（由设置页写入）
        self.cfg_fixed_max = 0.0          # 0 = 自动跟随峰值
        self.cfg_show_sub = True          # 显示反方向速度
        self.cfg_metrics = ["threads", "ping", "jitter", "loss"]
        self.cfg_rows = 1

        self._shown_down = 0.0
        self._shown_up = 0.0
        self._shown_progress = 0.0
        self._phase_label = "就绪"

        self._anim = QTimer(self)
        self._anim.timeout.connect(self._tick)
        self._anim.start(33)

    # ---------------- 数据接口 ----------------
    def apply_cfg(self, fixed_max: float = 0.0, show_sub: bool = True,
                  metrics: str = "threads,ping,jitter,loss", rows: int = 1):
        """由设置页写入的仪表盘自定义项：固定刻度上限 / 显示项 / 排列行数。"""
        self.cfg_fixed_max = max(0.0, float(fixed_max or 0))
        self.cfg_show_sub = bool(show_sub)
        keys = [k for k in str(metrics).split(",") if k in ("threads", "ping", "jitter", "loss")]
        self.cfg_metrics = keys
        self.cfg_rows = 2 if int(rows) == 2 else 1
        self.max_scale = self.cfg_fixed_max or self._nice_scale(max(100.0, self.peak * 1.1))
        self.update()

    def set_unit(self, unit: str):
        self.unit = unit
        self.max_scale = self.cfg_fixed_max or self._nice_scale(100.0)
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
        if self.cfg_fixed_max:
            self.max_scale = self.cfg_fixed_max
        elif peak_val > self.max_scale * 0.98:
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
        self.max_scale = self.cfg_fixed_max or 100.0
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

        # 主题色（切换主题后重绘即生效）
        C = theme.gauge_colors()

        # 背景光晕
        glow = QRadialGradient(QPointF(cx, cy), R * 1.5)
        glow.setColorAt(0.0, QColor(*C["G_GLOW"], 26 if self.phase != "idle" else 12))
        glow.setColorAt(0.55, QColor(*C["G_GLOW2"], 14))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(glow)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), R * 1.42, R * 1.42)

        # 底盘
        base = QRadialGradient(QPointF(cx, cy - R * 0.25), R * 1.25)
        base.setColorAt(0.0, QColor(*C["G_BASE_A"]))
        base.setColorAt(1.0, QColor(*C["G_BASE_B"]))
        p.setBrush(base)
        p.setPen(QPen(QColor(*C["G_BORDER"]), 1.2))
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
            color = QColor(*C["G_TICK_MAJOR"]) if major else QColor(*C["G_TICK_MINOR"])
            p.setPen(QPen(color, 2.0 if major else 1.0, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx + r1 * math.cos(ang), cy - r1 * math.sin(ang)),
                       QPointF(cx + r2 * math.cos(ang), cy - r2 * math.sin(ang)))

        # 轨道
        track_pen = QPen(QColor(*C["G_TRACK"]), 15, Qt.SolidLine, Qt.RoundCap)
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
                grad.setColorAt(0.45, QColor(C["UP_MID"]))
                grad.setColorAt(1.0, QColor(C["UP_SOFT"]))
            else:
                grad.setColorAt(0.0, QColor(theme.BLUE))
                grad.setColorAt(0.5, QColor(C["ARC_MID"]))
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
            halo.setColorAt(0, QColor(*C["G_HALO_CORE"]))
            halo.setColorAt(0.35, QColor(*C["G_HALO"]))
            halo.setColorAt(1, QColor(*C["G_HALO_OUT"]))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(ex, ey), 18, 18)
            p.setBrush(QColor(*C["G_HALO_CORE"][:3]))
            p.drawEllipse(QPointF(ex, ey), 2.6, 2.6)

        # 进度外环
        pr = R + 22
        ring_rect = QRectF(cx - pr, cy - pr, 2 * pr, 2 * pr)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(*C["G_RING"]), 3.0))
        p.drawArc(ring_rect, int(START_ANGLE * 16), int(SPAN_ANGLE * 16))
        if self._shown_progress > 0.002:
            p.setPen(QPen(QColor(theme.BLUE), 3.0, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ring_rect, int(START_ANGLE * 16),
                      int(SPAN_ANGLE * self._shown_progress * 16))

        # 刻度数字
        f_scale = QFont("Segoe UI", 8)
        p.setFont(f_scale)
        p.setPen(QColor(*C["G_SCALE_TXT"]))
        for i in range(5):
            frac2 = i / 4
            ang = math.radians(START_ANGLE + SPAN_ANGLE * frac2)
            rr = R - 38
            tx = cx + rr * math.cos(ang)
            ty = cy - rr * math.sin(ang)
            val = self.max_scale * frac2
            txt = f"{val:.0f}" if self.max_scale >= 10 else f"{val:.1f}"
            p.drawText(QRectF(tx - 22, ty - 9, 44, 18), Qt.AlignCenter, txt)

        # ---------- 中央文字：全部按实测字宽/字高逐段排布 ----------
        is_upload = self.phase == "upload"
        main_val = self._shown_up if is_upload else self._shown_down
        disp = bps_to(main_val, self.unit)
        label_txt = "上传速度" if is_upload else "下载速度"
        if disp >= 1000:
            num_txt = f"{disp:,.0f}"
        elif disp >= 100:
            num_txt = f"{disp:.0f}"
        else:
            num_txt = f"{disp:.2f}"

        f_lbl = QFont("Microsoft YaHei UI")
        f_lbl.setPixelSize(max(10, int(R * 0.068)))
        f_unit = QFont("Segoe UI")
        f_unit.setPixelSize(max(10, int(R * 0.062)))
        f_sub = QFont("Microsoft YaHei UI")
        f_sub.setPixelSize(max(9, int(R * 0.058)))
        f_tl = QFont("Microsoft YaHei UI")
        f_tl.setPixelSize(max(8, int(R * 0.045)))
        f_tv = QFont("Segoe UI")
        f_tv.setPixelSize(max(10, int(R * 0.064)))
        f_tv.setWeight(QFont.DemiBold)

        m_lbl, m_unit, m_sub = QFontMetricsF(f_lbl), QFontMetricsF(f_unit), QFontMetricsF(f_sub)
        m_tl, m_tv = QFontMetricsF(f_tl), QFontMetricsF(f_tv)

        # 主数字：从 0.32R 起步，超宽则收缩，「数字 + 单位」始终落在内圈里
        num_font = QFont("Segoe UI")
        num_font.setWeight(QFont.DemiBold)
        unit_w = m_unit.horizontalAdvance(self.unit)
        size = max(22.0, R * 0.32)
        while size > 18:
            num_font.setPixelSize(int(round(size)))
            if QFontMetricsF(num_font).horizontalAdvance(num_txt) + 8 + unit_w <= R * 1.30:
                break
            size -= 2
        m_num = QFontMetricsF(num_font)
        num_w = m_num.horizontalAdvance(num_txt)
        num_h = m_num.height()

        tile_h = max(26.0, R * 0.17)
        gap_lbl = max(4.0, R * 0.030)
        gap_unit = max(2.0, R * 0.014)
        gap_sub = max(3.0, R * 0.020)
        gap_tiles = max(8.0, R * 0.055)
        row_gap = max(5.0, R * 0.030)
        line_h = max(num_h, m_unit.height())

        catalog = {
            "threads": ("线程", f"{self.threads}", theme.CYAN),
            "ping": ("Ping", f"{self.ping:.0f}", theme.GREEN),
            "jitter": ("抖动", f"{self.jitter:.1f}", theme.AMBER),
            "loss": ("丢包", f"{self.loss:.0f}%", theme.RED if self.loss > 0 else theme.GREEN),
        }
        items = [catalog[k] for k in self.cfg_metrics if k in catalog]
        n_item = len(items)
        cols = n_item if self.cfg_rows == 1 else (2 if n_item > 1 else n_item)
        n_row = int(math.ceil(n_item / cols)) if n_item else 0
        tiles_h = (n_row * tile_h + (n_row - 1) * row_gap) if n_item else 0.0

        block_h = m_lbl.height() + gap_lbl + line_h + gap_unit
        if self.cfg_show_sub:
            block_h += m_sub.height() + gap_sub
        if n_item:
            block_h += gap_tiles + tiles_h
        y = cy - block_h / 2.0 + R * 0.02

        p.setFont(f_lbl)
        p.setPen(QColor(theme.TEXT2))
        p.drawText(QRectF(cx - R, y, 2 * R, m_lbl.height()), Qt.AlignCenter, label_txt)
        y += m_lbl.height() + gap_lbl

        # 数值与单位同一行：单位贴在数字右侧、垂直居中，不再往下拖出一截空白
        x0 = cx - (num_w + 8 + unit_w) / 2.0
        grad_txt = QLinearGradient(QPointF(cx - 80, y), QPointF(cx + 80, y + line_h))
        if is_upload:
            grad_txt.setColorAt(0, QColor(C["TXT_UP_A"]))
            grad_txt.setColorAt(1, QColor(C["TXT_UP_B"]))
        else:
            grad_txt.setColorAt(0, QColor(C["TXT_ARC_A"]))
            grad_txt.setColorAt(1, QColor(theme.CYAN))
        p.setFont(num_font)
        p.setPen(QPen(grad_txt, 1))
        p.drawText(QRectF(x0, y, num_w + 2, line_h), Qt.AlignLeft | Qt.AlignVCenter, num_txt)
        p.setFont(f_unit)
        p.setPen(QColor(theme.MUTED))
        p.drawText(QRectF(x0 + num_w + 8, y, unit_w + 2, line_h),
                   Qt.AlignLeft | Qt.AlignVCenter, self.unit)
        y += line_h + gap_unit

        # 反方向速度（可在设置里关闭）
        if self.cfg_show_sub:
            sub = bps_to(self._shown_down if is_upload else self._shown_up, self.unit)
            sub_label = "下载" if is_upload else "上传"
            p.setFont(f_sub)
            p.setPen(QColor(theme.MUTED))
            p.drawText(QRectF(cx - R, y, 2 * R, m_sub.height()), Qt.AlignCenter,
                       f"{sub_label}  {sub:.2f} {self.unit}")
            y += m_sub.height() + gap_sub

        # 迷你指标：显示项、顺序、单行/两行全部来自设置
        if n_item:
            y += gap_tiles
            gap = max(4.0, R * 0.022)
            for r in range(n_row):
                chunk = items[r * cols:(r + 1) * cols]
                cnt = len(chunk)
                ry = y + r * (tile_h + row_gap)
                dy = abs((ry + tile_h / 2.0) - cy)
                half = math.sqrt(max(0.0, (R * 0.86) ** 2 - dy ** 2))
                row_w = max(R * 0.86, min(R * 1.04, 2 * half))
                tile_w = (row_w - gap * (cols - 1)) / max(1, cols)
                left = cx - (cnt * tile_w + gap * (cnt - 1)) / 2.0
                for i, (k, v, color) in enumerate(chunk):
                    x = left + i * (tile_w + gap)
                    p.setPen(QPen(QColor(theme.BORDER2), 1))
                    p.setBrush(QColor(theme.PANEL3))
                    p.drawRoundedRect(QRectF(x, ry, tile_w, tile_h), 7, 7)
                    p.setFont(f_tl)
                    p.setPen(QColor(theme.MUTED))
                    p.drawText(QRectF(x, ry + tile_h * 0.14, tile_w, m_tl.height()),
                               Qt.AlignCenter, k)
                    p.setFont(f_tv)
                    p.setPen(QColor(color))
                    p.drawText(QRectF(x, ry + tile_h * 0.14 + m_tl.height(), tile_w,
                                      tile_h - tile_h * 0.14 - m_tl.height() - 2),
                               Qt.AlignCenter, v)

        # 进度文本
        p.setPen(QColor(theme.MUTED))
        p.setFont(QFont("Microsoft YaHei UI", 8))
        prog_y = min(cy + R + 20, h - 20)
        p.drawText(QRectF(cx - R, prog_y, 2 * R, 16), Qt.AlignCenter,
                   f"测试进度 {self._shown_progress * 100:.0f}%   ·   {self.status_text}")