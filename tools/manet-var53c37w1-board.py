"""Keep GPU/gesture evidence in the retained window; limit dirtied panel spans."""
from pathlib import Path
import sys

board=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c37w-clean'
fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
touch=board/'goodix.c'
for p in (fb,touch):
    assert p.read_bytes()==(base/p).read_bytes(),p

def change(s,old,new,count=1):
    assert s.count(old)==count,old
    return s.replace(old,new)

touch.write_text(change(touch.read_text(),'ms>=195000','ms>=242000'))
s=fb.read_text()
# The snapshot comparison already dirties the previous dot. Round the new
# coverage out to source blocks (46 px -> 80 panel px) with filter margins.
s=change(s,'            for (unsigned y=868;y<924;y++) {',"""            unsigned step=(request-1)%134;
            unsigned center=222+24+5*(step<=67 ? step : 134-step);
            uint16_t lo=(uint16_t)(((center-24)/46-1)*80);
            uint16_t hi=(uint16_t)(((center+24+45)/46+1)*80);
            for (unsigned y=868;y<924;y++) {""")
s=change(s,'                bounds[y]={0,1440};',"""                if (y>=872 && y<920) {
                    if (bounds[y].lo>lo) bounds[y].lo=lo;
                    if (bounds[y].hi<hi) bounds[y].hi=hi;
                }""")
s=change(s,'>= 24000)', '>= 50000)',2)
fb.write_text(s)
