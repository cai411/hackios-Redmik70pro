"""_summary_

Expand an APFS file that 7z left compressed with LZBITMAP.

7z extracts such a file as an empty file plus two NTFS alternate streams,
"NAME:com.apple.decmpfs" (the compression header) and
"NAME:com.apple.ResourceFork" (a table of block offsets and the compressed
blocks). This writes the real contents into NAME and deletes the streams, which
is what hk/kernel/deps/build/lzbitmap/unzbm.c does on a system that can build
it -- here the decompressor is zbitmap.dll, built from the same libzbitmap.c.

  expandzbm.py ZBITMAP.DLL NAME...

A file that is not LZBITMAP compressed is left alone.
"""
import ctypes
import os
import struct
import sys

BLOCK = 0x10000
LZBITMAP_RSRC = 14

dll = ctypes.CDLL(sys.argv[1])
dll.zbm_decompress.restype = ctypes.c_int
dll.zbm_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def expand(name):
	header_path = name + ':com.apple.decmpfs'
	fork_path = name + ':com.apple.ResourceFork'

	if not os.path.exists(header_path):
		return 'plain'

	with open(header_path, 'rb') as f:
		header = f.read()

	if len(header) < 16 or header[:4] != b'fpmc' or struct.unpack_from('<I', header, 4)[0] != LZBITMAP_RSRC:
		return 'not lzbitmap'

	size = struct.unpack_from('<Q', header, 8)[0]

	with open(fork_path, 'rb') as f:
		fork = f.read()

	blocks = (size + BLOCK - 1) // BLOCK

	if (blocks + 1) * 4 > len(fork):
		return 'block table does not fit (%d blocks, %d bytes)' % (blocks, len(fork))

	out = bytearray()

	for b in range(blocks):
		start, end = struct.unpack_from('<II', fork, 4 * b)

		if start < 0:
			return 'offsets'

		want = min(BLOCK, size - b * BLOCK)

		# a block that did not shrink is stored as it is behind one byte, 0xff
		if start < end <= len(fork) and end - start == want + 1 and fork[start] == 0xff:
			out += fork[start + 1:start + 1 + want]
			continue

		dest = ctypes.create_string_buffer(want + 1)
		got = ctypes.c_size_t(0)
		ret = dll.zbm_decompress(dest, want, fork[start:end], end - start, ctypes.byref(got))

		if ret != 0 or got.value != want:
			return 'block %d: ret %d, %d of %d bytes' % (b, ret, got.value, want)

		out += dest.raw[:want]

	with open(name, 'wb') as f:
		f.write(out)

	for p in (header_path, fork_path):
		try:
			os.remove(p)
		except OSError:
			pass

	return 'expanded %d bytes' % len(out)


for name in sys.argv[2:]:
	print('%s: %s' % (name, expand(name)))
