"""Run the generated z69 A2D packet path on the instrumented host model."""
import runpy
from pathlib import Path

if not __debug__:
    raise RuntimeError('assertions required')
tools=Path(__file__).resolve().parent
case=tools/'manet-z23-host.py'
env=runpy.run_path(str(case))['replace'].__globals__
board=runpy.run_path(str(tools/'manet-z69-board.py'))
mailbox=board['mailbox']
relative='board/manet-var53c23-batches.h'
source=(board['src']/relative).read_text()
assert source==env['env']['scope']['b']
assert mailbox(source)==(board['stage']/'hk/drivers'/relative).read_text()
env['code']=mailbox(env['code'])
env['replace']('    assert(send23(pair23(828,1792),NONE));',r'''
    assert(send23(pair23(828,1792),NONE));
    reference.tag=1;
    unsigned bytes=CA23_PITCH*CA23_HEIGHT*4;
    unsigned reads69=in_copies+back_copies,writes69=out_copies;
    active=1;
    assert(!manet_over69(NULL,(const uint8_t*)back23,(uint8_t*)out22));
    for(unsigned frame=0;frame<2;frame++){
        memset(out22,0x4d,bytes+4);
        src22[3]^=0x01010101;
        unsigned seq69=ca22_submitted+ca23_submitted+1;
        unsigned fence=manet_over69((const uint8_t*)src22,(const uint8_t*)back23,(uint8_t*)out22);
        assert(fence==0x5300+seq69 && !ca22_state && ca23_done+1==ca23_submitted);
        assert(out22[bytes/4]==0x4d4d4d4d && reads69==in_copies+back_copies && writes69==out_copies);
        for(unsigned k=0;k<bytes/4;k++){
            uint32_t expected=k%CA23_PITCH<CA23_WIDTH?oracle23(src22[k],back23[k]):0;
            assert(out22[k]==expected);
        }
    }
    active=0;
    puts("PASS kernel over path: two 828x1792 images, all pixels, padding, fences, guard");
''')
assert env['code'].count('PASS kernel over path:')==1
assert env['code'].count('unsigned manet_over69(')==2
tail=case.read_text().rsplit("if __name__=='__main__':",1)[1]
exec(compile("if True:"+tail,str(case),'exec'),env)
