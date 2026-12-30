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

# 5. run kernel, then stay QUIET (no USB traffic at all) until the kernel has
#    had its whole loader_return_after budget; the loader only answers one
#    command at a time, so any getvar during the run can wedge the USB channel
#    that get_staged needs afterwards.
$r = Invoke-Fb -Timeout 60000 @('oem', 'run')
Say ("oem run: " + ($r.Trim() -replace '\s+', ' '))
$t0 = Get-Date
$quiet = 0
if ($env:VAR47_QUIET) { $quiet = [int]$env:VAR47_QUIET }
Say ("quiet wait " + $quiet + " s (no USB commands)")
Start-Sleep -Seconds $quiet
$el = [int]((Get-Date) - $t0).TotalSeconds
Say ("quiet wait over at +" + $el + "s; now get_staged")

$g = Invoke-Fb -Timeout 120000 @('get_staged', $Log)
$bytes = 0
if (Test-Path $Log) { $bytes = (Get-Item $Log).Length }
Say ("get_staged#1: " + ($g.Trim() -replace '\s+', ' ').Substring(0, [Math]::Min(120, ($g.Trim() -replace '\s+', ' ').Length)) + " | file " + $bytes + " bytes")
if ($bytes -eq 0 -and (FbDevs) -match 'fastboot') {
    Start-Sleep -Seconds 5
    $g = Invoke-Fb -Timeout 120000 @('get_staged', $Log)
    if (Test-Path $Log) { $bytes = (Get-Item $Log).Length }
    Say ("get_staged#2: file " + $bytes + " bytes")
}
if ($bytes -eq 0 -and (FbDevs) -match 'fastboot') {
    $res = (Invoke-Fb -Timeout 20000 @('getvar', 'result') -replace "`r?`n", ' ').Trim()
    Say ("result after: " + ($res -replace '\s+', ' '))
}
if ($bytes -gt 0) {
    Say ("LOG OK " + $Log + " " + $bytes + " bytes")
    $rec = 'dist\rec-var48a-explore.bin'
    if (Test-Path $rec) { Remove-Item $rec -Force }
    $or = Invoke-Fb -Timeout 30000 @('oem', 'recording')
    Say ("oem recording: " + ($or.Trim() -replace '\s+', ' '))
    $gr = Invoke-Fb -Timeout 120000 @('get_staged', $rec)
    $rb = 0
    if (Test-Path $rec) { $rb = (Get-Item $rec).Length }
    Say ("recording get_staged: " + ($gr.Trim() -replace '\s+', ' ').Substring(0, [Math]::Min(140, ($gr.Trim() -replace '\s+', ' ').Length)) + " | file " + $rb + " bytes")
    Say 'done'; exit 0
}
Say ("NO LOG CAPTURED"); exit 5
