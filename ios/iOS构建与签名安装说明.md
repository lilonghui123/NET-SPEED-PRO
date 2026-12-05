# NET SPEED PRO · iOS 构建 / 签名 / 安装说明

> 重要前提：本机为 Windows 环境，**没有 macOS 与 Xcode**，因此 iOS 版本交付的是**完整可编译的 Xcode 工程与全部源码**，未产出 `.ipa` 二进制。要在 iPhone/iPad 上安装，必须在一台安装了 Xcode 的 Mac（或 macOS 云构建）上完成构建与签名。

## 一、工程信息

| 项目 | 内容 |
| --- | --- |
| 工程 | `NET_SPEED_PRO.xcodeproj`（含共享 Scheme） |
| 备用描述文件 | `project.yml`（XcodeGen，可一键重建工程） |
| Bundle ID | `com.netspeedpro.app` |
| 版本 | 1.0 (1) |
| 最低系统 | iOS 16.0 |
| 设备 | iPhone + iPad（TARGETED_DEVICE_FAMILY = 1,2） |
| 语言 | Swift 5 + SwiftUI |
| 依赖 | 系统 `libsqlite3.tbd`（无第三方库，无需 CocoaPods / SPM） |

## 二、目录结构

```
ios/
├─ NET_SPEED_PRO.xcodeproj/           # Xcode 工程（双击打开）
├─ project.yml                        # XcodeGen 描述文件（备用）
└─ NET_SPEED_PRO/
   ├─ Info.plist                      # ATS / 本地网络 / 方向 / 深色
   ├─ App/RootView.swift              # 入口 + 四个 Tab + 后台暂停策略
   ├─ Core/
   │  ├─ Units.swift                  # 三端统一单位换算
   │  ├─ NetProbe.swift               # 探测 / 302 跟随 / Range / TCP 延迟 / 网络类型
   │  ├─ DownloadTest.swift           # 多线程分段下载（Range 抢占式）
   │  ├─ UploadTest.swift             # 多线程上传（固定长度请求体，只计 2xx）
   │  ├─ SpeedEngine.swift            # 状态机 + 200ms 采样 + 入库
   │  ├─ HistoryStore.swift           # SQLite 历史 + CSV + HTML 报告
   │  └─ Settings.swift               # 配置持久化
   └─ UI/
      ├─ Theme.swift                  # 深色科技配色 + 动态字体
      ├─ GaugeView.swift              # 240° 圆形仪表盘 + 迷你曲线
      ├─ DashboardView.swift          # 测速主页
      ├─ ThreadsView.swift            # 线程管理中心
      ├─ HistoryView.swift            # 历史记录 / 导出分享
      └─ SettingsView.swift           # 设置
```

## 三、构建步骤（在 macOS 上）

1. 用 Xcode 15 或更高版本打开 `ios/NET_SPEED_PRO.xcodeproj`。
2. 选择 target `NET_SPEED_PRO` → Signing & Capabilities：
   - 勾选 **Automatically manage signing**
   - Team 选择你的 Apple 开发者账号
   - 如 Bundle ID 冲突，改成 `com.你的域名.netspeedpro`
3. 选择真机或模拟器，`⌘R` 运行。
4. 若工程未正常加载，可用 XcodeGen 重建：

```bash
brew install xcodegen
cd ios
xcodegen generate
open NET_SPEED_PRO.xcodeproj
```

## 四、生成 IPA

**方式一：Xcode 归档（推荐）**

1. 顶部设备选择 *Any iOS Device (arm64)*。
2. `Product → Archive`。
3. Organizer 中选中归档 → `Distribute App`：
   - App Store Connect（上架）
   - Ad Hoc（指定设备 UDID，最多 100 台/年）
   - Enterprise（仅企业账号）
   - Development（调试真机）
4. 导出得到 `NET_SPEED_PRO.ipa`。

**方式二：命令行**

