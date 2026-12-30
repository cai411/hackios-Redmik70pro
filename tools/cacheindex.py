"""_summary_

Read the split cache's own index: the main header names every subcache by file
suffix, and dyld opens exactly those names. Whatever the directory holds is
irrelevant -- if a suffix in this table has no file, or its file is truncated,
dyld fails and the caller sees only "cache not loaded" with no reason.

Offsets follow dyld_cache_format.h: subCacheArrayOffset at 392, its count at 396,
and each entry is uuid[16], cacheVMOffset u64, fileSuffix[32].
"""
import os
import struct
import sys

ROOT = sys.argv[1]
MAIN = os.path.join(ROOT, 'dyld_shared_cache_arm64e')

head = open(MAIN, 'rb').read(0x70000)

magic = head[:16].rstrip(b'\0').decode('ascii', 'replace')
mapping_offset, mapping_count = struct.unpack_from('<II', head, 16)
code_sig_offset, code_sig_size = struct.unpack_from('<QQ', head, 40)
cache_type = struct.unpack_from('<Q', head, 104)[0]
platform, fmt = struct.unpack_from('<II', head, 216)
region_start, region_size, max_slide = struct.unpack_from('<QQQ', head, 224)
array_offset, array_count = struct.unpack_from('<II', head, 392)

print('magic            %r' % magic)
print('mappings         %d at 0x%x' % (mapping_count, mapping_offset))
print('code signature   0x%x +0x%x' % (code_sig_offset, code_sig_size))
print('cacheType        %d' % cache_type)
print('platform/format  %d / 0x%08x' % (platform, fmt))
print('region           0x%x +0x%x (maxSlide 0x%x)' % (region_start, region_size, max_slide))
print('subCacheArray    0x%x, %d entries' % (array_offset, array_count))

missing = []
truncated = []

for i in range(array_count):
	o = array_offset + i * 56
	uuid = head[o:o + 16].hex()
	vm = struct.unpack_from('<Q', head, o + 16)[0]
	suffix = head[o + 24:o + 56].split(b'\0')[0].decode('ascii', 'replace')
	name = 'dyld_shared_cache_arm64e' + suffix
	path = os.path.join(ROOT, name)

	if not os.path.exists(path):
		missing.append(name)
		print('%3d %-40s vm 0x%011x MISSING' % (i, suffix, vm))
		continue

	size = os.path.getsize(path)

	if size < 0x4000:
		truncated.append((name, size))
		print('%3d %-40s vm 0x%011x file %d bytes TRUNCATED' % (i, suffix, vm, size))
		continue

	sub = open(path, 'rb').read(0x4000)
	soff, scount = struct.unpack_from('<II', sub, 16)
	need = 0

	for k in range(scount):
		q = soff + k * 32
		addr, msize, foff, maxprot, initprot = struct.unpack_from('<QQQII', sub, q)
		need = max(need, foff + msize)

	flag = '' if need <= size else ' header wants %d' % need
	print('%3d %-40s vm 0x%011x file %d mappings %d%s' % (i, suffix, vm, size, scount, flag))

	# the subcache uuid recorded in the main index must match the file's own
	if sub[88:104].hex() != uuid:
		print('      uuid mismatch: index %s file %s' % (uuid, sub[88:104].hex()))

print('missing %d, truncated %d' % (len(missing), len(truncated)))

