"""Only extend the verified z11 tree. Never publish the IB descriptors."""
from pathlib import Path
import sys

tools=Path(__file__).resolve().parent

def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError(a)
    return s.replace(a,b)

def client(s):
    a=s.index('    IOReturn z11Request()')
    b=s.index('        auto p=(uint64_t *)tables->getBytesNoCopy();',a)
    s=s[:a]+(tools/'manet-var53c37z12-client.inc').read_text()+'''
    IOReturn z11Run(const uint32_t *packets,uint64_t *reply) {
'''+s[b:]
    s=one(s,'manet_z11_copy(uintptr_t,uintptr_t,uintptr_t);',
            'manet_z11_copy(uintptr_t,uintptr_t,uintptr_t,const uint32_t *);')
    s=one(s,'(uintptr_t)buffers[1].mem->getBytesNoCopy());',
            '(uintptr_t)buffers[1].mem->getBytesNoCopy(),packets);')
    s=one(s,'",result);\n        return result==1?kIOReturnSuccess:kIOReturnNotReady;',
        '''",(unsigned)(result==5));
        if(result!=5)return kIOReturnNotReady;
        *reply=result;
        return kIOReturnSuccess;''')
    s=one(s,'z11Task=task;', 'z11Task=task;z12Used=false;z12Retired=0;')
    a=s.index('        if(hdr[1]==0x5a110001u)')
    b=s.index('        unsigned in=8,out=0;',a)
    return s[:a]+'''        if(hdr[1]==21 || hdr[1]==6)return z12Method(hdr[1],a);
'''+s[b:]

def stage(board):
    old=Path.home()/'manet-build/var53c37z11-clean/hk/drivers'
    fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
    w=board/'manet-var53c20-worker.h'
    ring=board/'manet-var53c1-ring.h'
    y=board/'manet-var53b5y.h'
    for f in [fb,w,ring,y,board/'manet-var53c19-service.h',board/'manet-var53c17-stop.h',board/'manet-var53c18-rebind.h']:
        if f.read_bytes()!=(old/f.parent.name/f.name).read_bytes():raise ValueError(f)
    fb.write_text(client(fb.read_text()))
    y.write_text('static uint32_t z12_packets[144];\n'+y.read_text())
    s=one(w.read_text(),'copy(uintptr_t,uintptr_t,uintptr_t);','copy(uintptr_t,uintptr_t,uintptr_t,const uint32_t *);')
    s=one(s,'uintptr_t dst)\n{\n    if(!tab','uintptr_t dst,const uint32_t *ib)\n{\n    if(!ib || !tab')
    s=one(s,'    z11_tab=tab;', '    memcpy(z12_packets,ib,sizeof(z12_packets));\n    z11_tab=tab;')
    s=one(s,'    return match && z11_fence==5 && !c19.device.w->latched;',
        '    return (match && z11_fence==5 && !c19.device.w->latched) ? z11_fence : 0;')
    w.write_text(s)
    s=ring.read_text()
    a=s.index('            c6a_copy(ring+pos,0x1e0000+offset')
    b=s.index('            pos+=6;',a)
    s=s[:a]+'''            const uint32_t *q=z12_packets+j*6;
            if(q[0]!=c53_pkt(0x75,5) || q[1]!=1024 || q[2]!=0x1e0000+offset ||
               q[3]!=1 || q[4]!=0x1c0000+offset || q[5]!=1)return false;
            memcpy(ring+pos,q,24);
'''+s[b:]
    s=one(s,'z11_fence=5;', 'z11_fence=c53_result[1];')
    ring.write_text(s.replace(r'prior=%u\\n',r'prior=%u\n').replace(r'retired=5 r=%u w=%u\\n',r'retired=5 r=%u w=%u\n'))

if __name__=='__main__':
    stage(Path(sys.argv[1]))
