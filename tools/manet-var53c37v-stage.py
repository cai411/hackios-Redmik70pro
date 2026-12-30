"""Extend the verified c37u ring before its final wrap."""
from pathlib import Path
import sys

board = Path(sys.argv[1])
base = Path.home() / 'manet-build/var53c37u-clean'
batch = board/'manet-var53c23-batches.h'
for p in (batch,):
    assert p.read_bytes() == (base/'hk/drivers/board'/p.name).read_bytes(), p

s = batch.read_text()
before = 'static bool c29_run('
wrap = '    /* Consume only initialized NOPs'
assert s.count(before) == s.count(wrap) == 1
s = s.replace(before, Path(__file__).with_name('manet-var53c37v-stream.h').read_text()+'\n'+before)
s = s.replace(wrap, """#ifndef B53_HOST
    __atomic_store_n(&c25_window,0,__ATOMIC_RELEASE);
#endif
    if (!v_run(a,ring,&pos,src,slots)) return false;
""" + wrap)
batch.write_text(s)

