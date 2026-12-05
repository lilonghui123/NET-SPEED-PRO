"""GUI 真实测速演练：从界面发起真实测速，截取运行中画面与结果弹窗。"""
from __future__ import annotations

import os
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402

from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

OUT = os.path.join(BASE, "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)

app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(theme.qss())
win = MainWindow()
win.show()

win.cfg.auto_threads = False
win.cfg.auto_loop = False
win.speed_page.spin_dur.setValue(8)
win.speed_page.spin_cap.setValue(800)
win.threads_page.spin.setValue(16)
win._threads_changed(16)

st = {"t0": time.time(), "shot_mid": False, "shot_threads": False, "done": False}
print("start test", flush=True)
QTimer.singleShot(1200, lambda: win.start_test("full"))


def tick():
    el = time.time() - st["t0"]
    if not st["shot_mid"] and el > 5.5 and win._running:
        win.switch_page(0)
        app.processEvents()
        ok = win.grab().save(os.path.join(OUT, "06_live_download.png"))
        print(f"mid shot {ok} at {el:.1f}s running={win._running}", flush=True)
        st["shot_mid"] = True
    if not st["shot_threads"] and el > 7.0 and win._running:
        win.switch_page(1)
        app.processEvents()
        ok = win.grab().save(os.path.join(OUT, "07_live_threads.png"))
        print(f"threads shot {ok} at {el:.1f}s", flush=True)
        st["shot_threads"] = True
        win.switch_page(0)
    dlg = QApplication.activeModalWidget()
    if isinstance(dlg, QDialog) and not st["done"]:
        st["done"] = True
        app.processEvents()
        ok = dlg.grab().save(os.path.join(OUT, "08_result_dialog.png"))
        print(f"result dialog shot {ok}", flush=True)
        dlg.accept()
    if st["done"] and el > 3:
        QTimer.singleShot(800, finish)
        return
    QTimer.singleShot(600, tick)


def finish():
    r = win._last_result
    if r:
        print("RESULT avg_dl_mbps=%.2f max_dl_mbps=%.2f avg_ul_mbps=%.2f ping=%.1f "
              "threads=%s bytes_dl=%.1fMB dur=%.1fs" % (
                  r.get("dl_avg", 0) * 8 / 1e6, r.get("dl_max", 0) * 8 / 1e6,
                  r.get("ul_avg", 0) * 8 / 1e6, r.get("ping", 0), r.get("threads"),
                  r.get("bytes_dl", 0) / 1048576, r.get("duration", 0)), flush=True)
        try:
            import json
            with open(os.path.join(BASE, "docs", "real_test_result.json"), "w",
                      encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:  # noqa: BLE001
            print("dump fail", e)
    win.history_page.refresh()
    win.switch_page(2)
    app.processEvents()
    win.grab().save(os.path.join(OUT, "09_history_filled.png"))
    print("history shot saved", flush=True)
    win._shutdown()
    app.quit()


QTimer.singleShot(1500, tick)
QTimer.singleShot(90000, lambda: (print("timeout"), app.quit()))
sys.exit(app.exec())