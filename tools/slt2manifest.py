"""slt2manifest.py: the file modes of a 7z technical listing, as an mkapfs manifest.

Windows keeps no mode a Darwin image can use: a file copied out of the dmg with shutil.copy2 or
os.link comes back 0644, so every executable in image-tree-prune would be stored without its x
bits and Darwin would refuse to exec it (ENOEXEC / EACCES).  The listing 7z makes of the same
dmg does carry them -- "Mode = -rwxr-xr-x" -- so this turns those into the lines mkapfs reads:

    mode in octal with the type bits, uid, gid, path

Only paths the tree actually has are written (a path only in a manifest is made by mkapfs, and
we want nothing made).  sbin/init and sbin/launchd are ours, not Apple's, and are added.

usage: slt2manifest.py LISTING TREE -o MANIFEST
"""
import os
import sys

TYPE = {'-': 0o100000, 'd': 0o040000, 'l': 0o120000, 'b': 0o060000, 'c': 0o020000, 'p': 0o010000,
        's': 0o140000}

# ours, not Apple's: always executable
OURS = ('sbin/init', 'sbin/launchd', 'sbin/stage0', 'sbin/child', 'sbin/var_store', 'sbin/t1')


def mode_of(text):
    if len(text) < 10 or text[0] not in TYPE:
        return None
    bits = 0
    for i, ch in enumerate(text[1:10]):
        if ch not in '-rwxst':
            return None
        if ch in 'rwxst':
            bits |= 1 << (8 - i)
    return TYPE[text[0]] | bits


def tree_paths(root):
    """The paths the tree has.  os.walk drops silently whatever path is over MAX_PATH, so on
    Windows it is walked through the \\?\ form; without it only the top level came back."""
    seen = set()
    root = os.path.abspath(root)
    walk = ('\\\\?\\' + root) if os.name == 'nt' else root
    for dp, dn, fns in os.walk(walk):
        rel = dp[len(walk) + 1:].replace(os.sep, '/')
        for d in dn:
            seen.add((rel + '/' + d) if rel else d)
        for f in fns:
            seen.add((rel + '/' + f) if rel else f)
    return seen


def main():
    if len(sys.argv) < 4 or sys.argv[3] != '-o':
        sys.exit(__doc__)
    listing, tree, out = sys.argv[1], sys.argv[2], sys.argv[4]
    have = tree_paths(tree)
    print('slt2manifest: the tree has %d paths' % len(have))
    out_lines = {}
    with open(listing, encoding='utf-8', errors='replace') as f:
        path = None
        for line in f:
            line = line.rstrip('\r\n')
            if ' = ' in line:
                k, v = line.split(' = ', 1)
                if k == 'Path':
                    path = v.replace('\\', '/')
                elif k == 'Mode' and path is not None:
                    m = mode_of(v)
                    if m is not None and path in have:
                        out_lines[path] = '%o\t0\t0\t%s' % (m, path)
                    path = None
            elif not line:
                path = None
    for p in OURS:
        if p in have:
            out_lines[p] = '100755\t0\t0\t%s' % p
    # symlinks the tree has (a path the listing knows nothing about, e.g. the
    # aliases tools/cachesuffix.py makes): mkapfs needs the target as a fifth field
    root = os.path.abspath(tree)
    links = 0
    for p in have:
        full = os.path.join(root, p.replace('/', os.sep))
        if os.path.islink(full):
            target = os.readlink(full).replace('\\', '/')
            out_lines[p] = '120755\t0\t0\t%s\t%s' % (p, target)
            links += 1
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        for p in sorted(out_lines):
            f.write(out_lines[p] + '\n')
    execs = sum(1 for v in out_lines.values() if v.startswith('1007'))
    print('slt2manifest: %d entries (%d executable, %d symlinks) -> %s' % (len(out_lines), execs, links, out))


main()
