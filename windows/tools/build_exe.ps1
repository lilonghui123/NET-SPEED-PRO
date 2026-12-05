param(
    [string]$Root = "C:\Users\Administrator\Doubao\chats\2026-12-05\new-chat-24\NET_SPEED_PRO_V1.0"
)
$ErrorActionPreference = "Stop"
Set-Location $Root
Write-Host "== 清理旧构建 =="
Remove-Item -Recurse -Force "build", "dist" -ErrorAction SilentlyContinue

Write-Host "== PyInstaller 打包 =="
python -m PyInstaller `
  --noconfirm --clean --windowed `
  --name "NET SPEED PRO" `
  --icon "src\assets\icon.ico" `
  --add-data "src\assets;assets" `
  --collect-submodules pyqtgraph `
  --hidden-import PySide6.QtOpenGL `
  --hidden-import PySide6.QtOpenGLWidgets `
  --hidden-import PySide6.QtSvg `
  --hidden-import PySide6.QtPrintSupport `
  --exclude-module PySide6.QtWebEngineCore `
  --exclude-module PySide6.QtWebEngineWidgets `
  --exclude-module PySide6.QtWebEngineQuick `
  --exclude-module PySide6.QtQuick `
  --exclude-module PySide6.QtQuick3D `
  --exclude-module PySide6.Qt3DCore `
  --exclude-module PySide6.QtMultimedia `
  --exclude-module PySide6.QtMultimediaWidgets `
  --exclude-module PySide6.QtPdf `
  --exclude-module PySide6.QtPdfWidgets `
  --exclude-module PySide6.QtCharts `
  --exclude-module PySide6.QtDataVisualization `
  --exclude-module PySide6.QtBluetooth `
  --exclude-module PySide6.QtDesigner `
  --exclude-module tkinter `
  "src\main.py"

Write-Host "== 复制说明文档 =="
$dist = Join-Path $Root "dist\NET SPEED PRO"
Copy-Item "README.md" $dist -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path "$dist\docs" | Out-Null
Copy-Item "docs\使用说明.html" "$dist\docs\" -ErrorAction SilentlyContinue

Write-Host "== 产物 =="
Get-ChildItem $dist | Select-Object Name, Length | Format-Table
$size = (Get-ChildItem $dist -Recurse -File | Measure-Object -Property Length -Sum).Sum
Write-Host ("总大小: {0:N1} MB" -f ($size / 1MB))
