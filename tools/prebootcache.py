"""Put the dyld shared cache where iOS keeps it: on the preboot volume.

shennong's port says it plainly (src/init-var-apfs.c:132-135):

    the image goes to its /private/preboot, the cryptexes onto that volume's
    Cryptexes/OS and App: the iOS volume's /System/Cryptexes/OS and App point
    to /private/preboot/Cryptexes/OS and App

So on a real iOS volume the two cryptex directories are not directories with a
cache inside them, they are links into the preboot volume. dyld resolves
/System/Cryptexes/OS/System/Library/Caches/com.apple.dyld/... through them, and
the kernel's shared-region check (`not on process' root volume`) sees the file
on the root volume all the same, because here preboot is a directory of the
same APFS volume.

This script does the same on the staged tree:

  * moves (hard links, so it is cheap) the staged cache from
    System/Cryptexes/OS/System/Library/Caches/com.apple.dyld
    to private/preboot/Cryptexes/OS/System/Library/Caches/com.apple.dyld
  * leaves System/Cryptexes/OS and System/Cryptexes/App as links to
    /private/preboot/Cryptexes/OS and /private/preboot/Cryptexes/App
  * points System/Library/Caches/com.apple.dyld at the same place, which is the
    other path dyld tries
  * writes the _x1 and .development names of every cache file next to it, since
    dyld builds the file name from its own arch suffix (ysuffix / dyldsuffix)

usage: prebootcache.py TREE [--cache DIR] [--keep-old]
"""

import os
import shutil
import sys

CACHE = 'System/Library/Caches/com.apple.dyld'
PREBOOT = 'private/preboot/Cryptexes'
OS_CACHE = PREBOOT + '/OS/System/Library/Caches/com.apple.dyld'
APP = PREBOOT + '/App'
MAIN = 'dyld_shared_cache_arm64e'

# dyld asks for dyld_shared_cache_<arch><suffix> with the same tail for the
# subcaches (.01, .dylddata, ...), so foo.01 also needs foo_x1.01.
TAILS = ('_x1', '_x1.development', '.development')


def long(p):
    p = os.path.abspath(p)
    if os.name == 'nt' and not p.startswith('\\\\?\\'):
        return '\\\\?\\' + p
    return p


def rel(tree, name):
    return os.path.join(long(tree), name.replace('/', os.sep))


def link(target, path):
    """A link with a POSIX target, replacing whatever was there."""
    path = long(path)
    if os.path.islink(path) or os.path.isfile(path):
        os.unlink(path)
    elif os.path.isdir(path):
        # what is left in System/Cryptexes/OS is only the empty shell of the
        # cache we just moved out
        def force(fn, p, exc):
            os.chmod(p, 0o777)
            fn(p)
        shutil.rmtree(path, onexc=force)
    os.makedirs(long(os.path.dirname(path.rstrip('\\'))), exist_ok=True)
    os.symlink(target, path, target_is_directory=True)


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    if not args:
        sys.stderr.write(__doc__)
        return 2
    tree = args[0]
    keep_old = '--keep-old' in argv

    src = rel(tree, CACHE)
    dst = rel(tree, OS_CACHE)
    # an earlier experiment left private/preboot/Cryptexes/OS as a link to
    # /System: a link cannot be a mount point, take it away
    for part in ('private/preboot/Cryptexes/OS', PREBOOT, 'private/preboot'):
        p = rel(tree, part)
        if os.path.islink(p):
            os.unlink(p)
            print('prebootcache: removed the link at %s' % part)
    os.makedirs(dst, exist_ok=True)
    os.makedirs(rel(tree, APP), exist_ok=True)

    moved = 0
    if os.path.isdir(src) and not os.path.islink(src):
        for name in sorted(os.listdir(src)):
            a = long(os.path.join(src, name))
            b = long(os.path.join(dst, name))
            if not os.path.exists(b):
                os.replace(a, b)
                moved += 1
        if not keep_old:
            try:
                os.rmdir(src)
            except OSError:
                pass
    print('prebootcache: moved %d files to %s' % (moved, OS_CACHE))

    # the _x1 / .development names dyld may build
    made = 0
    names = sorted(os.listdir(dst))
    for name in names:
        if not name.startswith(MAIN):
            continue
        tail = name[len(MAIN):]
        if tail.startswith(('_x1', '.development')):
            continue
        for extra in TAILS:
            alias = MAIN + extra + tail
            path = os.path.join(dst, alias)
            if os.path.lexists(long(path)):
                continue
            os.symlink('/' + OS_CACHE + '/' + name, long(path))
            made += 1
    print('prebootcache: %d names of the cache (suffixes %s)' % (made, ', '.join(TAILS)))

    # the links iOS itself has
    link('/' + PREBOOT + '/OS', rel(tree, 'System/Cryptexes/OS'))
    link('/' + PREBOOT + '/App', rel(tree, 'System/Cryptexes/App'))
    link('/' + OS_CACHE, rel(tree, CACHE))
    print('prebootcache: System/Cryptexes/{OS,App} and %s point into /%s' % (CACHE, PREBOOT))

    if os.path.isdir(src):
        print('prebootcache: %s is still a directory (%s)'
              % (CACHE, 'links inside it, harmless' if keep_old else 'not empty'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
