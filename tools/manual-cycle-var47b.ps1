param(
    [string]$Image = 'D:\ios\work\system27-var47.apfs',
    [string]$Payload = 'dist\payload-190v47.bin',
    [string]$Log = 'dist\xnu-var47b.log',
    [int]$Wait = 250
)
$ErrorActionPreference = 'Continue'
$w = 'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
Set-Location $w
function Invoke-Fb { param([string[]]$FbArgs) & powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs 240000 @FbArgs 2>&1 | Out-String }

Write-Host "[$(Get-Date -Format HH:mm:ss)] flash payloadtest"
$r = Invoke-Fb @('flash','payloadtest',$Payload)
Write-Host $r.Trim()
if ($r -notmatch "Sending 'payloadtest' .*OKAY") { Write-Host 'payload upload failed'; exit 1 }

Write-Host "[$(Get-Date -Format HH:mm:ss)] oem ramdisk"
$null = Invoke-Fb @('oem','ramdisk')

Write-Host "[$(Get-Date -Format HH:mm:ss)] stage"
$s = & powershell -ExecutionPolicy Bypass -File tools\stage-chunked.ps1 -Image $Image -Fb 'D:\android-toolchain\platform-tools\fastboot.exe' 2>&1 | Select-Object -Last 1 | Out-String
Write-Host $s.Trim()
if ($s -notmatch 'staged (\d+) bytes') { Write-Host 'staging failed'; exit 1 }

Write-Host "[$(Get-Date -Format HH:mm:ss)] oem run"
$null = Invoke-Fb @('oem','run')
Write-Host "[$(Get-Date -Format HH:mm:ss)] sleeping $Wait s for boot"
Start-Sleep -Seconds $Wait

Write-Host "[$(Get-Date -Format HH:mm:ss)] get_staged (pull log before device leaves fastboot)"
$g = Invoke-Fb @('get_staged',$Log)
Write-Host $g.Trim()
if (Test-Path $Log) { Write-Host "log $Log $((Get-Item $Log).Length) bytes" } else { Write-Host 'log NOT PULLED' }

# optional: try result quickly (non-blocking)
Write-Host "[$(Get-Date -Format HH:mm:ss)] getvar result"
$res = Invoke-Fb @('getvar','result')
Write-Host $res.Trim()
