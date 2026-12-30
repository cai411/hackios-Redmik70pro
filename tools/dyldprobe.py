import re
import sys

p = sys.argv[1] if len(sys.argv) > 1 else r'ios27\rootfs\usr\lib\dyld'
d = open(p, 'rb').read()
print('file', len(d))

for m in re.finditer(rb'preboot', d):
    s = max(0, m.start() - 140)
    e = min(len(d), m.start() + 180)
    txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in d[s:e])
    print(m.start(), txt)
    print()

print('=== candidates ===')
for pat in [rb'kern\.[a-z_]*ignition[a-z_]*', rb'ignition_[a-z_]+',
            rb'preboot[a-zA-Z_/]*', rb'/[a-zA-Z/]*preboot[a-zA-Z/]*']:
    for m in sorted(set(re.findall(pat, d))):
        print(pat, m)
