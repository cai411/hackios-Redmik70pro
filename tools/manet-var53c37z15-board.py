"""Two synchronous draws on one queue, two distinct receipts, one set of BOs."""
import runpy
import sys
from pathlib import Path

tools = Path(__file__).resolve().parent
parts = tools.parent / 'out/z15-parts'
base = Path.home()/'manet-build'
board = Path(sys.argv[1]).resolve()
if board not in (base/f'var53c37{tag}-clean/hk/drivers/board' for tag in ('z15', 'z15a', 'z15b', 'z16')):
    raise ValueError(board)
old = base/'var53c37z14c-clean/hk/drivers'
fb = board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
worker = board/'manet-var53c20-worker.h'
ring = board/'manet-var53c1-ring.h'
state = board/'manet-var53b5y.h'
for path in (fb, worker, ring, state, board/'manet-var53c19-service.h',
             board/'manet_a750.h', board/'manet_a750_map.h', board/'goodix.c'):
    if path.read_bytes() != (old/path.parent.name/path.name).read_bytes():
        raise ValueError(path)
runpy.run_path(str(tools/'manet-z15-profile.py'))


def change(s, before, after, count=1):
    if s.count(before) != count:
        raise ValueError(before)
    return s.replace(before, after)


# The client remains locked until quiescence on each synchronous call. Accept
# sequence 2 only after 1 succeeded, retain the CPU-only IB layout on reuse.
s = fb.read_text()
s = change(s, 'static const uint32_t z14_ib[]=', (parts/'second.h').read_text()+
           'static const uint32_t z14_ib[]=')
s = change(
    s,'manet_z11_copy(uintptr_t,uintptr_t,uintptr_t,const uint32_t *);',
    'manet_z11_copy(uintptr_t,uintptr_t,uintptr_t,const uint32_t *,unsigned);')
s = change(s,'f.sequence!=1','(f.sequence!=1 && f.sequence!=2)')
s = change(s,'if(z12Retired || queue!=f.id)', 'if(queue!=f.id || (f.sequence==1 ? z12Retired!=0 : z12Retired!=5))')
s = change(s,'z12Retired=fence;', 'z12Retired=fence;\n        z12Used=(f.sequence==2);')
s = change(s,'if(!z12Retired || wait[0]!=z12Retired)','if(wait[0]<5 || wait[0]>z12Retired)')
s = change(s,'if(!pa || leaf[i]!=(pa|0xe03ULL|(3ULL<<53)))',
           'if(!pa || leaf[i]!=(f.sequence==1 ? (pa|0xe03ULL|(3ULL<<53)) : 0))')
s = change(s,'if(memcmp(ib.mem->getBytesNoCopy(),z14_ib,sizeof(z14_ib)))',
           '''const uint32_t *trusted=f.sequence==1 ? z14_ib : z15_second;
        if(memcmp(ib.mem->getBytesNoCopy(),trusted,sizeof(z14_ib)))''')
s = change(s, r'''IOLog("manet-z12k: method=21 queue=2 seq=1 ib=3 bytes=3980 accesses=2 snapshot=1\n");
        return z11Run(z14_ib,reply);''',
           r'''IOLog("manet-z15k: method=21 queue=2 seq=%llu ib=3 bytes=3980 accesses=2 snapshot=1\n",f.sequence);
        return z11Run(trusted,reply,(unsigned)f.sequence);''')
s = change(s,'z11Run(const uint32_t *packets,uint64_t *reply)',
           'z11Run(const uint32_t *packets,uint64_t *reply,unsigned frame)')
s = change(s, 'getBytesNoCopy(),packets);', 'getBytesNoCopy(),packets,frame);')
s = change(s, 'manet-z14k: draw_ok=', 'manet-z15k: draw_ok=')
s = change(s,'(unsigned)(result==5)', '(unsigned)(result==4+frame)')
s = change(s,'if(result!=5)return kIOReturnNotReady;', 'if(result!=4+frame)return kIOReturnNotReady;')

# Ready/submitting/running = 1/2/3 then 4/5/6. State 4 acknowledges the first
# request and admits the second. Only the owner may reach the second submit.
w = worker.read_text()
w = change(w,'uintptr_t,const uint32_t *);','uintptr_t,const uint32_t *,unsigned);')
w = change(w,'uintptr_t dst,const uint32_t *ib)\n{', '''uintptr_t dst,const uint32_t *ib,unsigned frame)
{
    if(frame!=1 && frame!=2)return 0;''')
w = change(w,'unsigned ready=1;\n    if(!__atomic_compare_exchange_n(&z11_state,&ready,2,',
           'const unsigned start=frame==1?1:4;\n    unsigned ready=start;\n    if(!__atomic_compare_exchange_n(&z11_state,&ready,start+1,')
