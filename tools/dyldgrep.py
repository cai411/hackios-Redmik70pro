"""_summary_

Find, in dyld's source, how the shared cache file name is built: the base name,
the architecture part, and the ".development"/".customer" suffix that a
development install adds. Reading it here is faster than guessing file names on
the image.
"""
import os
import re
import sys

SRC = sys.argv[1]
PATTERN = sys.argv[2] if len(sys.argv) > 2 else r'x1|\.development|\.customer|forceCustomerCache|forceDevCache|cacheSubType|ARCH_NAME'

for name in sorted(os.listdir(SRC)):
	if not name.endswith(('.cpp', '.h')):
		continue

	with open(os.path.join(SRC, name), encoding='utf8', errors='replace') as f:
		text = f.read()

	for m in re.finditer(PATTERN, text):
		line = text.count('\n', 0, m.start()) + 1
		start = text.rfind('\n', 0, m.start()) + 1
		end = text.find('\n', m.start())
		print('%s:%d: %s' % (name, line, text[start:end].strip()[:170]))
