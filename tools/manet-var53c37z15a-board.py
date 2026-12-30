"""Mirror accepted touch replies into the loader log before msgbuf wraps."""
from hashlib import sha256
from pathlib import Path
import sys

build = Path.home() / 'manet-build'
board = Path(sys.argv[1]).resolve()
if board not in (build/f'var53c37{tag}-clean/hk/drivers/board' for tag in ('z15a', 'z15b', 'z16')):
    raise ValueError(board)
base = build / 'var53c37z15-clean/hk/drivers/board'
for name in ('input.c', 'log.h', 'manet_a750.h', 'manet_a750_map.h',
             'manet-var53c1-ring.h', 'manet-var53c20-worker.h', 'manet-var53b5y.h',
             'manet-var53c19-service.h', 'goodix.c', '../iokit/MiniIOMobileFramebuffer.cpp',
             '../../arch/arm64/kernel/loader_return.c'):
    if (board/name).read_bytes() != (base/name).read_bytes():
        raise ValueError(f'z15 baseline mismatch: {name}')

path = board/'input.c'
src = path.read_bytes()
if sha256(src).hexdigest() != 'abb474aa68dbfe32b86d28bfe8f566db8dba88c8e861bc4501db66f56c55b09e':
    raise ValueError('unknown touch driver')
if sha256((board/'log.h').read_bytes()).hexdigest() != 'bfc8fd8020257490acc1ea3c7e7b7c6cfe7037d41f2ed4935ffc791397ab6132':
    raise ValueError('unknown loader logger')
# One complete line under the loader log lock, plus the normal kernel copy.
# Keep the registered-reader check, probe branch, counter values and limit.
inc = b'#include "kernel.h"'
call = b'printf("manet-c30: ack37 pid='
if src.count(inc) != 1 or src.count(call) != 1 or b'#include "log.h"' in src:
    raise ValueError('unexpected ack37 site')
src = src.replace(inc, inc + b'\n#include "log.h"')
path.write_bytes(src.replace(call, b'hakios_say("manet-c30: ack37 pid='))
print('z15a: z15 renderer identical, ack37 mirrored at touch_report37 via hakios_say')
