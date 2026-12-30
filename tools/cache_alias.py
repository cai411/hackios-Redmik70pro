"""Point the system cache directory at the same bytes as /dyldc.

dyld looks for the shared cache in two places: DYLD_SHARED_CACHE_DIR (which the
kernel hands to a program only when its AMFI flags allow it), and the system
default of CacheFinder(), /System/Library/Caches/com.apple.dyld/.  When ignition
fails -- there is no preboot volume here -- dyld falls back to that default, so
the directory has to exist and hold the same cache files as /dyldc.

Files are hard links (one copy on disk); symlinks are recreated with the same
relative target.

usage: cache_alias.py TREE
"""

import os
import sys

LONG = '\\\\?\\' if os.name == 'nt' else ''


def lp(p):
    return LONG + os.path.abspath(p) if LONG else p


def main(tree):
    src = lp(os.path.join(tree, 'dyldc'))
    dst = lp(os.path.join(tree, 'System', 'Library', 'Caches', 'com.apple.dyld'))
    if not os.path.isdir(src):
        raise SystemExit('no %s' % src)
    os.makedirs(dst, exist_ok=True)
    files = links = 0
    for name in os.listdir(src):
        s = os.path.join(src, name)
        d = os.path.join(dst, name)
        if os.path.lexists(d):
            os.remove(d)
        if os.path.islink(s):
            os.symlink(os.readlink(s), d)
            links += 1
        else:
            try:
                os.link(s, d)
            except OSError:
                import shutil
                shutil.copy2(s, d)
            files += 1
    print('cache_alias: %s holds %d files and %d links' % (dst, files, links))


if __name__ == '__main__':
    main(sys.argv[1])
