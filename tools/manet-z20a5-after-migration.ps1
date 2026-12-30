# Offline only. Never boot, stage, or access a USB device.
$ErrorActionPreference='Stop'
$workspace='C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
if ($PSScriptRoot -ne "$workspace\tools") {throw 'Unexpected workspace'}
Set-Location -LiteralPath $workspace
$log=Join-Path $workspace 'z20a5-offline-queue.log'
$migration=Join-Path $workspace 'migration-20261227.log'
function Write-BuildStatus([string]$message) {
 Add-Content -LiteralPath $log -Value "$(Get-Date -Format s) $message" -Encoding utf8
}
try {
 $inputs=@('manet-z20a5-link.sh','manet-z20a5-front.py','manet-z20a5-pixels.h',
  'manet-z20a3-front.py','manet-z20-ca.m','manet-z18-layout.h',
  'manet_var53c37z20a5_image.py','manet_var53c37z20a3_image.py','manet_var53c37z19_image.py',
  'manet_var53c37z9_image.py','test_tramp_signature.py','container-image.py','check-var49y.py')
 $hashes=foreach($file in $inputs) { Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $file) }
 Write-BuildStatus "Waiting for verified migration. PID=$PID"
 $entry=Get-Content -LiteralPath $migration | Select-String 'Background migration monitor started PID=(\d+)' | Select-Object -Last 1
 $monitorId=[int]$entry.Matches[0].Groups[1].Value
 while ($true) {
  $state=Get-Content -LiteralPath $migration -Tail 1
  if ($state -match ' DONE all three migrations verified ') {break}
  if ($state -match ' CHECK REQUIRED ' -or !(Get-Process -Id $monitorId -ErrorAction SilentlyContinue | Where-Object Name -eq 'pwsh')) {throw "Migration incomplete. See $migration"}
  Start-Sleep -Seconds 60
 }
 foreach($folder in 'tmp','dist','out') {
  $item=Get-Item -LiteralPath (Join-Path $workspace $folder)
  if ($item.LinkType -ne 'Junction' -or $item.Target -ne "E:\ios-archive\manet-bringup-$folder") {throw "Check $folder destination"}
 }
 $reg=Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss\*' | Where-Object DistributionName -eq 'kali-linux'
 if ($reg.BasePath -ne 'E:\WSL\kali-linux-2026.3' -or (Get-PSDrive E).Free -lt 12GB) {throw 'Check E drive'}
 foreach($entry in $hashes) {
  if ((Get-FileHash -LiteralPath $entry.Path).Hash -ne $entry.Hash) {throw "Changed build input $($entry.Path)"}
 }
 foreach($path in 'dist\z20a5-link.log','dist\z20a5-image.log','out\z20a5-parts\ManetMetal19','tmp\var53c37z20a5') {
  if(Test-Path -LiteralPath $path) {throw "Preserving existing $path"}
 }
 if ((Get-FileHash -LiteralPath 'out\z20a5-parts\libmanetTurnip.dylib').Hash -ne '3958d48a0ff7c2accf7802afda1e6263aefec097fb0fa0ef593cb93510e34873') {throw 'Turnip mismatch'}
 Write-BuildStatus 'Linking z20a5 Metal'
 $env:WSL_UTF8='1'
 & 'C:\Program Files\WSL\wsl.exe' -d kali-linux --exec bash tools/manet-z20a5-link.sh *> 'dist\z20a5-link.log'
 if ($LASTEXITCODE -ne 0) {throw 'Link failed. See dist/z20a5-link.log'}
 Write-BuildStatus 'Building and reading back z20a5 APFS'
 & 'C:\Program Files\Python314\python.exe' -Bu tools/manet_var53c37z20a5_image.py *> 'dist\z20a5-image.log'
 if ($LASTEXITCODE -ne 0) {throw 'APFS packaging failed. See dist/z20a5-image.log'}
 $digest=(Get-Content -LiteralPath 'tmp\var53c37z20a5\verified.sha256' -Raw).Trim()
 if ($digest -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath 'tmp\var53c37z20a5\system.apfs').Hash -ne $digest) {throw 'APFS readback mismatch'}
 Write-BuildStatus "DONE offline image SHA256 $digest. No device access."
} catch {
 Write-BuildStatus "STOP $($_.Exception.Message)"
 exit 1
}
