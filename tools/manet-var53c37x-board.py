"""Copy only the changed overlay rectangle after verifying its background."""
from pathlib import Path
import sys
p = Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes() == (Path.home()/'manet-build/var53c37w1-clean'/p).read_bytes()
s = p.read_text()


def change(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)


# Retain the full immutable-background check in manet_v_take. Only the
# 48x48 foreground can change the snapshot. Recheck these live rows.
a = s.index('        bool current = true;',s.index('const uint32_t *patch = manet_v_take'))
b = s.index('            uint16_t lo=',a)
s=s[:a]+"""        unsigned step=(request-1)%134;
        unsigned center=222+24+5*(step<=67 ? step : 134-step);
        unsigned offset=(center-24)*4;
        bool current = true;
        for (unsigned y=872;y<920;y++)
            if (memcmp(saved+y*3312+offset,src+(size_t)y*stride+offset,192)) current=false;
        if (current) {
"""+s[b:]
a=s.index('            for (unsigned y=868;y<924;y++) {',a)
b=s.index('            *applied=request;',a)
s=s[:a]+"""            for (unsigned y=872;y<920;y++) {
                memcpy(saved+y*3312+offset,patch+(y-868)*384+center-246,192);
                if (bounds[y].lo>lo) bounds[y].lo=lo;
                if (bounds[y].hi<hi) bounds[y].hi=hi;
            }
"""+s[b:]
change('unsigned requestV, appliedV, surfaceV;', 'unsigned requestV, appliedV, surfaceV, waitX;')
change('unsigned request,unsigned *applied)', 'unsigned request,unsigned *applied,unsigned *waitX)')
change('    const uint32_t *patch = manet_v_take(request,frame,sid,saved);',
       """    uint64_t startX=mach_absolute_time();
    const uint32_t *patch = manet_v_take(request,frame,sid,saved);
    *waitX=(unsigned)micros(mach_absolute_time()-startX);""")
change('requestV,&appliedV);','requestV,&appliedV,&waitX);')
change(r'read=%u bad=%u take=%llu done=%llu\n",',r'read=%u bad=%u take=%llu done=%llu waitX=%u\n",')
change('(unsigned long long)micros(takeV),(unsigned long long)micros(drawn));',
       '(unsigned long long)micros(takeV),(unsigned long long)micros(drawn),waitX);')
p.write_text(s)
