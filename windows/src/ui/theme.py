"""NET SPEED PRO - 主题：深色科技风 + 浅色模式（跟随系统 / 手动切换）

颜色都以模块级名字暴露（theme.BG、theme.CYAN ...），各界面通过 ``theme.XXX``
读取，因此切换主题只需要 :func:`set_mode` 更新这些全局名字，再重设一次
``QApplication.setStyleSheet(theme.qss())`` 即可。
"""
from __future__ import annotations

FONT = "'Microsoft YaHei UI','Microsoft YaHei','Segoe UI',sans-serif"

MODE_SYSTEM = "system"
MODE_LIGHT = "light"
MODE_DARK = "dark"


# ---------------------------------------------------------------------------
# 两套调色板
# ---------------------------------------------------------------------------
DARK = {
    # 基础
    "BG": "#060A12", "BG2": "#080E19", "PANEL": "#0B1424", "PANEL2": "#0F1C2F",
    "PANEL3": "#13233A", "BORDER": "#152A42", "BORDER2": "#1D3A57",
    "CYAN": "#00E5FF", "CYAN_DIM": "#0A6F82", "BLUE": "#2D7BFF", "BLUE_DIM": "#16386B",
    "TEXT": "#DCE7F5", "TEXT2": "#9FB4C8", "MUTED": "#64758B",
    "GREEN": "#20D18F", "AMBER": "#FFB020", "RED": "#FF4D6A", "PURPLE": "#8B6CFF",
    # 按钮
    "BTN_HOVER": "#16283F", "BTN_PRESS": "#0C1A2B",
    "BTN_DIS_TEXT": "#4A5A6E", "BTN_DIS_BORDER": "#122033", "BTN_DIS_BG": "#0A1220",
    "ON_PRIMARY": "#04121C",
    "PRIMARY_HOVER_A": "#4A90FF", "PRIMARY_HOVER_B": "#5CF0FF",
    "PRIMARY_DIS_BG": "#14283C", "PRIMARY_DIS_TEXT": "#4C637A",
    "DANGER_BG": "rgba(255,77,106,0.12)", "DANGER_BORDER": "rgba(255,77,106,0.5)",
    "DANGER_TEXT": "#FF8095", "DANGER_HOVER": "rgba(255,77,106,0.22)",
    # 输入 / 容器
    "INPUT_BG": "#08111E", "INPUT_DIS_BG": "#070D17",
    "NAV_SEL_A": "rgba(0,229,255,0.13)", "NAV_SEL_B": "rgba(0,229,255,0.01)",
    "CHIP_SEL": "rgba(0,229,255,0.14)",
    "ROW_SEL": "rgba(45,123,255,0.25)", "ROW_ALT": "rgba(255,255,255,0.018)",
    "TABLE_HEAD": "#0A1626", "TEXTAREA_BG": "#070E19", "TEXTAREA_FG": "#8FA6BD",
    "SCROLLBAR": "#1D3A57", "PROGRESS_BG": "#0A1626", "TILE_SOFT": "rgba(255,255,255,0.03)",
    # 仪表盘
    "G_GLOW": (0, 229, 255), "G_GLOW2": (20, 60, 110),
    "G_BASE_A": (16, 32, 52, 235), "G_BASE_B": (6, 12, 22, 245),
    "G_BORDER": (22, 44, 68, 255),
    "G_TICK_MAJOR": (120, 155, 185, 165), "G_TICK_MINOR": (70, 95, 120, 110),
    "G_TRACK": (18, 36, 56, 255), "G_RING": (18, 38, 60, 190),
    "G_SCALE_TXT": (80, 105, 130),
    "G_HALO_CORE": (255, 255, 255, 200), "G_HALO": (0, 229, 255, 130), "G_HALO_OUT": (0, 229, 255, 0),
    "ARC_MID": "#00B8E8", "ARC_SOFT": "#8FD0FF",
    "UP_MID": "#4FA0FF", "UP_SOFT": "#8FD0FF",
    "TXT_ARC_A": "#7FF6FF", "TXT_UP_A": "#7FB6FF", "TXT_UP_B": "#4FA0FF",
    "CHECK_PEN": (4, 18, 28),
}

