# IPA 打包要求与签名兼容性说明

## 一、先明确一件事：没有"某平台专用 IPA"

所有 iOS 签名方式吃的是同一种东西：**一个未签名、arm64、真机（iphoneos）构建的 `.ipa`**。所谓"全能签版""轻松签版""AltStore 版"在文件层面没有区别，差别只在：
- 用哪张证书签
- Bundle ID 是否被改
- 描述文件里包含哪些设备 UDID

所以做完这件事只需要保证一件事：**产出一个"干净"的标准 IPA**。本工程已按这个标准收紧配置。

## 二、签名前必须满足的 6 个条件（本工程已全部满足）

| 条件 | 要求 | 本工程状态 |
| --- | --- | --- |
| 架构 | 只含 `arm64`，不能有模拟器切片（x86_64 / i386） | Release 已锁定 `ARCHS = arm64`、`ONLY_ACTIVE_ARCH = NO` |
| 平台 | `SUPPORTED_PLATFORMS = iphoneos`，不能是模拟器构建 | 已设置 |
| 签名 | 完全未签名（`CODE_SIGNING_ALLOWED=NO`），不能带半截签名 | 构建脚本与 workflow 均已禁用签名 |
| 结构 | `Payload/NET_SPEED_PRO.app` 的 zip | 脚本自动按此结构打包 |
| 扩展 | 不含 App Extension / Watch App / Widget | 工程只有单 target，无扩展 |
| 权限 | 不依赖特殊 entitlement（推送、iCloud、App Groups、Associated Domains） | 均未使用；已移除无用的 `UIBackgroundModes` |
| 最低系统 | 不高于目标设备系统 | iOS 16.0，实测设备需 iOS 16+ |
| Bundle ID | 可被签名方覆盖 | `com.netspeedpro.app`，签名时按需改 |

## 三、怎么产出这个包

**方式一：GitHub Actions（本机无 Mac 时用这个）**

1. 把 `ios/` 目录当作仓库根推上去（`.github/workflows/build-unsigned-ipa.yml` 在其中）。
2. Actions → `Build Unsigned IPA` → Run workflow。
3. 构建日志里会打印架构、Bundle ID、最低系统和签名状态，四项都对才继续。
4. 下载 artifact，解压得到 `NET_SPEED_PRO-unsigned.ipa`。

**方式二：任意 Mac**

```bash
cd ios
bash scripts/build_unsigned_ipa.sh
```

脚本会自己校验架构（非 arm64 直接报错退出）、打印 Bundle ID 与 MinimumOSVersion，最后输出 IPA 与包内结构。

## 四、拿到 IPA 后如何验证它是"可签"的

在 Mac 上（或装了 `lipo`/`plutil` 的环境）：

```bash
unzip -l NET_SPEED_PRO-unsigned.ipa | head          # 应看到 Payload/NET_SPEED_PRO.app/...
unzip -o NET_SPEED_PRO-unsigned.ipa -d /tmp/chk
lipo -archs /tmp/chk/Payload/NET_SPEED_PRO.app/NET_SPEED_PRO   # 只应输出 arm64
plutil -p /tmp/chk/Payload/NET_SPEED_PRO.app/Info.plist | grep -E "CFBundleIdentifier|MinimumOSVersion"
codesign -dv /tmp/chk/Payload/NET_SPEED_PRO.app 2>&1 | head -3 # 应提示 code object is not signed
```

四项全对，这个包对任何签名方式都是可签的。

## 五、关于第三方签名平台（如实说明，不提供操作指导）

- 这类平台用的是**运营方持有的企业证书**，签出来的 App 挂在别人证书下，证书被苹果吊销后 App 立刻无法打开，且无法通过"重新信任"恢复，只能换平台或改走别的路。
- 多数平台会要求登录 Apple ID 或安装描述文件（可能是 MDM 配置），存在账号与设备管理权限外流的风险。
- IPA 经过对方服务器中转，存在被重打包注入的可能。
- 这些行为违反 Apple 开发者协议，属于平台与 Apple 之间的问题，与本工程无关；本工程只保证产出一个标准、干净的未签名包，不对任何签名渠道做背书。

自己用的话，免费 Apple ID 自签（7 天重签一次）与这个包完全兼容，流程见 `iOS自签安装指南.md`；要长期稳定，走 $99/年开发者账号的 Ad Hoc（1 年，100 台设备）或 TestFlight（每构建 90 天）。

## 六、重新签名不需要重新编译

未签名 IPA 不会过期，过期的只是证书。把 `NET_SPEED_PRO-unsigned.ipa` 存好（建议 `D:\NET_SPEED_PRO\ipa\`），之后每次续签只是拿它再签一遍，覆盖安装即可，App 内的测速历史（SQLite）会保留。