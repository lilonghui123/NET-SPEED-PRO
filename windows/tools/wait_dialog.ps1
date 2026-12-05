param([string]$Out, [int]$TimeoutSec = 420)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$sig = @'
using System; using System.Text; using System.Runtime.InteropServices;
public class Cam2 {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  public struct RECT { public int Left, Top, Right, Bottom; }
  static IntPtr[] arr = new IntPtr[128]; static int cnt;
  public static IntPtr[] Wins(uint target) {
    cnt = 0; arr = new IntPtr[128];
    EnumWindows((h,l) => { uint pid; GetWindowThreadProcessId(h, out pid);
      if(pid==target && IsWindowVisible(h) && cnt<128){ arr[cnt++]=h; } return true; }, IntPtr.Zero);
    var o = new IntPtr[cnt]; Array.Copy(arr, o, cnt); return o;
  }
  public static string Title(IntPtr h) { var sb=new StringBuilder(256); GetWindowText(h, sb, 256); return sb.ToString(); }
}
'@
Add-Type -TypeDefinition $sig

function Grab([IntPtr]$h, [string]$path) {
    $r = New-Object Cam2+RECT
    [void][Cam2]::GetWindowRect($h, [ref]$r)
    $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
    if ($w -le 0 -or $ht -le 0) { return $false }
    $bmp = New-Object System.Drawing.Bitmap($w, $ht)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    [void][Cam2]::PrintWindow($h, $hdc, 2)
    $g.ReleaseHdc($hdc); $g.Dispose()
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    return $true
}

$proc = Get-Process "NET SPEED PRO" | Select-Object -First 1
$deadline = (Get-Date).AddSeconds($TimeoutSec)
$dialog = [IntPtr]::Zero
while ((Get-Date) -lt $deadline) {
    foreach ($h in [Cam2]::Wins([uint32]$proc.Id)) {
        $t = [Cam2]::Title($h)
        $r = New-Object Cam2+RECT
        [void][Cam2]::GetWindowRect($h, [ref]$r)
        $w = $r.Right - $r.Left
        if ($t -and $t -notlike "*V1.0.0*") { $dialog = $h; break }
        if ($w -gt 200 -and $w -lt 1400) { $dialog = $h; break }
    }
    if ($dialog -ne [IntPtr]::Zero) { break }
    Start-Sleep -Seconds 4
}

if ($dialog -ne [IntPtr]::Zero) {
    Start-Sleep -Milliseconds 1000
    [void](Grab $dialog $Out)
    Write-Host ("captured dialog: " + [Cam2]::Title($dialog))
} else {
    [void](Grab ([Cam2]::Wins([uint32]$proc.Id))[0] $Out)
    Write-Host "no dialog, captured main window"
}