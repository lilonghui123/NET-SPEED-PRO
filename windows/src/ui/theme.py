"""NET SPEED PRO - 深色科技风主题（蓝 / 青主色）"""
from __future__ import annotations

BG = "#060A12"
BG2 = "#080E19"
PANEL = "#0B1424"
PANEL2 = "#0F1C2F"
PANEL3 = "#13233A"
BORDER = "#152A42"
BORDER2 = "#1D3A57"
CYAN = "#00E5FF"
CYAN_DIM = "#0A6F82"
BLUE = "#2D7BFF"
BLUE_DIM = "#16386B"
TEXT = "#DCE7F5"
TEXT2 = "#9FB4C8"
MUTED = "#64758B"
GREEN = "#20D18F"
AMBER = "#FFB020"
RED = "#FF4D6A"
PURPLE = "#8B6CFF"

FONT = "'Microsoft YaHei UI','Microsoft YaHei','Segoe UI',sans-serif"


def _check_icon() -> str:
    """生成勾选图标（首次运行时写入数据目录），返回 QSS 可用的路径。"""
    import os
    from pathlib import Path

    base = Path(os.environ.get("APPDATA") or str(Path.home())) / "NetSpeedPro"
    try:
        base.mkdir(parents=True, exist_ok=True)
    except Exception:  # noqa: BLE001
        return ""
    png = base / "check.png"
    if not png.exists():
        try:
            from PySide6.QtCore import QPointF, Qt
            from PySide6.QtGui import QColor, QImage, QPainter, QPen
            img = QImage(14, 14, QImage.Format_ARGB32)
            img.fill(Qt.transparent)
            pa = QPainter(img)
            pa.setRenderHint(QPainter.Antialiasing)
            pa.setPen(QPen(QColor(4, 18, 28), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            pa.drawPolyline([QPointF(3, 7.2), QPointF(5.8, 10), QPointF(11, 4)])
            pa.end()
            img.save(str(png))
        except Exception:  # noqa: BLE001
            return ""
    return png.as_posix()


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
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(0,229,255,0.13), stop:1 rgba(0,229,255,0.01));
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
QPushButton:hover {{ border-color: {CYAN_DIM}; background: #16283F; }}
QPushButton:pressed {{ background: #0C1A2B; }}
QPushButton:disabled {{ color: #4A5A6E; border-color: #122033; background: #0A1220; }}
QPushButton#Primary {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {BLUE}, stop:1 {CYAN});
    border: none;
    color: #04121C;
    font-weight: 700;
    font-size: 14px;
    padding: 11px 26px;
    border-radius: 9px;
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4A90FF, stop:1 #5CF0FF);
}}
QPushButton#Primary:disabled {{ background: #14283C; color: #4C637A; }}
QPushButton#Danger {{
    background: rgba(255,77,106,0.12); border: 1px solid rgba(255,77,106,0.5); color: #FF8095;
}}
QPushButton#Danger:hover {{ background: rgba(255,77,106,0.22); }}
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
    background: rgba(0,229,255,0.14); border-color: {CYAN}; color: {CYAN}; font-weight: 600;
}}

/* ---------- 输入控件 ---------- */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: #08111E;
    border: 1px solid {BORDER2};
    border-radius: 7px;
    padding: 7px 10px;
    color: {TEXT};
    selection-background-color: {BLUE};
    min-height: 18px;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {CYAN_DIM}; }}
QLineEdit:disabled {{ color: {MUTED}; background: #070D17; }}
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
    border: 1px solid {BORDER2}; background: #08111E;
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
    selection-background-color: rgba(45,123,255,0.25);
    alternate-background-color: rgba(255,255,255,0.018);
}}
QTableWidget::item {{ padding: 6px 8px; border: none; }}
QHeaderView::section {{
    background: #0A1626;
    color: {TEXT2};
    border: none;
    border-bottom: 1px solid {BORDER2};
    padding: 8px 8px;
    font-size: 11px;
    font-weight: 600;
}}
QTableCornerButton::section {{ background: #0A1626; border: none; }}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #1D3A57; border-radius: 4px; min-height: 26px; }}
QScrollBar::handle:vertical:hover {{ background: {CYAN_DIM}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #1D3A57; border-radius: 4px; min-width: 26px; }}

/* ---------- 文本 ---------- */
QLabel#H1 {{ font-size: 21px; font-weight: 700; color: {TEXT}; }}
QLabel#H2 {{ font-size: 15px; font-weight: 600; color: {TEXT}; }}
QLabel#Muted {{ color: {MUTED}; font-size: 11px; }}
QLabel#Mono {{ color: {TEXT2}; font-family: 'Consolas','Cascadia Mono',monospace; font-size: 11px; }}
QTextEdit, QPlainTextEdit {{
    background: #070E19; border: 1px solid {BORDER}; border-radius: 8px;
    color: #8FA6BD; font-family: 'Consolas','Cascadia Mono',monospace; font-size: 11px;
    padding: 6px;
}}
QProgressBar {{
    background: #0A1626; border: none; border-radius: 4px; height: 8px; text-align: center;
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


def enable_dark_title_bar(hwnd: int) -> None:
    """Windows 10/11 深色标题栏。"""
    try:
        import ctypes
        for attr in (20, 19):
            val = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd), attr, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:  # noqa: BLE001
        pass