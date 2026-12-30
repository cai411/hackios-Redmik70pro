"""Connect the existing CoreAnimation swap and private NativeMetal queue in z16."""
from pathlib import Path
from hashlib import sha256
import sys

tools = Path(__file__).resolve().parent
board = Path(sys.argv[1]).resolve()
build = Path.home()/'manet-build'
if board != build/'var53c37z16-clean/hk/drivers/board':
    raise ValueError(board)
old = build/'var53c37z15b-clean/hk/drivers/board'
fb = '../iokit/MiniIOMobileFramebuffer.cpp'
gpu = 'manet-var53c23-batches.h'
pins = {
    'goodix.c':'865ef5884a5332b07938444b4adff33ef916f7e92523ee3f02cb9d8aed945dbf',
    'input.c':'07aab3beeb557c28a69bcdebe5a6c9eb75e471846893f56bce761eba7fe8d09d',
    gpu:'667e771b5bb876a59103768b597538efa9ef0d579167fc4f1e14f63015934f6c',
    fb:'e3e453afb6f6637fe93285696b1b8f22d02679579902ad958dd9f561d985493c',
}
for name in (*pins, 'log.h', 'manet-var53c1-ring.h', 'manet-var53c22-pair.h',
             'manet-var53c20-worker.h','manet-var53c19-service.h','manet-var53b5y.h',
             'manet_a750.h','manet_a750_map.h','../../arch/arm64/kernel/loader_return.c'):
    data=(board/name).read_bytes()
    if data!=(old/name).read_bytes() or (name in pins and sha256(data).hexdigest()!=pins[name]):
        raise ValueError(name)
sources = {name:(board/name).read_text() for name in pins}

def edit(name, before, after):
    if sources[name].count(before)!=1: raise ValueError((name,before))
    sources[name]=sources[name].replace(before,after)

def block(name, start, end, replacement):
    s=sources[name]
    i=s.index(start)
    j=s.index(end,i)
    edit(name,s[i:j],replacement)

def inc(file):
    return (tools/f'manet-z16-{file}').read_text()+'\n'

# Only the already registered backboardd reader learns when to open the
# queue. The signal carries no contacts, surfaces or addresses.
edit('goodix.c','unsigned manet_phase37,','unsigned manet_z16_window;\nunsigned manet_phase37,')
edit('goodix.c','        if(enable37==37 && seq37<4){','''        if(enable37==37 && ms>=239500)
            __atomic_store_n(&manet_z16_window,seq37<4?1u:2u,__ATOMIC_RELEASE);
        if(enable37==37 && seq37<4){''')
edit('input.c','typedef unsigned touch_stats37[12];', '''extern unsigned manet_z16_window;
int manet_z16_reader(void);
int manet_z16_reader(void)
{
    int pid=proc_selfpid();
    lck_mtx_lock(&touch_lock);
    int allowed=manet_input_trace && pid>0 && pid==touch_reader;
    lck_mtx_unlock(&touch_lock);
    return allowed;
}
typedef unsigned touch_stats37[12];''')
edit('input.c',"    if (cmd==_IOW('H',40,struct z2_desc))","""    if (cmd==_IOR('H',41,unsigned)){
        if(!manet_z16_reader())return EPERM;
        *(unsigned *)data=__atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE);
        return 0;
    }
    if (cmd==_IOW('H',40,struct z2_desc))""")

edit(gpu,'struct v_slot {',inc('atlas.h')+'struct v_slot {')
edit(gpu,'    uint32_t bg[V_WORDS], result[V_WORDS];','''    struct z16_input atlas;
    uint32_t counts[3],result[V_WORDS];''')
edit(gpu,'unsigned manet_z4_status(void);',inc('stream.inc')+'unsigned manet_z4_status(void);')
edit(gpu,'    return __atomic_load_n(&v_enabled,__ATOMIC_ACQUIRE);',
     '    return __atomic_load_n(&v_enabled,__ATOMIC_ACQUIRE) && __atomic_load_n(&z16_state,__ATOMIC_ACQUIRE)==1;')
edit(gpu,'    if (!__atomic_load_n(&v_enabled,__ATOMIC_ACQUIRE)) return 0;',
     '    if (!manet_z4_status())return 0;')
