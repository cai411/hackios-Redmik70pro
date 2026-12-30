"""Freeze the two NativeMetal sysmem passes and verify the color-only delta."""
import hashlib
from pathlib import Path
import runpy
import struct

tools = Path(__file__).resolve().parent
parts = tools.parent / "out/z15-parts"
base = runpy.run_path(str(tools / "manet-z14-profile.py"))
first, vs, red, vertices = base['profile']()
assert hashlib.sha256(first).hexdigest() == "4c2ed57ef4fb3f098c9ff21a875c17dd50cdd9a550cae9109d797a7cb21bd5b8"
a, b = [(parts / (cc+'.words')).read_bytes() for cc in ('g++','clang++-21')]
assert a == b
second = struct.pack('<995I', *(int(word,16) for word in a.splitlines()))
assert hashlib.sha256(second).hexdigest() == "c77acfd40792aca1935bd3e09137a5f5c18bf6740f05e73c281379283b10dc81"
assert second == first[:371*4] + struct.pack('<I', 0xff0000ff) + first[372*4:]
# The constant FS is four mov.f32 immediates followed by END. Swap R and B only.
blue = red[16:20] + red[4:16] + red[:4] + red[20:]
assert struct.unpack('<8I',blue[:32]) == (0,0x204cc000,0,0x204cc001,0x3f800000,0x204cc002,0x3f800000,0x204cc003)
for name, data in [('draw.bin', first), ('second.bin', second),
                   ('blue.h', base['array']('z15_blue',blue).encode()),
                   ('second.h',base['array']('z15_second',second).encode())]:
    path = parts/name
    if not path.exists():
        with path.open('xb') as f:
            f.write(data)
    if path.read_bytes() != data:
        raise ValueError(name)
print('z15 two 995-word passes: only clear at word 371 differs, FS swaps red and blue')
