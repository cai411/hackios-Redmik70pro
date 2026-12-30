param(
    [Parameter(Mandatory = $true)][string]$Image,
    [Parameter(Mandatory = $true)][string]$Payload,
    [Parameter(Mandatory = $true)][string]$Log,
    [int]$PollSecs = 15,
    [int]$MaxPolls = 60,
    [string]$FbWrap = 'tools\fb.ps1',
    [string]$Stage = 'tools\stage-chunked.ps1',
    [string]$Fb = 'D:\android-toolchain\platform-tools\fastboot.exe'
)

$ErrorActionPreference = 'Continue'

function Fb {
    param([string[]]$FbArgs, [int]$Timeout = 120000)
    return (& powershell -ExecutionPolicy Bypass -File $FbWrap -TimeoutMs $Timeout @FbArgs 2>&1 | Out-String)
}

Write-Host ("image   " + $Image)

$r = Fb @('flash', 'payloadtest', $Payload) 240000
if ($r -notmatch "Sending 'payloadtest' .*OKAY") { Write-Host "payload upload failed: $r"; exit 1 }
Write-Host 'payload uploaded'

$null = Fb @('oem', 'ramdisk')
$s = (& powershell -ExecutionPolicy Bypass -File $Stage -Image $Image -Fb $Fb 2>&1 | Select-Object -Last 1 | Out-String)
Write-Host ("stage   " + $s.Trim())
if ($s -notmatch 'staged (\d+) bytes') { Write-Host 'staging failed'; exit 1 }

$null = Fb @('oem', 'run') 60000
Write-Host 'run     started'

$done = $false
for ($i = 1; $i -le $MaxPolls; $i++) {
    Start-Sleep -Seconds $PollSecs
    $res = (Fb @('getvar', 'result') 25000 -replace "`r?`n", ' ').Trim()
    $short = if ($res.Length -gt 90) { $res.Substring(0, 90) } else { $res }
    Write-Host ("poll {0,2} {1,4}s  {2}" -f $i, ($i * $PollSecs), $short)
    if ($res -match 'result: returned') { $done = $true; break }
    if ($res -match 'TIMEOUT|not found|no devices') { continue }
    if ($res -match 'FAILED|error') { continue }
}

if (-not $done) { Write-Host 'result     never returned'; exit 2 }

$g = Fb @('get_staged', $Log) 240000
$bytes = 0
if (Test-Path $Log) { $bytes = (Get-Item $Log).Length }
Write-Host ("log     " + $Log + " " + $bytes + " bytes")
