"""Build system.var47.manifest = system.var46.manifest + the P0-1 activation
pre-seed rows.

var46's manifest already carries hakios/var/root, hakios/var/root/Library and
hakios/var/root/Library/Preferences. P0-1 adds the Lockdown record and the
mobileactivationd system-data container; the parent dirs are inserted before
their children so apply_manifest (which walks the file in order) sees each
directory before the files inside it.
"""
import sys

src = sys.argv[1]
dst = sys.argv[2]
ARK = '3F2A9C1E-5B7D-4A62-9E10-8C4D6B2F77A1'

rows = [
    ('040755', '0', '0', 'hakios/var/root/Library/Lockdown'),
    ('040755', '0', '0', 'hakios/var/containers'),
    ('040755', '0', '0', 'hakios/var/containers/Data'),
    ('040755', '0', '0', 'hakios/var/containers/Data/System'),
    ('040755', '501', '501', 'hakios/var/containers/Data/System/' + ARK),
    ('040755', '501', '501', 'hakios/var/containers/Data/System/' + ARK + '/Library'),
    ('040755', '501', '501', 'hakios/var/containers/Data/System/' + ARK + '/Library/internal'),
    ('100644', '0', '0', 'hakios/var/root/Library/Lockdown/data_ark.plist'),
    ('100644', '0', '0', 'hakios/var/containers/Data/System/' + ARK + '/.com.apple.mobile_container_manager.metadata.plist'),
    ('100600', '501', '501', 'hakios/var/containers/Data/System/' + ARK + '/Library/internal/data_ark.plist'),
]

with open(src, 'r', encoding='utf-8') as f:
    lines = f.read().splitlines()

# Anchor: insert right after hakios/var/root/Library/Preferences's last entry.
# Find the last line that is a hakios/var/root/Library/Preferences child.
anchor = None
for i, ln in enumerate(lines):
    if ln.startswith('100644\t0\t0\thakios/var/root/Library/Preferences/'):
        anchor = i
if anchor is None:
    # fallback: after hakios/var/root/Library/Preferences dir line
    for i, ln in enumerate(lines):
        if ln.rstrip() == '040755\t0\t0\thakios/var/root/Library/Preferences':
            anchor = i
        break
if anchor is None:
    raise SystemExit('anchor not found')

out = lines[:anchor + 1] + ['\t'.join(r) for r in rows] + lines[anchor + 1:]
with open(dst, 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(out) + '\n')
print('%s -> %s: %d rows, +%d activation rows' % (src, dst, len(out), len(rows)))
