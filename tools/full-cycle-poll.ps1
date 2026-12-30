param(
    [string]$Image = 'D:\ios\work\system27-var47.apfs',
    [string]$Payload = 'dist\payload-190v47.bin',
    [string]$Log = 'dist\xnu-var47b.log'
)
$ErrorActionPreference = 'Continue'
$w = 'C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
Set-Location $w
$fb = 'D:\android-toolchain\platform-tools\fastboot.exe'
$adb = 'D:\android-toolchain\platform-tools\adb.exe'

function Invoke-Fb {
    param([string[]]$FbArgs, [int]$TimeoutMs = 120000)
    $out = & powershell -ExecutionPolicy Bypass -File tools\fb.ps1 -TimeoutMs $TimeoutMs @FbArgs 2>&1 | Out-String
    return $out
}
function FbOnline {
    $d = & $fb devices 2>$null | Select-String 'fastboot'
    if ($d) { return ($d -split '\s+')[0] }
    return ''
}

# 1. if the device is already at the xnuloader, skip straight to flashing;
#    otherwise wait for Android, then into bootloader + boot resident.
$cur = & $fb devices 2>$null | Out-String
if ($cur -match 'fastboot') {
    Write-Host "[$(Get-Date -Format HH:mm:ss)] already in fastboot; skipping Android/boot steps"
} else {
    Write-Host "[$(Get-Date -Format HH:mm:ss)] waiting for Android (adb)"
    $adbReady = ''
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Seconds 3
        $a = & $adb devices 2>$null | Select-String 'device'
        if ($a) { $adbReady = ($a -split '\s+')[0]; break }
    }
    if (-not $adbReady) { Write-Host 'device never reached Android'; exit 1 }
    Write-Host "[$(Get-Date -Format HH:mm:ss)] Android up: $adbReady"

    Write-Host "[$(Get-Date -Format HH:mm:ss)] adb reboot bootloader"
    & $adb reboot bootloader 2>$null
    $fbReady = ''
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Seconds 3
        $fbReady = FbOnline
        if ($fbReady) { break }
    }
    if (-not $fbReady) { Write-Host 'fastboot never came online'; exit 1 }
    Write-Host "[$(Get-Date -Format HH:mm:ss)] fastboot online: $fbReady"

    $bootOk = $false
    for ($r = 0; $r -lt 4; $r++) {
        $bb = Invoke-Fb -TimeoutMs 120000 @('boot', 'dist\resident-manet-usb.img')
        $bt = $bb.Trim()
        Write-Host "[$(Get-Date -Format HH:mm:ss)] boot attempt $r : $bt"
        if ($bb -match 'Booting\s+OKAY') { $bootOk = $true; break }
        Start-Sleep -Seconds 8
    }
    if (-not $bootOk) { Write-Host 'boot resident failed'; exit 1 }

    Start-Sleep -Seconds 25
    $pv = Invoke-Fb -TimeoutMs 30000 @('getvar', 'product')
    Write-Host "[$(Get-Date -Format HH:mm:ss)] product: $($pv.Trim())"
}

# 4. flash payload — the payload lands in loader RAM during the Sending
# (download) phase; the loader answers the Writing step with 'unknown command',
# which is normal and expected (see tmp/pbc75.py, tmp/pbc91.py).
$fl = Invoke-Fb -TimeoutMs 60000 @('flash', 'payloadtest', $Payload)
Write-Host "[$(Get-Date -Format HH:mm:ss)] flash: $($fl.Trim())"
if ($fl -notmatch "Sending 'payloadtest' .*OKAY") { Write-Host 'payload upload failed'; exit 1 }
Write-Host 'payload uploaded (RAM)'

# 5. ramdisk + stage
$null = Invoke-Fb -TimeoutMs 60000 @('oem', 'ramdisk')
$st = & powershell -ExecutionPolicy Bypass -File tools\stage-chunked.ps1 -Image $Image -Fb $fb 2>&1 | Select-Object -Last 1 | Out-String
Write-Host "[$(Get-Date -Format HH:mm:ss)] stage: $($st.Trim())"
if ($st -notmatch 'staged (\d+) bytes') { Write-Host 'staging failed'; exit 1 }

# 6. run, then poll fastboot and pull staged log before the device leaves
$null = Invoke-Fb -TimeoutMs 30000 @('oem', 'run')
Write-Host "[$(Get-Date -Format HH:mm:ss)] oem run; polling fastboot for staged log"
$t0 = Get-Date
$lastSize = 0
$pulled = $false
while (((Get-Date) - $t0).TotalSeconds -lt 360) {
    Start-Sleep -Seconds 5
    if (-not (FbOnline)) {
        Write-Host "[$(Get-Date -Format HH:mm:ss)] device left fastboot; stop polling"
        break
    }
    $g = Invoke-Fb -TimeoutMs 20000 @('get_staged', $Log)
    if ($g -match 'OKAY|Sending|staged') {
        if (Test-Path $Log) {
            $cur = (Get-Item $Log).Length
            if ($cur -ge $lastSize) { $lastSize = $cur; $pulled = $true
                Write-Host "[$(Get-Date -Format HH:mm:ss)] pulled $cur bytes" }
        }
    }
}
if ($pulled) { Write-Host "[$(Get-Date -Format HH:mm:ss)] LOG OK: $Log = $lastSize bytes" }
else { Write-Host "[$(Get-Date -Format HH:mm:ss)] NO LOG PULLED" }
