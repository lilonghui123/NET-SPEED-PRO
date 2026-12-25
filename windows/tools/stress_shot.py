"""运行中截图：真实启动一次压测（0.5 GB / 30 秒），跑 10 秒后抓压测页，再停止。

只为出图验证界面与真实数据联通，不参与打包。
"""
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

theme.set_mode("dark")

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(theme.qss())
theme.apply_app_palette(app)

win = MainWindow()
# 主题必须与窗口内配置一致，否则 5 秒后的「跟随系统」检查会重建界面（截图会显示成新页面待机）
win.cfg.theme = "dark"
win._apply_theme("dark")
win.show()

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots_theme")
os.makedirs(OUT, exist_ok=True)


def begin():
    win.switch_page(5)
    p = win.stress_page
    p.spin_cap.setValue(10.0)
    p.spin_sec.setValue(600)
    p.spin_threads.setValue(16)
    win.start_stress()
    print("stress started", flush=True)


def grab():
    win.grab().save(os.path.join(OUT, "dark_p1_stress_running.png"))
    print("saved running shot", flush=True)
    win.stop_test()


def finish():
    win._shutdown()
    app.quit()


QTimer.singleShot(3000, begin)
QTimer.singleShot(13000, grab)
QTimer.singleShot(20000, finish)
sys.exit(app.exec())
