# Put a payload and a root image into a running HakiOS loader, start the kernel,
# and pull the log back. Every trial on the phone is this one sequence.
#
#   tools\push-and-run.ps1                                  # the defaults below
#   tools\push-and-run.ps1 -Image ios27\system-min.apfs -Wait 60
#
# The phone must sit at the loader (fastboot getvar product says xnuloader).
# Nothing here writes a partition: the payload goes to PAYLOAD_BASE through the
# download phase of a flash to a name the loader does not know, and the image
# goes to the loader's resident ramdisk through `stage`.

param(
    [string]$Image   = "ios27\system-min.apfs",
    [string]$Payload = "dist\payload3.bin",
    [string]$Log     = "dist\xnu-last.log",
    [int]   $Wait    = 40,
    [string]$Fb      = "D:\android-toolchain\platform-tools\fastboot.exe"
)

$ErrorActionPreference = 'Continue'
$base = Split-Path -Parent $PSScriptRoot
Set-Location $base

function Invoke-Fb([string[]]$FbArgs) {
    $out = (& $Fb @FbArgs 2>&1 | Out-String)
    return ($out -replace '\s+', ' ').Trim()
}

$product = Invoke-Fb @('getvar', 'product')
if ($product -notmatch 'xnuloader') {
    "loader not there: $product"
    "  (plug it in, or flash the image with 'fastboot flash boot dist\haki-fb2.img' and reboot)"
    exit 1
}

"payload  $Payload ($((Get-Item $Payload).Length) bytes)"
"image    $Image ($((Get-Item $Image).Length) bytes)"

Invoke-Fb @('flash', 'payloadtest', $Payload) | Out-Null
$r = Invoke-Fb @('oem', 'ramdisk')
if ($r -notmatch 'OKAY') { "oem ramdisk: $r"; exit 1 }

$t0 = Get-Date
$r = Invoke-Fb @('stage', $Image)
"stage    $r  ($([int]((Get-Date) - $t0).TotalSeconds) s)"

$r = Invoke-Fb @('oem', 'run')
if ($r -notmatch 'OKAY') { "oem run: $r"; exit 1 }
"run      $r"

Start-Sleep -Seconds $Wait
"result   $(Invoke-Fb @('getvar', 'result'))"

Invoke-Fb @('oem', 'log') | Out-Null
Invoke-Fb @('oem', 'log') | Out-Null
Invoke-Fb @('get_staged', $Log) | Out-Null

if (Test-Path $Log) {
    "log      $Log ($((Get-Item $Log).Length) bytes)"
} else {
    "log      nothing came back"
}
