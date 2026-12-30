"""Frame the A750 rendering IB on both BR and BV. Keep the z14 data and shaders."""
import sys
from pathlib import Path

board = Path(sys.argv[1])
ring = board/'manet-var53c1-ring.h'
old = Path.home()/'manet-build/var53c37z14-clean/hk/drivers'
for path in (ring, board/'manet-var53b5y.h', board/'manet-var53c20-worker.h',
             board.parent/'iokit/MiniIOMobileFramebuffer.cpp'):
    if path.read_bytes()!=(old/path.parent.name/path.name).read_bytes():
        raise ValueError(path)

s=ring.read_text()
a=s.index('        ring[pos++]=c53_pkt(0x3f,3);',s.index('memcpy(ring+7232,z14_fs'))
b=s.index('        pos=377;',a)
s=s[:a]+r'''        // NativeAdrenoRing context entry without a table switch. Fence 4 already retired.
        // Keep the same final WPTR used by the subsequent c11 passes.
        pos=40;
        const uint32_t frame[]={
            c53_pkt(0x17,1),0x80000001,
            c53_pkt(0x14,4),0,0x61048004,0,4,
            c53_pkt(0x17,1),0x80000003,
            c53_pkt(0x1f,1),15,
            c53_pkt(0x17,1),0x80000003,
            c53_pkt(0x46,1),0x26,
            c53_pkt(0x17,1),0x80000001,
            0x40000001u|(0x50eu<<8)|((1u^__builtin_parity(0x50eu))<<27),1,
            c53_pkt(0x46,1),0x31,
            c53_pkt(0x3c,6),3,0x50f,0,1,1,0,
            c53_pkt(0x46,1),0x32,c53_pkt(0x46,1),0x33,c53_pkt(0x26,0),
            c53_pkt(0x17,1),3,c53_pkt(0x65,1),0x101,
            c53_pkt(0x3f,3),0x61044000,0,995,
            c53_pkt(0x17,1),1,c53_pkt(0x46,1),0x18,c53_pkt(0x46,1),0x19,
            c53_pkt(0x17,1),2,c53_pkt(0x46,4),0x08000031,0x6104800c,0,5,
            c53_pkt(0x17,1),1,c53_pkt(0x14,4),0,0x6104800c,0,5,
            c53_pkt(0x17,1),3,c53_pkt(0x65,1),0x100,
            c53_pkt(0x17,1),0x88000001
        };
        memcpy(ring+pos,frame,sizeof(frame));
        pos+=sizeof(frame)/4;
        ring[pos]=c53_pkt(0x10,376-pos);
        memset(ring+pos+1,0,(376-pos)*4);
        hakios_say("manet-z14a: framed=%u bv_before=%u sram=%#x\n",pos-40,c53_result[3],gx[0x50f]);
'''+s[b:]
needle='        if(!c1_submit(a,pos,5) || c53_result[1]!=5 || !c53_ready(a))return false;'
assert s.count(needle)==1
s=s.replace(needle,r'''        bool submitted=c1_submit(a,pos,5);
        if(!c53_ready(a))return false;
        hakios_say("manet-z14a: br=%u ib=%#x rem=%u roq=%u bv=%u ib=%#x rem=%u roq=%u sram=%#x bv_fence=%u\n",
            gx[0x806],gx[0x928],gx[0x92a],gx[0x949]>>16,gx[0xa66],gx[0xa6d],gx[0xa70],gx[0xa90]>>16,
            gx[0x50f],c53_result[3]);
        if(!submitted || c53_result[1]!=5 || c53_result[3]!=5)return false;''')
ring.write_text(s)