w = change(w,'__atomic_store_n(&z11_state,3,','__atomic_store_n(&z11_state,start+2,')
w = change(w,'==4)return z11_result;', '==start+3)return z11_result;')
w = change(w,'static bool z11_content(bool after)','static bool z11_content(unsigned frame)')
w = change(w,'if(after && j>=4096', 'if(frame && j>=4096')
w = change(w,'bad+=pixel!=(inside?', 'bad+=pixel!=((inside==(frame==1))?')
w = change(w,'manet-z14: after=', 'manet-z15: image=')
w = change(w,'(unsigned)after,red,blue,bad,source,guard','frame,red,blue,bad,source,guard')
w = change(w,'bool z11_validate(void)', 'bool z11_validate(unsigned prior)')
w = change(w,'return z11_content(false);','return z11_content(prior);')
w = change(w,'unsigned z11_execute(void)\n{\n    if(c19.done!=4',
           '''unsigned z11_execute(unsigned frame)
{
    const unsigned ticket=4+frame;
    if((frame!=1 && frame!=2) || c19.done!=ticket-1''')
w = change(w,'c16_warm!=3 || !z11_validate()', 'c16_warm!=ticket-2 || !z11_validate(frame-1)')
w = change(w,'if(root[4] || z11_branch || z11_fence)return 0;',
           '''if(root[4] || z11_branch || z11_fence)return 0;
    // Preserve the original, fully validated offline entries for the same BOs.
    static uint64_t original[64];
    memcpy(original,t+1024+448,sizeof(original));''')
w = change(w, 'manet-z14: staged=', 'manet-z15: staged=')
w = change(w, 'c19_submit(5,0xff317091u)', 'c19_submit(ticket,0xff317091u)')
w = change(w, 'c19.done!=5 ||', 'c19.done!=ticket ||')
w = change(w,'bool match=z11_content(true);',
           '''memcpy(t+1024+448,original,sizeof(original));
    memset(original,0,sizeof(original));
    bool match=z11_content(frame);''')
w = change(w,'manet-z14: ticket=', 'manet-z15: ticket=')
w = change(w,'return (match && z11_fence==5 && !c19.device.w->latched) ? z11_fence : 0;',
           '''unsigned result=match && z11_fence==ticket && !c19.device.w->latched ? z11_fence : 0;
    z11_fence=0;
    return result;''')
a = w.index('    for(unsigned i=0;i<6000 && __atomic_load_n(&z11_state')
b = w.index('\n}', a)
w = w[:a]+'''    for(unsigned frame=1;frame<=2;frame++){
        const unsigned start=frame==1?1:4;
        for(unsigned i=0;i<6000 && __atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)==start;i++)z11_pause();
        unsigned ready=start;
        if(__atomic_compare_exchange_n(&z11_state,&ready,8,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
        while(__atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)==start+1)z11_pause();
        if(__atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)!=start+2)return;
        z11_result=z11_execute(frame);
        z11_tab=z11_cpu[0]=z11_cpu[1]=0;
        __atomic_store_n(&z11_state,start+3,__ATOMIC_RELEASE);
        if(!z11_result)return;
    }'''+w[b:]

# The legacy c11 self-test needs its local 5->69 timeline on every wake.
# Put the two per-draw timestamps in separate BR and BV words at +16 and
# +12, each cleared by c16_restart, and read them before that self-test.
r = ring.read_text()
r = change(r,'if(c16_warm==4 && z11_branch){',
           '''if((c16_warm==4 || c16_warm==5) && z11_branch){
        const uint32_t stamp=c16_warm+1;
        if(c53_result[3] || c53_result[4])return false;''')
r = change(r,'memcpy(ring+7232,z14_fs,sizeof(z14_fs));',
           'memcpy(ring+7232,stamp==5?z14_fs:z15_blue,sizeof(z14_fs));')
r = change(r,'0x6104800c,0,5,','0x6104800c,0,stamp,',2)
r = change(r,'c53_pkt(0x17,1),3,c53_pkt(0x65,1),0x100,',
           '''c53_pkt(0x46,4),0x08000031,0x61048010,0,stamp,
            c53_pkt(0x17,1),3,c53_pkt(0x65,1),0x100,''')
r = change(r,'manet-z14a: framed=', 'manet-z15: framed=')
r = change(r,'manet-z14: ib=', 'manet-z15: ib=')
r = change(r,'manet-z14a: br=', 'manet-z15: br=')
r = change(r, 'c53_result[1]!=5 || c53_result[3]!=5', 'c53_result[1]!=5 || c53_result[3]!=stamp || c53_result[4]!=stamp')
r = change(r, 'z11_fence=c53_result[1];', 'z11_fence=c53_result[4];')
r = change(r, r'manet-z14: retired=5 r=%u w=%u\n",gx[0x806]', r'manet-z15: retired=%u r=%u w=%u\n",z11_fence,gx[0x806]')
state.write_text((parts/'blue.h').read_text() + state.read_text())
ring.write_text(r)
worker.write_text(w)
fb.write_text(s)
