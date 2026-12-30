import plistlib
import sys

path = sys.argv[1]
d = plistlib.load(open(path, 'rb'))
ld = d.get('LaunchDaemons', {})
keys = sorted(ld)
print('LaunchDaemons entries:', len(keys))
for k in keys[:12]:
    print(' ', k)
print('--- sample entry')
k0 = keys[0]
v = ld[k0]
print(k0)
for kk, vv in v.items():
    print('   %-24s %r' % (kk, vv if not isinstance(vv, (dict, list)) else str(vv)[:160]))
print('--- Symlinks', d.get('Symlinks'))
print('--- VersionNumber', d.get('VersionNumber'))
print('--- SystemLibraryTreeState keys', list(d.get('SystemLibraryTreeState', {}))[:8])
