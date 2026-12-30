"""_summary_

Check every split cache file against its own header: a mapping may describe more
bytes than the file actually holds (a truncated copy), and a zero length file
makes dyld's pread of the header fail. Both look like "no dyld cache" from the
outside, because dyld reports a subcache failure through a local load info and
leaves the caller's error message empty.
"""
import os
import struct
import sys

ROOT = sys.argv[1]

bad = 0

for name in sorted(os.listdir(ROOT)):
	if not name.startswith('dyld_shared_cache_arm64e.'):
		continue

	path = os.path.join(ROOT, name)
	size = os.path.getsize(path)

	if size < 0x4000:
		print('%-36s file %d bytes: too small to hold a header' % (name, size))
		bad += 1
		continue

	with open(path, 'rb') as f:
		head = f.read(0x4000)

	magic = head[:16].rstrip(b'\0').decode('ascii', 'replace')

	if magic != 'dyld_v1  arm64e':
		print('%-36s magic %r' % (name, magic))
		bad += 1
		continue

	off, count = struct.unpack_from('<II', head, 16)
	need = 0

	if off < 16 or off > 0x4000 or count == 0 or count > 64:
		print('%-36s header offsets look wrong: mappingOffset 0x%x count %d' % (name, off, count))
		bad += 1
		continue

	for i in range(count):
		o = off + i * 32
		addr, msize, foff, maxprot, initprot = struct.unpack_from('<QQQII', head, o)
		need = max(need, foff + msize)

	if magic != 'dyld_v1  arm64e':
		print('%-36s magic %r' % (name, magic))
		bad += 1
	elif need > size:
		print('%-36s header wants %d bytes, file has %d' % (name, need, size))
		bad += 1

print('%d files, %d with problems' % (len([n for n in os.listdir(ROOT) if n.startswith('dyld_shared_cache_arm64e.')]), bad))
