"""NET SPEED PRO - 主窗口"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QMainWindow, QMenu, QMessageBox, QPushButton, QSizePolicy,
                               QStackedWidget, QStatusBar, QSystemTrayIcon, QVBoxLayout, QWidget)

from . import theme
from .page_speed import SpeedPage
from .widgets import NavButton, StatusPill

# 其余四个页面（以及它们依赖的 pyqtgraph）在首次进入 / 预热时才 import，
# 这样冷启动只需要装载真正会用到的模块。

from core import netinfo
from core.config import APP_NAME, APP_VERSION, Config, app_data_dir
from core.database import Database
from core.engine import SpeedEngine
from core.exporter import build_html_report
from core.units import fmt_bytes, fmt_speed


def resource_path(rel: str) -> str:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, rel)
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), rel)


_ICON_CACHE: Optional[QIcon] = None


def make_icon() -> QIcon:
    global _ICON_CACHE
    if _ICON_CACHE is not None:
        return _ICON_CACHE
    ico = resource_path(os.path.join("assets", "icon.ico"))
    if os.path.exists(ico):
        _ICON_CACHE = QIcon(ico)
        return _ICON_CACHE
    pm = QPixmap(256, 256)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(8, 16, 28))
    p.setPen(QPen(QColor(20, 40, 62), 3))
    p.drawRoundedRect(12, 12, 232, 232, 54, 54)
    pen = QPen(QColor(0, 229, 255), 16, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.drawArc(48, 48, 160, 160, 210 * 16, -240 * 16)
    p.setPen(QPen(QColor(45, 123, 255), 10, Qt.SolidLine, Qt.RoundCap))
    p.drawArc(70, 70, 116, 116, 200 * 16, -120 * 16)
    p.end()
    _ICON_CACHE = QIcon(pm)
    return _ICON_CACHE


class NetProbeThread(QThread):
    """后台探测网络环境，避免 GUI 线程被 subprocess / 连接超时阻塞。"""
    done = Signal(dict)

    def run(self):
        try:
            env = netinfo.environment_summary(False)
            env["online"] = netinfo.internet_ok(1.2)
        except Exception:  # noqa: BLE001
            env = {"online": False, "local_ip": "-", "link_speed": "-",
                   "primary_adapter": "-", "gateway": "-", "hostname": "-", "dns": []}
        self.done.emit(env)


class ResultDialog(QDialog):
    def __init__(self, result: Dict[str, Any], unit: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("测速结果")
        self.setMinimumWidth(680)
        self.setStyleSheet(f"QDialog{{background:{theme.PANEL};}}")
        self.report_requested = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        head = QLabel("本次测速结果")
        head.setObjectName("H1")
        lay.addWidget(head)

        sub = QLabel(f"{result.get('test_time', '')}  ·  服务器 {result.get('final_url') or result.get('server')}")
        sub.setObjectName("Muted")
        sub.setWordWrap(True)
        lay.addWidget(sub)

        grid = QGridLayout()
        grid.setSpacing(10)
        items = [
            ("平均下载", fmt_speed(result.get("dl_avg", 0), unit), unit, theme.CYAN),
            ("最大下载", fmt_speed(result.get("dl_max", 0), unit), unit, theme.CYAN),
            ("平均上传", fmt_speed(result.get("ul_avg", 0), unit) if result.get("ul_avg") else "-",
             unit if result.get("ul_avg") else "", theme.BLUE),
            ("最大上传", fmt_speed(result.get("ul_max", 0), unit) if result.get("ul_max") else "-",
             unit if result.get("ul_max") else "", theme.BLUE),
            ("Ping 延迟", f"{result.get('ping', 0):.0f}", "ms", theme.GREEN),
            ("抖动 Jitter", f"{result.get('jitter', 0):.1f}", "ms", theme.AMBER),
            ("丢包率", f"{result.get('loss', 0):.1f}", "%",
             theme.GREEN if (result.get("loss") or 0) < 1 else theme.RED),
            ("使用线程", f"{result.get('threads', 0)}", "线程", theme.TEXT),
            ("测试持续时间", f"{result.get('duration', 0):.1f}", "秒", theme.TEXT2),
            ("下载数据量", fmt_bytes(result.get("bytes_dl", 0)), "", theme.TEXT2),
        ]
        for i, (k, v, u, color) in enumerate(items):
            box = QFrame()
            box.setStyleSheet(f"background:{theme.PANEL2};border:1px solid {theme.BORDER};"
                              f"border-radius:10px;")
            b = QVBoxLayout(box)
            b.setContentsMargins(12, 9, 12, 9)
            b.setSpacing(2)
            kl = QLabel(k)
            kl.setStyleSheet(f"color:{theme.MUTED};font-size:11px;border:none;")
            row = QHBoxLayout()
            row.setSpacing(3)
            vl = QLabel(v)
            vl.setStyleSheet(f"color:{color};font-size:19px;font-weight:700;border:none;")
            ul = QLabel(u)
            ul.setStyleSheet(f"color:{theme.MUTED};font-size:10px;border:none;")
            row.addWidget(vl)
            row.addWidget(ul, 0, Qt.AlignBottom)
            row.addStretch(1)
            b.addWidget(kl)
            b.addLayout(row)
            grid.addWidget(box, i // 5, i % 5)
        lay.addLayout(grid)

        if result.get("notes"):
            note = QLabel("备注：" + "；".join(result["notes"]))
            note.setWordWrap(True)
            note.setStyleSheet(f"color:{theme.AMBER};font-size:11px;")
            lay.addWidget(note)
        if result.get("error"):
            err = QLabel("失败原因：" + str(result["error"]))
            err.setWordWrap(True)
            err.setStyleSheet(f"color:{theme.RED};font-size:11px;")
            lay.addWidget(err)

        btns = QHBoxLayout()
        self.btn_report = QPushButton("生成测速报告")
        self.btn_report.setObjectName("Primary")
        self.btn_report.clicked.connect(self._report)
        self.btn_close = QPushButton("关闭")
        self.btn_close.setObjectName("Ghost")
        self.btn_close.clicked.connect(self.accept)
        btns.addStretch(1)
        btns.addWidget(self.btn_report)
        btns.addWidget(self.btn_close)
        lay.addLayout(btns)

    def _report(self):
        self.report_requested = True
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = Config.load()
        self.cfg.clamp()
        self.db = Database()
        self.db.seed_servers(self.cfg.servers)
        self.engine = SpeedEngine(self.cfg)
        self.engine.start()

        self._running = False
        self._user_stopped = False
        self._theme_current = theme.current_mode()
        self._theme_pending = False
        self._last_result: Dict[str, Any] = {}
        self._last_probe = None
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.timeout.connect(lambda: self.start_test("full"))

        self.setWindowTitle(f"{APP_NAME}  V{APP_VERSION}")
        self.setWindowIcon(make_icon())
        self.resize(1520, 960)
        self.setMinimumSize(1280, 820)
        self._build_ui()
        self._build_tray()

        self._poll = QTimer(self)
        self._poll.timeout.connect(self._drain_events)
        self._poll.start(80)

        # 跟随系统：每 5 秒比对一次 Windows 深浅色设置
        self._theme_timer = QTimer(self)
        self._theme_timer.timeout.connect(self._watch_system_theme)
        self._theme_timer.start(5000)

        self._probe_thread: Optional[NetProbeThread] = None
        self._net_env: Dict[str, Any] = {}
        self._net_timer = QTimer(self)
        self._net_timer.timeout.connect(self._update_net_status)
        self._net_timer.start(6000)

        self.apply_settings_to_app(first=True)
        self._update_net_status()
        # 首帧之后再逐个预热：曲线（pyqtgraph）先挂上，其余页面分摊到后面几拍
        QTimer.singleShot(30, self.speed_page.build_charts)
        for delay, idx in ((900, 1), (1400, 3), (1700, 2), (2000, 4)):
            QTimer.singleShot(delay, lambda i=idx: self._ensure_page(i))
        self.status("就绪 · 默认测速源已设置为网易短链接，开始时会自动解析最终目标", ok=True)

    # ---------------- 界面 ----------------
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---- 侧栏 ----
        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(212)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 20, 0, 14)
        sl.setSpacing(0)

        brand = QWidget()
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(18, 0, 14, 18)
        bl.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(make_icon().pixmap(QSize(38, 38)))
        logo.setFixedSize(40, 40)
        bl.addWidget(logo)
        bt = QVBoxLayout()
        bt.setSpacing(1)
        t1 = QLabel("NET SPEED")
        t1.setObjectName("BrandTitle")
        t2 = QLabel("PRO  V1.0")
        t2.setObjectName("BrandSub")
        bt.addWidget(t1)
        bt.addWidget(t2)
        bl.addLayout(bt)
        bl.addStretch(1)
        sl.addWidget(brand)

        self.nav_buttons: List[NavButton] = []
        # (显示名, 图标, 页面索引)：压力测试页索引为 5，放在测速中心之后
        nav_items = [("测速中心", "◎", 0), ("压力测试", "⚡", 5), ("线程管理", "≡", 1),
                     ("历史记录", "◷", 2), ("测速服务器", "⇄", 3), ("软件设置", "⚙", 4)]
        self._nav_pages: List[int] = []
        for i, (name, ch, idx) in enumerate(nav_items):
            b = NavButton(name, ch)
            b.clicked.connect(lambda _=False, page=idx: self.switch_page(page))
            sl.addWidget(b)
            self.nav_buttons.append(b)
            self._nav_pages.append(idx)
        sl.addStretch(1)

        self.side_status = QLabel("●  网络在线")
        self.side_status.setStyleSheet(f"color:{theme.GREEN};font-size:11px;padding:0 18px;")
        sl.addWidget(self.side_status)
        ver = QLabel(f"版本 {APP_VERSION}  ·  Windows")
        ver.setStyleSheet(f"color:{theme.MUTED};font-size:10px;padding:6px 18px 0;")
        sl.addWidget(ver)
        outer.addWidget(side)

        # ---- 右侧 ----
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        top = QFrame()
        top.setObjectName("TopBar")
        top.setFixedHeight(64)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(20, 8, 20, 8)
        tl.setSpacing(12)
        tbox = QVBoxLayout()
        tbox.setSpacing(2)
        self.page_title = QLabel("测速中心")
        self.page_title.setObjectName("TopTitle")
        self.page_sub = QLabel("多线程真实流量测速 · 下载 / 上传 / 延迟")
        self.page_sub.setObjectName("TopSub")
        tbox.addWidget(self.page_title)
        tbox.addWidget(self.page_sub)
        tl.addLayout(tbox)
        tl.addStretch(1)

        self.pill = StatusPill("就绪", theme.GREEN)
        tl.addWidget(self.pill)

        tl.addWidget(QLabel("单位"))
        self.unit_combo = QComboBox()
        self.unit_combo.addItems(["Mbps", "MB/s", "KB/s"])
        self.unit_combo.setCurrentText(self.cfg.unit)
        self.unit_combo.setFixedWidth(92)
        self.unit_combo.currentTextChanged.connect(self._change_unit)
        tl.addWidget(self.unit_combo)

        self.btn_quick_start = QPushButton("▶  一键测速")
        self.btn_quick_start.setObjectName("Primary")
        self.btn_quick_start.setCursor(Qt.PointingHandCursor)
        self.btn_quick_start.clicked.connect(lambda: self.start_test("full"))
        tl.addWidget(self.btn_quick_start)
        self.btn_quick_stop = QPushButton("■  停止")
        self.btn_quick_stop.setObjectName("Danger")
        self.btn_quick_stop.setEnabled(False)
        self.btn_quick_stop.clicked.connect(self.stop_test)
        tl.addWidget(self.btn_quick_stop)
        rl.addWidget(top)

        # ---- 页面（除测速页外全部按需创建，首帧不等它们） ----
        self.stack = QStackedWidget()
        self._pages: Dict[int, QWidget] = {}
        self.speed_page = SpeedPage(self.cfg)
        self._pages[0] = self.speed_page
        self.stack.addWidget(self.speed_page)
        for _ in range(5):
            self.stack.addWidget(QWidget())   # 占位，首次访问时替换为真实页面
        rl.addWidget(self.stack, 1)

        # ---- 状态栏 ----
        sb = QStatusBar()
        sb.setSizeGripEnabled(False)
        sb.setStyleSheet(f"QStatusBar{{background:{theme.BG2};border-top:1px solid {theme.BORDER};"
                         f"color:{theme.MUTED};font-size:11px;}}")
        self.setStatusBar(sb)
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet(f"color:{theme.MUTED};font-size:11px;padding-left:8px;")
        sb.addWidget(self.status_label, 1)
        self.net_label = QLabel("-")
        self.net_label.setStyleSheet(f"color:{theme.TEXT2};font-size:11px;padding-right:14px;")
        sb.addPermanentWidget(self.net_label)

        outer.addWidget(right, 1)

        # ---- 连接（测速页常驻；其余页面在 _make_page 里接好） ----
        self.speed_page.request_start.connect(self.start_test)
        self.speed_page.request_stop.connect(self.stop_test)
        self.speed_page.request_pause.connect(self.pause_test)
        self.speed_page.request_probe.connect(self.probe_current)
        self.speed_page.request_report.connect(lambda: self.generate_report(self._last_result))
        self.speed_page.threads_changed.connect(self._threads_changed)

        self.switch_page(0)

    # ---------------- 外观主题 ----------------
    def _on_theme_pick(self, mode: str) -> None:
        mode = mode if mode in ("system", "light", "dark") else "system"
        self.cfg.theme = mode
        self.cfg.save()
        if self._running:
            self.status("测速进行中，结束后自动切换主题")
            self._theme_pending = True
            return
        self._apply_theme(f"{mode}")

    def _watch_system_theme(self) -> None:
        """系统模式：Windows 深浅色变化后自动跟随。"""
        if str(getattr(self.cfg, "theme", "system")) != "system":
            return
        if self._running or theme.resolve("system") == self._theme_current:
            return
        self._apply_theme("system")

    def _apply_theme(self, mode: str) -> None:
        resolved = theme.set_mode(mode)
        self._theme_pending = False
        if resolved == self._theme_current and getattr(self, "_theme_built", False):
            return
        self._theme_current = resolved
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.qss())
            theme.apply_app_palette(app)
        self.rebuild_ui()
        theme.apply_title_bar(int(self.winId()))

    def rebuild_ui(self) -> None:
        """保留配置/数据库/测速引擎，重建中央界面以套用新配色。"""
        idx = 0
        if getattr(self, "stack", None) is not None:
            idx = self.stack.currentIndex()
        old = self.centralWidget()
        self.setCentralWidget(None)
        if old is not None:
            old.deleteLater()
        self._theme_built = True
        self._build_ui()
        # 新页面要重新挂曲线（pyqtgraph 实例随旧页面一起销毁了）
        QTimer.singleShot(0, self.speed_page.build_charts)
        if idx:
            self.switch_page(idx)

    # ---------------- 页面懒加载 ----------------
    @property
    def threads_page(self):
        return self._ensure_page(1)

    @property
    def history_page(self):
        return self._ensure_page(2)

    @property
    def servers_page(self):
        return self._ensure_page(3)

    @property
    def settings_page(self):
        return self._ensure_page(4)

    @property
    def stress_page(self):
        return self._ensure_page(5)

    def _make_page(self, idx: int) -> QWidget:
        if idx == 5:
            from .page_stress import StressPage
            p = StressPage(self.cfg)
            p.request_start.connect(self.start_stress)
            p.request_stop.connect(self.stop_test)
            p.set_unit(self.cfg.unit)
            return p
        if idx == 1:
            from .page_threads import ThreadsPage
            p = ThreadsPage(self.cfg.unit)
            p.request_apply.connect(self._threads_changed)
            p.request_pause.connect(self.pause_test)
            p.request_stop.connect(self.stop_test)
            p.reset_rows(self.cfg.default_threads)
            p.spin.setValue(self.cfg.default_threads)
            p.set_unit(self.cfg.unit)
            return p
        if idx == 2:
            from .page_history import HistoryPage
            p = HistoryPage(self.db, self.cfg.unit)
            p.request_report.connect(self.generate_report)
            p.set_unit(self.cfg.unit)
            return p
        if idx == 3:
            from .page_servers import ServersPage
            p = ServersPage(self.db, self.cfg.unit)
            p.request_use.connect(self._use_server)
            p.request_check.connect(self._check_server)
            p.request_auto_best.connect(self._auto_best)
            p.set_unit(self.cfg.unit)
            return p
        from .page_settings import SettingsPage
        p = SettingsPage(self.cfg)          # 构造里已改为异步体检，不再阻塞
        p.settings_saved.connect(self._save_settings)
        p.gauge_changed.connect(self._apply_gauge_change)
        p.theme_changed.connect(self._on_theme_pick)
        p.probe_requested.connect(self._probe_url)
        return p

    def _ensure_page(self, idx: int) -> QWidget:
        page = self._pages.get(idx)
        if page is not None:
            return page
        page = self._make_page(idx)
        self._pages[idx] = page
        old = self.stack.widget(idx)
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()
        self.stack.insertWidget(idx, page)
        return page

    def _build_tray(self):
        self.tray: Optional[QSystemTrayIcon] = None
        if not self.cfg.tray_enabled:
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(make_icon(), self)
        self.tray.setToolTip(f"{APP_NAME} V{APP_VERSION}")
        menu = QMenu()
        act_show = QAction("显示主界面", self)
        act_show.triggered.connect(self._show_window)
        act_start = QAction("开始测速", self)
        act_start.triggered.connect(lambda: self.start_test("full"))
        act_stop = QAction("停止测速", self)
        act_stop.triggered.connect(self.stop_test)
        act_quit = QAction("退出", self)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_show)
        menu.addSeparator()
        menu.addAction(act_start)
        menu.addAction(act_stop)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda r: self._show_window() if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self.tray.show()

    # ---------------- 页面切换 ----------------
    def switch_page(self, idx: int):
        self._ensure_page(idx)      # 首次进入才构建该页
        self.stack.setCurrentIndex(idx)
        pages = getattr(self, "_nav_pages", None) or list(range(len(self.nav_buttons)))
        for i, b in enumerate(self.nav_buttons):
            b.setChecked(pages[i] == idx)
        titles = [
            ("测速中心", "多线程真实流量测速 · 下载 / 上传 / 延迟"),
            ("线程管理中心", "线程总数 / 活跃 / 完成 / 失败 · 动态负载均衡"),
            ("历史记录", "SQLite 本地存档 · 趋势曲线 · Excel 导出"),
            ("测速服务器", "多服务器管理 · 自动选择最佳节点"),
            ("软件设置", "测速地址 / 线程 / 超时 / 托盘 / 开机自启"),
            ("压力测试", "固定 GB 数据量 + 固定秒时长 · 持续真实流量压测"),
        ]
        self.page_title.setText(titles[idx][0])
        self.page_sub.setText(titles[idx][1])
        if idx == 2:
            self.history_page.refresh()
        elif idx == 3:
            self.servers_page.refresh()
        elif idx == 4:
            self.settings_page.refresh_env()

    # ---------------- 测速控制 ----------------
    def start_test(self, kind: str = "full"):
        if self._running:
            self.status("已有测速任务正在运行")
            return
        p = self.speed_page.current_params()
        self._user_stopped = False
        self._stress_active = False
        self._running = True
        self.engine.config = self.cfg
        ok = self.engine.start_test(kind, threads=p["threads"], duration=p["duration"],
                                    cap_mb=p["cap_mb"], rounds=p["rounds"])
        if not ok:
            self._running = False
            return
        self.speed_page.reset_display()
        self.speed_page.gauge.set_status("准备中")
        self.speed_page.set_running(True)
        self.threads_page.reset_rows(p["threads"])
        self.threads_page.set_engine_state("运行中", True)
        self.threads_page.spin.setValue(p["threads"])
        self.btn_quick_start.setEnabled(False)
        self.btn_quick_stop.setEnabled(True)
        self.pill.set_state("测速中", theme.CYAN)
        self.status(f"开始测速 · {p['threads']} 线程 · {p['duration']} 秒 · 上限 {p['cap_mb']} MB")

    def start_stress(self):
        """压力测试：固定 GB 数据量上限 + 固定秒时长上限，走独立入口与独立页。"""
        if self._running:
            self.status("已有任务正在运行")
            return
        p = self.stress_page.current_params()
        self._user_stopped = False
        self._stress_active = True
        self._running = True
        self.engine.config = self.cfg
        ok = self.engine.start_stress(direction=p["direction"], cap_gb=p["cap_gb"],
                                      duration=p["duration"], threads=p["threads"])
        if not ok:
            self._running = False
            self._stress_active = False
            return
        self.stress_page.reset_display()
        self.stress_page.set_running(True)
        self.speed_page.gauge.set_status("压测中")
        self.speed_page.set_running(True)
        self.btn_quick_start.setEnabled(False)
        self.btn_quick_stop.setEnabled(True)
        self.pill.set_state("压测中", theme.CYAN)
        self.status(f"开始压测 · {'上传' if p['direction'] == 'upload' else '下载'} · "
                    f"{p['cap_gb']:g} GB · 上限 {p['duration']} 秒 · {p['threads']} 线程")
        if self.stack.currentIndex() != 5:
            self.switch_page(5)

    def pause_test(self, paused: bool):
        self.engine.pause() if paused else self.engine.resume()
        self.pill.set_state("已暂停" if paused else "测速中", theme.AMBER if paused else theme.CYAN)
        self.speed_page.gauge.set_status("已暂停" if paused else "测速中")
        self.status("已暂停测速" if paused else "已继续测速")

    def stop_test(self):
        if not self._running:
            return
        self._user_stopped = True
        self._auto_timer.stop()
        self.engine.stop()
        self.status("已请求停止测速")

    def probe_current(self):
        url = self.speed_page.cfg.speed_url
        self._probe_url(url)

    def _probe_url(self, url: str):
        if not url:
            return
        self.speed_page.btn_probe.setEnabled(False)
        self.status(f"正在检测 {url} …")
        self.engine.probe_async(url)

    def _threads_changed(self, n: int):
        self.cfg.default_threads = max(1, min(self.cfg.max_threads, int(n)))
        if self.cfg.auto_threads:
            self.cfg.auto_threads = False
            if 4 in self._pages:
                self._pages[4].cb_auto_threads.setChecked(False)
            self.cfg.save()
        self.speed_page.spin_threads.setValue(self.cfg.default_threads)
        if 1 in self._pages:
            self._pages[1].spin.setValue(self.cfg.default_threads)
        if self._running:
            if self.engine.set_threads(n):
                self.status(f"已请求将线程数动态调整为 {n}")
            else:
                self.status("当前阶段不支持动态调整，将在下一轮生效")
        else:
            self.status(f"默认线程数已设置为 {n}")

    # ---------------- 事件循环 ----------------
    def _drain_events(self):
        stress = getattr(self, "_stress_active", False)
        for e in self.engine.drain():
            t = e.get("type")
            if t == "started":
                pass
            elif t == "phase":
                self.speed_page.gauge.phase = e.get("phase", "download")
                self.speed_page.gauge.set_status(e.get("text", "")[:28])
                self.pill.set_state(self._phase_name(e.get("phase")), theme.CYAN)
                self.status(e.get("text", ""))
                if stress and 5 in self._pages:
                    self._pages[5].on_phase(e.get("text", ""))
            elif t == "probe":
                info = e.get("info")
                self._last_probe = info
                self.speed_page.on_probe(info)
                self.settings_page.show_probe(info)
                if info.ok and info.kind != "page" and info.input_url.rstrip("/") == self.cfg.speed_url.rstrip("/"):
                    self.cfg.download_url = info.final_url
                    self.cfg.save()
            elif t == "latency":
                self.speed_page.on_latency(e)
            elif t == "sample":
                if stress and 5 in self._pages:
                    self._pages[5].on_sample(e)
                self.speed_page.on_sample(e)
                threads = e.get("threads") or []
                if threads:
                    self.threads_page.update_threads(
                        threads, total_speed=float(e.get("speed") or 0),
                        active=int(e.get("active_threads") or 0))
            elif t == "log":
                self.speed_page.add_log(e.get("message", ""))
                if stress and 5 in self._pages:
                    self._pages[5].on_log(e.get("message", ""))
                self.status(e.get("message", ""))
            elif t == "error":
                msg = e.get("message", "")
                self.speed_page.add_log("⚠ " + msg)
                if stress and 5 in self._pages:
                    self._pages[5].on_log("⚠ " + msg)
                self.status("⚠ " + msg)
            elif t == "finished":
                self._on_finished(e.get("result") or {})
            elif t == "servers_ranked":
                self._on_ranked(e.get("results") or [])

    @staticmethod
    def _phase_name(phase: str) -> str:
        return {"probe": "解析地址", "ping": "测量延迟", "download": "下载测速",
                "upload_check": "验证上传", "upload": "上传测速",
                "stress_down": "下载压测", "stress_up": "上传压测"}.get(phase, "测速中")

    def _on_finished(self, result: Dict[str, Any]):
        self._running = False
        self.speed_page.set_running(False)
        if self._theme_pending:
            self._apply_theme(str(getattr(self.cfg, "theme", "system")))
        self._last_result = result
        was_stress = bool(getattr(self, "_stress_active", False)) or result.get("kind") == "stress"
        self._stress_active = False
        self.speed_page.on_finished(result)
        self.threads_page.set_engine_state("空闲")
        self.btn_quick_start.setEnabled(True)
        self.btn_quick_stop.setEnabled(False)
        if 5 in self._pages:
            self._pages[5].on_finished(result)

        ok = bool(result.get("dl_avg") or result.get("ul_avg"))
        if ok and not result.get("cancelled") and not self._user_stopped:
            try:
                self.db.add_result(result)
                self.history_page.refresh()
            except Exception:  # noqa: BLE001
                pass
        if result.get("error"):
            self.pill.set_state("测速失败", theme.RED)
            self.status("测速失败：" + str(result["error"]))
            if self.isVisible() and not self.isMinimized():
                QMessageBox.warning(self, "测速失败", str(result["error"]))
        elif result.get("cancelled") or self._user_stopped:
            self.pill.set_state("已停止", theme.AMBER)
            self.status("压测已停止" if was_stress else "测速已停止")
        elif was_stress:
            up = str(result.get("stress_direction") or "") == "upload"
            avg = float(result.get("ul_avg" if up else "dl_avg") or 0)
            used = int(result.get("bytes_ul" if up else "bytes_dl") or 0)
            self.pill.set_state("压测完成", theme.GREEN)
            self.status(f"压测完成 · {'上传' if up else '下载'}平均 "
                        f"{fmt_speed(avg, self.cfg.unit)} {self.cfg.unit} · "
                        f"传输 {fmt_bytes(used)}")
            if self.tray and (not self.isVisible() or self.isMinimized()):
                self.tray.showMessage(
                    "压测完成",
                    f"{'上传' if up else '下载'}平均 {fmt_speed(avg, self.cfg.unit)} {self.cfg.unit}"
                    f"  传输 {fmt_bytes(used)}",
                    QSystemTrayIcon.Information, 4000)
        else:
            self.pill.set_state("已完成", theme.GREEN)
            self.status(f"测速完成 · 平均下载 {fmt_speed(result.get('dl_avg', 0), self.cfg.unit)} "
                        f"{self.cfg.unit} · 平均上传 "
                        f"{fmt_speed(result.get('ul_avg', 0), self.cfg.unit)} {self.cfg.unit}")
            if self.tray and (not self.isVisible() or self.isMinimized()):
                self.tray.showMessage(
                    "测速完成",
                    f"下载 {fmt_speed(result.get('dl_avg', 0), self.cfg.unit)} {self.cfg.unit}  "
                    f"上传 {fmt_speed(result.get('ul_avg', 0), self.cfg.unit)} {self.cfg.unit}",
                    QSystemTrayIcon.Information, 4000)

        # 压测结果已在压测页内完整展示，不再弹结果对话框打断长任务后的操作
        if ok and not result.get("cancelled") and not was_stress \
                and self.isVisible() and not self.isMinimized():
            dlg = ResultDialog(result, self.cfg.unit, self)
            dlg.exec()
            if dlg.report_requested:
                self.generate_report(result)

        if self.cfg.auto_loop and not self._user_stopped:
            ms = max(30, self.cfg.auto_interval) * 1000
            self._auto_timer.start(ms)
            self.status(f"自动循环已开启 · {self.cfg.auto_interval} 秒后进行下一次测速")

    # ---------------- 设置 ----------------
    def apply_settings_to_app(self, first: bool = False):
        self.cfg.clamp()
        self.cfg.save()
        self.unit_combo.blockSignals(True)
        self.unit_combo.setCurrentText(self.cfg.unit)
        self.unit_combo.blockSignals(False)
        for p in self._pages.values():
            if hasattr(p, "set_unit"):
                p.set_unit(self.cfg.unit)
        self.speed_page.spin_threads.blockSignals(True)
        self.speed_page.spin_threads.setValue(self.cfg.default_threads)
        self.speed_page.spin_threads.blockSignals(False)
        self.speed_page._sync_chips(self.cfg.default_threads)
        self.speed_page.spin_dur.setValue(self.cfg.duration)
        self.speed_page.spin_cap.setValue(self.cfg.data_cap_mb)
        self.speed_page.spin_rounds.setValue(self.cfg.rounds)
        self.speed_page.kv_url.set(self.cfg.speed_url)
        if 1 in self._pages:
            self._pages[1].spin.setValue(self.cfg.default_threads)
        self._set_autostart(self.cfg.auto_start)
        if self.cfg.tray_enabled and self.tray is None:
            self._build_tray()
        elif not self.cfg.tray_enabled and self.tray is not None:
            self.tray.hide()
            self.tray = None
        if not self.cfg.auto_loop:
            self._auto_timer.stop()

    def _save_settings(self, data: Dict[str, Any]):
        for k, v in data.items():
            setattr(self.cfg, k, v)
        self.cfg.clamp()
        self.apply_settings_to_app()
        if theme.resolve(str(getattr(self.cfg, "theme", "system"))) != self._theme_current:
            self._apply_theme(str(self.cfg.theme))
        self.status("设置已保存并生效", ok=True)

    def _apply_gauge_change(self, data: Dict[str, Any]):
        """仪表盘选项：改一项就立即存盘并刷新仪表盘，无需点“保存设置”。"""
        for k, v in data.items():
            setattr(self.cfg, k, v)
        self.cfg.clamp()
        self.cfg.save()
        self.speed_page._apply_gauge_cfg()

    def _change_unit(self, unit: str):
        self.cfg.unit = unit
        self.cfg.save()
        for p in self._pages.values():
            if hasattr(p, "set_unit"):
                p.set_unit(unit)
        self.status(f"速度单位已切换为 {unit}")

    def _set_autostart(self, enabled: bool):
        if not sys.platform.startswith("win"):
            return
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                                 winreg.KEY_SET_VALUE)
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    cmd = f'"{sys.executable}" "{os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")}"'
                winreg.SetValueEx(key, "NetSpeedPro", 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, "NetSpeedPro")
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception:  # noqa: BLE001
            pass

    # ---------------- 服务器 ----------------
    def _use_server(self, s: Dict[str, Any]):
        self.cfg.last_server = s.get("name", "")
        self.cfg.speed_url = s.get("download") or self.cfg.speed_url
        self.cfg.download_url = s.get("download") or self.cfg.download_url
        if s.get("upload"):
            self.cfg.upload_url = s["upload"]
        self.cfg.save()
        if 4 in self._pages:
            sp = self._pages[4]
            sp.ed_speed.setText(self.cfg.speed_url)
            sp.ed_down.setText(self.cfg.download_url)
            sp.ed_up.setText(self.cfg.upload_url)
        self.speed_page.kv_url.set(self.cfg.speed_url)
        self.status(f"已切换到服务器：{s.get('name')}")
        self.probe_current()

    def _check_server(self, s: Dict[str, Any]):
        self._probe_url(s.get("download", ""))
        self.status(f"正在检测服务器：{s.get('name')}")

    def _auto_best(self):
        servers = self.db.list_servers()
        if not servers:
            QMessageBox.information(self, "提示", "服务器列表为空")
            return
        self.status("正在对全部服务器测速并自动选择最佳节点…")
        self.engine.rank_servers(servers)

    def _on_ranked(self, results: List[Dict[str, Any]]):
        ok = [r for r in results if r.get("ok")]
        if not ok:
            QMessageBox.warning(self, "自动选择", "所有服务器均不可用，请检查网络或更换地址")
            return
        best = min(ok, key=lambda r: (r.get("ping") or 9999, -(r.get("speed") or 0)))
        self._use_server({"name": best["name"], "download": best["url"],
                          "upload": best.get("upload", self.cfg.upload_url)})
        for r in results:
            self.servers_page.update_stat(r["name"], r.get("ping") or 0, r.get("speed") or 0)
        QMessageBox.information(
            self, "自动选择完成",
            f"最佳服务器：{best['name']}\n延迟 {best.get('ping', 0):.0f} ms\n"
            f"小样本速度 {fmt_speed(best.get('speed') or 0, self.cfg.unit)} {self.cfg.unit}")

    # ---------------- 报告 ----------------
    def generate_report(self, result: Optional[Dict[str, Any]]):
        if not result:
            QMessageBox.information(self, "提示", "暂无测速结果，请先完成一次测速")
            return
        try:
            env = netinfo.cached_summary() or netinfo.fast_summary()
            out = Path.home() / "Desktop" / f"NET_SPEED_PRO_报告_{time.strftime('%Y%m%d_%H%M%S')}.html"
            path = build_html_report(result, env, self.cfg.unit, out)
            os.startfile(str(path))  # noqa: S606
            self.status(f"测速报告已生成：{path}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "生成失败", str(e))

    # ---------------- 状态 ----------------
    def _update_net_status(self):
        if self._probe_thread is not None and self._probe_thread.isRunning():
            return
        self._probe_thread = NetProbeThread(self)
        self._probe_thread.done.connect(self._apply_net_env)
        self._probe_thread.start()

    def _apply_net_env(self, env: Dict[str, Any]):
        self._net_env = env or {}
        online = bool(env.get("online"))
        ip = env.get("local_ip") or "-"
        color = theme.GREEN if online else theme.RED
        self.net_label.setText(("● 在线" if online else "● 离线") + f"   {ip}")
        self.net_label.setStyleSheet(f"color:{color};font-size:11px;padding-right:14px;")
        self.side_status.setText("●  网络在线" if online else "●  网络离线")
        self.side_status.setStyleSheet(f"color:{color};font-size:11px;padding:0 18px;")
        try:
            self.speed_page.set_env(env)
        except Exception:  # noqa: BLE001
            pass

    def status(self, text: str, ok: bool = False):
        self.status_label.setText(text[:180])

    # ---------------- 窗口行为 ----------------
    def _show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if self.cfg.minimize_to_tray and self.tray is not None and self.tray.isVisible():
            event.ignore()
            self.hide()
            self.tray.showMessage("NET SPEED PRO 仍在后台运行",
                                  "点击托盘图标可重新打开主界面", QSystemTrayIcon.Information, 2500)
            return
        self._shutdown()

    def _quit(self):
        self._shutdown()
        QApplication.quit()

    def _shutdown(self):
        self._auto_timer.stop()
        if self._probe_thread is not None and self._probe_thread.isRunning():
            self._probe_thread.wait(1500)
        try:
            self.engine.shutdown()
        except Exception:  # noqa: BLE001
            pass
        if self.tray:
            self.tray.hide()
        self.cfg.save()