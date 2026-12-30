<#
  Stage a root image larger than one fastboot download into the resident area.

  The loader takes a download 32 bits in size at most ("fastboot stage" size field), so an APFS
  image of several GB goes in pieces: "oem ramdisk" for the first, "oem ramdisk append" for each
  after it -- the loader writes each piece after what the area already holds.

  Example:
    powershell -ExecutionPolicy Bypass -File tools\stage-chunked.ps1 `
      -Image D:\ios\work\system27-lcl-launchd-stage0good.apfs `
      -Fb D:\android-toolchain\platform-tools\fastboot.exe
#>
param(
  [Parameter(Mandatory = $true)][string]$Image,
  [string]$Fb = 'D:\android-toolchain\platform-tools\fastboot.exe',
  [int64]$ChunkBytes = 0x1F000000,        # 496 MB, well inside the 32-bit download size
  [switch]$NoReset                        # keep the window the loader already chose
)

$ErrorActionPreference = 'Continue'

function Invoke-Fb {
  param([string[]]$FbArgs, [string]$What)
  $out = & $Fb @FbArgs 2>&1 | Out-String
  $code = $LASTEXITCODE
  Write-Host ("{0,-22} {1}" -f $What, ($out.Trim() -replace '\s+', ' '))
  if ($code -ne 0 -or $out -match 'FAILED|FAIL') { throw "$What failed (exit $code): $out" }
  return $out
}

$full = (Resolve-Path -LiteralPath $Image).Path
$len = (Get-Item -LiteralPath $full).Length
Write-Host "image $full ($len bytes, $([math]::Round($len / 1GB, 3)) GiB), chunk $ChunkBytes"

if (-not $NoReset) {
  $out = Invoke-Fb -FbArgs @('oem', 'ramdisk') -What 'oem ramdisk'
} 
$room = (Invoke-Fb -FbArgs @('getvar', 'max-download-size') -What 'max-download-size')
if ($room -match '0x([0-9a-fA-F]+)') {
  $roomBytes = [Convert]::ToUInt64($Matches[1], 16)
  Write-Host ("room reported 0x{0:x} ({1} bytes)" -f $roomBytes, $roomBytes)
  if ($roomBytes -lt $ChunkBytes) { $ChunkBytes = [int64]$roomBytes }
}

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) 'stage-chunk.bin'
$src = [System.IO.File]::OpenRead($full)
try {
  $offset = [int64]0
  $index = 0
  while ($offset -lt $len) {
    $take = [int64][math]::Min($ChunkBytes, $len - $offset)
    $src.Position = $offset
    $dst = [System.IO.File]::Create($tmp)
    try {
      $buf = New-Object byte[] (4MB)
      $left = $take
      while ($left -gt 0) {
        $want = [int][math]::Min([int64]$buf.Length, $left)
        $n = $src.Read($buf, 0, $want)
        if ($n -le 0) { throw "short read at $offset" }
        $dst.Write($buf, 0, $n)
        $left -= $n
      }
    } finally { $dst.Dispose() }

    if ($index -gt 0) {
      Invoke-Fb -FbArgs @('oem', 'ramdisk', 'append') -What "append #$index" | Out-Null
    }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    Invoke-Fb -FbArgs @('stage', $tmp) -What ("stage #{0} @{1:x}" -f $index, $offset) | Out-Null
    $sw.Stop()
    Write-Host ("  {0} bytes in {1:n1}s ({2:n1} MB/s)" -f $take, $sw.Elapsed.TotalSeconds, ($take / 1MB / $sw.Elapsed.TotalSeconds))
    $offset += $take
    $index++
  }
  Write-Host "staged $len bytes in $index piece(s)"
} finally {
  $src.Dispose()
  if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
}
