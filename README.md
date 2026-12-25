# NET SPEED PRO

双端网络测速工具：**Windows 桌面版 · Android APP**，同一套测速算法、同一套单位口径、同一套数据格式，同时提供**浅色 / 深色 / 跟随系统**三档界面主题，以及一个独立的 **GB 级压力测试**模式。

**中文** | [English](README.en.md)

> 所有数字都来自真实 HTTP 传输：下载走真实文件的 Range 分段请求，上传走真实请求体发送，延迟走真实 TCP 建连。工程里没有任何模拟数据、没有假进度条。

![Windows 主界面](screenshots/windows/01_speed.png)

## 两端一览

| | Windows | Android |
| --- | --- | --- |
| 技术栈 | Python 3 + PySide6 | Kotlin + Jetpack Compose |
| 最低系统 | Windows 10 | Android 10（API 29） |
| 交付物 | `NET_SPEED_PRO_V1.0_Setup.exe`（自研安装向导，装到 `D:\NET SPEED PRO V1.0`） | `NET_SPEED_PRO.apk`（已签名，可直接装） |
| 验证状态 | 已打包安装，安装版实测通过 | 模拟器 + 真机实测通过 |
| 界面 | 仪表盘 + 压力测试 + 线程管理 + 历史 + 服务器 + 设置六页，浅色 / 深色 | 五页底部导航（含压测），手机竖屏优先，浅色 / 深色 |

## 功能

- **多线程测速**：1 / 2 / 4 / 8 / 16 / 32 / 64 线程，可自定义线程数，自动线程优化。
- **同时测上下行**：实时下载速度、实时上传速度、进度、已传输字节。
- **网络质量**：Ping、Jitter、丢包率（TCP 建连 10 次采样）。
- **测速历史**：本地 SQLite，支持导出 CSV / Excel / HTML 报告。
- **实时曲线**：下载与上传各一条 sparkline，采样间隔 200ms。
- **控制**：开始 / 暂停 / 继续 / 停止，暂停期间不计入平均速度。
- **多服务器**：内置多台测速源，可自动选优，也可在设置里换地址。
- **单位切换**：Mbps / MB/s / KB/s 三档，两端算法完全一致。
- **浅色模式**：跟随系统 / 浅色 / 深色三档，手动切换即时生效，选择持久化；深色保留 v1.0 原配色。
- **压力测试**：独立页面，数据量上限按 **GB**（1 / 2 / 5 / 10 GB，自定义 0.5–12 GB）、时长上限按 **秒**（60 / 300 / 600 / 1800 秒，自定义 30–7200 秒），先到先停，持续真实流量压满链路。

## 界面主题

两端都支持三档主题：**跟随系统**（默认）、**浅色**、**深色**。手动切换立即生效，不需要重启；跟随系统时会监听操作系统的深浅色设置自动换色——Windows 每 5 秒比对一次注册表 `AppsUseLightTheme`，Android 跟随系统夜间模式重建界面。

配色不是简单反转：仪表盘刻度、轨道、进度弧渐变、中央数值、迷你指标块、窗口标题栏（Windows）、状态栏与导航栏图标（Android）都随主题走；深色配色与 v1.0 完全一致。

Windows 浅色（测速页 / 设置页 / 历史页）：

![Windows 浅色测速页](screenshots/windows/theme_light_speed.png)
![Windows 浅色设置页](screenshots/windows/theme_light_settings.png)
![Windows 浅色历史页](screenshots/windows/theme_light_history.png)

Android 浅色（真机 Redmi K20 Pro / Android 13）与深色：

<img src="screenshots/android/n01_theme_light_home.png" width="260" alt="Android 浅色测速页" /> <img src="screenshots/android/n03_theme_light_result.png" width="260" alt="Android 浅色测速结果" /> <img src="screenshots/android/n06_theme_dark_home.png" width="260" alt="Android 深色测速页" />

## 压力测试（v1.2）

普通测速是「跑固定时长看速度」，压力测试反过来：**给一条数据量或时长的上限，把链路一直压到上限为止**，用来看长时间满载下的平均速度、峰值与稳定性。

参数口径两端完全一致：

| 参数 | 档位 | 自定义范围 | 默认 |
| --- | --- | --- | --- |
| 压测方向 | 下载压力 / 上传压力（单向） | — | 下载压力 |
| 数据量上限 | 1 / 2 / 5 / 10 GB | 0.5–12 GB（步进 0.5） | 5 GB |
| 时长上限 | 60 / 300 / 600 / 1800 秒 | 30–7200 秒 | 300 秒 |
| 并发线程 | 4 / 8 / 16 / 32 / 64（Android 沿用 1–64） | 同左 | 16 |

- **先到先停**：数据量到达、时长到达、手动点停止，任一先发生就结束；数据量与时长各一条进度条，两条同时推进。
- **可以压过源文件体积**：压测下载对分段队列做回绕，读到测速源末尾后从起点继续抢下一段，所以 12 GB 目标也能真实喂满，不会空转。
- **单独入库**：结果写进同一个历史库，用 `kind` 区分，历史列表里压测记录带琥珀色「压测」标签并额外显示实际上传量，CSV 导出多一列「类型」。
- **Android 前台服务**：通知栏实时显示「方向 速度 · 已传/总量 · 已用/目标秒」，结束时通知标题为「压测结束」。

Windows 压测页（浅色待机 / 深色运行中 / 深色完成）：

![Windows 压测页](screenshots/windows/theme_light_stress.png)
![Windows 压测运行中](screenshots/windows/14_stress_running.png)
![Windows 压测完成](screenshots/windows/15_stress_result.png)

