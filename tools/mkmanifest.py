"""Write an mkapfs manifest that fixes the permission bits os.stat() cannot give on Windows.

mkapfs.py takes every mode from st_mode; on Windows no file has an execute bit, so the
system image came out with /sbin/launchd (our stage0) not executable and the kernel
answered errno 13 at exec.  This walks the staged tree and says, per entry, what the
mode has to be: a directory 040755, a Mach-O/ELF/script 100755, anything else 100644.
"""
import os, stat, sys

MACHO = (b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe', b'\xfe\xed\xfa\xcf',
         b'\xfe\xed\xfa\xce', b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca')
ELF = b'\x7fELF'

def executable(path):
    try:
        with open(path, 'rb') as f:
            head = f.read(4)
    except OSError:
        return False
    if head in MACHO or head == ELF or head[:2] == b'#!':
        return True
    return False

def main():
    root, out = sys.argv[1], sys.argv[2]
    rows, dirs, exes, plain, links = [], 0, 0, 0, 0
    def relof(base, name):
        rel_base = os.path.relpath(base, root)
        return name if rel_base == '.' else rel_base.replace('\\', '/') + '/' + name
    for base, dnames, fnames in os.walk(root):
        for d in dnames:
            full = os.path.join(base, d)
            rel = relof(base, d)
            if os.path.islink(full):
                # a symlink is a file of the image, not a directory to walk into: the cache path
                # /System/Library/Caches/com.apple.dyld is one, standing in for the cryptex mount
                rows.append('120755\t0\t0\t' + rel + '\t' + os.readlink(full).replace('\\', '/'))
                links += 1
                continue
            rows.append('040755\t0\t0\t' + rel)
            dirs += 1
        for f in fnames:
            full = os.path.join(base, f)
            rel = relof(base, f)
            if os.path.islink(full):
                rows.append('120755\t0\t0\t' + rel + '\t' + os.readlink(full).replace('\\', '/'))
                links += 1
                continue
            if executable(full):
                rows.append('100755\t0\t0\t' + rel)
                exes += 1
            else:
                rows.append('100644\t0\t0\t' + rel)
                plain += 1
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')
    print('manifest: %d entries (%d dirs, %d executable, %d plain, %d symlinks) -> %s'
          % (len(rows), dirs, exes, plain, links, out))
    for probe in ('sbin/launchd', 'sbin/launchd.darwin', 'usr/lib/dyld'):
        hit = [r for r in rows if r.endswith('\t' + probe)]
        print('  %-24s %s' % (probe, hit[0].split('\t')[0] if hit else 'ABSENT'))

main()
