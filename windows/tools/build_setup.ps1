param(
    [string]$Root = "C:\Users\Administrator\Doubao\chats\2026-12-05\new-chat-24\NET_SPEED_PRO_V1.0"
)
$ErrorActionPreference = "Stop"
Set-Location $Root

$app = Join-Path $Root "dist\NET SPEED PRO"
if (-not (Test-Path (Join-Path $app "NET SPEED PRO.exe"))) {
    throw "app folder not found, run tools\build_exe.ps1 first"
}

Write-Host "== copy docs into app folder =="
Copy-Item "README.md" $app -Force
New-Item -ItemType Directory -Force -Path "$app\docs" | Out-Null
Copy-Item "docs\*.html" "$app\docs\" -Force
Copy-Item "docs\screenshots" "$app\docs\screenshots" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "== build payload.zip =="
python tools\mk_payload.py

Write-Host "== build setup exe =="
python -m PyInstaller `
  --noconfirm --clean --onefile --windowed `
  --name "NET_SPEED_PRO_V1.0_Setup" `
  --icon "src\assets\icon.ico" `
  --add-data "installer\payload.zip;." `
  --add-data "installer\uninstall.bat.tpl;." `
  --add-data "installer\uninstall.vbs.tpl;." `
  --add-data "src\assets\icon.ico;." `
  --add-data "src\assets\logo.png;." `
  --exclude-module tkinter `
  --exclude-module numpy `
  --exclude-module PySide6.QtWebEngineCore `
  --exclude-module PySide6.QtQuick `
  --exclude-module PySide6.QtPdf `
  "installer\setup.py"

$setup = Join-Path $Root "dist\NET_SPEED_PRO_V1.0_Setup.exe"
if (Test-Path $setup) {
    $mb = (Get-Item $setup).Length / 1MB
    Write-Host ("setup.exe = {0:N1} MB" -f $mb)
} else {
    throw "setup build failed"
}