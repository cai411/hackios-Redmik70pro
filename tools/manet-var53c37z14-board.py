"""Specialize the verified z12a service for one fixed A750 3D pass."""
from pathlib import Path
import sys,runpy

tools=Path(__file__).resolve().parent
parts=tools.parent/'out/z14-parts'
one=runpy.run_path(str(tools/'manet-var53c37z12-board.py'))['one']


def stage(board):
    old=Path.home()/'manet-build/var53c37z12a-clean/hk/drivers'
    fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
    w=board/'manet-var53c20-worker.h'
    ring=board/'manet-var53c1-ring.h'
    y=board/'manet-var53b5y.h'
    for f in (fb,w,ring,y,board/'manet-var53c19-service.h',board/'manet-var53c17-stop.h'):
        if f.read_bytes()!=(old/f.parent.name/f.name).read_bytes():raise ValueError(f)
    runpy.run_path(str(tools/'manet-z14-profile.py'),run_name='__main__')
    s=fb.read_text()
    s=one(s,'static uint64_t z10_ids', (parts/'fixed.h').read_text()+'static uint64_t z10_ids')
    s=one(s,'f.bytes!=576','f.bytes!=sizeof(z14_ib)')
    s=one(s,'0x40000018','0x40000001')
    s=one(s,'0x80000018','0x80000004')
    a=s.index('        // Copy once. The caller')
    b=s.index('        z12Used=true;',a)
    s=s[:a]+'''        // The GPU only sees the matching immutable kernel template.
        if(memcmp(ib.mem->getBytesNoCopy(),z14_ib,sizeof(z14_ib)))return kIOReturnBadArgument;
'''+s[b:]
    s=one(s,'ib=3 bytes=576','ib=3 bytes=3980')
    s=one(s,'return z11Run(packets,reply);','return z11Run(z14_ib,reply);')
    s=one(s,'manet-z11k: fixed_copy=', 'manet-z14k: draw_ok=')
    s=one(s,'if(z12Retired)return kIOReturnNotReady;', 'if(z12Retired || queue!=f.id)return kIOReturnNotReady;')
    a=s.index('        IOReturn rc;\n        if(queue==f.id)')
    b=s.index('        if(rc)return rc;',a)
    s=s[:a]+'        IOReturn rc=z12Submit(f,&fence);\n'+s[b:]
    fb.write_text(s)
    y.write_text((parts/'shaders.h').read_text()+one(y.read_text(),'z12_packets[144]','z12_packets[995]'))
    s=w.read_text()
    a=s.index('    unsigned source=0,guard=0,copy=0;')
    b=s.index('static bool z11_validate',a)
    s=s[:a]+r'''    unsigned source=0,guard=0,bad=0,red=0,blue=0;
    for(unsigned j=0;j<32768;j++){
        uint32_t expected=j>=4096 && j<4108 ? z14_vertex[j-4096] : (0x53100000u^j);
        source+=src[j]!=expected;
        uint32_t pixel=dst[j];
        if(after && j>=4096 && j<8192){
            int x=(int)(j%64),y=(int)((j-4096)/64);
            int dx=2*x-63;
            bool inside=y<56 && 2*(dx<0?-dx:dx)<2*y-15;
            red+=pixel==0xffff0000u;
            blue+=pixel==0xff0000ffu;
            bad+=pixel!=(inside?0xffff0000u:0xff0000ffu);
        }else guard+=pixel!=(0x75100000u^j);
    }
    hakios_say("manet-z14: after=%u red=%u blue=%u bad=%u vertex_bad=%u guard_bad=%u\n",
        (unsigned)after,red,blue,bad,source,guard);
    return !source && !guard && !bad;
}
'''+s[b:]
    s=one(s,'if(j%32<4 || j%32>=28)*leaf=0;', 'if(j>=32 ? j!=36 : (j<4 || j>=8))*leaf=0;')
    s=one(s,'manet-z11: staged=48 guards=16','manet-z14: staged=5 guards=59')
    s=one(s,'manet-z11: ticket=', 'manet-z14: ticket=')
    w.write_text(s)
    s=ring.read_text()
    a=s.index('        for(unsigned j=0;j<24;j++){',s.index('if(c16_warm==4 && z11_branch)'))
    b=s.index('        if(!c1_submit(a,pos,5)',a)
    s=s[:a]+r'''        // Private ring tail, fetched only through IB1 and SP. c1_submit cleans the full 32 KiB.
        memcpy(ring+4096,z12_packets,sizeof(z12_packets));
        memset(ring+7168,0,4096);
        memcpy(ring+7168,z14_vs,sizeof(z14_vs));
        memcpy(ring+7232,z14_fs,sizeof(z14_fs));
        ring[pos++]=c53_pkt(0x3f,3);
        ring[pos++]=0x61044000;
        ring[pos++]=0;
        ring[pos++]=995;
        ring[pos]=c53_pkt(0x10,219);
        memset(ring+pos+1,0,219*4);
        pos=377;
        hakios_say("manet-z14: ib=995 draw=3 target=1001c4000 prior=%u\n",c53_result[1]);
'''+s[b:]
    ring.write_text(one(s,'manet-z11: retired=5','manet-z14: retired=5'))


if __name__=='__main__':
    stage(Path(sys.argv[1]))
