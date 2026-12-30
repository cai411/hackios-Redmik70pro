"""Use a dedicated 128 KiB instruction BO, above NativeMetal's small slab threshold."""
from pathlib import Path
import sys


def dedicated(source):
    changes = [
        ("ib.bytes!=16384", "ib.bytes!=131072"),
        ("ib.va>baseVA+0x1bc000", "ib.va>baseVA+0x1a0000"),
        ("for(unsigned i=0;i<4;i++){\n            uint64_t pa=physical(ib.mem,",
         "for(unsigned i=0;i<32;i++){\n            uint64_t pa=physical(ib.mem,"),
        ("memset(leaf,0,32); // CPU-only IB", "memset(leaf,0,32*sizeof(*leaf)); // CPU-only IB"),
    ]
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError(old)
        source = source.replace(old, new)
    return source


if __name__ == "__main__":
    board = Path(sys.argv[1])
    old = Path.home() / "manet-build/var53c37z12-clean/hk/drivers"
    fb = board.parent / "iokit/MiniIOMobileFramebuffer.cpp"
    for file in [fb, board/"manet-var53c1-ring.h", board/"manet-var53c20-worker.h", board/"manet-var53b5y.h"]:
        if file.read_bytes() != (old/file.parent.name/file.name).read_bytes():
            raise ValueError(file)
    fb.write_text(dedicated(fb.read_text()))
