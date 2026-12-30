"""Use only graphics state for the fixed draw. Leave global tuning to GPU bring-up."""
from pathlib import Path
import hashlib
import struct
import sys

board = Path(sys.argv[1]).resolve()
build = Path.home() / 'manet-build'
if board not in (build / f'var53c37{tag}-clean/hk/drivers/board' for tag in ('z14c', 'z15', 'z15a', 'z15b', 'z16')):
    raise ValueError(board)
ring = board / 'manet-var53c1-ring.h'
base = build / 'var53c37z14b-clean/hk/drivers'
for path in (ring, board/'manet_a750.h', board/'manet_a750_map.h',
             board/'manet-var53c20-worker.h', board.parent/'iokit/MiniIOMobileFramebuffer.cpp'):
    if path.read_bytes() != (base/path.parent.name/path.name).read_bytes():
        raise ValueError(path)
data = (Path(__file__).resolve().parents[1]/'out/z14-parts/draw.bin').read_bytes()
if hashlib.sha256(data).hexdigest() != '4c2ed57ef4fb3f098c9ff21a875c17dd50cdd9a550cae9109d797a7cb21bd5b8':
    raise ValueError('unknown render stream')
words = struct.unpack('<995I', data)
source = ring.read_text()
needle = '        memcpy(ring+4096,z12_packets,sizeof(z12_packets));'
if source.count(needle) != 1 or words[22:24] != (0x48b60201,0x000c0700):
    raise ValueError('unexpected fixed template')
# The trusted IB copy keeps the original offsets and all actual draw packets.
# Omit global debug/cache configuration and the unused bicubic sampling table.
lines = [needle]
for first, end in ((18,36), (38,74), (84,88), (94,107)):
    i = first
    while i < end:
        if words[i] >> 28 != 4 or not words[i] & 127:
            raise ValueError(i)
        i += 1 + (words[i] & 127)
    if i != end:
        raise ValueError('partial packet')
    lines += [f'        ring[4096+{first}]=c53_pkt(0x10,{end-first-1});',
              f'        memset(ring+4096+{first+1},0,{end-first-1}*4);']
source = source.replace(needle, '\n'.join(lines))
ring.write_text(source)
