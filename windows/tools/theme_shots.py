"""浅色/深色主题截图：验证两套配色 + 运行中切换主题后界面重建（不参与打包）"""
from __future__ import annotations

import os
import sys

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

theme.set_mode("light")

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(theme.qss())
theme.apply_app_palette(app)

win = MainWindow()
win.show()

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_theme")
os.makedirs(OUT, exist_ok=True)

PAGES = (("p0_speed", 0), ("p1_stress", 5), ("p2_threads", 1), ("p3_history", 2),
         ("p4_servers", 3), ("p5_settings", 4))


def shots(tag: str):
    for name, idx in PAGES:
        win.switch_page(idx)
        app.processEvents()
        win.grab().save(os.path.join(OUT, f"{tag}_{name}.png"))


def run():
    shots("light")
    print("light done", flush=True)
    win._apply_theme("dark")
    app.processEvents()
    shots("dark")
    print("dark done", flush=True)
    win._apply_theme("light")
    app.processEvents()
    shots("light2")
    print("switch back done", flush=True)
    print("saved to", OUT, flush=True)
    win._shutdown()
    app.quit()


QTimer.singleShot(3200, run)
sys.exit(app.exec())