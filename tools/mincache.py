"""Write a minimal launchd cache plist for the A/B parse test.

usage: mincache.py OUT
"""

import plistlib
import sys

cache = {
    'LaunchDaemons': {},
    'AppExtensions': {},
    'AppRemovalServices': {},
    'Symlinks': {},
    'SystemLibraryTreeState': {},
    'VersionNumber': 7,
}
with open(sys.argv[1], 'wb') as f:
    plistlib.dump(cache, f, fmt=plistlib.FMT_BINARY)
print(sys.argv[1], len(open(sys.argv[1], 'rb').read()), 'bytes')
