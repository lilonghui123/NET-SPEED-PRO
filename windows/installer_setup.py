"""NET SPEED PRO V1.0 安装向导

用法：
    NET_SPEED_PRO_V1.0_Setup.exe                          图形界面安装
    NET_SPEED_PRO_V1.0_Setup.exe --silent --dir "D:\\..."   安静安装
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

APP_NAME = "NET SPEED PRO"
APP_TITLE = "NET SPEED PRO V1.0"
APP_VER = "1.0.0"
EXE_NAME = "NET SPEED PRO.exe"
DEFAULT_DIR = r"D:\NET SPEED PRO V1.0"
UNINST_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\NET SPEED PRO"

ACCENT = "#00E5FF"
ACCENT2 = "#2D7BFF"
BG = "#060A12"
PANEL = "#0C1424"
LINE = "#1B2A44"
TEXT = "#DCE7F5"
DIM = "#7E90AC"


# --------------------------------------------------------------------------- 资源
def resource(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def payload_path() -> str:
    cands = [os.path.join(resource("."), "payload.zip"),
             os.path.join(os.path.dirname(os.path.abspath(__file__)), "payload.zip")]
    for c in cands:
        if os.path.exists(c):
            return c
    raise FileNotFoundError("安装包缺少 payload.zip，请重新下载安装程序")


def payload_size() -> int:
    try:
        with zipfile.ZipFile(payload_path()) as z:
            return sum(i.file_size for i in z.infolist())
    except Exception:  # noqa: BLE001
        return 0


def template(name: str) -> str:
    path = resource(name)
    if not os.path.exists(path):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def desktop_dir() -> str:
    return os.path.join(os.path.expanduser("~"), "Desktop")


def start_menu_dir() -> str:
    return os.path.join(os.environ.get("APPDATA", ""),
                        "Microsoft", "Windows", "Start Menu", "Programs")


def free_space(path: str) -> int:
    drive = os.path.splitdrive(os.path.abspath(path))[0] + "\\"
    try:
        return shutil.disk_usage(drive).free
    except Exception:  # noqa: BLE001
        return 0


# --------------------------------------------------------------------------- 快捷方式
def make_shortcuts(install_dir: str, desktop: bool, startmenu: bool) -> list[str]:
    exe = os.path.join(install_dir, EXE_NAME)
    docs = os.path.join(install_dir, "docs", "使用说明.html")
    jobs: list[tuple[str, str]] = []
    if desktop:
        jobs.append((os.path.join(desktop_dir(), APP_NAME + ".lnk"), exe))
    if startmenu:
        sm = os.path.join(start_menu_dir(), APP_NAME)
        os.makedirs(sm, exist_ok=True)
        jobs.append((os.path.join(sm, APP_NAME + ".lnk"), exe))
        if os.path.exists(docs):
            jobs.append((os.path.join(sm, "使用说明.lnk"), docs))
        jobs.append((os.path.join(sm, "卸载 NET SPEED PRO.lnk"),
                     os.path.join(install_dir, "uninstall.vbs")))
    if not jobs:
        return []

    lines = ["$ErrorActionPreference='SilentlyContinue'"]
    for lnk, target in jobs:
        lines.append(
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
            "$s.TargetPath='%s';$s.WorkingDirectory='%s';"
            "$s.IconLocation='%s,0';$s.Description='%s';$s.Save()"
            % (lnk.replace("'", "''"), target.replace("'", "''"),
               install_dir.replace("'", "''"), exe.replace("'", "''"), APP_TITLE)
        )
    ps1 = os.path.join(tempfile.gettempdir(), "nsp_shortcut.ps1")
    with open(ps1, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lines))
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-File", ps1], capture_output=True, timeout=90)
    except Exception:  # noqa: BLE001
        pass
    finally:
        try:
            os.remove(ps1)
        except OSError:
            pass
    return [j[0] for j in jobs]


# --------------------------------------------------------------------------- 卸载脚本
def write_uninstaller(install_dir: str) -> None:
    bat = (template("uninstall.bat.tpl")
           .replace("{APP}", install_dir)
           .replace("{EXE}", EXE_NAME)
           .replace("{NAME}", APP_NAME)
           .replace("{KEY}", UNINST_KEY))
    with open(os.path.join(install_dir, "uninstall.bat"), "w",
              encoding="gbk", errors="replace") as f:
        f.write(bat)
    with open(os.path.join(install_dir, "uninstall.vbs"), "w",
              encoding="gbk", errors="replace") as f:
        f.write(template("uninstall.vbs.tpl"))


# --------------------------------------------------------------------------- 注册表
def write_registry(install_dir: str) -> None:
    import datetime
    import winreg

    exe = os.path.join(install_dir, EXE_NAME)
    size_kb = 0
    for root, _dirs, files in os.walk(install_dir):
        for fn in files:
            try:
                size_kb += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    size_kb //= 1024

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINST_KEY) as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, APP_TITLE)
        winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, APP_VER)
        winreg.SetValueEx(k, "Publisher", 0, winreg.REG_SZ, "NET SPEED PRO")
        winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, install_dir + "\\")
        winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, exe + ",0")
        winreg.SetValueEx(k, "UninstallString", 0, winreg.REG_SZ,
                          'wscript.exe "%s"' % os.path.join(install_dir, "uninstall.vbs"))
        winreg.SetValueEx(k, "QuietUninstallString", 0, winreg.REG_SZ,
                          'wscript.exe "%s"' % os.path.join(install_dir, "uninstall.vbs"))
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)
        winreg.SetValueEx(k, "InstallDate", 0, winreg.REG_SZ,
                          datetime.date.today().strftime("%Y%m%d"))
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)


# --------------------------------------------------------------------------- 安装主体
def do_install(install_dir: str, desktop: bool, startmenu: bool,
               progress=None, log=None) -> None:
    def rep(p: int, t: str) -> None:
        if progress:
            progress(p, t)
        if log:
            log(t)

    install_dir = os.path.abspath(install_dir)
    rep(2, "准备安装到 " + install_dir)
    os.makedirs(install_dir, exist_ok=True)
    try:
        test = os.path.join(install_dir, ".nsp_write_test")
        with open(test, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(test)
    except OSError as exc:
        raise PermissionError(
            "目标目录不可写：%s\n请更换安装目录，或以管理员身份运行安装程序。\n(%s)"
            % (install_dir, exc)) from exc

    with zipfile.ZipFile(payload_path()) as z:
        infos = z.infolist()
        total = sum(i.file_size for i in infos) or 1
        done = 0
        for i, info in enumerate(infos):
            z.extract(info, install_dir)
            done += info.file_size
            if i % 8 == 0 or i == len(infos) - 1:
                rep(min(5 + int(done / total * 78), 83),
                    "释放文件 %d/%d" % (i + 1, len(infos)))

    rep(85, "写入卸载程序")
    write_uninstaller(install_dir)

    rep(90, "创建快捷方式")
    try:
        make_shortcuts(install_dir, desktop, startmenu)
    except Exception:  # noqa: BLE001
        pass

    rep(95, "登记到「应用和功能」")
    try:
        write_registry(install_dir)
    except Exception:  # noqa: BLE001
        pass

    rep(100, "安装完成")


# --------------------------------------------------------------------------- GUI
def run_gui() -> int:
    from PySide6.QtCore import Qt, QThread, Signal
    from PySide6.QtGui import QFont, QIcon, QPixmap
    from PySide6.QtWidgets import (QApplication, QCheckBox, QFileDialog, QFrame,
                                   QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                                   QProgressBar, QPushButton, QVBoxLayout, QWidget)

    class Worker(QThread):
        sig = Signal(int, str)
        done = Signal(str)
        fail = Signal(str)

        def __init__(self, path, desk, menu):
            super().__init__()
            self.path, self.desk, self.menu = path, desk, menu

        def run(self):
            try:
                do_install(self.path, self.desk, self.menu,
                           progress=lambda p, t: self.sig.emit(p, t))
                self.done.emit(self.path)
            except Exception as exc:  # noqa: BLE001
                self.fail.emit(str(exc))

    qss = """
    QWidget{background:%(bg)s;color:%(text)s;font-family:'Microsoft YaHei UI';font-size:13px;}
    QLabel#title{font-size:24px;font-weight:600;color:#EAF4FF;}
    QLabel#sub{color:%(dim)s;font-size:12px;}
    QLabel#sec{color:%(accent)s;font-size:12px;font-weight:600;}
    QLineEdit{background:#0A1220;border:1px solid %(line)s;border-radius:6px;
              padding:7px 10px;color:%(text)s;}
    QLineEdit:focus{border-color:%(accent)s;}
    QPushButton{background:#12203A;border:1px solid %(line)s;border-radius:6px;
                padding:7px 14px;color:%(text)s;}
    QPushButton:hover{border-color:%(accent)s;color:%(accent)s;}
    QPushButton#primary{background:%(accent2)s;color:#04121C;font-weight:700;
                        border:none;padding:9px 22px;}
    QPushButton#primary:hover{background:%(accent)s;}
    QPushButton#primary:disabled{background:#1B2A44;color:#5A6B85;}
    QCheckBox{color:%(text)s;}
    QProgressBar{background:#0A1220;border:1px solid %(line)s;border-radius:6px;
                 height:14px;text-align:center;color:%(text)s;}
    QProgressBar::chunk{background:%(accent)s;border-radius:5px;}
    """ % {"bg": BG, "text": TEXT, "dim": DIM, "accent": ACCENT,
           "accent2": ACCENT2, "line": LINE}

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(qss)
    app.setFont(QFont("Microsoft YaHei UI", 9))

    win = QWidget()
    win.setWindowTitle(APP_TITLE + " 安装向导")
    win.setFixedSize(720, 560)
    ico = resource("icon.ico")
    if os.path.exists(ico):
        win.setWindowIcon(QIcon(ico))

    root = QVBoxLayout(win)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    head = QFrame()
    head.setStyleSheet("QFrame{background:#0A1B33;border-bottom:1px solid %s;}" % LINE)
    hl = QHBoxLayout(head)
    hl.setContentsMargins(28, 20, 28, 18)
    hl.setSpacing(14)
    logo = QLabel()
    png = resource("logo.png")
    if os.path.exists(png):
        logo.setPixmap(QPixmap(png).scaled(46, 46, Qt.KeepAspectRatio,
                                           Qt.SmoothTransformation))
    else:
        logo.setText("NSP")
        logo.setStyleSheet("color:%s;font-size:20px;font-weight:700;" % ACCENT)
    hl.addWidget(logo)

    tbox = QVBoxLayout()
    tbox.setSpacing(2)
    title = QLabel("NET SPEED <span style='color:%s'>PRO</span>" % ACCENT)
    title.setObjectName("title")
    title.setTextFormat(Qt.RichText)
    sub = QLabel("多线程网络测速软件 · 版本 %s · 安装向导" % APP_VER)
    sub.setObjectName("sub")
    tbox.addWidget(title)
    tbox.addWidget(sub)
    hl.addLayout(tbox)
    hl.addStretch(1)
    root.addWidget(head)

    body = QVBoxLayout()
    body.setContentsMargins(28, 18, 28, 16)
    body.setSpacing(10)

    sec1 = QLabel("安装位置")
    sec1.setObjectName("sec")
    body.addWidget(sec1)

    row = QHBoxLayout()
    row.setSpacing(8)
    edit = QLineEdit(DEFAULT_DIR)
    row.addWidget(edit, 1)
    browse = QPushButton("浏览…")
    row.addWidget(browse)
    body.addLayout(row)

    need_mb = payload_size() / 1048576
    hint = QLabel("建议安装到 D 盘 · 需要约 %.0f MB · 当前 D 盘可用 %.1f GB"
                  % (need_mb + 60, free_space(DEFAULT_DIR) / 1073741824))
    hint.setObjectName("sub")
    body.addWidget(hint)

    cb_desktop = QCheckBox("创建桌面快捷方式")
    cb_desktop.setChecked(True)
    cb_menu = QCheckBox("创建开始菜单项（含卸载与使用说明）")
    cb_menu.setChecked(True)
    cb_run = QCheckBox("安装完成后立即运行 NET SPEED PRO")
    cb_run.setChecked(True)
    body.addWidget(cb_desktop)
    body.addWidget(cb_menu)
    body.addWidget(cb_run)

    sec2 = QLabel("包含内容")
    sec2.setObjectName("sec")
    body.addWidget(sec2)
    feat = QLabel("· 主程序 NET SPEED PRO.exe（独立运行，无需安装 Python）\n"
                  "· 多线程下载 / 上传测速引擎、实时图表、线程管理中心\n"
                  "· 历史记录数据库（SQLite）与 Excel / HTML 报告导出\n"
                  "· 使用说明 docs\\使用说明.html")
    feat.setObjectName("sub")
    feat.setWordWrap(True)
    body.addWidget(feat)

    body.addStretch(1)

    prog = QProgressBar()
    prog.setRange(0, 100)
    prog.setVisible(False)
    body.addWidget(prog)
    status = QLabel("")
    status.setObjectName("sub")
    body.addWidget(status)

    btns = QHBoxLayout()
    btns.addStretch(1)
    cancel = QPushButton("取消")
    go = QPushButton("开始安装")
    go.setObjectName("primary")
    btns.addWidget(cancel)
    btns.addWidget(go)
    body.addLayout(btns)
    root.addLayout(body)

    def pick_dir():
        d = QFileDialog.getExistingDirectory(win, "选择安装目录", "D:\\")
        if d:
            edit.setText(d if os.path.basename(d).upper().startswith("NET SPEED")
                         else os.path.join(d, "NET SPEED PRO V1.0"))

    browse.clicked.connect(pick_dir)

    def finish_ok(path: str):
        prog.setValue(100)
        status.setText("安装完成")
        if cb_run.isChecked():
            try:
                subprocess.Popen([os.path.join(path, EXE_NAME)], cwd=path)
            except Exception:  # noqa: BLE001
                pass
        QMessageBox.information(win, "安装完成",
                                "%s 已安装到：\n%s\n\n桌面快捷方式与开始菜单项已创建，"
                                "可在「设置 → 应用」中卸载。" % (APP_TITLE, path))
        win.close()

    def finish_fail(msg: str):
        go.setEnabled(True)
        cancel.setEnabled(True)
        edit.setEnabled(True)
        browse.setEnabled(True)
        prog.setVisible(False)
        status.setText("")
        QMessageBox.critical(win, "安装失败", msg)

    def start():
        path = edit.text().strip().strip('"')
        if not path or len(path) < 4 or not os.path.splitdrive(path)[0]:
            QMessageBox.warning(win, "提示",
                                "请填写完整的绝对路径，例如 D:\\NET SPEED PRO V1.0")
            return
        free = free_space(path)
        if free and free < payload_size() + 200 * 1024 * 1024:
            QMessageBox.warning(win, "空间不足",
                                "目标磁盘剩余 %.1f GB，安装至少需要 %.0f MB。\n请更换位置。"
                                % (free / 1073741824, need_mb + 200))
            return
        if os.path.exists(os.path.join(path, EXE_NAME)):
            r = QMessageBox.question(win, "已存在",
                                     "该目录已安装 %s，是否覆盖安装？" % APP_NAME,
                                     QMessageBox.Yes | QMessageBox.No)
            if r != QMessageBox.Yes:
                return
        go.setEnabled(False)
        cancel.setEnabled(False)
        edit.setEnabled(False)
        browse.setEnabled(False)
        prog.setVisible(True)
        prog.setValue(0)
        w = Worker(path, cb_desktop.isChecked(), cb_menu.isChecked())
        w.sig.connect(lambda p, t: (prog.setValue(p), status.setText(t)))
        w.done.connect(finish_ok)
        w.fail.connect(finish_fail)
        w.start()
        win._worker = w  # 保持引用

    go.clicked.connect(start)
    cancel.clicked.connect(win.close)
    win.show()
    return app.exec()


# --------------------------------------------------------------------------- 入口
def parse_args(argv: list[str]) -> dict:
    out = {"silent": False, "dir": DEFAULT_DIR, "desktop": True, "startmenu": True}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--silent", "-s", "/S"):
            out["silent"] = True
        elif a.startswith("--dir=") or a.startswith("/D="):
            out["dir"] = a.split("=", 1)[1].strip('"')
        elif a in ("--dir", "/D") and i + 1 < len(argv):
            out["dir"] = argv[i + 1].strip('"')
            i += 1
        elif a == "--no-shortcut":
            out["desktop"] = out["startmenu"] = False
        i += 1
    return out


def main() -> int:
    args = parse_args(sys.argv[1:])
    if args["silent"]:
        try:
            do_install(args["dir"], args["desktop"], args["startmenu"],
                       progress=lambda p, t: print("[%3d%%] %s" % (p, t), flush=True))
        except Exception as exc:  # noqa: BLE001
            print("[ERROR] %s" % exc, flush=True)
            return 1
        print("[OK] " + os.path.abspath(args["dir"]), flush=True)
        return 0
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())