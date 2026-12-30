param(
    [string]$Image = 'D:\ios\work\system27-var47.apfs',
    [string]$Payload = 'dist\payload-190c.bin',
    [string]$Log = 'dist\xnu-var47c2.log',
    [int]$PollSecs = 10,
    [int]$MaxPolls = 50
)
$ErrorActionPreference = 'Continue'
$w = 'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
Set-Location $w
$adb = 'D:\android-toolchain\platform-tools\adb.exe'
$fbd = 'D:\android-toolchain\platform-tools\fastboot.exe'
function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
function Invoke-Fb { param([string[]]$FbArgs, [int]$Timeout=20000) (& powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs $Timeout @FbArgs 2>&1 | Out-String) }

if (Test-Path $Log) { if ((Get-Item $Log).Length -eq 0) { Remove-Item $Log } }

$devs = & $fbd devices 2>$null | Out-String
if ($devs -notmatch 'fastboot') {
    Say 'adb reboot bootloader'
    $ra = & $adb reboot bootloader 2>&1 | Out-String
    Say ("reboot: " + $ra.Trim())
    $ok = $false
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 3
        $devs = & $fbd devices 2>$null | Out-String
        if ($devs -match 'fastboot') { $ok = $true; break }
    }
    Say ("fastboot online: $ok")
    if (-not $ok) { Say 'fastboot never came online'; exit 1 }
}

Say 'fastboot boot resident'
$b = Invoke-Fb -Timeout 180000 @('boot','dist\resident-manet-usb.img')
Say ($b.Trim() -replace '\s+',' ')
Start-Sleep -Seconds 20
$prod = Invoke-Fb -Timeout 30000 @('getvar','product')
Say ("product: " + ($prod.Trim() -replace '\s+',' '))
if ($prod -notmatch 'xnuloader') {
    Say 'resident not at loader; retry boot once'
    $b = Invoke-Fb -Timeout 180000 @('boot','dist\resident-manet-usb.img')
    Say ($b.Trim() -replace '\s+',' ')
    Start-Sleep -Seconds 20
    $prod = Invoke-Fb -Timeout 30000 @('getvar','product')
    Say ("product(2): " + ($prod.Trim() -replace '\s+',' '))
    if ($prod -notmatch 'xnuloader') { Say 'not at xnuloader; stop'; exit 2 }
}

Say 'run-poll'
& powershell -ExecutionPolicy Bypass -File tools\run-poll.ps1 -Image $Image -Payload $Payload -Log $Log -PollSecs $PollSecs -MaxPolls $MaxPolls 2>&1 | Out-Host
Say 'done'
