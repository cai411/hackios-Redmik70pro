"""Generate z22 from the measured z20f tree. Never edit the measured source."""
from pathlib import Path
import hashlib
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
old=base/'var53c37z20f-clean/hk/drivers'
dest=base/'var53c37z22-clean/hk/drivers'
assert Path.cwd()==dest.parents[1]
def pinned(name,sha):
    data=(old/name).read_bytes()
    assert hashlib.sha256(data).hexdigest()==sha,name
    return data.decode()
def change(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
inp='board/input.c'
batch='board/manet-var53c23-batches.h'
worker='board/manet-var53c20-worker.h'
fb='iokit/MiniIOMobileFramebuffer.cpp'
i=pinned(inp,'23e6d79837151fb26c9b08bdcd27ff1053c4469c1d841b49486bc5b2748de632')
b=pinned(batch,'45d7a7fbb4b40cec0cf63f9a0b38b46833f527ad8d783a18f79d2c34d6046ffb')
w=pinned(worker,'b30211a04004557debe91ca154e66677060e8c4c54df52d1ab64079adee007b3')
assert pinned(fb,'4ded193cec4d3f488f02127fe8d5a0f7766a0456ded47f2ccbe10c7cce92c753')==(dest/fb).read_text()

abi=(tools/'manet-z22-abi.h').read_text()+'\n'
anchor='typedef unsigned touch_stats37[12];'
i=change(i,anchor,abi+'extern int manet_ca22_submit(struct ca22_req *);\n'+anchor)
anchor="    if (cmd==_IOW('H',44,struct zd_batch)"
i=change(i,anchor,"""    if(cmd==_IOWR('H',50,struct ca22_req)){
        if(!manet_z16_reader() || __atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1)
            return EPERM;
        struct ca22_req *q=(struct ca22_req *)data;
        if(!ca22_valid(q))return EINVAL;
        return manet_ca22_submit(q)?0:EBUSY;
    }
"""+anchor)

# Preserve all five desktop intervals. Reserve the last two 6 MiB ranges of
# the existing 64 MiB page-table aperture for the extra input and output.
b=change(b,"    D30_ALLOC_BYTES=D30_TABLE_BYTES+D30_MAX*D30_LAYER_BYTES+D30_OUT_BYTES+16384",
"""    D30_DESKTOP_BYTES=D30_TABLE_BYTES+D30_MAX*D30_LAYER_BYTES+D30_OUT_BYTES+16384,
    CA22_SRC=5,CA22_DST=6,
    D30_ALLOC_BYTES=D30_DESKTOP_BYTES+2*D30_LAYER_BYTES+16384""")
b=change(b,'#define D30_IOVA(i) (0x100004000ULL+((uint64_t)(i)<<23))',
r"""#define D30_IOVA(i) ((i)==CA22_SRC?0x103400000ULL:((i)==CA22_DST?0x103a00000ULL: \
    (0x100004000ULL+((uint64_t)(i)<<23))))
_Static_assert(D30_MAX+1==CA22_SRC && D30_IOVA(D30_MAX)+D30_OUT_BYTES+16384<=D30_IOVA(CA22_SRC) &&
               D30_IOVA(CA22_SRC)+D30_LAYER_BYTES<=D30_IOVA(CA22_DST) &&
               D30_IOVA(CA22_DST)+D30_LAYER_BYTES+16384<=0x104000000ULL,"CA22 private intervals");""")
anchor='static uint32_t *d30_src(unsigned i){'
b=change(b,anchor,anchor+"""
    if(i==CA22_SRC || i==CA22_DST)
        return (uint32_t *)(d30_mem+D30_DESKTOP_BYTES+(i-CA22_SRC)*D30_LAYER_BYTES);""")
b=change(b,"""    for(unsigned i=0;i<=D30_MAX;i++){
        unsigned bytes=i==D30_MAX?D30_OUT_BYTES+16384:D30_LAYER_BYTES;""",
"""    for(unsigned i=0;i<=CA22_DST;i++){
        unsigned bytes=i==D30_MAX?D30_OUT_BYTES+16384:
                       i==CA22_DST?D30_LAYER_BYTES+16384:D30_LAYER_BYTES;""")
b=change(b,'pa|(i==D30_MAX?0xe43ULL:0xec3ULL)','pa|((i==D30_MAX || i==CA22_DST)?0xe43ULL:0xec3ULL)')
anchor='/* The optional CA span verifier'
b=change(b,anchor,abi+(tools/'manet-z22-worker.inc').read_text()+'\n'+anchor)
w=change(w,'    manet_d32_dump();','    manet_d32_dump();\n    extern void manet_ca22_dump(void);\n    manet_ca22_dump();')

# Keep presentation first. Handle the request only when there is no pending
# desktop frame. Both sources recheck readiness after registering their wait.
b=change(b,'        if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq) {',
    '        if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq && __atomic_load_n(&ca22_state,__ATOMIC_ACQUIRE)!=2) {')
b=change(b,'if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)>=seq) thread_wakeup(&v_request);',
    'if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)>=seq || __atomic_load_n(&ca22_state,__ATOMIC_ACQUIRE)==2) thread_wakeup(&v_request);')
anchor='        if(v_slots[(seq-1)&1].full){'
b=change(b,anchor,"""        if(__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq){
            if(!ca22_execute(a,ring,head)){safe=false;break;}
            continue;
        }
"""+anchor)
for name,data in [(inp,i),(worker,w),(batch,b)]:
    (dest/name).write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest())
