"""Check the Rust static library against C declarations using Clang and LLVM in WSL."""
import collections
import hashlib
import json
from pathlib import Path
import struct
import subprocess as sp

root = Path(__file__).resolve().parents[1]
work = root / 'out/z18-bridge'
headers = work / 'drivers/AdrenoMetal/bridge'
archive = work / 'build/target/arm64e-apple-ios/release/libadreno_metal_bridge.a'
sdk = Path.home() / 'manet-build/iPhoneOS27.2.sdk'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify():
    cmd = ['clang-21', '-target', 'arm64e-apple-ios27.2', '-isysroot', str(sdk),
           '-I', str(headers), '-fsyntax-only', '-x', 'c', '-Xclang', '-ast-dump=json', '-']
    source = '#include "NativeMetalBridge.h"\n#include "NativeMetalObjects.h"\n'
    ast = json.loads(sp.check_output(cmd, input=source, text=True))
    names = {item['name'] for item in ast['inner'] if item['kind'] == 'FunctionDecl'
             and item['name'].startswith('nmb_')}
    required = {'nmb_device_open', 'nmb_command_buffer_commit', 'nmb_render_draw',
                'nmb_selftest', 'nmb_render_draw_indexed', 'nmb_runtime_build'}
    if not required <= names:
        raise ValueError('missing bridge declarations')
    # Read the native Mach-O symbols. LLVM 21 cannot decode the optional
    # LLVM 23 bitcode embedded in rustc's compiler_builtins object.
    symbols = sp.check_output(['llvm-nm-21', '--no-llvm-bc', '-g', '--defined-only', '-j',
                               str(archive)], text=True)
    counts = collections.Counter(line[1:] for line in symbols.splitlines() if line.startswith('_nmb_'))
    bad = {n: counts[n] for n in sorted(names) if counts[n] != 1}
    if bad:
        raise ValueError(bad)
    members = sp.check_output(['llvm-ar-21', 't', str(archive)], text=True).splitlines()
    with archive.open('rb') as f:
        if f.read(8) != b'!<arch>\n':
            raise ValueError('archive format')
        cpus = collections.Counter()
        while header := f.read(60):
            if len(header) != 60 or header[58:] != b'\x60\n':
                raise ValueError('archive member')
            size = int(header[48:58])
            pos = f.tell()
            name = header[:16].strip()
            if name.startswith(b'#1/'):
                name = f.read(int(name[3:])).rstrip(b'\0')
            if not name.startswith(b'__.SYMDEF') and name not in (b'/', b'//'):
                magic, cpu, subtype, kind = struct.unpack('<4I', f.read(16))
                if (magic, cpu, kind) != (0xfeedfacf, 0x100000c, 1):
                    raise ValueError((name, magic, cpu, kind))
                cpus[subtype & 0xffffff] += 1
            f.seek(pos + size + size % 2)
    if not members or cpus != {2: len(members)}:
        raise ValueError((cpus, len(members)))
    return dict(sha256=digest(archive), bytes=archive.stat().st_size,
                cargo_lock=digest(work / 'build/Cargo.lock'), mach_o_subtypes=dict(cpus),
                objects=len(members), c_declarations=len(names), defined_once=len(names),
                checked_entrypoints=sorted(required), link_tested=False, device_tested=False)


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
