[CmdletBinding()]
param([switch]$IconOnly, [switch]$Tests, [switch]$UseExistingIcon)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$obj = Join-Path $PSScriptRoot 'obj'
$dist = Join-Path $PSScriptRoot 'bin'
$fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$sdk = (dotnet --list-sdks | Select-Object -Last 1)
if ($sdk -notmatch '^(\S+) \[(.+)\]$') {throw 'Install .NET SDK with Roslyn.'}
$compiler = Join-Path $Matches[2] "$($Matches[1])\Roslyn\bincore\csc.dll"
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$null = [IO.Directory]::CreateDirectory($obj)
$null = [IO.Directory]::CreateDirectory($dist)

function Invoke-ManetCompiler {
    param([string[]]$Options)
    & dotnet $compiler /nologo /noconfig /nostdlib+ /utf8output /codepage:65001 /optimize+ /warnaserror+ /deterministic+ "/r:$fx\mscorlib.dll" "/r:$fx\System.dll" "/r:$fx\System.Core.dll" @Options
    if ($LASTEXITCODE -ne 0) {throw 'C# build failed'}
}

if ($UseExistingIcon) {
    foreach ($file in @('Startup.png','Startup.ico')) {
        Copy-Item -LiteralPath (Join-Path $root "out\launcher\$file") -Destination (Join-Path $obj $file)
    }
} else {
    Invoke-ManetCompiler @('/target:exe',"/r:$fx\System.Drawing.dll","/out:$obj\StartupIcon.exe","$PSScriptRoot\StartupIcon.cs")
    & "$obj\StartupIcon.exe" "$root\hk\arch\arm64\boot\manet-startup" $obj
    if ($LASTEXITCODE -ne 0) {throw 'Icon build failed'}
}
foreach ($file in @('Startup.png','Startup.ico')) {
    if (-not (Test-Path -LiteralPath (Join-Path $obj $file) -PathType Leaf)) {throw "Missing $file"}
}
if ($IconOnly) {return}

[IO.File]::WriteAllLines("$obj\paths.txt", [string[]]@($root,$python), [Text.UTF8Encoding]::new($false))
$shared = @(
    "/r:$fx\WPF\WindowsBase.dll", "/r:$fx\WPF\PresentationCore.dll", "/r:$fx\WPF\PresentationFramework.dll",
    "/r:$fx\System.Xaml.dll", "/r:$fx\System.Xml.dll", "/r:$fx\System.Web.Extensions.dll",
    "/resource:$obj\paths.txt,paths", "/resource:$obj\Startup.png,logo",
    "/resource:$PSScriptRoot\Window.xaml,window", "/win32icon:$obj\Startup.ico",
    "$PSScriptRoot\Launcher.cs"
)
Invoke-ManetCompiler ($shared + @('/target:winexe',"/out:$dist\ManetLauncher.exe"))
Get-FileHash -LiteralPath "$dist\ManetLauncher.exe" | Format-List Path,Hash
if ($Tests) {
    Invoke-ManetCompiler ($shared + @('/target:exe','/main:UiChecks',"/out:$obj\UiChecks.exe","$PSScriptRoot\UiChecks.cs"))
    & "$obj\UiChecks.exe" $obj
    if ($LASTEXITCODE -ne 0) {throw 'Launcher UI check failed'}
}
