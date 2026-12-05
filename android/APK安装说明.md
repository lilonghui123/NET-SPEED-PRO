# NET SPEED PRO · Android APK 安装说明

## 一、文件信息

| 项目 | 内容 |
| --- | --- |
| 安装包 | `NET_SPEED_PRO.apk`（41.9 MB，签名发布版） |
| 包名 | `com.netspeedpro.app` |
| 版本 | 1.0（versionCode 1） |
| 最低系统 | Android 10（API 29） |
| 目标系统 | Android 14（API 34），实测运行于 Android 15 |
| 签名 | 自签证书 `CN=NET SPEED PRO`，SHA-256 `8b056f32…43a9`，有效期 10000 天 |
| 架构 | 通用（arm64-v8a / armeabi-v7a / x86_64 均可运行，无本地 .so） |

## 二、安装方式

**方式一：手机直接安装**

1. 把 `NET SPEED_PRO.apk` 传到手机（微信文件传输、数据线、网盘均可）。
2. 点击 APK，系统提示"未知来源应用"，前往设置允许该来源安装。
3. 安装完成后桌面出现 **NET SPEED PRO** 图标。

**方式二：adb 安装**

```bash
adb install -r NET_SPEED_PRO.apk
adb shell pm grant com.netspeedpro.app android.permission.POST_NOTIFICATIONS
```

**关于"应用未安装 / 解析包错误"的处理**

- 若手机上已装过其他签名的同包名版本，先 `adb uninstall com.netspeedpro.app` 再装。
- 请勿用压缩软件改写 APK 内容，会破坏 v2 签名。

## 三、首次启动

1. 首次启动会请求「通知」权限，用于测速完成提醒（Android 13+ 必须授权，否则只有前台通知）。
2. 首页顶部右侧显示当前网络类型（WiFi / 5G / 4G）。
3. 点「开始测速」即可。

## 四、权限说明

| 权限 | 用途 |
| --- | --- |
| INTERNET | 真实下载/上传数据传输 |
| ACCESS_NETWORK_STATE | 识别 WiFi / 移动数据 |
| FOREGROUND_SERVICE + FOREGROUND_SERVICE_DATA_SYNC | 后台测速（Android 10+ 限制下唯一可行方式） |
| POST_NOTIFICATIONS | 测速状态与完成通知 |
| WAKE_LOCK | 测速期间保持 CPU 唤醒 |

## 五、功能对照

- 一键测速、多线程下载/上传（1/2/4/8/16/32/64 线程，可自定义 1–64）
- 实时下载/上传速度、速度曲线、Ping、Jitter、丢包率
- 暂停 / 继续 / 停止，暂停期间不计入平均速度
- 测速历史（本地 SQLite），CSV 导出/分享
- 深色科技风 UI，横竖屏自适应，手机/平板通用
- 前台服务 + 完成通知，遵循 Android 后台运行限制

## 六、卸载

设置 → 应用 → NET SPEED PRO → 卸载；或 `adb uninstall com.netspeedpro.app`。
历史数据库随应用一起删除。