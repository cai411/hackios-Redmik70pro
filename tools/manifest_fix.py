"""Fix the manifest lines that tools/reald.py invalidated.

slt2manifest writes etc/var/tmp as symbolic links because that is what the
7z listing says they are.  reald.py turned those three into real directories,
so the manifest has to agree or mkapfs builds a link where a directory should
be.  Anything the tree has and the manifest does not is appended as it is on
disk.

usage: manifest_fix.py MANIFEST TREE
"""

import os
import sys

DIRS = ('etc', 'var', 'tmp')


def long_path(p):
    return ('\\\\?\\' + os.path.abspath(p)) if os.name == 'nt' else p


main_path, tree = sys.argv[1], sys.argv[2]
with open(main_path, 'r', encoding='utf-8') as f:
    lines = [ln.rstrip('\n') for ln in f if ln.strip()]

fixed, seen = [], set()
for ln in lines:
    fields = ln.split('\t')
    path = fields[3] if len(fields) > 3 else ''
    if path in DIRS:
        ln = '40755\t0\t0\t%s' % path
    fixed.append(ln)
    seen.add(path)

extra = []
rc = os.path.join(tree, 'etc', 'rc')
if os.path.exists(long_path(rc)):
    if 'etc/rc' not in seen:
        extra.append('100755\t0\t0\tetc/rc')
for rel in ('sbin/launchd.darwin', 'sbin/t1'):
    if rel not in seen and os.path.exists(long_path(os.path.join(tree, rel))):
        extra.append('100755\t0\t0\t%s' % rel)
for prefix in ('dyldc', 'System/Library/Caches/com.apple.dyld'):
    cache = os.path.join(tree, *prefix.split('/'))
    if os.path.islink(long_path(cache)):
        if prefix not in seen:
            extra.append('120755\t0\t0\t%s\t%s' % (prefix, os.readlink(long_path(cache))))
            seen.add(prefix)
        continue
    if not os.path.isdir(long_path(cache)):
        continue
    for name in os.listdir(long_path(cache)):
        rel = prefix + '/' + name
        if rel in seen:
            continue
        full = long_path(os.path.join(cache, name))
        if os.path.islink(full):
            extra.append('120755\t0\t0\t%s\t%s' % (rel, os.readlink(full)))
        else:
            extra.append('100644\t0\t0\t%s' % rel)
for prefix in ('System/Library/Caches',):
    rel = prefix
    if rel not in seen and os.path.isdir(long_path(os.path.join(tree, *prefix.split('/')))):
        extra.append('40755\t0\t0\t%s' % rel)


# tzinit wants /var/db/timezone to exist with zoneinfo inside it, or it exits 2
# and launchd panics the machine ("boot task failure: tzinit").
for top in ('private/var', 'var'):
    for rel in (top + '/db', top + '/db/timezone'):
        if rel not in seen and os.path.isdir(long_path(os.path.join(tree, *rel.split('/')))):
            extra.append('40755\t0\t0\t%s' % rel)
            seen.add(rel)
    for name in ('zoneinfo', 'localtime'):
        rel = top + '/db/timezone/' + name
        if rel in seen:
            continue
        full = long_path(os.path.join(tree, *rel.split('/')))
        if os.path.islink(full):
            extra.append('120755\t0\t0\t%s\t%s' % (rel, os.readlink(full)))
            seen.add(rel)

with open(main_path, 'w', encoding='utf-8', newline='\n') as f:
    for ln in fixed + extra:
        f.write(ln + '\n')

print('manifest_fix: %d lines (%d added), etc/var/tmp are directories' % (len(fixed) + len(extra), len(extra)))
