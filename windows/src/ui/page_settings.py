"""NET SPEED PRO - 测速配置与网络环境"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QSpinBox, QVBoxLayout, QWidget)

from core import netinfo
from core.config import Config, app_data_dir, temp_dir
from core.units import UNITS
from . import theme
from .widgets import Card, KeyValueRow


class EnvProbeThread(QThread):
    """后台体检网络环境：启动时不能阻塞 GUI 线程。"""
    done = Signal(dict)

    def __init__(self, refresh: bool = False, parent=None):
        super().__init__(parent)
        self.refresh = refresh

    def run(self):
        try:
            env = netinfo.environment_summary(self.refresh)
        except Exception:  # noqa: BLE001
            env = {}
        self.done.emit(env or {})


class SettingsPage(QWidget):
    settings_saved = Signal(dict)
    gauge_changed = Signal(dict)          # 仪表盘选项改动 → 立即预览，无需点保存
    theme_changed = Signal(str)           # 外观主题切换 → 立即应用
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
            checks.addWidget(cb, i // 4, i % 4)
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

        # ---------------- 右：外观 ----------------
        right = QVBoxLayout()
        right.setSpacing(12)
        ap = Card("外观", "跟随系统会随 Windows 深浅色自动切换")
        trow = QHBoxLayout()
        trow.setSpacing(8)
        self.theme_buttons: Dict[str, QPushButton] = {}
        for key, label in (("system", "跟随系统"), ("light", "浅色"), ("dark", "深色")):
            b = QPushButton(label)
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setChecked(str(getattr(cfg, "theme", "system")) == key)
            b.clicked.connect(lambda _=False, k=key: self._pick_theme(k))
            self.theme_buttons[key] = b
            trow.addWidget(b)
        trow.addStretch(1)
        ap.add(trow)
        right.addWidget(ap)

        # ---------------- 右：网络环境 ----------------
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

        # ---------------- 仪表盘自定义 ----------------
        gc = Card("仪表盘", "刻度、显示项改动后即时生效")
        gform = QFormLayout()
        gform.setSpacing(8)
        self.sp_gauge_max = QSpinBox()
        self.sp_gauge_max.setRange(0, 100000)
        self.sp_gauge_max.setSingleStep(50)
        self.sp_gauge_max.setSpecialValueText("自动（跟随峰值）")
        self.sp_gauge_max.setValue(int(getattr(cfg, "gauge_scale_max", 0)))
        gform.addRow("刻度上限", self.sp_gauge_max)
        self.cb_gauge_rows = QComboBox()
        self.cb_gauge_rows.addItems(["单行排列", "两行排列"])
        self.cb_gauge_rows.setCurrentIndex(1 if int(getattr(cfg, "gauge_metric_rows", 1)) == 2 else 0)
        gform.addRow("指标排列", self.cb_gauge_rows)
        gc.add(gform)

        self.cb_gauge_sub = QCheckBox("显示反方向速度")
        self.cb_gauge_sub.setChecked(bool(getattr(cfg, "gauge_show_sub", True)))
        gc.add(self.cb_gauge_sub)

        lbl_metrics = QLabel("中央显示指标（取消勾选即隐藏）")
        lbl_metrics.setObjectName("Muted")
        gc.add(lbl_metrics)
        mbox = QGridLayout()
        mbox.setHorizontalSpacing(18)
        mbox.setVerticalSpacing(4)
        self.cb_m_threads = QCheckBox("线程数")
        self.cb_m_ping = QCheckBox("Ping")
        self.cb_m_jitter = QCheckBox("抖动")
        self.cb_m_loss = QCheckBox("丢包率")
        _keys = [k.strip() for k in str(getattr(cfg, "gauge_metrics", "threads,ping,jitter")).split(",") if k.strip()]
        for i, (cb, key) in enumerate(((self.cb_m_threads, "threads"), (self.cb_m_ping, "ping"),
                                       (self.cb_m_jitter, "jitter"), (self.cb_m_loss, "loss"))):
            cb.setChecked(key in _keys)
            mbox.addWidget(cb, i // 2, i % 2)
        gc.add(mbox)
        # 任何一项改动都立刻同步给仪表盘，不用等“保存设置”
        self.sp_gauge_max.valueChanged.connect(self._emit_gauge)
        self.cb_gauge_rows.currentIndexChanged.connect(self._emit_gauge)
        self.cb_gauge_sub.toggled.connect(self._emit_gauge)
        for cb in (self.cb_m_threads, self.cb_m_ping, self.cb_m_jitter, self.cb_m_loss):
            cb.toggled.connect(self._emit_gauge)
        right.addWidget(gc)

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

        self._env_thread = None
        # 先填缓存，再后台探测：构造函数里绝不跑子进程（原来同步体检要 2.7 秒）
        self.refresh_env(False)

    # ---------------- 环境 ----------------
    def _apply_env(self, e: Dict[str, str]) -> None:
        if not e:
            return
        if e.get("hostname"):
            self.kv_host.set(e.get("hostname"))
        if e.get("local_ip"):
            self.kv_ip.set(e.get("local_ip"))
        if e.get("gateway"):
            self.kv_gw.set(e.get("gateway"))
        if e.get("primary_adapter"):
            self.kv_ad.set(str(e.get("primary_adapter"))[:48])
        if e.get("link_speed"):
            self.kv_link.set(str(e.get("link_speed")))
        if e.get("dns"):
            self.kv_dns.set(", ".join(e.get("dns", [])[:3]))
        if "online" in e:
            self.kv_online.set("在线" if e.get("online") else "离线",
                               theme.GREEN if e.get("online") else theme.RED)

    def refresh_env(self, refresh: bool = False):
        """立即用缓存/快速信息刷新界面，真正探测放后台线程。"""
        if refresh:
            self.btn_env.setEnabled(False)
            self.btn_env.setText("检测中…")
        cached = None if refresh else netinfo.cached_summary()
        try:
            self._apply_env(cached or netinfo.fast_summary())
        except Exception:  # noqa: BLE001
            pass
        if self._env_thread is not None and self._env_thread.isRunning():
            return
        self._env_thread = EnvProbeThread(refresh, self)
        self._env_thread.done.connect(self._on_env_done)
        self._env_thread.start()

    def _on_env_done(self, env: Dict[str, str]):
        self._apply_env(env)
        self.btn_env.setEnabled(True)
        self.btn_env.setText("重新检测网络环境")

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
    def theme_mode(self) -> str:
        for k, b in self.theme_buttons.items():
            if b.isChecked():
                return k
        return "system"

    def _pick_theme(self, mode: str) -> None:
        for k, b in self.theme_buttons.items():
            b.setChecked(k == mode)
        self.theme_changed.emit(mode)

    def gauge_dict(self) -> Dict[str, Any]:
        return {
            "gauge_scale_max": self.sp_gauge_max.value(),
            "gauge_show_sub": self.cb_gauge_sub.isChecked(),
            "gauge_metrics": ",".join([k for k, cb in (("threads", self.cb_m_threads),
                                                       ("ping", self.cb_m_ping),
                                                       ("jitter", self.cb_m_jitter),
                                                       ("loss", self.cb_m_loss)) if cb.isChecked()]),
            "gauge_metric_rows": 1 if self.cb_gauge_rows.currentIndex() == 0 else 2,
        }

    def _emit_gauge(self, *_):
        self.gauge_changed.emit(self.gauge_dict())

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
            "theme": self.theme_mode(),
            **self.gauge_dict(),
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
        self.sp_gauge_max.setValue(int(d.gauge_scale_max))
        self.cb_gauge_rows.setCurrentIndex(1 if d.gauge_metric_rows == 2 else 0)
        self.cb_gauge_sub.setChecked(d.gauge_show_sub)
        for cb in (self.cb_m_threads, self.cb_m_ping, self.cb_m_jitter, self.cb_m_loss):
            cb.setChecked(True)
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