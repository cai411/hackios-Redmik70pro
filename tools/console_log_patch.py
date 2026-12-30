"""Point a binary's log-file path at /dev/console so its output lands in the
captured kernel console log instead of a file we cannot read.

usage: console_log_patch.py FILE OLDPATH [NEWPATH]
"""

import sys

path, old = sys.argv[1], sys.argv[2].encode()
new = (sys.argv[3] if len(sys.argv) > 3 else '/dev/console').encode()

data = bytearray(open(path, 'rb').read())
idx = data.find(old + b'\0')
if idx < 0:
    idx = data.find(old)
    if idx < 0:
        raise SystemExit('path not found: %r' % old.decode())
if len(new) > len(old):
    raise SystemExit('replacement longer than the slot')
data[idx:idx + len(old)] = new + b'\0' * (len(old) - len(new))
open(path, 'wb').write(data)
print('%s: %r -> %r at file 0x%x (slot %d bytes)' % (path, old.decode(), new.decode(), idx, len(old)))
