param(
    [int]$TimeoutMs = 20000,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$FbArgs
)

$fb = 'D:\android-toolchain\platform-tools\fastboot.exe'
$outFile = Join-Path $env:TEMP ('fb-' + [guid]::NewGuid().ToString('N') + '.txt')
$errFile = Join-Path $env:TEMP ('fb-' + [guid]::NewGuid().ToString('N') + '.err')

$p = Start-Process -FilePath $fb -ArgumentList $FbArgs -NoNewWindow -PassThru `
    -RedirectStandardOutput $outFile -RedirectStandardError $errFile

if (-not $p.WaitForExit($TimeoutMs)) {
    try { $p.Kill() } catch { }
    "TIMEOUT after $TimeoutMs ms: fastboot $($FbArgs -join ' ')"
    exit 2
}

$out = @()
if (Test-Path $outFile) { $out += Get-Content $outFile }
if (Test-Path $errFile) { $out += Get-Content $errFile }
Remove-Item $outFile, $errFile -ErrorAction SilentlyContinue
($out -join "`n") -replace '\s+', ' '
exit $p.ExitCode