Android 压测页（真机 Redmi K20 Pro，1 GB / 60 s / 8 线程）：

<img src="screenshots/android/s01_stress_page.png" width="260" alt="Android 压测页" /> <img src="screenshots/android/s04_stress_live.png" width="260" alt="Android 压测运行中" /> <img src="screenshots/android/s05_stress_done.png" width="260" alt="Android 压测完成" />

## 测速算法（两端同一套）

1. 先对测速地址发 HEAD/GET 探测，拿到文件大小与 `Accept-Ranges`，确认支持 206。
2. 按线程数把文件切成若干段，每段带 `Range: bytes=start-end` 请求；段队列是**抢占式**的——哪个线程先空出来就先领下一段，避免慢线程拖后腿。
3. 每段起点加一个**随机偏移**，绕开 CDN 缓存，防止读到缓存导致速度虚高。
4. 速度 = 真实累加字节 / 有效计时。暂停的时间不计入分母；上传只统计服务端返回 2xx 的确认字节。
5. 上传用**固定长度请求体**（256KB–8MB 自适应），不用 chunked，否则部分端点会直接掐断长连接。
6. 延迟：独立 TCP 建连 10 次，Ping 取均值，Jitter 取相邻差值均值，丢包率取失败比例。

单位换算统一为：

- `Mbps = bytes/s × 8 / 1e6`
- `MB/s = bytes/s / 1048576`
- `KB/s = bytes/s / 1024`

默认测速源 `https://url.163.com/MN2`（302 到网易 CDN 的 13.63GB 镜像，支持 Range 206），默认上传端点 `https://speed.cloudflare.com/__up`。

## 实测数据

Windows（安装版，千兆有线，16 线程）：

| 下载平均/峰值 | 上传平均/峰值 | Ping | Jitter | 丢包 | 传输量 | 耗时 |
| --- | --- | --- | --- | --- | --- | --- |
| 661.6 / 970.1 Mbps | 45.44 / 61.28 Mbps | 19 ms | 4.6 ms | 0% | 796.14 MB | 24.8 s |

Android（MuMu 模拟器，18.2 s 一轮）：467.7 / 601.1 Mbps 下载，37.05 / 60.22 Mbps 上传，25 ms / 14.1 ms / 0%。

Android（Redmi K90 Pro Max 真机，WiFi，16 线程）：97.70 MB/s（约 782 Mbps）下载，8.76 MB/s 上传，55 ms Ping，0% 丢包。

Android（Redmi K20 Pro 真机，Android 13，WiFi 5GHz，16 线程，浅色主题）：385.4 Mbps 下载（峰值 416.3），58.91 Mbps 上传（峰值 88.47），Ping 34 ms，Jitter 1.6 ms，丢包 0%，18.8 s 一轮。

压力测试（v1.2，全部真实流量）：

| 端 / 参数 | 结束原因 | 传输量 | 平均 / 峰值 | 耗时 |
| --- | --- | --- | --- | --- |
| Windows 下载 0.5 GB / 30 s / 16 线程 | 数据量先到 | 512.01 MB | 98.08 MB/s（约 785 Mbps）/ 113.4 MB/s | 5.2 s |
| Windows 上传 0.5 GB / 30 s / 8 线程 | 时长先到 | 184.5 MB | 6.45 MB/s（约 51.6 Mbps）/ — | 33.7 s |
| K20 Pro 下载 1 GB / 60 s / 8 线程 | 时长先到 | 588.7 MB | 82.31 / 109.0 Mbps | 61.4 s |

![Windows 测速中](screenshots/windows/06_live_download.png)

![Android 真机](screenshots/android/p05_result.png)

## 下载

到 [Releases](../../releases/latest) 拿编译好的文件：

- `NET_SPEED_PRO_V1.0_Setup.exe` — Windows 安装包（约 115 MB）
- `NET_SPEED_PRO.apk` — Android 安装包（约 40 MB，已用自有密钥签名）

## 从源码构建

**Windows**

```bash
cd windows
pip install -r requirements.txt
python src/main.py                      # 直接运行
pyinstaller NET_SPEED_PRO.spec          # 打包 EXE
```

**Android**（需要 JDK 17 + Android SDK 34）

```bash
cd android
gradle :app:assembleRelease
```

签名材料不入仓库，构建时通过环境变量传：

```bash
export NSP_KEYSTORE=/path/to/your.jks
export NSP_STORE_PASS=******
export NSP_KEY_ALIAS=youralias
export NSP_KEY_PASS=******
```

不传这些变量也能构建，产物是未签名 APK。

## 目录结构

```
windows/      桌面端源码（core 测速引擎 / ui 五页界面 / installer 安装向导）
android/      安卓工程（core / service 前台服务 / ui Compose 界面）
docs/         交付说明与各端安装说明
screenshots/  Windows 与 Android 实测截图
CHANGELOG.md  版本记录
```

## 已知限制

- Android 在国产 ROM 上受后台策略影响，需要允许自启动/后台运行，否则长时间后台测速会被系统杀掉。
- 默认单阶段 10 秒、下载上限 200 MB；千兆环境约 20 秒跑完一轮，可在设置里改到 2048 MB / 60 秒。
- 压力测试是单向的，一轮只压一个方向；压测期间会长时间占满带宽，1 GB 数据量约等于 8 Gb 流量，移动网络注意套餐。
- 测速依赖公网节点（网易 CDN、Cloudflare），节点变更时在设置里换地址即可。
- 模拟器（NAT 网络）上传速率会明显低于真机，属正常现象。

## 许可

MIT，见 [LICENSE](LICENSE)。测速节点为第三方公共服务，请勿用于压测他人服务。
