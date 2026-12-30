"""Replace the symlinks this bring-up depends on with real files.

The APFS driver in HakiOS does not follow a symbolic link: init's own self test
says "[FAIL] follow a symlink to a directory" and /etc/motd (which is reached as
/etc, a link to private/etc) comes back ENOENT.  Everything we need at boot has
been reached through one of those links:

  etc                                  -> private/etc        /etc/rc
  var, tmp                             -> private/...
  System/Library/Caches/com.apple.dyld -> /private/preboot/...

so put a real directory where the link was, with the same content behind it:

  * a directory link becomes a directory, its entries hard linked in (same
    volume, so no extra space is used)
  * a file link becomes a copy of its target

usage: reald.py TREE [--cache DIR] [--rc FILE]
"""

import os
import shutil
import sys

CACHE = 'dyld_shared_cache_arm64e'


def long_path(path):
    if os.name == 'nt':
        return '\\\\?\\' + os.path.abspath(path)
    return path


def force(func, path, exc):
    try:
        os.chmod(path, 0o777)
        func(path)
    except OSError:
        pass


def link_or_copy(src, dst):
    try:
        os.link(long_path(src), long_path(dst))
    except OSError:
        shutil.copy2(long_path(src), long_path(dst))
        try:
            os.chmod(long_path(dst), 0o755)
        except OSError:
            pass


def materialize(tree, rel):
    path = os.path.join(tree, rel)
    if not os.path.islink(long_path(path)):
        return False
    target = os.readlink(long_path(path))
    resolved = target if os.path.isabs(target) else os.path.join(os.path.dirname(path), target)
    if not os.path.isdir(long_path(resolved)):
        return False
    os.unlink(long_path(path))
    os.makedirs(long_path(path), exist_ok=True)
    for name in os.listdir(long_path(resolved)):
        src = os.path.join(resolved, name)
        dst = os.path.join(path, name)
        if os.path.isdir(long_path(src)) and not os.path.islink(long_path(src)):
            shutil.copytree(long_path(src), long_path(dst), symlinks=False,
                            ignore_dangling_symlinks=True)
        else:
            link_or_copy(src, dst)
    print('reald: %s is a directory now (%d entries from %s)' % (rel, len(os.listdir(long_path(path))), target))
    return True


def main():
    tree = sys.argv[1]
    cache = None
    rc = '/bin/sh'
    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == '--cache':
            cache = args[i + 1]
            i += 2
        elif args[i] == '--rc':
            rc = args[i + 1]
            i += 2
        else:
            i += 1

    for rel in ('etc', 'var', 'tmp'):
        materialize(tree, rel)

    rc_path = os.path.join(tree, 'etc', 'rc')
    with open(long_path(rc_path), 'w', encoding='utf-8', newline='\n') as f:
        f.write(rc + '\n')
    os.chmod(long_path(rc_path), 0o755)
    print('reald: etc/rc is %r' % rc)

    caches = os.path.join(tree, 'System', 'Library', 'Caches', 'com.apple.dyld')
    if os.path.islink(long_path(caches)):
        os.unlink(long_path(caches))
        os.makedirs(long_path(caches), exist_ok=True)
        src = cache or os.path.join(tree, 'private', 'preboot', 'Cryptexes', 'OS',
                                    'System', 'Library', 'Caches', 'com.apple.dyld')
        n = 0
        for name in os.listdir(long_path(src)):
            link_or_copy(os.path.join(src, name), os.path.join(caches, name))
            n += 1
        print('reald: System/Library/Caches/com.apple.dyld holds %d real files' % n)

    print('reald: done')


if __name__ == '__main__':
    main()
