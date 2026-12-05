# 更新记录 / Changelog

所有历史版本保留，不覆盖、不删除。旧版本可在 Releases 与 git 历史中取回。
All versions are kept; nothing is overwritten or deleted. Older builds stay available in Releases and in git history.

## v1.0.2 — 2026-12-06

**中文**

- 产品收敛为双端：只保留 Windows 与 Android，iOS 工程与文档从仓库移除。
- README / README.en.md 同步改为双端说明；交付说明重写为 `docs/交付说明.md`。
- 二进制产物无变化，仍为 Releases 里的 v1.0.1 安装包与 APK，可直接继续使用。

**English**

- The product is now two platforms: Windows and Android only. The iOS project and its docs were removed from the repository.
- README / README.en.md rewritten for two platforms; delivery notes replaced by `docs/交付说明.md`.
- No binary changes: the v1.0.1 installer and APK in Releases remain current.

## v1.0.1 — 2026-12-06

**中文**

- 修复安卓仪表盘中央文字排版：大数字与上方 `DOWNLOAD/UPLOAD` 标签重叠。原因是标签基线与数字顶端都按半径固定系数摆放，两者只差约 1.8dp；模拟器默认字形较矮未暴露，真机（Redmi K90 Pro Max，MiSans）字形更高即叠字。
- 改为「先测量后排版」：按 `Paint.measureText` 反推字号，超宽自动收缩，标签 / 数字 / 单位 / 副标题各占独立区间，并保证数字顶端距标签至少 0.10R。
- 左右刻度标签（0 / 满量程）内移，避免与弧端光点重叠；仪表盘高度 268dp → 238dp，首屏提示语不再被底部导航遮挡。
- 版本号 1.0 → 1.0.1（versionCode 2）。签名密钥不变，可直接覆盖安装，SQLite 历史保留。
- 签名配置移出源码：改为从 `NSP_KEYSTORE` / `NSP_STORE_PASS` / `NSP_KEY_ALIAS` / `NSP_KEY_PASS` 读取，仓库不再包含密钥库与口令。

**English**

- Fixed the Android gauge's centre text: the big number overlapped the `DOWNLOAD/UPLOAD` caption above it. Both were positioned by fixed coefficients of the radius, leaving only ~1.8 dp of clearance — invisible with the emulator's shorter default font, but the taller MiSans on a real Redmi K90 Pro Max pushed the digits into the caption.
- Reworked as measure-then-layout: the value's font size is derived from `Paint.measureText`, shrinks when too wide, and caption / value / unit / sub-label now occupy separate bands with at least 0.10R clearance above the digits.
- Moved the 0 / full-scale tick labels inward so they no longer sit under the arc head dot; reduced gauge height from 268 dp to 238 dp so the first-screen hint is no longer clipped by the bottom navigation bar.
- Version 1.0 → 1.0.1 (versionCode 2). Same signing key, so it upgrades in place and keeps local SQLite history.
- Signing moved out of source: read from `NSP_KEYSTORE` / `NSP_STORE_PASS` / `NSP_KEY_ALIAS` / `NSP_KEY_PASS`. The keystore and its passwords are no longer in the repository.

## v1.0.0 — 2026-12-05

**中文**

- 首个版本：Windows（PySide6）与 Android（Kotlin + Compose）。
- Windows：240° 圆形仪表盘、pyqtgraph 实时曲线、线程管理中心、SQLite 历史 + Excel 导出、HTML 报告、多服务器自动选优、托盘 / 开机自启 / 自动循环。PyInstaller 打包，自研安装向导，装到 `D:\NET SPEED PRO V1.0`。
- Android：1–64 线程与自定义线程数、前台服务 + 完成通知、暂停 / 继续 / 停止、历史记录、网络类型识别；minSdk 29、targetSdk 34。

**English**

- First release: Windows (PySide6) and Android (Kotlin + Compose).
- Windows: 240° gauge, pyqtgraph live charts, thread manager, SQLite history with Excel export, HTML report, multi-server auto-selection, tray / autostart / auto-repeat. Packaged with PyInstaller behind a custom installer wizard into `D:\NET SPEED PRO V1.0`.
- Android: 1–64 threads plus custom counts, foreground service with completion notification, pause/resume/stop, history, network-type detection; minSdk 29, targetSdk 34.
