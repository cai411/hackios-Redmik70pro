"""Append isolated blend tests after the final scale fence, before ring wrap."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / 'manet-var53c23-batches.h'
s = p.read_text()
anchor = 'static bool c29_run('
wrap = '    /* Consume only initialized NOPs'
assert s.count(anchor) == s.count(wrap) == 1
s = s.replace(anchor, Path(__file__).with_name('manet-var53c37u-blend.h').read_text() + '\n' + anchor)
s = s.replace(wrap, '    if (!u_run(a,ring,&pos,src,slots[0],count)) return false;\n' + wrap)
p.write_text(s)
