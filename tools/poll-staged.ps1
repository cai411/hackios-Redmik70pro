param(
    [string]$Image = 'D:\ios\work\system27-var47.apfs',
    [string]$Payload = 'dist\payload-190v47.bin',
    [string]$Log = 'dist\xnu-var47b.log',
    [int]$MaxWait = 360
)
$ErrorActionPreference = 'Continue'
$w = 'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
Set-Location $w
$fb = 'D:\android-toolchain\platform-tools\fastboot.exe'

function Invoke-Fb { param([string[]]$FbArgs, [int]$Timeout=15000) & powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs $Timeout @FbArgs 2>&1 | Out-String }
function FbOnline { & $fb devices 2>$null | Select-String 'fastboot' | ForEach-Object { ($_ -split '\s+')[0] } }

Write-Host "[$(Get-Date -Format HH:mm:ss)] flash payloadtest"
$r = Invoke-Fb -Timeout 60000 @('flash','payloadtest',$Payload)
Write-Host $r.Trim()
if ($r -notmatch "Writing 'payloadtest' .*OKAY") { Write-Host 'payload flash FAILED'; exit 1 }

Write-Host "[$(Get-Date -Format HH:mm:ss)] oem ramdisk"
$null = Invoke-Fb -Timeout 60000 @('oem','ramdisk')

Write-Host "[$(Get-Date -Format HH:mm:ss)] stage"
$s = & powershell -ExecutionPolicy Bypass -File tools\stage-chunked.ps1 -Image $Image -Fb $fb 2>&1 | Select-Object -Last 1 | Out-String
Write-Host $s.Trim()
if ($s -notmatch 'staged (\d+) bytes') { Write-Host 'staging failed'; exit 1 }

Write-Host "[$(Get-Date -Format HH:mm:ss)] oem run"
$null = Invoke-Fb -Timeout 30000 @('oem','run')

# Poll: pull staged log repeatedly while device is still in fastboot.
Write-Host "[$(Get-Date -Format HH:mm:ss)] polling fastboot, pulling staged log"
$t0 = Get-Date
$lastSize = 0
$pulled = $false
while (((Get-Date) - $t0).TotalSeconds -lt $MaxWait) {
    Start-Sleep -Seconds 5
    $dev = FbOnline
    if (-not $dev) {
        Write-Host "[$(Get-Date -Format HH:mm:ss)] device left fastboot (Android); stopping poll"
        break
    }
    $g = Invoke-Fb -Timeout 20000 @('get_staged',$Log)
    if ($g -match 'staged log' -or $g -match 'OKAY' -or $g -match 'Sending') {
        if (Test-Path $Log) {
            $cur = (Get-Item $Log).Length
            if ($cur -ge $lastSize) {
                $lastSize = $cur
                $pulled = $true
                Write-Host "[$(Get-Date -Format HH:mm:ss)] pulled $cur bytes (dev $dev)"
            }
        }
    }
}

if ($pulled) { Write-Host "[$(Get-Date -Format HH:mm:ss)] log at $Log = $lastSize bytes" }
else { Write-Host "[$(Get-Date -Format HH:mm:ss)] NO LOG PULLED" }
