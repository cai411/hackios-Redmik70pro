param(
    [Parameter(Mandatory = $true)][string]$Image,
    [string]$Payload = 'dist\payload-unsec1.bin',
    [string]$Log = 'dist\xnu-run.log',
    [string]$Fb = 'D:\android-toolchain\platform-tools\fastboot.exe',
    [int]$Wait = 96,
    [string]$Adb = 'D:\android-toolchain\platform-tools\adb.exe',
    [string]$Resident = 'dist\resident-manet-usb.img',
    [string]$Stage = 'tools\stage-chunked.ps1',
    [string]$FbWrap = 'tools\fb.ps1'
)

$ErrorActionPreference = 'Continue'

function Invoke-Fb {
    param([string[]]$FbArgs)
    $out = & powershell -ExecutionPolicy Bypass -File $FbWrap -TimeoutMs 240000 @FbArgs 2>&1 | Out-String
    return $out
}

Write-Host ("image   " + $Image)
Write-Host ("payload " + $Payload)

# 1. the payload goes to PAYLOAD_BASE through the download phase of flash payloadtest
$r = Invoke-Fb @('flash', 'payloadtest', $Payload)
if ($r -notmatch "Sending 'payloadtest' .*OKAY") { Write-Host "payload upload failed: $r"; exit 1 }
Write-Host 'payload uploaded'

# 2. ramdisk request, image staging, run
$null = Invoke-Fb @('oem', 'ramdisk')
$s = & powershell -ExecutionPolicy Bypass -File $Stage -Image $Image -Fb $Fb 2>&1 | Select-Object -Last 1 | Out-String
Write-Host ("stage   " + $s.Trim())
if ($s -notmatch 'staged (\d+) bytes') { Write-Host 'staging failed'; exit 1 }

$null = Invoke-Fb @('oem', 'run')
Start-Sleep -Seconds $Wait

$res = ''
for ($i = 0; $i -lt 4; $i++) {
    $res = (Invoke-Fb @('getvar', 'result') -replace "`r?`n", ' ').Trim()
    if ($res -match 'result: returned') { break }
    Start-Sleep -Seconds 8
}
Write-Host ("result  " + $res)

$g = Invoke-Fb @('get_staged', $Log)
Write-Host ("log     " + $Log + " " + (Get-Item $Log).Length + " bytes")