LIGHT = {
    # 基础
    "BG": "#F2F6FC", "BG2": "#E9F0F9", "PANEL": "#FFFFFF", "PANEL2": "#FBFDFF",
    "PANEL3": "#EFF4FA", "BORDER": "#DCE5F1", "BORDER2": "#C6D4E6",
    "CYAN": "#0091B8", "CYAN_DIM": "#4FA6BE", "BLUE": "#1B6EF3", "BLUE_DIM": "#CDE0FB",
    "TEXT": "#0F1F2E", "TEXT2": "#3D5265", "MUTED": "#74879B",
    "GREEN": "#019A66", "AMBER": "#B36A00", "RED": "#D3304C", "PURPLE": "#5B45D6",
    # 按钮
    "BTN_HOVER": "#E8F0FB", "BTN_PRESS": "#DBE7F6",
    "BTN_DIS_TEXT": "#A3B2C1", "BTN_DIS_BORDER": "#E3EAF3", "BTN_DIS_BG": "#F5F8FC",
    "ON_PRIMARY": "#FFFFFF",
    "PRIMARY_HOVER_A": "#3E86F6", "PRIMARY_HOVER_B": "#22AECC",
    "PRIMARY_DIS_BG": "#E2EAF4", "PRIMARY_DIS_TEXT": "#A9B8C7",
    "DANGER_BG": "rgba(211,48,76,0.09)", "DANGER_BORDER": "rgba(211,48,76,0.45)",
    "DANGER_TEXT": "#C42A45", "DANGER_HOVER": "rgba(211,48,76,0.17)",
    # 输入 / 容器
    "INPUT_BG": "#FFFFFF", "INPUT_DIS_BG": "#F3F7FB",
    "NAV_SEL_A": "rgba(0,145,184,0.12)", "NAV_SEL_B": "rgba(0,145,184,0.0)",
    "CHIP_SEL": "rgba(0,145,184,0.12)",
    "ROW_SEL": "rgba(27,110,243,0.13)", "ROW_ALT": "rgba(15,31,46,0.025)",
    "TABLE_HEAD": "#EFF4FA", "TEXTAREA_BG": "#FFFFFF", "TEXTAREA_FG": "#46586B",
    "SCROLLBAR": "#C2D1E2", "PROGRESS_BG": "#E6EDF6", "TILE_SOFT": "rgba(15,31,46,0.04)",
    # 仪表盘
    "G_GLOW": (0, 145, 184), "G_GLOW2": (140, 180, 215),
    "G_BASE_A": (255, 255, 255, 252), "G_BASE_B": (236, 243, 251, 252),
    "G_BORDER": (208, 220, 235, 255),
    "G_TICK_MAJOR": (96, 118, 140, 190), "G_TICK_MINOR": (150, 168, 188, 140),
    "G_TRACK": (226, 234, 244, 255), "G_RING": (206, 218, 232, 220),
    "G_SCALE_TXT": (110, 128, 148),
    "G_HALO_CORE": (255, 255, 255, 235), "G_HALO": (0, 145, 184, 120), "G_HALO_OUT": (0, 145, 184, 0),
    "ARC_MID": "#0089B3", "ARC_SOFT": "#4FC4DE",
    "UP_MID": "#4A8CF7", "UP_SOFT": "#79B6FF",
    "TXT_ARC_A": "#0B7EA0", "TXT_UP_A": "#3E86F6", "TXT_UP_B": "#1B6EF3",
    "CHECK_PEN": (255, 255, 255),
}

PALETTES = {MODE_DARK: DARK, MODE_LIGHT: LIGHT}

# 先按深色初始化，set_mode() 会整体替换
globals().update(DARK)

_current = MODE_DARK           # 实际生效的 dark / light
_requested = MODE_SYSTEM       # 用户选择：system / light / dark


# ---------------------------------------------------------------------------
# 系统深浅色
# ---------------------------------------------------------------------------
def system_is_dark() -> bool:
    """读取 Windows 的「应用使用浅色主题」设置；读不到时按深色处理。"""
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as k:
            light, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
        return int(light) == 0
    except Exception:  # noqa: BLE001
        return True


