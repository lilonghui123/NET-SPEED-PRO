# 更新记录 / Changelog

所有历史版本保留，不覆盖、不删除。旧版本可在 Releases 与 git 历史中取回。
All versions are kept; nothing is overwritten or deleted. Older builds stay available in Releases and in git history.

## v1.1 — 2026-12-16 · 浅色模式 / Light mode

**中文**

- 两端新增浅色模式，三档可选：跟随系统（默认）/ 浅色 / 深色，手动切换即时生效，选择持久化，重启保持。深色配色与 v1.0 完全一致。
- 主题联动到自绘部分，而不只是换底色：仪表盘刻度 / 轨道 / 进度弧渐变 / 中央数值 / 迷你指标块、Windows 窗口标题栏与 Fusion 调色板、Android 状态栏与导航栏底色及图标颜色都随主题切换。
- Windows：`windows/src/ui/theme.py` 拆为 `DARK` / `LIGHT` 双调色板 + `set_mode(system|light|dark)`，QSS 里写死的深色值全部提为变量；设置页新增「外观」卡片；系统模式每 5 秒比对注册表 `AppsUseLightTheme`；切换采用「保留配置与引擎、重建中央界面」，曲线自动重新挂载，测速中切换会延后到本轮结束。
- Android：`ui/theme/Theme.kt` 改为双调色板 + 可变状态，`NspColors.XXX` 的 80 多处引用无需改动即随主题重组；新增 `res/values-night`；设置页新增「外观主题」三按钮；状态栏 / 导航栏底色与图标随主题同步。
- 真机复测（Redmi K20 Pro / Android 13）：修复系统为浅色、App 手动切深色时状态栏残留浅色底、白色图标看不清的问题；实跑 385.4 Mbps 下载 / 58.91 Mbps 上传 / 34 ms Ping / 1.6 ms Jitter / 0% 丢包。签名不变，可直接覆盖安装。
- 文档：README 与 README.en 同步补充主题章节与浅色 / 深色截图，`docs/交付说明.md` 新增第八章。

**English**

- Light mode on both platforms with three modes: follow system (default) / light / dark. Manual switching applies instantly, the choice persists across restarts, and dark mode is unchanged from v1.0.
- The theme reaches the custom-drawn parts, not just the background: gauge ticks, track, progress-arc gradient, the big value and the mini metric tiles, the Windows title bar and Fusion palette, and the Android status/navigation bar colours and icon tint all follow the theme.
- Windows: `windows/src/ui/theme.py` split into `DARK` / `LIGHT` palettes plus `set_mode(system|light|dark)`; hard-coded dark values in the QSS became variables. A new “Appearance” card lives in Settings, follow-system polls `AppsUseLightTheme` every 5 s, and switching rebuilds the central widget while keeping config, history and engine state — charts remount automatically, and a switch during a run is deferred to the end of the run.
- Android: `ui/theme/Theme.kt` now holds two palettes behind observable state, so the 80+ existing `NspColors.XXX` references recompose without edits; added `res/values-night`; a new “Appearance” row of three buttons in Settings; status/navigation bar colour and icon tint follow the theme.
- Re-tested on a Redmi K20 Pro (Android 13): fixed a light strip behind the status bar when forcing dark mode on a light system; a real run measured 385.4 Mbps down / 58.91 Mbps up / 34 ms ping / 1.6 ms jitter / 0% loss. Same signing key, upgrades in place.
- Docs: README and README.en gained a theming section with light/dark screenshots; `docs/交付说明.md` has a new chapter 8.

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
