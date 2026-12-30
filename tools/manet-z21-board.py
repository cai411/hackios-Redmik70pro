"""Generate z21 from the measured z20f tree. Never edit the measured source."""
from pathlib import Path
import hashlib
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
old=base/'var53c37z20f-clean/hk/drivers'
dest=base/'var53c37z21-clean/hk/drivers'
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
abi=(tools/'manet-z21-planes.h').read_text()+'\n'
anchor='typedef unsigned touch_stats37[12];'
i=change(i,anchor,abi+"""extern int manet_ca21_direct(struct ca21_live *);
extern int manet_ca21_input(const struct ca21_pack *);
extern int manet_ca21_output(struct ca21_out *);
"""+anchor)
anchor="    if (cmd==_IOW('H',44,struct zd_batch)"
i=change(i,anchor,"""    if(cmd==_IOWR('H',46,struct ca21_live) || cmd==_IOW('H',47,struct ca21_pack) ||
       cmd==_IOR('H',48,struct ca21_out)){
        if(!manet_z16_reader())return EPERM;
        unsigned window=__atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE);
        if(cmd==_IOR('H',48,struct ca21_out)){
            if(window!=1 && window!=2)return EPERM;
            return manet_ca21_output((struct ca21_out *)data)?0:EAGAIN;
        }
        if(window!=1)return EPERM;
        if(cmd==_IOWR('H',46,struct ca21_live))
            return manet_ca21_direct((struct ca21_live *)data)?0:EBUSY;
        return manet_ca21_input((const struct ca21_pack *)data)?0:EBUSY;
    }
"""+anchor)
anchor='/* The optional CA span verifier'
b=change(b,anchor,abi+(tools/'manet-z21-worker.inc').read_text()+r"""
void manet_ca21_dump(void);
void manet_ca21_dump(void){
    hakios_say("manet-c30: CA21 k served=%u mixed=%u timeout=%u banks=%u done=%u pixels=%u\n",
        ca21_served,ca21_direct_mixed,ca21_timeouts,ca21_work,ca21_done,ca21_mixed);
}
"""+anchor)
w=change(w,'    manet_d32_dump();','    manet_d32_dump();\n    extern void manet_ca21_dump(void);\n    manet_ca21_dump();')
b=change(b,'    bool audit=seq<=V_FRAMES',"""    bool bank21=false;
    if(seq<=V_FRAMES && (__atomic_load_n(&ca21_bank,__ATOMIC_ACQUIRE)==2 ||
        __atomic_load_n(&zb_state,__ATOMIC_ACQUIRE)==2)){
        memset(fg,0,sizeof(fg));memset(bg,0,sizeof(bg));
        bank21=ca21_stage(fg,bg);
    }
    bool audit=seq<=V_FRAMES""")
b=change(b,'*texture=audit?src+index*24576:NULL,*out=audit?dst[index]:NULL;',
    '*texture=(audit||bank21)?src+index*24576:NULL,*out=(audit||bank21)?dst[index]:NULL;')
b=change(b,'    if(audit){\n        memcpy((void *)texture','    if(audit||bank21){\n        memcpy((void *)texture')
b=change(b,'    if(audit){\n        c30_sync(out,V_WORDS);','    if(audit||bank21)c30_sync(out,V_WORDS);\n    if(audit){')
b=change(b,'    slot->ok=1;\n    x_verify_ns','    if(bank21)ca21_return(out,seq,slot->frame,slot->sid);\n    slot->ok=1;\n    x_verify_ns')
b=change(b,'        if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq) {',
    '        if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq && __atomic_load_n(&ca21_state,__ATOMIC_ACQUIRE)!=2) {')
b=change(b,'if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)>=seq) thread_wakeup(&v_request);',
    'if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)>=seq || __atomic_load_n(&ca21_state,__ATOMIC_ACQUIRE)==2) thread_wakeup(&v_request);')
anchor='        if(v_slots[(seq-1)&1].full){'
b=change(b,anchor,"""        if(__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq){
            if(!ca21_execute(a,ring,head,src,dst)){safe=false;break;}
            continue;
        }
"""+anchor)
for name,data in [(inp,i),(worker,w),(batch,b)]:
    (dest/name).write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest())
