"""Check the exact BGRA8 shader pair separately from system device discovery."""
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

image = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z64_image.py')))
root = image['root']
work = root / 'out/z19-qc'
tool = work / 'target/debug/qc19.exe'
profile = root / 'out/z18-bridge/metal2vulkan/crates/metal2vulkan-validation/profiles/runtime-floor.json'
if sha256(tool.read_bytes()).hexdigest() != '4bcf85c501a7950216d5c162464cf1d3860b15bc690a690b430aea5b71d56403':
    raise ValueError('changed offline translator')
key = image['qc']
data = image['files'](image['folder'] / 'system.apfs', [key])[key]
if sha256(data).hexdigest() != image['qc_hash']:
    raise ValueError('wrong default.metallib')
cpu, sub, offset, size = struct.unpack_from('>4I', data, 8)
air = data[offset:offset + size]
if ((cpu, sub, offset, size) != (0x1000017, 13, 48, 2711492)
        or air != (work / 'QuartzCore.air64.metallib').read_bytes()):
    raise ValueError('wrong AIR slice')
with tempfile.TemporaryDirectory(dir=root / 'out') as temp:
    dst = Path(temp)
    (dst / 'QuartzCore.air64.metallib').write_bytes(air)
    result = subprocess.run([tool, profile], cwd=dst, capture_output=True,
                            text=True, timeout=120, check=True)
    if 'OK 18 Vertex image_rect_blit_vert_lpf' not in result.stdout.splitlines():
        raise ValueError('no BGRA8 output')
    for i, expected in enumerate(('4769b78da5051ba93d098c7dd7a404cf97da0849e8f227e10c03a564bb85301c',
                                  '0ac2c1a9ffc944948784dce9b04996440820992362622f18c19e56d06a3b29c4')):
        name = f'stage-18-{i}.spv'
        fresh = (dst / name).read_bytes()
        if fresh != (work / name).read_bytes() or sha256(fresh).hexdigest() != expected:
            raise ValueError('changed SPIR-V ' + name)
        print('image_rect_blit_lpf BGRA8', ('vertex', 'fragment')[i], len(fresh), expected)
    print('Offline translation only, no device or GPU submission')
