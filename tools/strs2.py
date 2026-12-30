import re
import sys

paths = {
    'LCL': r'D:\ios\work\image-tree-prune-lcl-candidate\usr\libexec\launchd_cache_loader',
    'launchd': r'D:\ios\work\image-tree-prune-lcl-candidate\sbin\launchd.darwin',
}
pat = re.compile(rb'[\x20-\x7e]{6,}')
kws = sys.argv[1:] or ['MRM', 'cache', 'send', 'plist', 'unsecure', 'sig', 'launchd']
for name, p in paths.items():
    data = open(p, 'rb').read()
    hits = [m.group().decode() for m in pat.finditer(data)]
    print('=====', name, len(data), 'bytes,', len(hits), 'strings')
    for kw in kws:
        sel = [h for h in hits if kw in h]
        print(' -- %s: %d' % (kw, len(sel)))
        for s in sel[:14]:
            print('    ', s[:110])