```bash
cd ios

# 无签名（仅用于验证能否编译）
xcodebuild -project NET_SPEED_PRO.xcodeproj \
  -scheme NET_SPEED_PRO -configuration Release \
  -sdk iphoneos -destination 'generic/platform=iOS' \
  CODE_SIGNING_ALLOWED=NO build

# 归档 + 导出（需先准备 ExportOptions.plist，method 取 development / ad-hoc / app-store）
xcodebuild -project NET_SPEED_PRO.xcodeproj -scheme NET_SPEED_PRO \
  -configuration Release -archivePath build/NET_SPEED_PRO.xcarchive archive

xcodebuild -exportArchive -archivePath build/NET_SPEED_PRO.xcarchive \
  -exportPath build/ipa -exportOptionsPlist ExportOptions.plist
```

`ExportOptions.plist` 最小示例（Ad Hoc）：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>method</key><string>ad-hoc</string>
  <key>teamID</key><string>你的TeamID</string>
  <key>signingStyle</key><string>automatic</string>
  <key>stripSwiftSymbols</key><true/>
  <key>compileBitcode</key><false/>
</dict></plist>
```

## 五、签名与安装（必须合法签名）

Apple 不允许安装未签名或签名无效的 App，因此：

| 分发方式 | 证书 / 描述文件 | 谁可以安装 | 有效期 |
| --- | --- | --- | --- |
| 免费个人账号（Personal Team） | 自动生成 | 仅本机连线的设备，最多 3 台 | 7 天，到期需重签 |
| 付费开发者账号 · Development | Development 证书 | 已登记 UDID 的设备 | 1 年 |
| 付费开发者账号 · Ad Hoc | Distribution 证书 | 最多 100 台已登记 UDID | 1 年 |
| TestFlight | Distribution 证书 | 公开测试者（需审核） | 90 天/构建 |
| App Store | Distribution 证书 | 所有人 | 长期 |
| 企业分发（Enterprise） | Enterprise 证书 | 企业内部员工 | 1 年 |

安装方式：

- **Xcode 直装**：数据线连 Mac，`⌘R` 直接装到真机（最省事，免费账号即可，但 7 天需重装）。
- **Ad Hoc**：把 `NET_SPEED_PRO.ipa` 与 `.mobileprovision` 一起用 Apple Configurator / 爱思助手 / `xcrun devicectl` 安装。
- **TestFlight**：上传 App Store Connect → 邀请测试者 → 通过 TestFlight App 安装。

**不做任何"绕过签名"的承诺**：任何声称免签名安装 iOS 应用的方法都违反 Apple 开发者协议，且无法在本工程上使用。

## 六、iOS 平台限制说明

- **后台测速**：iOS 不允许普通应用长时间后台跑网络任务。本工程采用「进入后台自动暂停、回到前台可继续」的策略，与系统规则一致（Android 用前台服务实现后台继续，属两个平台机制差异）。
- **本地网络权限**：首次探测局域网地址时系统会弹出「允许访问本地网络」，需用户允许，否则局域网测速服务器不可达。
- **ATS**：`Info.plist` 已开启 `NSAllowsArbitraryLoads`，以便对 http 测速节点做 Range 探测；上架审核时可在说明中注明"测速需要访问第三方测速服务器"。
- **蜂窝网络测速**：默认会走当前活动网络（WiFi 优先）。若要强制蜂窝，请在系统设置中关闭 WiFi。

## 七、与另两端的一致性

- 单位换算：`Mbps = bytes/s × 8 / 1e6`、`MB/s = bytes/s / 1048576`、`KB/s = bytes/s / 1024`（三端同一份 `Units`）。
- 算法：Range 分段 + 抢占式段队列 + 随机起始偏移（防缓存假高速）+ 真实字节累加；平均值 = 有效字节 / 有效计时（暂停不计）。
- 上传：固定长度请求体（自适应 256KB–8MB），只有 2xx 响应才计入。
- 延迟：TCP 建连 10 次采样，Ping = 均值，Jitter = 相邻差值均值，丢包 = 失败率。
- 默认测速源：`https://url.163.com/MN2`（302 → 网易 CDN 13.63GB 镜像）；默认上传端点：`https://speed.cloudflare.com/__up`。
- 历史表字段与 Android 版 SQLite 完全一致，报告格式与 Windows 版 HTML 报告同构。