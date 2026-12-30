param(
    [string]$Image = 'D:\ios\work\system27-var47.apfs',
    [string]$Payload = 'dist\payload-190c.bin',
    [string]$Log = 'dist\xnu-var47d.log',
    [int]$MaxWait = 360
)
$ErrorActionPreference = 'Continue'
$w = 'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
Set-Location $w
$adb = 'D:\android-toolchain\platform-tools\adb.exe'
$fbd = 'D:\android-toolchain\platform-tools\fastboot.exe'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
function Invoke-Fb {
    param([string[]]$FbArgs, [int]$Timeout = 30000)
    return (& powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs $Timeout @FbArgs 2>&1 | Out-String)
}
function FbDevs { (& $fbd devices 2>$null | Out-String) }

if (Test-Path $Log) { Remove-Item $Log -Force }
Say ("image " + $Image + " payload " + $Payload)

# 1. device must be in Android; reboot to bootloader
$alive = $false
for ($i = 0; $i -lt 15; $i++) {
    $a = & $adb devices 2>$null | Out-String
    if ($a -match 'device\s') { $alive = $true; break }
    Start-Sleep -Seconds 3
}
Say ("adb online: $alive")
if (-not $alive) { Say 'adb not online; stop'; exit 1 }
& $adb reboot bootloader 2>&1 | Out-Null
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 3
    if ((FbDevs) -match 'fastboot') { $ok = $true; break }
}
Say ("fastboot online after reboot: $ok")
if (-not $ok) { Say 'fastboot never came online; stop'; exit 1 }

# 2. boot the resident loader; confirm product xnuloader
$prodOk = $false
for ($r = 0; $r -lt 3; $r++) {
    $b = Invoke-Fb -Timeout 180000 @('boot', 'dist\resident-manet-usb.img')
    Say ("boot resident #{0}: {1}" -f $r, ($b.Trim() -replace '\s+', ' '))
    Start-Sleep -Seconds 20
    $prod = Invoke-Fb -Timeout 30000 @('getvar', 'product')
    Say ("product: " + ($prod.Trim() -replace '\s+', ' '))
    if ($prod -match 'xnuloader') { $prodOk = $true; break }
}
if (-not $prodOk) { Say 'not at xnuloader; stop'; exit 2 }

# 3. upload payload to RAM via flash payloadtest (Writing fails 'unknown command' is normal)
$p = Invoke-Fb -Timeout 60000 @('flash', 'payloadtest', $Payload)
Say ("upload payload: " + ($p.Trim() -replace '\s+', ' ').Substring(0, [Math]::Min(160, ($p.Trim() -replace '\s+', ' ').Length)))
if ($p -notmatch "Sending 'payloadtest'") { Say 'payload upload did not start; stop'; exit 3 }

# 4. ramdisk + stage image
$null = Invoke-Fb -Timeout 60000 @('oem', 'ramdisk')
$sw = [Diagnostics.Stopwatch]::StartNew()
$st = & powershell -ExecutionPolicy Bypass -File tools\stage-chunked.ps1 -Image $Image -Fb $fbd 2>&1 | Select-Object -Last 1 | Out-String
$sw.Stop()
Say ("stage: " + ($st.Trim() -replace '\s+', ' ') + ("  (" + [math]::Round($sw.Elapsed.TotalSeconds) + "s)"))
if ($st -notmatch 'staged (\d+) bytes') { Say 'staging failed; stop'; exit 4 }

# 5. run kernel
$r = Invoke-Fb -Timeout 60000 @('oem', 'run')
Say ("oem run: " + ($r.Trim() -replace '\s+', ' '))
$t0 = Get-Date
$got = $false
for ($i = 1; $i -le [int]($MaxWait / 6); $i++) {
    Start-Sleep -Seconds 6
    $el = [int]((Get-Date) - $t0).TotalSeconds
    $res = (Invoke-Fb -Timeout 20000 @('getvar', 'result') -replace "`r?`n", ' ').Trim()
    $short = ($res -replace '\s+', ' ')
    if ($short.Length -gt 110) { $short = $short.Substring(0, 110) }
    Write-Host ("poll {0,3} {1,4}s  {2}" -f $i, $el, $short)
    if ($res -match 'result: returned') {
        Say ('RESULT RETURNED -> get_staged immediately')
        $g = Invoke-Fb -Timeout 90000 @('get_staged', $Log)
        $bytes = 0
        if (Test-Path $Log) { $bytes = (Get-Item $Log).Length }
        Say ("get_staged: " + ($g.Trim() -replace '\s+', ' ') + " | file " + $bytes + " bytes")
        $got = $true
        break
    }
    if ((FbDevs) -notmatch 'fastboot') { Say 'device left fastboot; stop polling'; break }
}
if (-not $got) {
    $bytes = 0
    if (Test-Path $Log) { $bytes = (Get-Item $Log).Length }
    Say ("NO LOG CAPTURED (" + $bytes + " bytes)")
    exit 5
}
Say 'done'