def resolve(mode: str) -> str:
    """把 system / light / dark 解析成实际生效的 dark / light。"""
    if mode == MODE_LIGHT:
        return MODE_LIGHT
    if mode == MODE_DARK:
        return MODE_DARK
    return MODE_DARK if system_is_dark() else MODE_LIGHT


def set_mode(mode: str) -> str:
    """切换主题（system / light / dark），返回实际生效的 dark / light。"""
    global _current, _requested
    _requested = mode if mode in (MODE_SYSTEM, MODE_LIGHT, MODE_DARK) else MODE_SYSTEM
    _current = resolve(_requested)
    globals().update(PALETTES[_current])
    return _current


def current_mode() -> str:
    """当前实际生效的 dark / light。"""
    return _current


def requested_mode() -> str:
    """用户选择的模式（含 system）。"""
    return _requested


def is_dark() -> bool:
    return _current == MODE_DARK


def is_light() -> bool:
    return _current == MODE_LIGHT


def gauge_colors() -> dict:
    """仪表盘自绘用的一组颜色（QColor(*tuple) / QColor(str) 均可）。"""
    p = PALETTES[_current]
    return {k: p[k] for k in p if k.startswith("G_") or k in (
        "ARC_MID", "ARC_SOFT", "UP_MID", "UP_SOFT", "TXT_ARC_A", "TXT_UP_A", "TXT_UP_B",
        "BLUE", "CYAN", "TEXT2", "MUTED", "GREEN", "AMBER", "RED")}


