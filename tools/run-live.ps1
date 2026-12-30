param(
    [Parameter(Mandatory = $true)][string]$Image,
    [Parameter(Mandatory = $true)][string]$Payload,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [int]$PollSecs = 20,
    [int]$MaxPolls = 40,
    [string]$FbWrap = 'tools\fb.ps1',
    [string]$Stage = 'tools\stage-chunked.ps1'
)

$ErrorActionPreference = 'Continue'
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }

function Fb {
    param([string[]]$FbArgs, [int]$Timeout = 120000)
    return (& powershell -ExecutionPolicy Bypass -File $FbWrap -TimeoutMs $Timeout @FbArgs 2>&1 | Out-String)
}

$r = Fb @('flash', 'payloadtest', $Payload) 240000
if ($r -notmatch "Sending 'payloadtest' .*OKAY") { Write-Host "payload upload failed: $r"; exit 1 }
Write-Host 'payload uploaded'

$null = Fb @('oem', 'ramdisk')
$s = (& powershell -ExecutionPolicy Bypass -File $Stage -Image $Image -Fb 'D:\android-toolchain\platform-tools\fastboot.exe' -NoReset 2>&1 | Out-String)
Write-Host ("stage   " + ($s.Trim() -replace "`r?`n", ' | '))
if ($s -notmatch 'staged (\d+) bytes') { Write-Host 'staging failed'; exit 1 }

$null = Fb @('oem', 'run') 60000
Write-Host 'run     started'

for ($i = 1; $i -le $MaxPolls; $i++) {
    Start-Sleep -Seconds $PollSecs
    $t = $i * $PollSecs
    $res = (Fb @('getvar', 'result') 30000 -replace "`r?`n", ' ').Trim()
    Write-Host ("poll {0,2} {1,4}s result  {2}" -f $i, $t, ($res.Substring(0, [Math]::Min(80, $res.Length))))
    if ($res -match 'result: returned') {
        $log = Join-Path $OutDir ("final.log")
        $null = Fb @('get_staged', $log) 240000
        $len = 0; if (Test-Path $log) { $len = (Get-Item $log).Length }
        Write-Host ("final log " + $len + " bytes")
        exit 0
    }
    $lg = (Fb @('oem', 'log') 30000 -replace "`r?`n", ' ').Trim()
    Write-Host ("            oem log {0}" -f ($lg.Substring(0, [Math]::Min(80, $lg.Length))))
    if ($lg -match 'OKAY') {
        $log = Join-Path $OutDir ("live-{0:d3}.log" -f $i)
        $null = Fb @('get_staged', $log) 120000
        $len = 0; if (Test-Path $log) { $len = (Get-Item $log).Length }
        Write-Host ("            snapshot " + $log + " " + $len + " bytes")
    }
}
Write-Host 'done      max polls reached'