block(gpu,'    for (unsigned y=0; y<V_H; y++)\n        memcpy(slot->bg', '    return seq;',
      '    slot->atlas.n=0;\n')
block(gpu,'    if (saved) {\n        for (unsigned y=0; y<V_H;', '    return slot->result;', '    (void)saved;\n')
edit(gpu,'(event_t)&slot->done,THREAD_UNINT,3,NSEC_PER_MSEC','(event_t)&slot->done,THREAD_UNINT,5,NSEC_PER_MSEC')
block(gpu,'static uint32_t v_dot(', 'static unsigned x_jobs;', '')
block(gpu,'    unsigned step=(seq-1)%134;', '    for (unsigned i=V_WORDS;i<V_WORDS+256;i++)',inc('job.inc'))
block(gpu,'    for (unsigned i=0;i<V_WORDS;i++) hash=', '    for (unsigned i=V_WORDS;i<V_WORDS+256;i++)',inc('check.inc'))
edit(gpu,'    slot->ok=!bad && !guard && changed;', '''    slot->counts[0]=delta;slot->counts[1]=retained;slot->counts[2]=cleared;
    slot->ok=!bad && !guard;''')
block(gpu,'    for (unsigned y=0;y<X_SIDE;y++)\n        for (unsigned x=0;x<X_SIDE;x++)', '    x_jobs=0;', '')
block(gpu,'#else\n    for (unsigned f=1; f<=134; f++)', '#endif\n    /* Each service starts', '')
edit(gpu,'    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);',r'''    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);
    unsigned last=completed ? v_slots[(completed-1)&1].sid : 0;
    bool complete=safe && last && __atomic_load_n(&v_request,__ATOMIC_ACQUIRE)==completed;
    z16_final[0]=completed;z16_final[1]=completed?0x3800+completed:0;z16_final[2]=last;
    __atomic_store_n(&z16_state,complete?2u:3u,__ATOMIC_RELEASE);
    hakios_say("manet-z16k: retired=%u fence=%u surface=%u complete=%u\n",
        completed,z16_final[1],last,(unsigned)complete);''')

key='extern "C" unsigned manet_z4_status(void);'
edit(fb,key,inc('atlas.h')+'''extern "C" struct z16_input *manet_z16_input(unsigned);
extern "C" void manet_z16_stats(unsigned,unsigned *);
extern "C" void manet_z16_publish(unsigned);
extern "C" int manet_z16_control(const unsigned *,unsigned *);
'''+key)
block(fb,'static unsigned snapshotK(', '    for(unsigned y=0;y<3200;y++){\n        unsigned at=(unsigned)sample_at(y,1792,3200);',inc('snapshot.inc'))
block(fb,'            // Sample inside the dot,', '                unsigned at=(unsigned)sample_at(y,1792,3200);', '''            // Sample actual panel memory inside the first GPU-resolved span.
            unsigned center=z16_sample_x;
            __asm__ volatile("dsb sy" ::: "memory");
            {
                unsigned y=z16_sample_y;
''')
edit(fb,'for (unsigned x=center-6;x<center+6;x+=3)', 'for (unsigned x=center-24;x<center+24;x+=3)')
edit(fb,'blend(top[u],top[u+828],v)', 'blend(top[u],top[u+(v?828:0)],v)')
edit(fb,'blend(top[u+1],top[u+829],v)', 'blend(top[u+1],top[u+1+(v?828:0)],v)')
key='        if(hdr[1]==21 || hdr[1]==6)return z12Method(hdr[1],a);'
edit(fb,key,'''        if(hdr[1]==0x5a160001u){
            if(queue!=2 || z11Task!=current_task() || z12Used || z12Retired ||
               a->structureInputSize!=40 || a->structureOutputSize!=16 || !a->structureOutput)
                return kIOReturnBadArgument;
            for(auto &b:buffers)if(b.mem)return kIOReturnNotReady;
            unsigned input[8],output[4]={};
            memcpy(input,(const uint8_t *)a->structureInput+8,sizeof(input));
            if(!manet_z16_control(input,output))return kIOReturnNotReady;
            memcpy(a->structureOutput,output,sizeof(output));
            return kIOReturnSuccess;
        }
'''+key)
for name,body in sources.items():
    (board/name).write_text(body)
print('z16: bound NativeMetal desktop stream, retained CA spans from live BGRA surfaces, panel readback')
