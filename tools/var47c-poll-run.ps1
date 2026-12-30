param(
    [string]$Image = 'D:\ios\work\system27-var47.apfs',
    [string]$Payload = 'dist\payload-190c.bin',
    [string]$Log = 'dist\xnu-var47c.log',
    [int]$MaxWait = 300
)
$ErrorActionPreference = 'Continue'
$w = 'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
Set-Location $w
$adb = 'D:\android-toolchain\platform-tools\adb.exe'
function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
function Invoke-Fb { param([string[]]$FbArgs, [int]$Timeout=20000) & powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs $Timeout @FbArgs 2>&1 | Out-String }

if (Test-Path $Log) { $n = (Get-Item $Log).Length; if ($n -eq 0) { Remove-Item $Log } }

Say 'adb reboot bootloader'
& $adb reboot bootloader 2>&1 | Out-Host
Start-Sleep -Seconds 28

Say 'fastboot boot resident'
$b = Invoke-Fb -Timeout 180000 @('boot','dist\resident-manet-usb.img')
Say ($b.Trim())
Start-Sleep -Seconds 18

$prod = Invoke-Fb -Timeout 30000 @('getvar','product')
Say ("product: " + $prod.Trim())
if ($prod -notmatch 'xnuloader') {
    Say 'retry boot resident once'
    $b = Invoke-Fb -Timeout 180000 @('boot','dist\resident-manet-usb.img')
    Say ($b.Trim())
    Start-Sleep -Seconds 18
    $prod = Invoke-Fb -Timeout 30000 @('getvar','product')
    Say ("product(2): " + $prod.Trim())
}

Say 'poll-staged'
& powershell -ExecutionPolicy Bypass -File tools\poll-staged.ps1 -Image $Image -Payload $Payload -Log $Log -MaxWait $MaxWait 2>&1 | Out-Host
Say 'done'
