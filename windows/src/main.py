"""NET SPEED PRO V1.0 —— 程序入口"""
from __future__ import annotations

import os
import sys
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)


def _log_error(exc_text: str) -> None:
    """把异常写入 %APPDATA%\\NetSpeedPro\\error.log，便于排查（打包后无控制台）。"""
    try:
        from pathlib import Path
        import datetime
        d = Path(os.environ.get("APPDATA", os.path.expanduser("~"))) / "NetSpeedPro"
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "error.log", "a", encoding="utf-8") as f:
            f.write("\n===== %s =====\n%s\n" % (
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), exc_text))
    except Exception:  # noqa: BLE001
        pass


def _excepthook(exc_type, exc_value, exc_tb) -> None:
    _log_error("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))


sys.excepthook = _excepthook

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402


def main() -> int:
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NetSpeedPro.1.0")
        except Exception:  # noqa: BLE001
            pass

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("NET SPEED PRO")
    app.setApplicationDisplayName("NET SPEED PRO")
    app.setOrganizationName("NetSpeedPro")
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 9))

    # 主题：按 config.json 的 theme（system / light / dark）先定色，再建窗口
    from core.config import Config
    try:
        theme.set_mode(str(getattr(Config.load(), "theme", "system")))
    except Exception:  # noqa: BLE001
        theme.set_mode("system")
    app.setStyleSheet(theme.qss())
    theme.apply_app_palette(app)

    win = MainWindow()
    win.show()
    try:
        theme.apply_title_bar(int(win.winId()))
    except Exception:  # noqa: BLE001
        pass
    return app.exec()


def _selftest(argv: list[str]) -> int:
    """控制台自检模式：--selftest [线程数] [时长秒] [数据量MB]

    走与 GUI 完全相同的引擎链路，跑一次真实测速并把结果打成 JSON，
    用于验证打包后的可执行文件确实能进行真实网络传输。
    """
    import json
    import time

    def _p(*args, **kwargs):
        if sys.stdout is not None:
            print(*args, **kwargs)

    from core.config import Config
    from core.engine import SpeedEngine

    nums = [int(a) for a in argv if a.isdigit()]
    threads = nums[0] if len(nums) > 0 else 8
    duration = nums[1] if len(nums) > 1 else 8
    cap_mb = nums[2] if len(nums) > 2 else 300

    cfg = Config()
    cfg.auto_threads = False          # 自检时严格使用传入线程数
    cfg.write_to_disk = True
    cfg.cleanup_temp = True
    cfg.save()
    eng = SpeedEngine(cfg)
    eng.start()
    _p(f"[selftest] threads={threads} duration={duration}s cap={cap_mb}MB", flush=True)
    eng.start_test("full", threads=threads, duration=duration, cap_mb=cap_mb, rounds=1)
    t0 = time.time()
    result = None
    while time.time() - t0 < duration * 3 + 90:
        try:
            ev = eng.events.get(timeout=0.5)
        except Exception:  # noqa: BLE001
            continue
        if ev.get("type") == "sample":
            s = ev.get("sample") or {}
            _p(f"  t={s.get('elapsed', 0):5.1f}s  {s.get('speed', 0) * 8 / 1e6:8.2f} Mbps")
        elif ev.get("type") == "log":
            _p("  [log]", ev.get("message"))
        elif ev.get("type") == "error":
            _p("  [error]", ev.get("message"))
        elif ev.get("type") == "finished":
            result = ev.get("result")
            break
    eng.shutdown()
    out = json.dumps(result, ensure_ascii=False, indent=2) if result else "{}"
    try:
        with open(os.path.join(os.environ.get("TEMP", "."), "nsp_selftest.json"),
                  "w", encoding="utf-8") as f:
            f.write(out)
    except Exception:  # noqa: BLE001
        pass
    if not result:
        _p("[selftest] FAILED: no result")
        return 2
    _p("[selftest] RESULT " + out)
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(_selftest(sys.argv[sys.argv.index("--selftest") + 1:]))
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:  # noqa: BLE001
        _log_error(traceback.format_exc())
        raise