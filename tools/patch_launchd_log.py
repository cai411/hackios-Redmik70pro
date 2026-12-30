"""Point launchd's job log at the console: its log file is opened once for the
boot tasks' stdout/stderr, and that open is what fails on our read-only root.

usage: patch_launchd_log.py FILE
"""

import sys

TARGETS = [b'%s/launchd.log\0', b'%s/launchd.log.1\0', b'%s/launchd.log.2\0']
REPL = b'/dev/console\0'

path = sys.argv[1]
data = bytearray(open(path, 'rb').read())
for t in TARGETS:
    idx = data.find(t)
    if idx < 0:
        print('missing %r' % t)
        continue
    data[idx:idx + len(t)] = REPL + b'\0' * (len(t) - len(REPL))
    print('patched %r -> %r at 0x%x' % (t.rstrip(b'\0').decode(), REPL.rstrip(b'\0').decode(), idx))
open(path, 'wb').write(data)
