param(
    [Parameter(Mandatory=$true)][string]$Image,
    [Parameter(Mandatory=$true)][string]$Log,
    [string]$Payload = 'dist\payload-unsec1.bin',
    [int]$Wait = 100
)

$ErrorActionPreference = 'Continue'
$env:PATH = "D:\android-toolchain\platform-tools;$env:PATH"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Say 'adb reboot bootloader'
adb reboot bootloader 2>&1 | Out-Host
Start-Sleep -Seconds 30

Say 'fastboot boot resident'
powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs 180000 boot dist\resident-manet-usb.img 2>&1 | Out-Host
Start-Sleep -Seconds 18

$prod = powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs 30000 getvar product 2>&1
Say ("product: " + ($prod -join ' '))
if (($prod -join ' ') -notmatch 'xnuloader') {
    Say 'retry boot once'
    powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs 180000 boot dist\resident-manet-usb.img 2>&1 | Out-Host
    Start-Sleep -Seconds 18
    $prod = powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs 30000 getvar product 2>&1
    Say ("product(2): " + ($prod -join ' '))
}

Say "run-cycle image=$Image"
powershell -ExecutionPolicy Bypass -File tools\run-cycle.ps1 -Image $Image -Payload $Payload -Log $Log -Wait $Wait 2>&1 | Out-Host
Say 'done'
