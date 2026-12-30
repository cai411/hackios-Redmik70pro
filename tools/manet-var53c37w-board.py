"""Match the enlarged patch and add a fourth, downward automatic gesture."""
from pathlib import Path
import sys

board = Path(sys.argv[1])
base = Path.home()/'manet-build/var53c37v-clean'
fb = board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
touch = board/'goodix.c'
for path in (fb,touch):
    assert path.read_bytes()==(base/path).read_bytes(),path

def sub(old,new,count=1):
    global s
    assert s.count(old)==count, old
    s=s.replace(old,new)

s=fb.read_text()
sub('y=880;y<912','y=868;y<924',2)
sub('3312+286*4','3312+222*4',2)
sub('stride+286*4,1024','stride+222*4,1536')
sub('patch+(y-880)*256,1024','patch+(y-868)*384,1536')
sub('unsigned center=(286+12+231*(appliedV-1)/39)*1440/828;',
    """unsigned step=(appliedV-1)%134;
            unsigned center=(222+24+5*(step<=67 ? step : 134-step))*1440/828;""")
sub('phase && phase<=7','phase && phase<=9')
s+=r"""
extern "C" void manet_w_note(unsigned seq,unsigned frame,unsigned sid,unsigned slot,
    unsigned fence,unsigned bg,unsigned out,unsigned changed,unsigned bad,unsigned guard,
    uint64_t kick,uint64_t retired,uint64_t ready)
{
    IOLog("manet-c30: mixV n=%u f=%u sid=%u slot=%u fence=%u bg=%u out=%u changed=%u bad=%u guard=%u kick=%llu retired=%llu ready=%llu\n",
        seq,frame,sid,slot,fence,bg,out,changed,bad,guard,(unsigned long long)kick,
        (unsigned long long)retired,(unsigned long long)ready);
}
"""
fb.write_text(s)

s=touch.read_text()
sub('enable37==37 && seq37<3','enable37==37 && seq37<4')
sub('step37=0;seq37=3;', 'step37=0;seq37=4;')
sub('seq37==3 && ms>=due37','seq37==4 && ms>=due37')
sub('seq37==0?32768:seq37==1?53000:12500','(seq37==0 || seq37==3)?32768:seq37==1?53000:12500')
sub('seq37==0?64700:34500','seq37==0?64700:seq37==3?14500:34500')
sub('else x37=seq37==1?', 'else if(seq37==3)y37=14500+1650*step37;\n                    else x37=seq37==1?')
touch.write_text(s)
