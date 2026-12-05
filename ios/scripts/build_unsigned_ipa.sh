#!/bin/bash
# 在 macOS 上把本工程编译成「标准未签名 .ipa」。
# 该包是签名前的通用形态：任何签名方式（Xcode 自动签名、Sideloadly 免费账号、
# 开发者账号 Ad Hoc、企业证书平台）都是拿这个包去签，不存在平台专用格式。
#
# 用法：bash scripts/build_unsigned_ipa.sh [输出目录]
set -e

cd "$(dirname "$0")/.."
PROJ="NET_SPEED_PRO.xcodeproj"
SCHEME="NET_SPEED_PRO"
OUT="${1:-build}"

rm -rf "$OUT/NET_SPEED_PRO.xcarchive" "$OUT/Payload" "$OUT/NET_SPEED_PRO-unsigned.ipa"
mkdir -p "$OUT"

echo "==> 1/5 编译归档（Release / arm64 / 禁用签名）"
xcodebuild \
  -project "$PROJ" \
  -scheme "$SCHEME" \
  -configuration Release \
  -sdk iphoneos \
  -destination 'generic/platform=iOS' \
  -archivePath "$OUT/NET_SPEED_PRO.xcarchive" \
  archive \
  ARCHS=arm64 \
  ONLY_ACTIVE_ARCH=NO \
  CODE_SIGNING_ALLOWED=NO \
  CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY="" \
  CODE_SIGN_ENTITLEMENTS=""

APP="$OUT/NET_SPEED_PRO.xcarchive/Products/Applications/NET_SPEED_PRO.app"
if [ ! -d "$APP" ]; then
  echo "!! 未找到构建产物：$APP"
  exit 1
fi

echo "==> 2/5 校验可执行文件架构"
ARCHS_FOUND=$(lipo -archs "$APP/NET_SPEED_PRO" 2>/dev/null || echo "unknown")
echo "    可执行文件架构：$ARCHS_FOUND"
case "$ARCHS_FOUND" in
  *arm64*) ;;
  *) echo "!! 不是 arm64 真机包，第三方签名无法安装"; exit 1 ;;
esac

echo "==> 3/5 校验 Bundle ID 与最低系统"
BUNDLE_ID=$(/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$APP/Info.plist" 2>/dev/null || echo "")
MIN_OS=$(/usr/libexec/PlistBuddy -c "Print :MinimumOSVersion" "$APP/Info.plist" 2>/dev/null || echo "")
echo "    Bundle ID：$BUNDLE_ID    MinimumOSVersion：$MIN_OS"

echo "==> 4/5 打包 Payload"
mkdir -p "$OUT/Payload"
cp -R "$APP" "$OUT/Payload/"

echo "==> 5/5 生成 ipa"
cd "$OUT"
zip -qry NET_SPEED_PRO-unsigned.ipa Payload
cd ..
SIZE=$(du -h "$OUT/NET_SPEED_PRO-unsigned.ipa" | cut -f1)
echo ""
echo "完成：$(pwd)/$OUT/NET_SPEED_PRO-unsigned.ipa（$SIZE）"
echo "包内结构：Payload/NET_SPEED_PRO.app"
echo "提示：这个 .ipa 未签名，任何签名方式都直接拿它签；重新签名不需要重新编译。"