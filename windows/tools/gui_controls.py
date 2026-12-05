"""控制功能演练：暂停 / 继续 / 动态线程调整 / 停止 / 临时文件清理"""
from __future__ import annotations

import os
import sys
import tempfile
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from core.config import temp_dir  # noqa: E402
from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

app = QApplication(sys.argv)
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(theme.qss())
win = MainWindow()
win.show()
win.cfg.auto_threads = False
win.cfg.auto_loop = False

log = []
t0 = time.time()


def step(name, fn):
    def run():
        fn()
        log.append(f"{time.time() - t0:5.1f}s  {name}  running={win._running} "
                   f"gauge={win.speed_page.gauge.status_text} "
                   f"threads={win.speed_page.gauge.threads} "
                   f"cur={win.speed_page.cur_dl * 8 / 1e6:.1f}Mbps")
        print(log[-1], flush=True)
    return run


def do_start():
    win.speed_page.spin_dur.setValue(20)
    win.speed_page.spin_cap.setValue(4000)
    win.threads_page.spin.setValue(8)
    win._threads_changed(8)
    win.start_test("full")


def do_pause():
    win.speed_page.btn_pause.click()


def do_resume():
    win.speed_page.btn_pause.click()


def do_threads24():
    win.threads_page.spin.setValue(24)
    win.threads_page.request_apply.emit(24)


def do_stop():
    win.stop_test()


def finish():
    left = list(temp_dir().glob("nsp_*.tmp")) if temp_dir().exists() else []
    print(f"残留临时文件: {len(left)}", flush=True)
    print("历史条数:", win.db.count(), flush=True)
    r = win._last_result
    print("停止原因:", r.get("stop_reason"), "cancelled:", r.get("cancelled"),
          "bytes:", round((r.get("bytes_dl") or 0) / 1048576, 1), "MB", flush=True)
    win._shutdown()
    app.quit()


QTimer.singleShot(1500, step("start", do_start))
QTimer.singleShot(6000, step("pause", do_pause))
QTimer.singleShot(9000, step("resume", do_resume))
QTimer.singleShot(12000, step("threads=24", do_threads24))
QTimer.singleShot(16500, step("stop", do_stop))
QTimer.singleShot(20000, finish)
sys.exit(app.exec())