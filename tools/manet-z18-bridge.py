"""Fetch, check or build the arm64e bridge in an isolated Windows Cargo workspace."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tarfile

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'out/z18-inputs'
WORK = ROOT / 'out/z18-bridge'
RUST = ROOT / 'out/z9-parts/rust-gnu/bin'
FIX = D / 'fixtures'


def export(name, ref, dst):
    bare = (D / (name + '.git')).resolve()
    marker = dst.parent / (name + '.source')
    if marker.exists() and marker.read_text() == ref and dst.is_dir():
        return
    dst.mkdir(parents=True, exist_ok=False)
    cmd = ['git', '-c', 'safe.directory=' + bare.as_posix(), '-C', str(bare), 'archive', ref]
    with sp.Popen(cmd, stdout=sp.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
            archive.extractall(dst, filter='data')
        if process.wait():
            raise ValueError('export failed ' + name)
    marker.write_text(ref)


def main(*, port=None, parts=None, cargo_home=None):
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--fetch', action='store_true', help='populate private dependency cache')
    mode.add_argument('--release', action='store_true', help='build the bridge archive offline')
    mode.add_argument('--ir', action='store_true', help='separate optimized arm64e IR for the z19 frontend')
    args = cli.parse_args()
    cfg = json.loads((ROOT / 'dist/z18-inputs.json').read_text(encoding='utf-8-sig'))
    tree = cfg['patched_tree']
    pin = cfg['commits']['metal2vulkan']
    component = cfg['commits']['AdrenoMetal']
    export('AdrenoMetal', component, WORK / 'drivers/AdrenoMetal')
    export('metal2vulkan', tree, WORK / 'metal2vulkan')
    for line in (ROOT / 'dist/z18-bridge-inputs.log').read_text().splitlines():
        if '  build/adreno-metal-bridge/' in line:
            digest, file = line.split()
            if hashlib.sha256((FIX / Path(file).name).read_bytes()).hexdigest() != digest:
                raise ValueError(file)
    src = (FIX / 'Cargo.toml').read_text()
    prefix = src.split('path = "', 1)[1].split('/drivers/AdrenoMetal', 1)[0]
    if not prefix.startswith('/') or src.count(prefix) != 3:
        raise ValueError('unexpected source paths')
    build = WORK / 'build'
    build.mkdir(exist_ok=True)
    manifest = build / 'Cargo.toml'
    content = src.replace(prefix, WORK.as_posix()).encode()
    if not manifest.exists():
        manifest.write_bytes(content)
    if manifest.read_bytes() != content:
        raise ValueError('existing manifest is different')
    runtime = hashlib.sha256((pin + '\n' + tree).encode()).hexdigest()[:32]
    if port:
        if not args.ir or not parts or not cargo_home:
            raise ValueError('private runtime requires isolated IR build')
        runtime = port(WORK, runtime)
    temp = WORK / 'temp'
    temp.mkdir(exist_ok=True)
    env = dict(os.environ, RUSTC_BOOTSTRAP='1', CARGO_HOME=str(cargo_home or WORK / 'cargo-home'),
               TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp),
               RUSTC=str(RUST / 'rustc.exe'), SDKROOT='D:/ios/work/sdk/iPhoneOS27.2.sdk',
               IPHONEOS_DEPLOYMENT_TARGET='27.2', NMB_COMPONENT_ID=component, NMB_RUNTIME_ID=runtime,
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld',
               CC_arm64e_apple_ios='clang.exe', AR_arm64e_apple_ios='ar.exe',
               CFLAGS_arm64e_apple_ios='-target arm64e-apple-ios27.2 -isysroot D:/ios/work/sdk/iPhoneOS27.2.sdk')
    env['PATH'] = str(RUST) + os.pathsep + env['PATH']
    for key, name in zip(('FIXTURE', 'FC', 'SCANOUT', 'YCBCR'),
                         ('runtime_examples', 'function_constant', 'scanout_convert', 'ycbcr_convert')):
        env['NMB_' + key + '_AIR'] = str(FIX / (name + '.air'))
    cmd = [RUST / 'cargo.exe', '-Zbuild-std=std,panic_unwind',
           'fetch' if args.fetch else 'rustc' if args.ir else 'build' if args.release else 'check',
           '--target', 'arm64e-apple-ios']
    if args.release or args.ir:
        cmd.append('--release')
    if not args.fetch:
        cmd.extend(['--offline', '--locked', '-j', '4'])
    else:
        cmd.extend(['--target', 'x86_64-pc-windows-gnu'])
        if (build / 'Cargo.lock').exists():
            cmd.append('--locked')
    if args.ir:
        env['CARGO_TARGET_DIR'] = str((parts or ROOT / 'out/z19-parts') / 'target')
        env['CARGO_PROFILE_RELEASE_OPT_LEVEL'] = 'z'
        env['CARGO_PROFILE_RELEASE_DEBUG'] = '0'
        cmd += ['--lib', '--', '--emit=llvm-bc', '-C', 'lto=fat', '-C', 'embed-bitcode=yes']
    raise SystemExit(sp.call(cmd, cwd=build, env=env, stderr=sp.STDOUT if port else None))


if __name__ == '__main__':
    main()
