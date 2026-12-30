import plistlib
import sys

p = sys.argv[1]
raw = open(p, 'rb').read()
print('file %s %d bytes, starts %r' % (p, len(raw), raw[:16]))
try:
    v = plistlib.loads(raw)
except Exception as exc:  # noqa: BLE001
    print('parse failed:', type(exc).__name__, exc)
    raise SystemExit(1)
print('top type', type(v).__name__)
if isinstance(v, dict):
    keys = list(v)[:12]
    print('keys', len(v), keys)
    for k in keys:
        item = v[k]
        print('  %-40s %s' % (k, type(item).__name__),
              (len(item) if hasattr(item, '__len__') else item))
