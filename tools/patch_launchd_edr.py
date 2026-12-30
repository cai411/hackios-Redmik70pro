#!/usr/bin/env python3
"""Remove the jobs/services that stall the software renderer, from an image tree.

  * com.apple.libEDR.Notification out of backboardd's MachServices (both the
    per-job plist and the launchd job cache): with no libhakios injected there
    is no libEDR server, and CoreAnimation waits out libEDR's timeout on every
    display state change (2 frames in 290 s in the reference tree).
  * com.apple.ScreenTimeAgent, com.apple.PerfPowerServices,
    com.apple.PerfPowerServicesExtended: jobs that cost more than they give.
"""
import os
import plistlib
import sys

TREE = sys.argv[1] if len(sys.argv) > 1 else r'D:\ios\work\image-tree-prune-lcl-candidate'
CACHE = os.path.join(TREE, 'System/Library/xpc/launchd.plist')
LD = os.path.join(TREE, 'System/Library/LaunchDaemons')
EDR = 'com.apple.libEDR.Notification'
DROP_JOBS = ['com.apple.ScreenTimeAgent', 'com.apple.PerfPowerServices', 'com.apple.PerfPowerServicesExtended']


def strip_edr(d, tag):
    ms = d.get('MachServices')
    if isinstance(ms, dict) and EDR in ms:
        del ms[EDR]
        print(f'{tag}: dropped {EDR}')
    return d


def main():
    with open(CACHE, 'rb') as f:
        cache = plistlib.load(f)
    ld = cache.get('LaunchDaemons', {})
    for k in list(ld):
        base = os.path.basename(k)
        if base in ('com.apple.backboardd.plist',):
            strip_edr(ld[k], f'cache {base}')
        if base[:-len('.plist')] in DROP_JOBS:
            del ld[k]
            print(f'cache: dropped job {base}')
    # AppExtensions / AppRemovalServices / Symlinks may name the dropped jobs too
    for section in ('AppExtensions', 'AppRemovalServices', 'Symlinks'):
        sec = cache.get(section)
        if isinstance(sec, dict):
            for k in list(sec):
                if os.path.basename(k)[:-len('.plist')] in DROP_JOBS:
                    del sec[k]
                    print(f'cache[{section}]: dropped {k}')
    with open(CACHE, 'wb') as f:
        plistlib.dump(cache, f, fmt=plistlib.FMT_BINARY)
    print('wrote', CACHE, os.path.getsize(CACHE), 'bytes')

    p = os.path.join(LD, 'com.apple.backboardd.plist')
    with open(p, 'rb') as f:
        d = plistlib.load(f)
    strip_edr(d, p)
    with open(p, 'wb') as f:
        plistlib.dump(d, f, fmt=plistlib.FMT_BINARY)

    for name in DROP_JOBS:
        q = os.path.join(LD, name + '.plist')
        if os.path.exists(q):
            os.remove(q)
            print('removed', q)


if __name__ == '__main__':
    main()
