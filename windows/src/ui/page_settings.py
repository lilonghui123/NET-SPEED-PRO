"""NET SPEED PRO - 测速配置与网络环境"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QSpinBox, QVBoxLayout, QWidget)

from core import netinfo
from core.config import Config, app_data_dir, temp_dir
from core.units import UNITS
from . import theme
from .widgets import Card, KeyValueRow


class SettingsPage(QWidget):
    settings_saved = Signal(dict)
    probe_requested = Signal(str)

    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        outer.addWidget(scroll)

        host = QWidget()
        scroll.setWidget(host)
        root = QVBoxLayout(host)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        title = QLabel("测速配置")
        title.setObjectName("H1")
        root.addWidget(title)

        cols = QHBoxLayout()
        cols.setSpacing(12)

        # ---------------- 左：地址与参数 ----------------
        left = QVBoxLayout()
        left.setSpacing(12)

        addr = Card("测速地址", "网易短链接会自动解析并检测最终目标")
        form = QFormLayout()
        form.setSpacing(9)
        form.setLabelAlignment(Qt.AlignLeft)
        self.ed_speed = QLineEdit(cfg.speed_url)
        self.ed_down = QLineEdit(cfg.download_url)
        self.ed_up = QLineEdit(cfg.upload_url)
        for ed in (self.ed_speed, self.ed_down, self.ed_up):
            ed.setMinimumWidth(430)
        form.addRow("测速网址", self.ed_speed)
        form.addRow("下载资源地址", self.ed_down)
        form.addRow("上传测速地址", self.ed_up)
        addr.add(form)
        row = QHBoxLayout()
        self.btn_probe = QPushButton("解析并检测地址")
        self.btn_probe.setObjectName("Ghost")
        self.btn_probe.clicked.connect(lambda: self.probe_requested.emit(self.ed_speed.text().strip()))
        self.btn_use_resolved = QPushButton("采用检测到的直链")
        self.btn_use_resolved.setObjectName("Ghost")
        self.btn_use_resolved.setEnabled(False)
        self.btn_use_resolved.clicked.connect(self._use_resolved)
        row.addWidget(self.btn_probe)
        row.addWidget(self.btn_use_resolved)
        row.addStretch(1)
        addr.add(row)
        self.lbl_probe = QLabel("尚未检测")
        self.lbl_probe.setObjectName("Mono")
        self.lbl_probe.setWordWrap(True)
        addr.add(self.lbl_probe)
        left.addWidget(addr)

        par = Card("测速参数", "所有参数在保存后立即生效")
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(9)

        self.sp_max = QSpinBox()
        self.sp_max.setRange(1, 128)
        self.sp_max.setValue(cfg.max_threads)
        self.sp_def = QSpinBox()
        self.sp_def.setRange(1, 128)
        self.sp_def.setValue(cfg.default_threads)
        self.sp_dur = QSpinBox()
        self.sp_dur.setRange(3, 120)
        self.sp_dur.setSuffix(" 秒")
        self.sp_dur.setValue(cfg.duration)
        self.sp_cap = QSpinBox()
        self.sp_cap.setRange(10, 4096)
        self.sp_cap.setSuffix(" MB")
        self.sp_cap.setValue(cfg.data_cap_mb)
        self.sp_round = QSpinBox()
        self.sp_round.setRange(1, 5)
        self.sp_round.setValue(cfg.rounds)
        self.sp_interval = QSpinBox()
        self.sp_interval.setRange(30, 36000)
        self.sp_interval.setSuffix(" 秒")
        self.sp_interval.setValue(cfg.auto_interval)
        self.sp_ct = QSpinBox()
        self.sp_ct.setRange(2, 60)
        self.sp_ct.setSuffix(" 秒")
        self.sp_ct.setValue(cfg.connect_timeout)
        self.sp_rt = QSpinBox()
        self.sp_rt.setRange(5, 180)
        self.sp_rt.setSuffix(" 秒")
        self.sp_rt.setValue(cfg.read_timeout)
        self.cb_unit = QComboBox()
        self.cb_unit.addItems(list(UNITS))
        self.cb_unit.setCurrentText(cfg.unit)

        items = [("最大线程数", self.sp_max), ("默认线程数", self.sp_def),
                 ("测速持续时间", self.sp_dur), ("单轮数据量上限", self.sp_cap),
                 ("多轮测速轮数", self.sp_round), ("自动测速间隔", self.sp_interval),
                 ("连接超时", self.sp_ct), ("请求超时", self.sp_rt),
                 ("速度单位", self.cb_unit)]
        for i, (k, w) in enumerate(items):
            lab = QLabel(k)
            lab.setStyleSheet(f"color:{theme.TEXT2};")
            grid.addWidget(lab, i // 3, (i % 3) * 2)
            grid.addWidget(w, i // 3, (i % 3) * 2 + 1)
        par.add(grid)

        checks = QGridLayout()
        checks.setHorizontalSpacing(24)
        checks.setVerticalSpacing(6)
        self.cb_auto_threads = QCheckBox("自动选择线程数量")
        self.cb_auto_loop = QCheckBox("自动循环测速")
        self.cb_upload = QCheckBox("包含上传测速")
        self.cb_disk = QCheckBox("真实写入临时文件")
        self.cb_clean = QCheckBox("测速结束自动清理临时文件")
        self.cb_tray = QCheckBox("启用系统托盘")
        self.cb_min_tray = QCheckBox("关闭窗口时最小化到托盘")
        self.cb_autostart = QCheckBox("开机自动启动")
        for i, cb in enumerate([self.cb_auto_threads, self.cb_auto_loop, self.cb_upload,
                                self.cb_disk, self.cb_clean, self.cb_tray,
                                self.cb_min_tray, self.cb_autostart]):
            cb.setChecked({
                "自动选择线程数量": cfg.auto_threads, "自动循环测速": cfg.auto_loop,
                "包含上传测速": cfg.test_upload, "真实写入临时文件": cfg.write_to_disk,
                "测速结束自动清理临时文件": cfg.cleanup_temp, "启用系统托盘": cfg.tray_enabled,
                "关闭窗口时最小化到托盘": cfg.minimize_to_tray, "开机自动启动": cfg.auto_start,
            }[cb.text()])
            checks.addWidget(cb, i // 2, i % 2)
        par.add(checks)
        left.addWidget(par)

        btns = QHBoxLayout()
        self.btn_save = QPushButton("保存设置")
        self.btn_save.setObjectName("Primary")
        self.btn_save.clicked.connect(self.save)
        self.btn_default = QPushButton("恢复默认")
        self.btn_default.setObjectName("Ghost")
        self.btn_default.clicked.connect(self.restore_default)
        self.btn_open_dir = QPushButton("打开数据目录")
        self.btn_open_dir.setObjectName("Ghost")
        self.btn_open_dir.clicked.connect(self.open_data_dir)
        self.btn_clean = QPushButton("清理临时文件")
        self.btn_clean.setObjectName("Ghost")
        self.btn_clean.clicked.connect(self.clean_temp)
        btns.addWidget(self.btn_save)
        btns.addWidget(self.btn_default)
        btns.addStretch(1)
        btns.addWidget(self.btn_clean)
        btns.addWidget(self.btn_open_dir)
        left.addLayout(btns)
        left.addStretch(1)
        cols.addLayout(left, 3)

        # ---------------- 右：网络环境 ----------------
        right = QVBoxLayout()
        right.setSpacing(12)
        env = Card("本机网络环境", "自动检测")
        self.kv_host = KeyValueRow("主机名", "-")
        self.kv_ip = KeyValueRow("内网 IP", "-")
        self.kv_gw = KeyValueRow("默认网关", "-")
        self.kv_ad = KeyValueRow("主网卡", "-")
        self.kv_link = KeyValueRow("链路速率", "-")
        self.kv_dns = KeyValueRow("DNS", "-")
        self.kv_online = KeyValueRow("联网状态", "-")
        for w in (self.kv_host, self.kv_ip, self.kv_gw, self.kv_ad, self.kv_link,
                  self.kv_dns, self.kv_online):
            env.add(w)
        self.btn_env = QPushButton("重新检测网络环境")
        self.btn_env.setObjectName("Ghost")
        self.btn_env.clicked.connect(lambda: self.refresh_env(True))
        env.add(self.btn_env)
        right.addWidget(env)

        about = Card("关于", "NET SPEED PRO V1.0")
        lbl = QLabel("多线程网络测速工具\n\n· 真实 HTTP Range 分段下载\n· 真实字节与耗时统计\n"
                     "· SQLite 历史记录 / Excel 导出\n· PySide6 + asyncio + aiohttp + PyQtGraph\n"
                     "· Windows 10 / 11 兼容")
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color:{theme.TEXT2};line-height:170%;")
        about.add(lbl)
        right.addWidget(about)
        right.addStretch(1)
        cols.addLayout(right, 2)
        root.addLayout(cols, 1)

        self.refresh_env(True)

    # ---------------- 环境 ----------------
    def refresh_env(self, refresh: bool = False):
        try:
            e = netinfo.environment_summary(refresh)
        except Exception:  # noqa: BLE001
            return
        self.kv_host.set(e.get("hostname", "-"))
        self.kv_ip.set(e.get("local_ip", "-"))
        self.kv_gw.set(e.get("gateway") or "-")
        self.kv_ad.set(e.get("primary_adapter", "-")[:48])
        self.kv_link.set(e.get("link_speed") or "-")
        self.kv_dns.set(", ".join(e.get("dns", [])[:3]) or "-")
        self.kv_online.set("在线" if e.get("online") else "离线",
                           theme.GREEN if e.get("online") else theme.RED)

    def _use_resolved(self):
        url = self.lbl_probe.property("resolved")
        if url:
            self.ed_down.setText(url)
            self.ed_speed.setText(url)

    def show_probe(self, info):
        self.btn_use_resolved.setEnabled(False)
        if info.ok and info.kind != "page":
            self.lbl_probe.setText(f"✓ {info.final_url}\n{info.summary()}")
            self.lbl_probe.setStyleSheet(f"color:{theme.GREEN};")
            if info.range_verified and info.final_url:
                self.lbl_probe.setProperty("resolved", info.final_url)
                self.btn_use_resolved.setEnabled(True)
        else:
            msg = info.error if not info.ok else "该地址是网页/文本内容，不能用于下载测速"
            self.lbl_probe.setText(f"✗ {msg}")
            self.lbl_probe.setStyleSheet(f"color:{theme.RED};")

    # ---------------- 保存 ----------------
    def collect(self) -> Dict[str, Any]:
        return {
            "speed_url": self.ed_speed.text().strip(),
            "download_url": self.ed_down.text().strip(),
            "upload_url": self.ed_up.text().strip(),
            "max_threads": self.sp_max.value(),
            "default_threads": self.sp_def.value(),
            "duration": self.sp_dur.value(),
            "data_cap_mb": self.sp_cap.value(),
            "rounds": self.sp_round.value(),
            "auto_interval": self.sp_interval.value(),
            "connect_timeout": self.sp_ct.value(),
            "read_timeout": self.sp_rt.value(),
            "unit": self.cb_unit.currentText(),
            "auto_threads": self.cb_auto_threads.isChecked(),
            "auto_loop": self.cb_auto_loop.isChecked(),
            "test_upload": self.cb_upload.isChecked(),
            "write_to_disk": self.cb_disk.isChecked(),
            "cleanup_temp": self.cb_clean.isChecked(),
            "tray_enabled": self.cb_tray.isChecked(),
            "minimize_to_tray": self.cb_min_tray.isChecked(),
            "auto_start": self.cb_autostart.isChecked(),
        }

    def save(self):
        data = self.collect()
        if not data["download_url"].lower().startswith("http"):
            QMessageBox.warning(self, "提示", "下载资源地址必须是 http/https 链接")
            return
        self.settings_saved.emit(data)

    def restore_default(self):
        if QMessageBox.question(self, "确认", "恢复所有设置到默认值？") != QMessageBox.Yes:
            return
        d = Config()
        self.ed_speed.setText(d.speed_url)
        self.ed_down.setText(d.download_url)
        self.ed_up.setText(d.upload_url)
        self.sp_max.setValue(d.max_threads)
        self.sp_def.setValue(d.default_threads)
        self.sp_dur.setValue(d.duration)
        self.sp_cap.setValue(d.data_cap_mb)
        self.sp_round.setValue(d.rounds)
        self.sp_interval.setValue(d.auto_interval)
        self.sp_ct.setValue(d.connect_timeout)
        self.sp_rt.setValue(d.read_timeout)
        self.cb_unit.setCurrentText(d.unit)
        for cb, val in ((self.cb_auto_threads, d.auto_threads), (self.cb_auto_loop, d.auto_loop),
                        (self.cb_upload, d.test_upload), (self.cb_disk, d.write_to_disk),
                        (self.cb_clean, d.cleanup_temp), (self.cb_tray, d.tray_enabled),
                        (self.cb_min_tray, d.minimize_to_tray), (self.cb_autostart, d.auto_start)):
            cb.setChecked(val)
        self.save()

    def open_data_dir(self):
        try:
            os.startfile(str(app_data_dir()))  # noqa: S606
        except Exception:  # noqa: BLE001
            QMessageBox.information(self, "数据目录", str(app_data_dir()))

    def clean_temp(self):
        try:
            n = 0
            for p in temp_dir().glob("*"):
                try:
                    p.unlink()
                    n += 1
                except Exception:  # noqa: BLE001
                    pass
            QMessageBox.information(self, "完成", f"已清理 {n} 个临时文件\n{temp_dir()}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "清理失败", str(e))