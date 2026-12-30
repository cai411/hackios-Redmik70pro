"""Expand a release frame to four drawers only for a full panel snapshot."""
from pathlib import Path
import sys

fb = Path(sys.argv[1]).parent / 'iokit/MiniIOMobileFramebuffer.cpp'
base = Path.home() / 'manet-build/var53c37p-clean'
assert fb.read_bytes() == (base / fb).read_bytes()
source = fb.read_text()
anchor = '        if(pixelsK<144000)job.workers34=1;'
assert source.count(anchor) == 1
source = source.replace(anchor, """        // workers34 == 2 already excludes diff mode and an incomplete pool.
        // The presenter recomputes the budget at the next swap.
        if (pixelsK == 1440u * 3200u && job.workers34 == 2 && fThreads == 4) {
            fFrameDrawers = 4;
            job.workers34 = 4;
        } else if (pixelsK < 144000) {
            job.workers34 = 1;
        }""")
fb.write_text(source)
