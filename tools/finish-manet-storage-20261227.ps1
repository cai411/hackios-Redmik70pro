# One-time migration for the checked project folders. Never start a device test.
$ErrorActionPreference='Stop'
$workspace='C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
if ($PSScriptRoot -ne "$workspace\tools") {throw 'Unexpected workspace'}
Set-Location -LiteralPath $workspace
$log=Join-Path $workspace 'migration-20261227.log'
function Write-MigrationStatus([string]$message) {
 $summary=Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Name -in 'C','D','E' } | ForEach-Object { "$($_.Name)=$([math]::Round($_.Free/1GB,1))GiB" }
 Add-Content -LiteralPath $log -Value "$(Get-Date -Format s) $message | free $summary" -Encoding utf8
}
function Complete-ManetMigration([string]$name) {
$ErrorActionPreference='Stop'
$root='C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup'
if ($PWD.Path -ne $root) {throw "unexpected root"}
if ($name -notin @('dist','out')) {throw "unexpected folder"}
$source=Join-Path $root $name
$backup=Join-Path $root "$name.moving-to-e-20261227"
$destination=Join-Path 'E:\ios-archive' "manet-bringup-$name"
foreach ($directory in @($root,$source,'E:\ios-archive',$destination)) {
 $item=Get-Item -Force -LiteralPath $directory
 if ($item.LinkType -or !$item.PSIsContainer -or $item.FullName -ne $directory) {throw "Unexpected location $directory"}
}
if (Test-Path -LiteralPath $backup) {throw "existing backup"}
function Get-ManetInventory([string]$path) {
 $items=[System.Collections.Generic.Dictionary[string,object]]::new([System.StringComparer]::Ordinal)
 foreach($item in [System.IO.DirectoryInfo]::new($path).EnumerateFileSystemInfos('*',[System.IO.SearchOption]::AllDirectories)){
  $relative=$item.FullName.Substring($path.Length+1)
  if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
   if($item -is [IO.DirectoryInfo] -or !$item.LinkTarget -or !$item.LinkTarget.StartsWith('E:\Cdrive-Archive-2026-12-25\manet-bringup-dist-old\',[StringComparison]::OrdinalIgnoreCase)) {throw "Unexpected reparse point $relative $($item.LinkTarget)"}
  }
  $items.Add($relative,$item)
 }
 return ,$items
}
function Get-ManetDigest([string]$file) {
 $stream=[IO.File]::OpenRead($file)
 try {return [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream))} finally {$stream.Dispose()}
}
$before=Get-ManetInventory $source
$copy=Get-ManetInventory $destination
foreach($key in $copy.Keys){
 if(!$before.ContainsKey($key)){throw "Unrecognized destination entry $key"}
}
Write-MigrationStatus "$name resuming copy with $($copy.Count) of $($before.Count) entries"
robocopy.exe $source $destination /E /SL /COPY:DAT /DCOPY:DAT /MT:6 /R:2 /W:2 /NFL /NDL /NP /NJH
if ($LASTEXITCODE -ge 8) {throw "Copy failed $name"}
$copy=Get-ManetInventory $destination
Write-MigrationStatus "$name checking SHA256"
if ($copy.Count -ne $before.Count -or !$before.Count) {throw "inventory mismatch $($before.Count) $($copy.Count)"}
$bytes=0L
$files=0
$links=0
$records=[Collections.Generic.List[string]]::new()
foreach($relative in $before.Keys){
 $a=$before[$relative]
 $b=$copy[$relative]
 if(!$b -or $a.GetType() -ne $b.GetType() -or $a.LinkTarget -cne $b.LinkTarget) {throw "type or link mismatch $relative"}
 if ($a -is [IO.DirectoryInfo]) {continue}
 if($a.LinkTarget){$links++; $records.Add("LINK  $relative  $($a.LinkTarget)");continue}
 if ($a.Length -ne $b.Length) {throw "length mismatch $relative"}
 $digest=Get-ManetDigest $a.FullName
 if($digest -cne (Get-ManetDigest $b.FullName)) {
  if ($b.LinkTarget -or !$b.FullName.StartsWith($destination+'\') -or $b.FullName -ne (Join-Path $destination $relative)) {throw "Unexpected location $relative"}
  Write-MigrationStatus "Preserving interrupted copy and recopying $relative"
  $partial=Join-Path 'E:\ios-archive' ("interrupted-"+[guid]::NewGuid().ToString()+".partial")
  Move-Item -LiteralPath $b.FullName -Destination $partial
  [IO.File]::Copy($a.FullName,$b.FullName,$false)
  if($digest -cne (Get-ManetDigest $b.FullName)) {throw "SHA256 mismatch $relative"}
 }
 $records.Add("$digest  $relative")
 $bytes+=$a.Length
 $files++
 if (($files % 2000) -eq 0 -or ($name -eq 'dist' -and $files % 100 -eq 0)) {Write-MigrationStatus "$name SHA256 verified $files files ($bytes bytes)"}
}
Write-Output "verified $files files, $links symbolic links, $bytes bytes, $($before.Count) total entries"
$manifest=Join-Path 'E:\ios-archive' "manet-bringup-$name-20261227.sha256"
if(Test-Path -LiteralPath $manifest){throw "existing manifest"}
[IO.File]::WriteAllLines($manifest,$records)
Rename-Item -LiteralPath $source -NewName ([IO.Path]::GetFileName($backup))
try {
 $link=New-Item -ItemType Junction -Path $source -Target $destination
 if ($link.LinkType -ne 'Junction' -or $link.Target -ne $destination) {throw "junction failure"}
 $original=Get-ManetInventory $backup
 if ($original.Count -ne $before.Count) {throw "source changed"}
 foreach($relative in $before.Keys){
  $a=$before[$relative]
  $b=$original[$relative]
  if(!$b -or $a.GetType() -ne $b.GetType() -or $a.LinkTarget -cne $b.LinkTarget -or ($a -is [IO.FileInfo] -and !$a.LinkTarget -and ($a.Length -ne $b.Length -or $a.LastWriteTimeUtc -ne $b.LastWriteTimeUtc))) {throw "modified during copy $relative"}
 }
 $file=if($name -eq 'dist'){'xnu-var53c37z20a3-auto-startup-ram2c-container-t351.log'}else{'z20a5-parts\bridge.arm64e.o'}
 if ((Get-ManetDigest (Join-Path $source $file)) -ne (Get-ManetDigest (Join-Path $backup $file))) {throw "read through junction failed"}
} catch {
 if (!(Test-Path -LiteralPath $source)) {Rename-Item -LiteralPath $backup -NewName $name}
 throw
}
$confirmed=Get-Item -LiteralPath $backup -Force
if ($confirmed.FullName -ne $backup -or $confirmed.Parent.FullName -ne $root -or $confirmed.LinkType -or (Get-Item -LiteralPath $source).Target -ne $destination) {throw 'backup path mismatch'}
Remove-Item -LiteralPath $backup -Force -Recurse
Write-MigrationStatus "$name switched to E and verified $files files, $links links, $bytes bytes"
Get-Item -LiteralPath $source | Format-Table FullName,LinkType,Target
Get-PSDrive -PSProvider FileSystem | Format-Table Name,Free
}
function Test-ManetTarget([string]$name) {
 $here=Get-Item -LiteralPath (Join-Path $workspace $name)
 return ($here.LinkType -eq 'Junction' -and $here.Target -eq "E:\ios-archive\manet-bringup-$name" -and (Test-Path -LiteralPath "E:\ios-archive\manet-bringup-$name-20261227.sha256") -and !(Test-Path -LiteralPath "$workspace\$name.moving-to-e-20261227"))
}
$env:WSL_UTF8='1'
$wsl='C:\Program Files\WSL\wsl.exe'
$drivePath='E:\WSL\kali-linux-2026.3'
$done=@{}
$errorsSeen=@()
Write-MigrationStatus "Background migration monitor started PID=$PID"
while($done.Count -lt 3) {
 foreach($job in 'dist','out','kali-linux') {
  if($done.ContainsKey($job)){continue}
  try {
   if ($job -eq 'kali-linux') {
    $reg=Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss\*' | Where-Object DistributionName -eq 'kali-linux'
    if ($reg.BasePath -ne $drivePath -or !(Test-Path -LiteralPath "$drivePath\ext4.vhdx")) {throw 'Check WSL registration before further action'}
    & $wsl -d kali-linux --exec bash -lc 'test -s ~/manet-build/z20a5/libmanetTurnip.dylib && test -s ~/manet-build/z20a3/ManetMetal19 && test -d ~/manet-build/iPhoneOS27.2.sdk && command -v clang-21'
    if ($LASTEXITCODE -ne 0) {throw 'Linux paths check failed'}
    Write-MigrationStatus 'Kali registered on E, Linux project and toolchain verified'
   } else {
    if (!(Test-ManetTarget $job)) {
     Write-MigrationStatus "$job checking both trees"
     Complete-ManetMigration $job
     if (!(Test-ManetTarget $job)) {throw "Check $job junction or leftover backup"}
    }
    Write-MigrationStatus "$job verified on E"
   }
  } catch {
   $errorsSeen+=$job
   Write-MigrationStatus "ERROR $job $($_.Exception.Message)"
  }
  $done[$job]=$true
 }
 if($done.Count -lt 3) {
  $waiting=('dist','out','kali-linux' | Where-Object {!$done.ContainsKey($_)}) -join ', '
  Write-MigrationStatus "Waiting for $waiting"
  Start-Sleep -Seconds 60
 }
}
if ($errorsSeen.Count) {Write-MigrationStatus "CHECK REQUIRED $errorsSeen"; exit 1}
Write-MigrationStatus 'DONE all three migrations verified'
