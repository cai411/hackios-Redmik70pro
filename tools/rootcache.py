#!/usr/bin/env python3
"""Put the shared cache's file names at the image's root as symlinks.

dyld 6 (Darwin 27) asks libignition for the cache first.  libignition's preboot
stage asks the kernel for boot objects, which this loader does not publish, so
ignition fails with ENOTTY and dyld goes on with an empty cache directory: it
then opens the bare names ("dyld_shared_cache_arm64e_x1") relative to its
current directory, which for process 1 is the root of the volume.  Symlinks
there let those opens land on the cache the image already carries under
System/Library/Caches/com.apple.dyld.

usage: rootcache.py IMAGE_TREE [CACHE_DIR_IN_IMAGE]
"""
import os
import sys

TARGET_DIR = '/System/Library/Caches/com.apple.dyld'


def main(argv):
    tree = argv[1]
    inside = argv[2] if len(argv) > 2 else TARGET_DIR
    source = os.path.join(tree, inside.strip('/').replace('/', os.sep))
    if not os.path.isdir(source):
        sys.exit('rootcache: no cache directory at %s' % source)
    made = 0
    for name in sorted(os.listdir(source)):
        if not name.startswith('dyld_shared_cache_'):
            continue
        link = os.path.join(tree, name)
        target = inside + '/' + name
        if os.path.islink(link):
            if os.readlink(link) == target:
                continue
            os.remove(link)
        os.symlink(target, link)
        made += 1
    print('rootcache: %d symlinks at the root of %s -> %s' % (made, tree, inside))


if __name__ == '__main__':
    main(sys.argv)
