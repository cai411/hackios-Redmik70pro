"""z20f keeps z20e hardware commands. Accumulate timing and release the caller early."""
from pathlib import Path
tools=Path(__file__).resolve().parent
prev=(tools/'manet-z20e-board.py').read_text()
exec(prev[:prev.rindex('\nemit(fb,a)')].replace("'z20e-clean'","'z20f-clean'"))
a=change(a,'struct SpanK {',(tools/'manet-z20f-trace.inc').read_text()+'struct SpanK {')
record=between(a,'        if(mode30 || answer30.failed){','        }else if(phase && phase<=9){')
args=record[record.index('                phase,fSwapsShown,'):].rstrip()
assert args.endswith(');')
a=change(a,record,'''        if(mode30 || answer30.failed || (phase>=2 && phase<=9)){
            d32_record({
'''+args[:-2]+'''});
''')
# The display server has already committed by SwapEnd. Keep its producer
# path short and limit slow-operation traces to 1 per 16 in each direction.
a=change(a,'micros(nowR[0]-prevR[0]) >= 50000) {',
         'micros(nowR[0]-prevR[0]) >= 50000 && !(sidL&15)) {')
a=change(a,'micros(endNow[0]-endPrev[0]) >= 50000) {',
         'micros(endNow[0]-endPrev[0]) >= 50000 && !(swapWord(old,SWAP_ID)&15)) {')
a=change(a,'    if(z5p==8 || z5p==9){','    if((z5p>=2 && z5p<=9 && manet_z4_status()) || z5p==8 || z5p==9){')
# Store every sample only after a complete submission. Dump after all test
# clients; the buffers of the measured swaps have long been released.
w=change(w,'\n}\n/* Same kernel image,','''
    extern void manet_d32_dump(void);
    manet_d32_dump();
}
/* Same kernel image,''')
# Improve discrimination on sparse screens. Link the stable grid to
# independently checked damage samples. Maintain the old assertion budget.
b=change(b,'// 8 x 6 stable screen grid plus selected stores in actual damage.',
         '// 16 x 12 stable screen grid plus selected stores in actual damage.')
b=change(b,'j<6;j++)for(unsigned k=0;k<8;k++){\n        unsigned at=((2*j+1)*D30_Y/12)*stride+(2*k+1)*stride/16;',
         'j<12;j++)for(unsigned k=0;k<16;k++){\n        unsigned at=((2*j+1)*D30_Y/24)*stride+(2*k+1)*stride/32;')
emit(fb,a)
emit(batch,b)
emit(worker,w)
emit(ring,rr)
emit(touch,tt)
