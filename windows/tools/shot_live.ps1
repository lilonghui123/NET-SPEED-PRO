param(
    [string]$Exe,
    [string]$Dir,
    [string]$OutLive,
    [string]$OutResult,
    [int]$LiveAfter = 10,
    [int]$ResultAfter = 40
)
$ErrorActionPreference = "Stop"
$sig = @'
using System;
using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
'@
Add-Type -TypeDefinition $sig -ReferencedAssemblies System.Drawing

function Grab([IntPtr]$h, [string]$path) {
    $r = New-Object W2+RECT
    [void][W2]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
    if ($w -le 0 -or $ht -le 0) { Write-Host "bad rect"; return }
    $bmp = New-Object System.Drawing.Bitmap($w, $ht)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    [void][W2]::PrintWindow($h, $hdc, 2)
    $g.ReleaseHdc($hdc); $g.Dispose()
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    Write-Host "saved $path ($w x $ht)"
}

Get-Process "NET SPEED PRO" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800
$p = Start-Process -FilePath $Exe -WorkingDirectory $Dir -PassThru
Start-Sleep -Seconds 8
$p.Refresh()
$h = $p.MainWindowHandle
Write-Host "hwnd=$h"
[void][W2]::ShowWindow($h, 9)
[void][W2]::SetForegroundWindow($h)
Start-Sleep -Milliseconds 700
$wsh = New-Object -ComObject WScript.Shell
[void]$wsh.AppActivate($p.Id)
Start-Sleep -Milliseconds 400
$wsh.SendKeys("{F5}")
Start-Sleep -Seconds $LiveAfter
Grab $h $OutLive
Start-Sleep -Seconds $ResultAfter
Grab $h $OutResult
Write-Host "pid=$($p.Id)"