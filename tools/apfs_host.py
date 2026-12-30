"""Run hk/tools/apfs/apfs.py on Windows: give the reader os.pread.

usage: apfs_host.py cat|stat|lstree|info IMAGE PATH [VOLUME]
"""

import os
import runpy
import sys

_open = os.open


def _binary_open(path, flags, *args, **kwargs):
    return _open(path, flags | getattr(os, 'O_BINARY', 0), *args, **kwargs)


os.open = _binary_open

if not hasattr(os, 'pread'):
    def _pread(fd, length, off):
        os.lseek(fd, off, 0)
        return os.read(fd, length)
    os.pread = _pread

HERE = os.path.dirname(os.path.abspath(__file__))
APFS = os.path.join(os.path.dirname(HERE), 'hk', 'tools', 'apfs', 'apfs.py')
sys.argv = [APFS] + sys.argv[1:]
runpy.run_path(APFS, run_name='__main__')
