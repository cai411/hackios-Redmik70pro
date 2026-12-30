"""Apply z16b only to a checked, private clone of the z16a kernel sources."""
from pathlib import Path
from hashlib import sha256
import sys

root=Path.home()/'manet-build'
d=Path(sys.argv[1]).resolve()
tools=Path(__file__).resolve().parent
if d!=root/'var53c37z16b-clean/hk/drivers/board': raise ValueError(d)
old=root/'var53c37z16-clean/hk/drivers/board'
gpu='manet-var53c23-batches.h'
prof='../../arch/arm64/kernel/prof.c'
fb='../iokit/MiniIOMobileFramebuffer.cpp'
pins={prof:'41fbf3f7db70f645a0bb21a9f6d3f64ddb4ae8910af74daafa8d440d0cf5028f',
      gpu:'559d4347c7ccba3b8788743b3291a21f238619dd1b3f15ae174ee4ac52091f79',
      'input.c':'8be5576e3e9403092cbbced6a90c320b25f8fc2a2b8314fc1d4855a53aa86c63',
      fb:'f72fe9861320d01b95b1a70893ecb7cdd393803274cf9cd512b166c99a510af3'}
for k,h in pins.items():
    data=(d/k).read_bytes()
    if data!=(old/k).read_bytes() or sha256(data).hexdigest()!=h: raise ValueError(k)
src={k:(d/k).read_text() for k in pins}
def edit(k,a,b):
    if src[k].count(a)!=1: raise ValueError((k,a))
    src[k]=src[k].replace(a,b)

edit(prof,'if (!phase || phase > 7) return;', 'if (!phase || phase > 9) return;')
edit(prof,'if (phase < 2 || phase > 7 ||', 'if (phase < 8 || phase > 9 ||')
edit(prof,'} manet_samples[MANET_T_MAX];','} manet_samples[2*MANET_T_MAX];')
edit(prof,'static unsigned manet_sample_count;', 'static unsigned manet_sample_count[2], manet_candidates[2];')
s=src[prof]
edit(prof,s[s.index('    static unsigned ticket;',s.index('manet_irq_sample(arm_saved_state_t *state)')):s.index('    manet_samples[i].at =')],'''    unsigned bank=phase-8;
    unsigned ticket=__atomic_fetch_add(&manet_candidates[bank],1,__ATOMIC_RELAXED);
    if ((ticket&63u)!=(((ticket>>6)*2654435761u)>>26)) return;
    unsigned i=__atomic_fetch_add(&manet_sample_count[bank],1,__ATOMIC_RELAXED);
    if(i>=MANET_T_MAX) return;
    i+=bank*MANET_T_MAX;
''')
s=src[prof]
edit(prof,s[s.index('    unsigned n = __atomic_load_n(&manet_sample_count,'):s.index('    extern void manet_dump_calls')],r'''    for(unsigned b=0;b<2;b++){
        unsigned n=__atomic_load_n(&manet_sample_count[b],__ATOMIC_ACQUIRE);
        unsigned seen=__atomic_load_n(&manet_candidates[b],__ATOMIC_ACQUIRE);
        unsigned stored=n<MANET_T_MAX?n:MANET_T_MAX, emit=stored<144?stored:144;
        printf("manet-c30: profB phase=%u seen=%u sampled=%u dropped=%u emit=%u\n",8+b,seen,n,n-stored,emit);
        for(unsigned j=0;j<emit;j++){
            unsigned i=b*MANET_T_MAX+(emit>1?j*(stored-1)/(emit-1):0);
            unsigned phase=__atomic_load_n(&manet_samples[i].phase,__ATOMIC_ACQUIRE);
            if (phase!=8+b) continue;
            uint64_t ns=0;
            absolutetime_to_nanoseconds(manet_samples[i].at,&ns);
            printf("manet-c30: pcT %u %llu %llu %llx %llx\n",phase,manet_samples[i].tid,
                ns/1000,manet_samples[i].pc,manet_samples[i].lr);
            if(j%24==23)delay(2000);
        }
    }
''')
row=(tools/'manet-z16b-row.h').read_text()+'\n'
edit('input.c','typedef unsigned touch_stats37[12];',row+'''extern int manet_zb_send(const struct zb_row *);
extern int manet_zb_recv(struct zb_reply *);
typedef unsigned touch_stats37[12];''')
key="    if (cmd==_IOR('H',41,unsigned)){"
edit('input.c',key,"""    if (cmd==_IOW('H',42,struct zb_row) || cmd==_IOR('H',43,struct zb_reply)){
        if(!manet_z16_reader() || __atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1)
            return EPERM;
        if(cmd==_IOW('H',42,struct zb_row))
            return manet_zb_send((const struct zb_row *)data)?0:EBUSY;
        return manet_zb_recv((struct zb_reply *)data)?0:EAGAIN;
    }
"""+key)
key='static unsigned x_jobs;'
edit(gpu,key,row+(tools/'manet-z16b-worker.inc').read_text()+'\n'+key)
key='    memcpy((void *)fg,texture,sizeof(texture));'
edit(gpu,key,'    bool layerB=zb_stage(texture,background);\n'+key)
key='    memcpy((void *)out,background,sizeof(background));'
edit(gpu,key,key+'\n    if(layerB)for(unsigned t=0;t<ZB_N;t++)background[zb_at(t)]=0;')
key='    memcpy(slot->result,(const void *)out,sizeof(slot->result));'
edit(gpu,key,key+'\n    if(layerB)zb_readback(seq,slot->result,background);')
key='    slot->ok=!bad && !guard;'
edit(gpu,key,key+'\n    if(layerB)zb_finish(bad||guard);')
key='    z16_final[0]=completed;'
edit(gpu,key,r'''    hakios_say("manet-z16b: rows=%u exact=%u diff=%u max=%u mixed=%u\n",
        zb_tested,zb_exact,zb_diff,zb_max,zb_mixed_pixels);
'''+key)
key='        if(use)manet_z16_stats(request,counts);'
edit(fb,key,key+r'''
        else IOLog("manet-z16b: fallback=%u frame=%u source_changed=%u wait=%u\n",
            request,frame,(unsigned)(patch!=nullptr),*waitX);''')
for name,body in src.items(): (d/name).write_text(body)
print('z16b: phase 8/9 IRQ banks, isolated BGRA layer rows, fallback reason')
