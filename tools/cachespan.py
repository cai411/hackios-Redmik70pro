"""_summary_

Print the unslid address extent of a dyld shared cache from its header, and
compare it with the shared region the kernel reserves (SHARED_REGION_BASE /
SHARED_REGION_SIZE). The cache is mapped with MAP_FIXED at sms_address, so a
cache that reaches past the region cannot be mapped at all.
"""
import struct
import sys

BASE = 0x180000000  # arm64 SHARED_REGION_BASE in xnu
SIZE = 0x1C0000000  # 7 GiB, as patched in hk/kernel/patches/0005-vm.patch


def main():
	path = sys.argv[1]
	data = open(path, 'rb').read(0x1000)
	magic = data[:16].rstrip(b'\0').decode('ascii', 'replace')
	mapping_offset, mapping_count = struct.unpack_from('<II', data, 16)

	print('magic %r mappingOffset 0x%x count %d' % (magic, mapping_offset, mapping_count))
	lo = None
	hi = 0

	for i in range(mapping_count):
		o = mapping_offset + i * 32
		addr, size, file_off, maxprot, initprot = struct.unpack_from('<QQQII', data, o)
		end = addr + size
		hi = max(hi, end)
		lo = addr if lo is None else min(lo, addr)
		print('%2d 0x%011x - 0x%011x size 0x%010x file 0x%x' % (i, addr, end, size, file_off))

	print('cache span 0x%011x - 0x%011x' % (lo, hi))
	print('region     0x%011x - 0x%011x' % (BASE, BASE + SIZE))
	print('fits       %s (over by 0x%x)' % (hi <= BASE + SIZE, max(0, hi - (BASE + SIZE))))


main()
