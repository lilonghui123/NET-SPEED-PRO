"""GUI 冒烟测试：真实启动主窗口、逐页截图、并监测是否异常退出。"""
from __future__ import annotations

import os
import sys
import traceback

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "src")
sys.path.insert(0, SRC)

import faulthandler  # noqa: E402

faulthandler.enable()

from PySide6.QtCore import QTimer, Qt  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

OUT = os.path.join(BASE, "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)
errors = []


def hook(exc_type, exc, tb):
    errors.append("".join(traceback.format_exception(exc_type, exc, tb)))
    print("UNCAUGHT:", errors[-1], flush=True)


sys.excepthook = hook

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(theme.qss())
win = MainWindow()
win.show()
theme.enable_dark_title_bar(int(win.winId()))

shots = [(0, "01_speed"), (1, "02_threads"), (2, "03_history"),
         (3, "04_servers"), (4, "05_settings")]
state = {"i": 0}


def capture():
    idx, name = shots[state["i"]]
    win.switch_page(idx)
    QApplication.processEvents()
    path = os.path.join(OUT, f"{name}.png")
    ok = win.grab().save(path)
    print(f"capture {name}: {ok} size={win.width()}x{win.height()}", flush=True)
    state["i"] += 1
    if state["i"] < len(shots):
        QTimer.singleShot(900, capture)
    else:
        QTimer.singleShot(600, finish)


def finish():
    print("alive check: running=", win._running, "errors=", len(errors), flush=True)
    win.close()
    app.quit()


QTimer.singleShot(2200, capture)
code = app.exec()
print("exec returned", code, "errors:", len(errors), flush=True)
if errors:
    print(errors[0])