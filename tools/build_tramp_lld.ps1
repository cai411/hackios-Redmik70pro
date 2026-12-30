# Build /usr/lib/libobjc-trampolines.dylib with clang + ld64.lld (arm64e, ad-hoc signed).
#
# dyld refuses to dlopen a dylib that has no LC_LOAD_DYLIB at all:
#   "missing LC_LOAD_DYLIB (must link with at least libSystem.dylib)"
# so link against the SDK's libSystem stub, then patch cpusubtype to arm64e and
# redo the ad-hoc signature.
#
# Usage: powershell -ExecutionPolicy Bypass -File tools\build_tramp_lld.ps1
param(
    [string]$Out = "tools\tramp_lld.dylib",
    [string]$Clang = "C:\msys64\ucrt64\bin\clang.exe",
    [string]$Lld = "C:\msys64\ucrt64\bin\ld64.lld.exe",
    [string]$Sdk = "D:\ios\work\sdk\iPhoneOS27.2.sdk",
    [string]$Py = "C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
)
$ErrorActionPreference = 'Stop'
$obj = Join-Path $PSScriptRoot 'tramp_lld.o'

& $Clang --target=arm64e-apple-ios16.0 -O2 -ffreestanding -nostdlib -c `
    (Join-Path $PSScriptRoot 'tramp_lld.s') -o $obj
if ($LASTEXITCODE -ne 0) { throw "clang failed" }

& $Lld -dylib -arch arm64e -platform_version ios 16.0 27.2 `
    -syslibroot $Sdk "$Sdk\usr\lib\libSystem.B.tbd" `
    -install_name /usr/lib/libobjc-trampolines.dylib `
    -adhoc_codesign -o $Out $obj
if ($LASTEXITCODE -ne 0) { throw "ld64.lld failed" }

# lld writes cpusubtype 0 for -arch arm64e; dyld needs 0x80000002 to pick arm64e.
& $Py -c "import struct,sys
p=sys.argv[1]
d=bytearray(open(p,'rb').read())
struct.pack_into('<I',d,8,0x80000002)
open(p,'wb').write(d)" $Out

& $Py (Join-Path $PSScriptRoot 'resign_adhoc.py') -q $Out
if ($LASTEXITCODE -ne 0) { throw "resign failed" }

$f = Get-Item $Out
Write-Host ("built {0} bytes -> {1}" -f $f.Length, $f.FullName)
Write-Host ("sha256 " + (Get-FileHash $Out -Algorithm SHA256).Hash)

