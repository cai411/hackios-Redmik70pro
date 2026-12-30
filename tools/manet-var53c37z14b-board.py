"""Keep the two A750 time checks in sync with the 285 s RAM capture."""
from pathlib import Path
import sys

board = Path(sys.argv[1]).resolve()
build = Path.home() / 'manet-build'
if board not in (build / f'var53c37{tag}-clean/hk/drivers/board' for tag in ('z14b', 'z14c', 'z15', 'z15a', 'z15b', 'z16')):
    raise ValueError(board)
base = build / 'var53c37z14a-clean/hk/drivers/board'
for name in ('manet_a750.h', 'manet_a750_map.h', 'manet-var53c1-ring.h',
             'manet-var53c20-worker.h', 'goodix.c', '../iokit/MiniIOMobileFramebuffer.cpp'):
    if (board / name).read_bytes() != (base / name).read_bytes():
        raise ValueError(name)
for name in ('manet_a750.h', 'manet_a750_map.h'):
    path = board / name
    data = path.read_bytes()
    if data.count(b'seconds != 300') != 1 or data.count(b'"loader_return_after"') != 1:
        raise ValueError(name)
    path.write_bytes(data.replace(b'seconds != 300', b'seconds != 285'))
