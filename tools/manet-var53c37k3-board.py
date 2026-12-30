from pathlib import Path
import sys
d=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c37k1-clean'
p=d.parent/'iokit/MiniIOMobileFramebuffer.cpp'
q=d/'manet-var53c20-worker.h'
for f in (p,q):
    assert f.read_bytes()==(base/f).read_bytes()
s=q.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('if(armed && moves!=baseline){moved=1;break;}',
    '''if(armed && moves!=baseline){moved=1;break;}
        if(armed && visible>=armed && visible-armed>=12)break;''')
q.write_text(s)
s=p.read_text()
sub('unsigned        fSwapFirst, fSwapsWaiting;',"""unsigned        fSwapFirst, fSwapsWaiting;
    uint64_t queuedK[SWAP_QUEUE],enterK[SWAP_QUEUE],pickedK,submittedK,enqueuedK;""")
sub('fSwapsWaiting++;',"""enterK[slot]=now;
    queuedK[slot]=mach_absolute_time();
    fSwapsWaiting++;""")
sub('fShowFresh = fSwapFresh[fSwapFirst];',"""fShowFresh = fSwapFresh[fSwapFirst];
        submittedK=enterK[fSwapFirst];
        enqueuedK=queuedK[fSwapFirst];
        pickedK=mach_absolute_time();""")
sub('dt=%u\\n",','dt=%u gap=%u hold=%u q=%u prep=%u\\n",')
sub('(unsigned)micros(drawn-shown),dt);',"""(unsigned)micros(drawn-shown),dt,
                (unsigned)(prevK && submittedK>prevK?micros(submittedK-prevK):0),
                (unsigned)micros(enqueuedK-submittedK),(unsigned)micros(pickedK-enqueuedK),
                (unsigned)micros(shown-pickedK));""")
p.write_text(s)
