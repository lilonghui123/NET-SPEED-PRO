param(
    [string]$OutFile = "screenshot.png",
    [string]$WorkDir = "C:\Users\Administrator\Doubao\chats\2026-12-05\new-chat-24\NET_SPEED_PRO_V1.0\src",
    [int]$Wait = 9
)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public class Win32 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
'@
$proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*NET SPEED PRO*" } | Select-Object -First 1
if (-not $proc) {
    $p = Start-Process python -ArgumentList "main.py" -WorkingDirectory $WorkDir -PassThru
    Write-Output "started pid=$($p.Id)"
    Start-Sleep -Seconds $Wait
    $proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue
}
if ($proc) {
    $h = $proc.MainWindowHandle
    [Win32]::ShowWindow($h, 3) | Out-Null
    [Win32]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 1800
    $r = New-Object Win32+RECT
    [Win32]::GetWindowRect($h, [ref]$r) | Out-Null
    Write-Output "handle=$h rect=$($r.Left),$($r.Top),$($r.Right),$($r.Bottom)"
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    if ($w -le 0) { $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $r.Left = $b.X; $r.Top = $b.Y; $w = $b.Width; $hh = $b.Height }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size $w, $hh))
    $bmp.Save($OutFile, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Output "saved $OutFile (${w}x${hh})"
} else {
    Write-Output "window not found"
}