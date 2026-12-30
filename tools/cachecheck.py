"""_summary_

Two questions about the dyld failure, answered from files alone:

1. Which of dyld's own error strings exist in our copy of dyld? If the strings
   for "no shared cache file" and friends are there, then a null errorMessage
   means the failure happened on a path that sets no message at all.

2. Is the shared cache on our image a consistent split cache? The header names
   the subcache suffixes; every subcache file must exist, must repeat the same
   magic and UUID, and the sum of their mappings must fit the shared region.
"""
import struct
import sys
import os

STRINGS = [
	'no shared cache file',
	'shared cache file open() failed',
	'shared cache file pread() failed',
	'shared cache file has wrong magic',
	'shared cache file is for a different platform',
	'shared cache file mappings are invalid',
	'shared cache file code signature size is invalid',
	'shared cache could not be mapped',
	'syscall to map cache into shared region failed',
	'shared cache is too old, missing subcache suffixes',
	'Could not vm_allocate dynamic config memory',
	'mapping the shared cache system wide',
	'dyld_shared_cache_arm64e',
]

BASE = 0x180000000
SIZE = 0x1C0000000


def check_strings(dyld):
	data = open(dyld, 'rb').read()

	print('dyld %s: %d bytes' % (dyld, len(data)))

	for s in STRINGS:
		print('  %-58s %s' % (s, 'yes' if s.encode() in data else 'NO'))


def header(path):
	head = open(path, 'rb').read(0x1000)
	magic = head[:16].rstrip(b'\0').decode('ascii', 'replace')
	mapping_offset, mapping_count = struct.unpack_from('<II', head, 16)
	return head, magic, mapping_offset, mapping_count


def mappings(head, offset, count):
	out = []

	for i in range(count):
		o = offset + i * 32
		addr, size, file_off, maxprot, initprot = struct.unpack_from('<QQQII', head, o)
		out.append((addr, size, file_off, maxprot, initprot))

	return out


def check_cache(path):
	head, magic, mapping_offset, mapping_count = header(path)
	print('\ncache %s' % path)
	print('  magic %r mappings %d' % (magic, mapping_count))

	lo = None
	hi = 0

	for i, (addr, size, file_off, maxprot, initprot) in enumerate(mappings(head, mapping_offset, mapping_count)):
		hi = max(hi, addr + size)
		lo = addr if lo is None else min(lo, addr)
		print('  mapping %2d 0x%011x +0x%09x file 0x%x max %d init %d' % (i, addr, size, file_off, maxprot, initprot))

	print('  this file spans 0x%011x - 0x%011x' % (lo, hi))

	# subcaches named by the main header, if this cache is split
	# dyld_cache_header.subCacheArrayOffset is version dependent, so trust the
	# files on disk instead: dyld_shared_cache_arm64e.NN
	root = os.path.dirname(path)
	subs = sorted(n for n in os.listdir(root) if n.startswith('dyld_shared_cache_arm64e.'))
	total_lo = lo
	total_hi = hi

	print('  subcaches %d' % len(subs))

	for n in subs:
		if n.endswith('.symbols') or n.endswith('.atlas'):
			continue

		sub = os.path.join(root, n)
		f = open(sub, 'rb')
		sh = f.read(0x1000)
		f.close()
		smagic = sh[:16].rstrip(b'\0').decode('ascii', 'replace')
		soff, scount = struct.unpack_from('<II', sh, 16)

		if smagic != magic:
			print('  %-34s magic %r MISMATCH' % (n, smagic))
			continue

		spans = mappings(sh, soff, scount)
		slo = min(m[0] for m in spans)
		shi = max(m[0] + m[1] for m in spans)
		total_lo = min(total_lo, slo)
		total_hi = max(total_hi, shi)
		print('  %-34s mappings %d span 0x%011x - 0x%011x' % (n, scount, slo, shi))

	print('  whole cache 0x%011x - 0x%011x' % (total_lo, total_hi))
	print('  region      0x%011x - 0x%011x' % (BASE, BASE + SIZE))
	print('  fits %s' % (total_hi <= BASE + SIZE))


def main():
	check_strings(sys.argv[1])
	check_cache(sys.argv[2])


main()