# ---------------------------------------------------------------------------
# 勾选图标（复选框勾在不同底色下需要不同颜色）
# ---------------------------------------------------------------------------
def _check_icon() -> str:
    """生成当前主题的勾选图标（写入数据目录），返回 QSS 可用的路径。"""
    import os
    from pathlib import Path

    base = Path(os.environ.get("APPDATA") or str(Path.home())) / "NetSpeedPro"
    try:
        base.mkdir(parents=True, exist_ok=True)
    except Exception:  # noqa: BLE001
        return ""
    png = base / ("check_light.png" if _current == MODE_LIGHT else "check_dark.png")
    try:
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QColor, QImage, QPainter, QPen
        img = QImage(14, 14, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        pa = QPainter(img)
        pa.setRenderHint(QPainter.Antialiasing)
        pa.setPen(QPen(QColor(*PALETTES[_current]["CHECK_PEN"]), 2.2,
                       Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        pa.drawPolyline([QPointF(3, 7.2), QPointF(5.8, 10), QPointF(11, 4)])
        pa.end()
        img.save(str(png))
    except Exception:  # noqa: BLE001
        return ""
    return png.as_posix()


# ---------------------------------------------------------------------------
# 全局样式表
# ---------------------------------------------------------------------------
def qss() -> str:
    check = _check_icon()
    check_rule = f"image: url('{check}');" if check else ""
    return f"""
* {{ outline: 0; }}
QWidget {{
    background: transparent;
    color: {TEXT};
    font-family: {FONT};
    font-size: 13px;
}}
QMainWindow, #Root {{ background: {BG}; }}

/* ---------- 侧边导航 ---------- */
#Sidebar {{
    background: {BG2};
    border-right: 1px solid {BORDER};
}}
#BrandTitle {{ font-size: 17px; font-weight: 700; color: {TEXT}; letter-spacing: 2px; }}
#BrandSub {{ font-size: 10px; color: {CYAN}; letter-spacing: 3px; }}
#NavBtn {{
    background: transparent;
    border: none;
    border-left: 3px solid transparent;
    color: {TEXT2};
    text-align: left;
    padding: 11px 16px;
    font-size: 13px;
    border-radius: 0;
}}
#NavBtn:hover {{ background: {PANEL}; color: {TEXT}; }}
#NavBtn:checked {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {NAV_SEL_A}, stop:1 {NAV_SEL_B});
    border-left: 3px solid {CYAN};
    color: {CYAN};
    font-weight: 600;
}}

/* ---------- 顶部条 ---------- */
#TopBar {{ background: {BG2}; border-bottom: 1px solid {BORDER}; }}
#TopTitle {{ font-size: 15px; font-weight: 600; color: {TEXT}; }}
#TopSub {{ font-size: 11px; color: {MUTED}; }}
#StatusDot {{ font-size: 12px; color: {GREEN}; }}

/* ---------- 卡片 ---------- */
#Card {{
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {PANEL2}, stop:1 {PANEL});
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
#CardTitle {{ font-size: 13px; font-weight: 600; color: {TEXT}; }}
#CardHint {{ font-size: 11px; color: {MUTED}; }}
#Tile {{
    background: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 10px;
}}
#TileLabel {{ font-size: 11px; color: {MUTED}; }}
#TileValue {{ font-size: 20px; font-weight: 700; color: {TEXT}; }}
#TileUnit {{ font-size: 11px; color: {MUTED}; }}

/* ---------- 按钮 ---------- */
QPushButton {{
    background: {PANEL3};
    border: 1px solid {BORDER2};
    border-radius: 8px;
    padding: 8px 16px;
    color: {TEXT};
    font-size: 13px;
}}
QPushButton:hover {{ border-color: {CYAN_DIM}; background: {BTN_HOVER}; }}
QPushButton:pressed {{ background: {BTN_PRESS}; }}
QPushButton:disabled {{ color: {BTN_DIS_TEXT}; border-color: {BTN_DIS_BORDER}; background: {BTN_DIS_BG}; }}
QPushButton#Primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {BLUE}, stop:1 {CYAN});
    border: none;
    color: {ON_PRIMARY};
    font-weight: 700;
    font-size: 14px;
    padding: 11px 26px;
    border-radius: 9px;
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {PRIMARY_HOVER_A}, stop:1 {PRIMARY_HOVER_B});
}}
QPushButton#Primary:disabled {{ background: {PRIMARY_DIS_BG}; color: {PRIMARY_DIS_TEXT}; }}
QPushButton#Danger {{
    background: {DANGER_BG}; border: 1px solid {DANGER_BORDER}; color: {DANGER_TEXT};
}}
QPushButton#Danger:hover {{ background: {DANGER_HOVER}; }}
QPushButton#Ghost {{
    background: transparent; border: 1px solid {BORDER2}; color: {TEXT2};
    padding: 7px 14px;
}}
QPushButton#Ghost:hover {{ color: {CYAN}; border-color: {CYAN_DIM}; }}
QPushButton#Chip {{
    background: {PANEL}; border: 1px solid {BORDER}; border-radius: 14px;
    padding: 5px 14px; font-size: 12px; color: {TEXT2};
}}
QPushButton#Chip:checked {{
    background: {CHIP_SEL}; border-color: {CYAN}; color: {CYAN}; font-weight: 600;
}}

/* ---------- 输入控件 ---------- */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {INPUT_BG};
    border: 1px solid {BORDER2};
    border-radius: 7px;
    padding: 7px 10px;
    color: {TEXT};
    selection-background-color: {BLUE};
    min-height: 18px;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {CYAN_DIM}; }}
QLineEdit:disabled {{ color: {MUTED}; background: {INPUT_DIS_BG}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: {PANEL2}; border: 1px solid {BORDER2}; color: {TEXT};
    selection-background-color: {BLUE_DIM}; padding: 4px;
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    background: {PANEL3}; border: none; width: 16px;
}}
QCheckBox {{ color: {TEXT2}; spacing: 8px; }}
QCheckBox::indicator {{
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid {BORDER2}; background: {INPUT_BG};
}}
QCheckBox::indicator:checked {{
    background: {CYAN}; border-color: {CYAN}; {check_rule}
}}
QRadioButton {{ color: {TEXT2}; spacing: 6px; }}

/* ---------- 表格 ---------- */
QTableWidget {{
    background: transparent;
    border: 1px solid {BORDER};
    border-radius: 9px;
    gridline-color: {BORDER};
    selection-background-color: {ROW_SEL};
    alternate-background-color: {ROW_ALT};
}}
QTableWidget::item {{ padding: 6px 8px; border: none; }}
QHeaderView::section {{
    background: {TABLE_HEAD};
    color: {TEXT2};
    border: none;
    border-bottom: 1px solid {BORDER2};
    padding: 8px 8px;
    font-size: 11px;
    font-weight: 600;
}}
QTableCornerButton::section {{ background: {TABLE_HEAD}; border: none; }}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {SCROLLBAR}; border-radius: 4px; min-height: 26px; }}
QScrollBar::handle:vertical:hover {{ background: {CYAN_DIM}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {SCROLLBAR}; border-radius: 4px; min-width: 26px; }}

/* ---------- 文本 ---------- */
QLabel#H1 {{ font-size: 21px; font-weight: 700; color: {TEXT}; }}
QLabel#H2 {{ font-size: 15px; font-weight: 600; color: {TEXT}; }}
QLabel#Muted {{ color: {MUTED}; font-size: 11px; }}
QLabel#Mono {{ color: {TEXT2}; font-family: 'Consolas','Cascadia Mono',monospace; font-size: 11px; }}
QTextEdit, QPlainTextEdit {{
    background: {TEXTAREA_BG}; border: 1px solid {BORDER}; border-radius: 8px;
    color: {TEXTAREA_FG}; font-family: 'Consolas','Cascadia Mono',monospace; font-size: 11px;
    padding: 6px;
}}
QProgressBar {{
    background: {PROGRESS_BG}; border: none; border-radius: 4px; height: 8px; text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    border-radius: 4px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {BLUE}, stop:1 {CYAN});
}}
QGroupBox {{
    border: 1px solid {BORDER}; border-radius: 10px; margin-top: 14px;
    padding-top: 8px; color: {TEXT2}; font-weight: 600;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 14px; padding: 0 6px; color: {CYAN}; }}
QToolTip {{
    background: {PANEL2}; color: {TEXT}; border: 1px solid {CYAN_DIM};
    border-radius: 6px; padding: 5px 8px;
}}
QMenu {{
    background: {PANEL2}; border: 1px solid {BORDER2}; border-radius: 8px; padding: 6px;
}}
QMenu::item {{ padding: 7px 22px; border-radius: 5px; color: {TEXT2}; }}
QMenu::item:selected {{ background: {BLUE_DIM}; color: {TEXT}; }}
QSplitter::handle {{ background: {BORDER}; }}
"""


# ---------------------------------------------------------------------------
# 应用级调色板（影响没被 QSS 覆盖的原生控件，例如消息框、输入法候选框）
# ---------------------------------------------------------------------------
def apply_app_palette(app=None) -> None:
    try:
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QApplication
        app = app or QApplication.instance()
        if app is None:
            return
        pal = QPalette()
        dark = _current == MODE_DARK
        pal.setColor(QPalette.Window, QColor(BG))
        pal.setColor(QPalette.Base, QColor(INPUT_BG))
        pal.setColor(QPalette.AlternateBase, QColor(PANEL))
        pal.setColor(QPalette.Text, QColor(TEXT))
        pal.setColor(QPalette.WindowText, QColor(TEXT))
        pal.setColor(QPalette.Button, QColor(PANEL3))
        pal.setColor(QPalette.ButtonText, QColor(TEXT))
        pal.setColor(QPalette.ToolTipBase, QColor(PANEL2))
        pal.setColor(QPalette.ToolTipText, QColor(TEXT))
        pal.setColor(QPalette.PlaceholderText, QColor(MUTED))
        pal.setColor(QPalette.Highlight, QColor(BLUE if dark else BLUE))
        pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF" if not dark else ON_PRIMARY))
        pal.setColor(QPalette.Disabled, QPalette.Text, QColor(BTN_DIS_TEXT))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(BTN_DIS_TEXT))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(BTN_DIS_TEXT))
        app.setPalette(pal)
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# 标题栏
# ---------------------------------------------------------------------------
def apply_title_bar(hwnd: int) -> None:
    """让 Windows 标题栏跟随当前主题（深色=1，浅色=0）。"""
    try:
        import ctypes
        val = ctypes.c_int(1 if _current == MODE_DARK else 0)
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd), attr, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:  # noqa: BLE001
        pass


def enable_dark_title_bar(hwnd: int) -> None:
    """兼容旧调用：按当前主题设置标题栏。"""
    apply_title_bar(hwnd)