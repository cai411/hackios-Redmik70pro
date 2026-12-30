"""Measure swap boundaries in the same timebase as both run loops."""
from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37k3-clean'/p).read_bytes()
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('uint32_t        fSwapID;',"""uint32_t        fSwapID;
    struct StampL {uint32_t id;uint64_t at;};
    StampL fBeginL[32];
    uint64_t beginSlotL[SWAP_QUEUE],beginL;""")
sub('out[0] = OSIncrementAtomic(&fOwner->fSwapID) + 1;',"""out[0] = OSIncrementAtomic(&fOwner->fSwapID) + 1;
        if(fOwner->fManetReadback){
            uint32_t sidL=(uint32_t)out[0];
            IOLockLock(fOwner->fSwapLock);
            fOwner->fBeginL[sidL&31].id=sidL;
            fOwner->fBeginL[sidL&31].at=mach_absolute_time();
            IOLockUnlock(fOwner->fSwapLock);
        }""")
sub('enterK[slot]=now;',"""uint32_t idL=swapWord(swap,SWAP_ID);
    StampL stampL=fBeginL[idL&31];
    beginSlotL[slot]=(stampL.id==idL && stampL.at && stampL.at<=now)?stampL.at:0;
    if(stampL.id==idL)fBeginL[idL&31].at=0;
    enterK[slot]=now;""")
sub('submittedK=enterK[fSwapFirst];','beginL=beginSlotL[fSwapFirst];\n        submittedK=enterK[fSwapFirst];')
sub('prep=%u\\n",','prep=%u id=%u begin=%llu end=%llu done=%llu\\n",')
sub('(unsigned)micros(shown-pickedK));',"""(unsigned)micros(shown-pickedK),swapWord(swap,SWAP_ID),
                (unsigned long long)micros(beginL),(unsigned long long)micros(submittedK),
                (unsigned long long)micros(drawn));""")
p.write_text(s)
