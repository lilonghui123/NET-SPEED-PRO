param([string]$Exe, [string]$Dir, [string]$OutLive, [string]$OutResult)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

function Shot([string]$path) {
    $b = [System.Windows.Forms.SystemInformation]::VirtualScreen
    $bmp = New-Object System.Drawing.Bitmap($b.Width, $b.Height)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
    $g.Dispose()
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    Write-Host "saved $path"
}

$p = Start-Process -FilePath $Exe -WorkingDirectory $Dir -PassThru
Start-Sleep -Seconds 7
$wsh = New-Object -ComObject WScript.Shell
[void]$wsh.AppActivate($p.Id)
Start-Sleep -Milliseconds 500
$wsh.SendKeys("{F5}")
Start-Sleep -Seconds 9
Shot $OutLive
Start-Sleep -Seconds 34
Shot $OutResult
Write-Host "pid=$($p.Id)"