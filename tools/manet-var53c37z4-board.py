"""Start the GPU warm-up earlier, keep the gesture deadline and measure coverage."""
from pathlib import Path
import sys

board = Path(sys.argv[1])
gpu = board/'manet-var53c23-batches.h'
fb = board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
touch = board/'goodix.c'
old = Path.home()/'manet-build/var53c37z3a-clean/hk/drivers'
for path in (gpu,fb,touch):
    if path.read_bytes() != (old/path.parent.name/path.name).read_bytes():
        raise ValueError(path)

def change(s, before, after):
    if s.count(before)!=1:
        raise ValueError(before)
    return s.replace(before,after)

s=change(touch.read_text(),'!arm37 && ms>=242000','!arm37 && ms>=241000')
s=change(s,'arm37=ms;due37=ms+2000;', '''arm37=ms;due37=ms+2000;
                if(due37<244000)due37=244000;''')
s=change(s,'                    y37=seq37==0?64700:seq37==3?14500:34500;', '''                    y37=seq37==0?64700:seq37==3?14500:34500;
                    if(!seq37)printf("manet-z4: down ms=%u due=%u at=%llu\\n",ms,due37,
                        (unsigned long long)micros_now());''')
touch.write_text(s)

s=change(gpu.read_text(),'uint64_t limit=c22_now()+17000000000ULL;', '''uint64_t limit=c22_now()+18000000000ULL;
    hakios_say("manet-z4: ready at=%llu\\n",(unsigned long long)(c22_now()/1000));''')
s=change(s,'unsigned manet_v_begin(unsigned frame, unsigned sid, const uint8_t *pixels, unsigned stride);',
'''unsigned manet_z4_status(void);
unsigned manet_z4_status(void) {
    return __atomic_load_n(&v_enabled,__ATOMIC_ACQUIRE);
}
unsigned manet_v_begin(unsigned frame, unsigned sid, const uint8_t *pixels, unsigned stride);''')
gpu.write_text(s)

s=change(fb.read_text(),'extern "C" unsigned manet_v_begin(','''extern "C" unsigned manet_z4_status(void);
extern "C" unsigned manet_v_begin(''')
s=change(s,'unsigned requestV, appliedV, surfaceV, waitX, phaseX;',
    'unsigned requestV, appliedV, surfaceV, waitX, phaseX, readyZ4, startZ4;')
s=change(s,'requestV=appliedV=surfaceV=0;', '''requestV=appliedV=surfaceV=0;
    startZ4=phaseX=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    readyZ4=manet_z4_status();''')
s=change(s,'        if (requestV && phaseX>=2 && phaseX<=9) phase=phaseX;',r'''        if ((phase>=2 && phase<=9 && !requestV) || requestV==1) {
            IOLog("manet-z4: frame=%u start=%u submit=%u end=%u active=%u allowed=%u ready=%u now=%u req=%u sid=%u at=%llu\n",
                fSwapsShown,startZ4,phaseX,phase,(unsigned)activeK,(unsigned)allowK,readyZ4,
                manet_z4_status(),requestV,surfaceV,(unsigned long long)micros(drawn));
        }
        if (requestV && phaseX>=2 && phaseX<=9) phase=phaseX;''')
fb.write_text(s)
