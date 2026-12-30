"""Read a single linear vendor or ODM extent from manet's local sparse super image."""
from hashlib import sha256
from pathlib import Path
import struct
import sys


def sparse_reader(f):
    magic, ver, _, head, chunk, bs, blocks, count, _ = struct.unpack("<IHHHHIIII", f.read(28))
    if (magic, ver, head, chunk, bs) != (0xed26ff3a, 1, 28, 12, 4096):
        raise ValueError("Unexpected sparse format")
    ranges = []
    pos = 0
    for _ in range(count):
        kind, _, n, length = struct.unpack("<HHII", f.read(chunk))
        size = n * bs
        if length - chunk != {0xcac1: size, 0xcac2: 4, 0xcac3: 0}.get(kind, -1):
            raise ValueError("Bad or unsupported sparse chunk")
        ranges.append((pos, pos + size, kind, f.tell()))
        f.seek(length - chunk, 1)
        pos += size
    if pos != blocks * bs or f.tell() != f.seek(0, 2):
        raise ValueError("Unexpected image size")

    def read(start, size):
        data = bytearray()
        for left, right, kind, offset in ranges:
            a, b = max(start, left), min(start + size, right)
            if b <= a:
                continue
            if kind == 0xcac1:
                f.seek(offset + a - left)
                data.extend(f.read(b - a))
            else:
                f.seek(offset)
                word = f.read(4) if kind == 0xcac2 else bytes(4)
                data.extend((word * ((b - a + 6)//4))[a%4:a%4+b-a])
        if len(data) != size:
            raise ValueError("Missing range")
        return data
    return read


def vendor_extent(read, name="vendor_a"):
    if name not in ("vendor_a", "odm_a", "vendor_dlkm_a"):
        raise ValueError("Unexpected firmware partition")
    h = read(12288, 256)
    if struct.unpack_from("<IHHI", h) != (0x414c5030, 10, 2, 256):
        raise ValueError("Unexpected LP header")
    digest = h[12:44]
    h[12:44] = bytes(32)
    size, = struct.unpack_from("<I", h, 44)
    if sha256(h).digest() != digest or size > 65536:
        raise ValueError("Bad LP header")
    table = read(12544, size)
    if sha256(table).digest() != h[48:80]:
        raise ValueError("Bad LP tables")
    p, count, ps, e, ne, es = struct.unpack_from("<6I", h, 80)
    if (ps, es) != (52, 24):
        raise ValueError("Unexpected entry sizes")
    parts = [struct.unpack_from("<36sIIII", table, p+i*ps) for i in range(count)]
    part, = [x for x in parts if x[0].rstrip(bytes(1)) == name.encode()]
    if part[3] != 1 or part[2] >= ne:
        raise ValueError("Expected single vendor extent")
    n, kind, sector, device = struct.unpack_from("<QIQI", table, e+part[2]*es)
    if kind or device or not 0 < n <= 4194304:
        raise ValueError("Expected linear vendor on super")
    return sector*512, n*512


if __name__ == "__main__":
    with Path(sys.argv[1]).open("rb") as f:
        read = sparse_reader(f)
        name = sys.argv[3] if len(sys.argv) == 4 else "vendor_a"
        start, size = vendor_extent(read, name)
        print(name, start, size, flush=True)
        if read(start+1024, 4) != bytes.fromhex("e2e1f5e0"):
            raise ValueError("Expected EROFS")
        step = 4 << 20
        with Path(sys.argv[2]).open("xb") as out:
            for pos in range(0, size, step):
                out.write(read(start+pos, min(step, size-pos)))
