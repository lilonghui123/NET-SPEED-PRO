"""NET SPEED PRO - 实时曲线（PyQtGraph）"""
from __future__ import annotations

from typing import List, Sequence

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont

from . import theme

pg.setConfigOptions(antialias=True, useOpenGL=False)
pg.setConfigOption("background", None)
pg.setConfigOption("foreground", theme.TEXT2)


def _style(plot: pg.PlotWidget, ylabel: str = "", yrange=None):
    plot.setBackground(None)
    plot.showGrid(x=True, y=True, alpha=0.08)
    for name in ("left", "bottom", "right", "top"):
        ax = plot.getAxis(name)
        ax.setPen(pg.mkPen(color=theme.BORDER, width=1))
        ax.setTextPen(pg.mkPen(color=theme.MUTED))
        ax.setStyle(tickFont=QFont("Segoe UI", 7), tickLength=-4)
    plot.getAxis("left").setLabel(ylabel, color=theme.MUTED, size="8pt")
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=False, y=False)
    plot.hideButtons()
    if yrange:
        plot.setYRange(*yrange, padding=0)


class SpeedChart(pg.PlotWidget):
    MAXP = 300  # 60s @ 5Hz

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        _style(self, "速度", (0, 100))
        self.setMinimumHeight(170)
        self.down = np.zeros(self.MAXP)
        self.up = np.zeros(self.MAXP)
        self.x = np.arange(self.MAXP)
        self.c_down = self.plot(self.x, self.down, pen=pg.mkPen(theme.CYAN, width=2),
                                fillLevel=0, brush=QBrush(QColor(0, 229, 255, 26)),
                                name="下载")
        self.c_up = self.plot(self.x, self.up, pen=pg.mkPen(theme.BLUE, width=2),
                              fillLevel=0, brush=QBrush(QColor(45, 123, 255, 22)),
                              name="上传")
        self.setXRange(0, self.MAXP, padding=0)
        self.getAxis("bottom").setTicks([[(0, "-60s"), (75, "-45s"), (150, "-30s"),
                                          (225, "-15s"), (300, "现在")]])

    def push(self, down_val: float, up_val: float):
        self.down = np.roll(self.down, -1)
        self.up = np.roll(self.up, -1)
        self.down[-1] = down_val
        self.up[-1] = up_val
        self.c_down.setData(self.x, self.down)
        self.c_up.setData(self.x, self.up)
        peak = float(max(self.down.max(), self.up.max(), 1.0)) * 1.25
        self.setYRange(0, peak, padding=0)

    def clear_data(self):
        self.down[:] = 0
        self.up[:] = 0
        self.c_down.setData(self.x, self.down)
        self.c_up.setData(self.x, self.up)
        self.setYRange(0, 100, padding=0)


class LatencyChart(pg.PlotWidget):
    MAXP = 60

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        _style(self, "ms", (0, 100))
        self.setMinimumHeight(140)
        self.ping = np.zeros(self.MAXP)
        self.jit = np.zeros(self.MAXP)
        self.x = np.arange(self.MAXP)
        self.c_ping = self.plot(self.x, self.ping, pen=pg.mkPen(theme.GREEN, width=2),
                                name="Ping")
        self.c_jit = self.plot(self.x, self.jit, pen=pg.mkPen(theme.AMBER, width=1.6),
                               name="抖动")
        self.setXRange(0, self.MAXP, padding=0)

    def push(self, ping: float, jitter: float):
        self.ping = np.roll(self.ping, -1)
        self.jit = np.roll(self.jit, -1)
        self.ping[-1] = ping
        self.jit[-1] = jitter
        self.c_ping.setData(self.x, self.ping)
        self.c_jit.setData(self.x, self.jit)
        top = float(max(self.ping.max(), self.jit.max(), 10.0)) * 1.3
        self.setYRange(0, top, padding=0)


class ThreadBars(pg.PlotWidget):
    """多线程速度对比（柱状）。"""

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        _style(self, "速度", (0, 100))
        self.setMinimumHeight(160)
        self.bar = pg.BarGraphItem(x=[], height=[], width=0.68,
                                   brush=pg.mkBrush(0, 229, 255, 150),
                                   pen=pg.mkPen(0, 229, 255, 90))
        self.addItem(self.bar)
        self.count = 8
        self.setXRange(-0.6, 7.6, padding=0)

    def set_threads(self, speeds: Sequence[float], unit_scale: float = 1 / 1e6):
        vals = [max(0.0, v * unit_scale) for v in speeds][:32]
        if not vals:
            return
        xs = np.arange(len(vals))
        colors = []
        peak = max(vals) or 1.0
        for v in vals:
            ratio = v / peak
            c = QColor(theme.CYAN)
            c.setAlphaF(0.35 + 0.6 * ratio)
            colors.append(c)
        self.bar.setOpts(x=xs, height=vals, width=0.68,
                         brushes=colors, pens=[pg.mkPen(None)] * len(vals))
        if len(vals) != self.count:
            self.count = len(vals)
            self.setXRange(-0.6, len(vals) - 0.4, padding=0)
        self.setYRange(0, max(vals) * 1.25 or 10, padding=0)


class HistoryChart(pg.PlotWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        _style(self, "速度", (0, 100))
        self.setMinimumHeight(180)
        self.c_dl = self.plot([], [], pen=pg.mkPen(theme.CYAN, width=2),
                              symbol="o", symbolSize=7, symbolBrush=pg.mkBrush(theme.CYAN),
                              symbolPen=pg.mkPen(None))
        self.c_ul = self.plot([], [], pen=pg.mkPen(theme.BLUE, width=1.8),
                              symbol="t", symbolSize=6, symbolBrush=pg.mkBrush(theme.BLUE),
                              symbolPen=pg.mkPen(None))
        self.c_ping = self.plot([], [], pen=pg.mkPen(theme.AMBER, width=1.2, style=Qt.DashLine))
        self.legend = None
        self.getAxis("bottom").setTicks(None)

    def set_history(self, labels: List[str], dl: List[float], ul: List[float],
                    ping: List[float] = None):
        x = np.arange(len(labels))
        self.c_dl.setData(x, np.array(dl) if len(dl) else np.array([]))
        self.c_ul.setData(x, np.array(ul) if len(ul) else np.array([]))
        if ping:
            self.c_ping.setData(x, np.array(ping))
        if len(labels) <= 12:
            ticks = [[(i, labels[i][5:16]) for i in range(len(labels))]]
        else:
            step = max(1, len(labels) // 8)
            ticks = [[(i, labels[i][5:16]) for i in range(0, len(labels), step)]]
        self.getAxis("bottom").setTicks(ticks)
        self.setXRange(-0.5, max(1, len(labels) - 0.5), padding=0)
        top = max(list(dl) + list(ul) + [1])
        self.setYRange(0, top * 1.25, padding=0)