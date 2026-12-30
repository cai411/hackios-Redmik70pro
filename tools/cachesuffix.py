#!/usr/bin/env python3
"""Alias the shared cache's files under the names dyld looks for.

dyld asks for names it builds from "dyld_shared_cache_" + arch + optional suffix
+ optional ".development".  On this port the kernel names the arm64e x1 variant
("_x1") and a development cache (".development"), and dyld gives up as soon as
one of those probes misses, so the image carries every spelling as a symlink:

    dyld_shared_cache_arm64e[.NN]
    dyld_shared_cache_arm64e.development[.NN]
    dyld_shared_cache_arm64e_x1[.NN]
    dyld_shared_cache_arm64e_x1.development[.NN]

inside the cache directory, and the bare names at the volume root, where a dyld
that has no directory of its own opens a relative path.

usage: cachesuffix.py IMAGE_TREE [SUFFIX]
"""
import os
import sys

CACHE_IN_IMAGE = '/System/Library/Caches/com.apple.dyld'
BASE = 'dyld_shared_cache_arm64e'
DEV = '.development'


def link(tree, name, target):
    # a name that starts with '/' would reset os.path.join on Windows
    full = os.path.join(tree, name.lstrip('/').replace('/', os.sep))
    if os.path.islink(full):
        if os.readlink(full) == target:
            return 0
        os.remove(full)
    if os.path.exists(full):
        return 0
    os.symlink(target, full)
    return 1


def main(argv):
    tree = argv[1]
    suffix = argv[2] if len(argv) > 2 else '_x1'
    cache = os.path.join(tree, CACHE_IN_IMAGE.strip('/').replace('/', os.sep))
    if not os.path.isdir(cache):
        sys.exit('cachesuffix: no cache directory at %s' % cache)
    made = 0
    names = []
    for name in sorted(os.listdir(cache)):
        if name.startswith(BASE):
            names.append(name)

    for name in names:
        rest = name[len(BASE):]
        # alias every family to the real name
        for alias in (suffix + DEV, suffix, DEV):
            if rest.startswith(alias):
                continue
            made += link(tree, CACHE_IN_IMAGE + '/' + BASE + alias + rest, name)
            made += link(tree, BASE + alias + rest, CACHE_IN_IMAGE + '/' + name)
    print('cachesuffix: %d symlinks for suffix %r under %s' % (made, suffix, tree))


if __name__ == '__main__':
    main(sys.argv)
