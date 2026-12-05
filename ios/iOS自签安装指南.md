# NET SPEED PRO · iOS 自签安装指南（Windows 环境）

自签（sideload）指的是：**用你自己的 Apple ID 生成开发证书，给你自己的 App 签名，然后装到自己的设备上**。这是 Apple 允许的个人开发用途，和"买第三方企业签名"不是一回事。

难点只有一个：**签名之前必须先有一个编译好的 `.ipa`**，而编译 iOS 应用离不开 Xcode（仅 macOS 可用）。本机是 Windows，所以整条链路分两段：

```
[云端/借用的 Mac] 编译未签名 IPA  →  [本机 Windows] Sideloadly 用 Apple ID 自签 → 装到 iPhone
```

---

## 一、第一步：拿到未签名 IPA（三选一）

本机无法编译，必须借助 macOS 环境。已把现成的构建流程放进工程，任选一种：

### 方案 A：GitHub Actions 云端构建（推荐，零成本）

工程里已带工作流：`ios/.github/workflows/build-unsigned-ipa.yml`

1. 在 GitHub 新建一个私有仓库（Private 也可，macOS runner 私有仓库按分钟计费；公开仓库免费）。
2. 把 `D:\NET_SPEED_PRO\ios\` 目录里的全部内容推上去（`.github/workflows/` 要在仓库根）。
3. 进入仓库 **Actions → Build Unsigned IPA → Run workflow**。
4. 约 3–5 分钟后，在该次运行页面底部下载产物 **NET_SPEED_PRO-unsigned-ipa**，解压得到 `NET_SPEED_PRO-unsigned.ipa`。

注意：`macos-14` runner 自带 Xcode 15，与本工程（iOS 16+ / SwiftUI）匹配；若你的账号只能用 `macos-13`，把 `runs-on` 改成 `macos-13` 并把 `IPHONEOS_DEPLOYMENT_TARGET` 保持 16.0 即可。

### 方案 B：租一台云 Mac

- MacinCloud、MacStadium、Scaleway Apple Silicon 等，按小时计费（约 ¥10–30/小时）。
- 连上去后把 `ios/` 目录拷进去，执行：

```bash
cd ios
bash scripts/build_unsigned_ipa.sh
```

- 脚本会输出 `build/NET_SPEED_PRO-unsigned.ipa`，用网盘传回 Windows。

### 方案 C：借一台 Mac（最省事）

用 Xcode 打开工程 → 选你的 Team（免费 Apple ID 也行）→ 数据线连 iPhone → `⌘R`。
这条路径是 Xcode 直接签名安装，不需要 Sideloadly，但**7 天后要重新运行一次**（免费账号限制），且设备必须连在那台 Mac 上。

---

## 二、第二步：Windows 上自签安装

工具选择：

| 工具 | 说明 | 是否需要 Apple ID |
| --- | --- | --- |
| **Sideloadly** | Windows 上最省事，直接填 Apple ID 签完就装 | 是 |
| AltStore + AltServer | 装一次后可在设备上 7 天自动续签（需电脑常开） | 是 |
| 爱思助手 | 国内常用，走的是同一套 Apple ID 自签 | 是 |

### Sideloadly 操作步骤

1. 装好 iTunes（微软商店版或 Apple 官网版）与 iCloud，确保电脑能识别 iPhone。**不要装 Microsoft Store 精简版以外的第三方驱动包**。
2. 下载 Sideloadly 官方版并安装（sideloadly.io）。
3. iPhone 用数据线连电脑，解锁屏幕，点"信任此电脑"。
4. 打开 Sideloadly：
   - **Apple ID**：填你的 Apple ID 邮箱
   - **IPA**：拖入 `NET_SPEED_PRO-unsigned.ipa`
   - **iDevice**：选中已连接的 iPhone
   - 高级选项里可改 Bundle ID（如 `com.yourname.netspeedpro`），多人共用同一 Apple ID 时建议改，避免冲突
5. 点 **Start**，输入 Apple ID 密码。
   - 如果开了双重认证，Sideloadly 会提示去 appleid.apple.com 生成**App 专用密码**（推荐用这个，不要直接填主密码）。
6. 等待出现 `Done`，手机上会出现 App 图标但打不开——这是正常现象，还需要信任证书。

### 手机端信任证书

设置 → 通用 → VPN与设备管理 → 开发者 App → 选中你的 Apple ID → **信任**。

之后点图标即可启动。

---

## 三、免费 Apple ID 的限制（务必知情）

| 限制项 | 数值 |
| --- | --- |
| 签名有效期 | **7 天**，到期 App 闪退，需重新签名安装 |
| 同时可安装的自签 App | 3 个 |
| 每 7 天可注册的 App ID | 10 个 |
| 可安装设备 | 本人设备，最多 3 台 |
| 需要重签 | 是，每次过期都要重走 Sideloadly |

付费开发者账号（$99/年）可以把有效期延长到 1 年，并支持 Ad Hoc 分发给最多 100 台已登记 UDID 的设备。若要长期稳定使用，建议上付费账号 + Ad Hoc，或走 TestFlight。

---

## 四、常见报错对照

| 报错 | 原因 | 处理 |
| --- | --- | --- |
| `Unable to verify app` / 打开闪退 | 证书未信任 | 设置 → 通用 → VPN与设备管理 → 信任 |
| `The maximum number of apps for free development profiles has been reached` | 免费账号 3 个 App 名额满了 | 删掉其他自签 App，或换 Apple ID |
| `Your device is not registered` | 设备未在该账号下登记 | 重新签名一次，让工具重新登记 UDID |
| `Provisioning profile doesn't include signing certificate` | 描述文件与证书不匹配 | 在 Sideloadly 里点刷新，重新生成 |
| `Unable to install ... A valid provisioning profile ... not found` | Bundle ID 被别人占用 | 在高级选项里改成唯一 Bundle ID |
| 装完第 7 天突然打不开 | 免费证书过期 | 重新用 Sideloadly 签一次（覆盖安装） |
| 编译阶段报 `No signing certificate` | 云端构建未禁用签名 | 确认构建命令带 `CODE_SIGNING_ALLOWED=NO`（工程里的脚本和 workflow 已带） |

---

## 五、合规提醒

- 自签只应用于**你自己开发、自己使用**的 App。用别人的企业证书批量分发、或购买所谓"企业签名"，违反 Apple 开发者协议，证书随时被吊销，且安装包存在被植入后门的风险——不建议。
- 本工程的 `Info.plist` 开启了 `NSAllowsArbitraryLoads`（测速需要访问第三方 HTTP 测速节点）。自签自用没问题；若将来上架 App Store，审核时需要在备注里说明用途，否则可能被拒。
- 任何声称"永久免签名安装 iOS 应用"的方法都不成立，除非越狱或利用已被修复的系统漏洞。

---

## 六、本工程相关文件

| 文件 | 用途 |
| --- | --- |
| `ios/.github/workflows/build-unsigned-ipa.yml` | GitHub Actions 云端编译出未签名 IPA |
| `ios/scripts/build_unsigned_ipa.sh` | 在任意 Mac 上一条命令产出未签名 IPA |
| `ios/NET_SPEED_PRO.xcodeproj` | Xcode 工程本体 |
| `ios/iOS构建与签名安装说明.md` | 正式签名 / Archive / 导出 IPA / 各分发方式说明 |