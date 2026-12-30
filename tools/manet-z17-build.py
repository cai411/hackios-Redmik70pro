"""Cross-build Mesa Turnip for arm64e iOS from a verified, out-of-tree checkout."""
from pathlib import Path
import hashlib
import json
import os
import subprocess as sp
import sys

work = Path.cwd()
mesa = work / 'mesa'
sdk = work.parent / 'iPhoneOS27.2.sdk'
ld = work.parent / 'theos/toolchain/linux/iphone/bin/ld'
abi = work / 'abi/NativeAdrenoABI.h'
pins = json.loads((work/'unixnu/scripts/data/adreno-compiler-inputs.json').read_text())
build = work / 'ios'
target = 'src/freedreno/vulkan/libvulkan_freedreno.dylib'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def output(*cmd):
    return sp.check_output(cmd, text=True).strip()

def run(log, *cmd):
    with (work/log).open('w') as f:
        result = sp.run(cmd, stdout=f, stderr=sp.STDOUT)
    lines = (work/log).read_text(errors='replace').splitlines()
    if result.returncode:
        problems = [s[:420] for s in lines if ' error:' in s or s.startswith('FAILED:')]
        print('\n'.join(problems[:18] + [s[:480] for s in lines[-10:]]))
        sys.exit(result.returncode)
    print(log, *lines[-3:], sep='\n', flush=True)

def configure():
    if pins['mesa']['tree'] != 'b72ff1eb2138026ed6aba524770899faabf7d7c8':
        raise ValueError('Mesa tree')
    if digest(abi) != '94c04889d1a1659311a8e0775e7a5ed8b2adfdcf590e7aff54f5da59c5df4584':
        raise ValueError('NativeAdrenoABI.h')
    for k in list(os.environ):
        if k.startswith(('TU_', 'IR3_', 'FD_MESA_', 'NIR_', 'MESA_SHADER_')):
            del os.environ[k]
    flags = ['-target', 'arm64e-apple-ios27.2', '-isysroot', str(sdk), '-fstack-protector-strong']
    link = [*flags, '-fuse-ld='+str(ld)]
    cross = work / 'ios.cross'
    cross.write_text("""[binaries]
c = 'clang-21'
cpp = 'clang++-21'
objc = 'clang-21'
ar = 'llvm-ar-21'
strip = 'llvm-strip-21'
pkg-config = '/usr/bin/false'
[host_machine]
system = 'darwin'
cpu_family = 'aarch64'
cpu = 'arm64'
endian = 'little'
[properties]
needs_exe_wrapper = true
[built-in options]
""" + ''.join(f'{lang}_args = {flags!r}\n{lang}_link_args = {link!r}\n'
              for lang in ['c','cpp','objc']))
    options = ['gallium-drivers=', 'vulkan-drivers=freedreno', 'freedreno-kmds=darwin',
               'tu-darwin-abi-dir='+str(abi.parent), 'platforms=macos', 'glx=disabled',
               'egl=disabled', 'gbm=disabled', 'opengl=false', 'gles1=disabled', 'gles2=disabled',
               'llvm=disabled', 'shared-glapi=disabled', 'xmlconfig=disabled', 'shader-cache=enabled',
               'tools=', 'build-tests=false', 'video-codecs=', 'vulkan-layers=', 'libunwind=disabled',
               'lmsensors=disabled','valgrind=disabled','expat=disabled','zstd=disabled',
               'buildtype=release','b_ndebug=true','optimization=s']
    tree = output('git','-C',mesa,'write-tree')
    profile = dict(mesa=pins['mesa'], tree=tree, abi=digest(abi), cross=digest(cross), options=options,
                   compiler=output('clang-21','--version'), patches={p:digest(work/'unixnu'/p) for p in pins['patches']})
    key = hashlib.sha256(json.dumps(profile,sort_keys=True).encode()).hexdigest()
    (work/'profile.json').write_text(json.dumps(dict(profile, source_id=key),indent=2)+'\n')
    options += ['tu-builtin-source-id='+key, 'tu-builtin-pack-header=', 'tu-build-id='+key[:40]]
    run('configure.log','meson','setup',build,mesa,'--cross-file',cross,'--wrap-mode=nodownload',
        *(['--reconfigure'] if (build/'build.ninja').exists() else []), *['-D'+v for v in options])

if __name__=='__main__':
    if '--compile' not in sys.argv:
        configure()
    if '--configure' not in sys.argv:
        run('compile.log','ninja','-C',build,'-j6','-k','6',target)
        print(target, (build/target).stat().st_size, digest(build/target))
