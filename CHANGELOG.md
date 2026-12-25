# 更新记录 / Changelog

所有历史版本保留，不覆盖、不删除。旧版本可在 Releases 与 git 历史中取回。
All versions are kept; nothing is overwritten or deleted. Older builds stay available in Releases and in git history.

## v1.2 — 2026-12-26 · 压力测试 / Stress test

**中文**

- 两端新增独立「压力测试」页，与普通测速并列（Windows 导航第二项，Android 底部第二页）。数据量上限用固定 GB，时长上限用固定秒，参数「档位 + 自定义」两用：数据量 1 / 2 / 5 / 10 GB（自定义 0.5–12 GB，步进 0.5），时长 60 / 300 / 600 / 1800 秒（自定义 30–7200 秒），线程 4 / 8 / 16 / 32 / 64（Android 沿用 1–64 全部档位），默认 5 GB / 300 秒 / 16 线程 / 下载压力。
- 结束条件是「先到先停」：数据量到达、时长到达、手动停止，任一先发生即结束；界面上数据量与时长各一条进度条，两条同时推进。
- 压测下载开启段回绕（`loop_on_end`）：读到测速源文件末尾后回到起点继续抢下一段，因此目标量可以超过源文件体积，12 GB 也不会空转。
- 结果照常写历史库，用 `kind` 字段区分；历史列表用琥珀色小标签「压测」标记，压测记录额外显示实际上传量，CSV 导出多一列「类型」。Android 历史库 DB 版本 1 → 2，用 `ALTER TABLE ADD COLUMN` 加列，旧记录全部保留。
- Windows：新增 `src/ui/page_stress.py`（方向 / 数据量 / 时长 / 线程四张卡片 + 实时进度卡 + 压测日志卡），`engine.start_stress()` 与 `_stress_job()` 走独立分支，`downloader` 增加 `loop_on_end`，导航与页面索引解耦（导航改为三元组 + `_nav_pages`，否则按钮顺序与 stack 索引不符会串页）。
- Android：新增 `ui/StressScreen.kt`、`SpeedEngine.startStress()/runStressJob()`、`SettingsStore.loadStress()/saveStress()`、前台服务 `ACTION_START_STRESS`（通知显示「方向 速度 · 已传/总量 · 已用/目标秒」，结束标题「压测结束」）。versionCode 3 / versionName 1.2.0，签名不变可直接覆盖安装。
- 实测（真实流量）：Windows 下载压测 0.5 GB / 30 s / 16 线程数据量先到，512.01 MB / 5.2 s，平均 98.08 MB/s（约 785 Mbps）、峰值 113.4 MB/s；上传压测 0.5 GB / 30 s / 8 线程时长先到，184.5 MB / 33.7 s，平均 6.45 MB/s（约 51.6 Mbps）。Redmi K20 Pro 真机 1 GB / 60 s / 8 线程时长先到，61.4 s 传输 588.7 MB，平均 82.31 Mbps、峰值 109.0 Mbps、Ping 25 ms、Jitter 5.6 ms、丢包 0%，历史页标签与旧记录均正常。
- 顺带修掉一个隐藏 bug：`main_window.py` 里页面懒加载的注释与 `@property` 挤在同一行，`threads_page` 实际不是 property，每次调用 `update_threads()` 都抛 AttributeError。

**English**

- Both platforms get a standalone **Stress test** page next to the normal speed test (second item in the Windows sidebar, second tab in the Android bottom bar). The data cap is expressed in whole GB and the duration cap in whole seconds, each with presets *and* a free input: 1 / 2 / 5 / 10 GB (custom 0.5–12 GB, step 0.5), 60 / 300 / 600 / 1800 s (custom 30–7200 s), 4 / 8 / 16 / 32 / 64 threads (Android keeps all of 1–64). Defaults are 5 GB / 300 s / 16 threads / download.
- A run ends on first-trigger: byte cap reached, time cap reached, or manual stop. Two progress bars — bytes and time — advance together.
- Stress downloads use segment wrap-around (`loop_on_end`): after reaching the end of the test file the cursor returns to the start and keeps taking segments, so the target can exceed the file size and a 12 GB run never idles.
- Results are stored in the same history database and tagged with a `kind` field; the history list shows an amber “压测” badge, stress rows also show the bytes actually uploaded, and CSV export gains a type column. On Android the database moves from version 1 to 2 via `ALTER TABLE ADD COLUMN`, so existing rows survive.
- Windows: new `src/ui/page_stress.py` (direction / data cap / duration / threads cards plus a live-progress card and a stress log), `engine.start_stress()` and `_stress_job()` as a separate branch, `loop_on_end` in the downloader, and navigation decoupled from stack indices (labels, icons and page indices are now a triple plus a `_nav_pages` map, otherwise the button order and the stack diverge).
- Android: new `ui/StressScreen.kt`, `SpeedEngine.startStress()/runStressJob()`, `SettingsStore.loadStress()/saveStress()` and a foreground-service `ACTION_START_STRESS` action whose notification shows “direction speed · sent/cap · elapsed/limit” and ends with “压测结束”. versionCode 3 / versionName 1.2.0, same signing key, in-place upgrade.
- Measured with real traffic: on Windows a 0.5 GB / 30 s / 16-thread download stress stopped on bytes — 512.01 MB in 5.2 s, 98.08 MB/s average (~785 Mbps), 113.4 MB/s peak; a 0.5 GB / 30 s / 8-thread upload stress stopped on time — 184.5 MB in 33.7 s, 6.45 MB/s average (~51.6 Mbps). On a Redmi K20 Pro a 1 GB / 60 s / 8-thread stress stopped on time after 61.4 s with 588.7 MB transferred, 82.31 Mbps average, 109.0 Mbps peak, 25 ms ping, 5.6 ms jitter, 0% loss; the history badge and the older rows were both intact.
- Also fixed a latent bug: in `main_window.py` the page-lazy-loading comment sat on the same line as `@property`, so `threads_page` was not a property and every `update_threads()` call raised AttributeError.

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
