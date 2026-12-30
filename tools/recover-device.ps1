# Wait for the phone to show up on USB, in either adb or fastboot mode, and
# normalise it to the loader (fastboot with product xnuloader).
#
# After `oem run` the loader returns control and USB can stay dead for a while;
# restarting the adb server is what usually brings the Android side back.
param(
    [string]$Adb = 'D:\android-toolchain\platform-tools\adb.exe',
    [string]$Fb = 'D:\android-toolchain\platform-tools\fastboot.exe',
    [string]$FbWrap = 'tools\fb.ps1',
    [string]$Resident = 'dist\resident-manet-usb.img',
    [int]$Tries = 24
)
$ErrorActionPreference = 'Continue'

function Test-Adb {
    $out = & $Adb devices 2>&1 | Select-Object -Skip 1 | Where-Object { $_ -match '\sdevice$' }
    return [bool]$out
}
function Test-Fb {
    $out = & powershell -ExecutionPolicy Bypass -File $FbWrap -TimeoutMs 20000 devices 2>&1
    return ($out -match 'fastboot')
}

for ($i = 1; $i -le $Tries; $i++) {
    if (Test-Fb) { Write-Host "fastboot ready (try $i)"; return 'fastboot' }
    if (Test-Adb) {
        Write-Host "adb ready (try $i); rebooting to bootloader"
        & $Adb reboot bootloader 2>&1 | Out-Null
        Start-Sleep 28
        if (Test-Fb) { Write-Host 'fastboot ready'; return 'fastboot' }
    } else {
        Write-Host "no device (try $i); cycling adb server"
        & $Adb kill-server 2>&1 | Out-Null
        Start-Sleep 2
        & $Adb start-server 2>&1 | Out-Null
        Start-Sleep 6
    }
}
Write-Host 'device did not appear'
return $null
