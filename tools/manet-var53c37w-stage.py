"""Use the two existing mapped regions and wrap only at a completed fence."""
from pathlib import Path
import sys

p = Path(sys.argv[1])/'manet-var53c23-batches.h'
base = Path.home()/'manet-build/var53c37v-clean/hk/drivers/board'
assert p.read_bytes() == (base/p.name).read_bytes()
s = p.read_text()
a = s.index('/* One presenter owns requests')
b = s.index('static bool c29_run(',a)
v = s[a:b]

def sub(old,new,count=1):
    global v
    assert v.count(old)==count, old
    v = v.replace(old,new)

sub('V_W=256, V_H=32, V_WORDS=8192, V_FRAMES=40, V_X=286, V_Y=880',
    'V_W=384, V_H=56, V_WORDS=21504, V_FRAMES=900, V_X=222, V_Y=868')
sub('if (__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE) != 3) return 0;',
    'if (__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE) < 2) return 0;')
sub('int dx=(int)x-(int)(12+231*(seq-1)/(V_FRAMES-1)), dy=(int)y-16;',
    """unsigned step = (seq-1)%134;
    unsigned center = 24+5*(step<=67 ? step : 134-step);
    int dx=(int)x-(int)center, dy=(int)y-28;""")
sub('d>=144','d>=576')
sub('d<100 ? 192 : (144-d)*192/44','d<400 ? 192 : (576-d)*192/176')
sub('index*16384','index*24576')
sub('index*65536','index*98304')
sub('6200000000ULL','17000000000ULL')
sub('if (c22_now()>=limit || !phase || phase>3) break;',
    """if (c22_now()>=limit || !c53_ready(a)) break;
        if (!phase && __atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq) break;""")
sub('if (!v_job(a,ring,head,src,dst,seq))',"""if (*head >= 7900) {
            // c33_wait of the last job has retired, no outstanding readers.
            unsigned pos = *head;
            if (pos >= 8190) { safe=false; break; }
            ring[pos] = c53_pkt(0x10,8191-pos);
            memset(ring+pos+1,0,(8191-pos)*4);
            ring[0] = c53_pkt(0x10,376);
            memset(ring+1,0,376*4);
            if (!c33_kick(a,ring,pos,377,0x29ff) || !c33_wait(a,382,0x29ff)) {
                safe=false;
                break;
            }
            *head=382;
            hakios_say("manet-c30: wrapW seq=%u from=%u head=382\\n",seq,pos);
        }
        if (!v_job(a,ring,head,src,dst,seq))""")
# The timestamped loader replay is small. Send per-job details only to
# the same console as the panel acknowledgements.
sub('    hakios_say("manet-c30: mixV', '''#ifndef B53_HOST
    extern void manet_w_note(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,
                             unsigned,unsigned,unsigned,uint64_t,uint64_t,uint64_t);
    manet_w_note(seq,frame,sid,index,0x3800+seq,hash,digest,changed,bad,guard,kick,retired,ready);
#else
    hakios_say("manet-c30: mixV''')
sub('    return !guard;', '#endif\n    return !guard;')
p.write_text(s[:a]+v+s[b:])
