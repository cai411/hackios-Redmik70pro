"""Separate waited reads from queued reads and record first-client probes."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'input.c'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37f1-clean/hk/drivers/board/input.c').read_bytes()
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('int error = 0, moved = 0;',"""int error = 0, moved = 0;
    bool slept=false;
    static unsigned waited[2],peak[2],slow[2],total[2];""")
sub('error = msleep(&touch_queue','slept=true;\n        error = msleep(&touch_queue')
sub('t = touch_queue[touch_head++ % TOUCH_QUEUE];',r"""t = touch_queue[touch_head++ % TOUCH_QUEUE];
        if (manet_input_trace && moved==0) {
            uint64_t ns;
            absolutetime_to_nanoseconds(mach_absolute_time()-t.time,&ns);
            unsigned us=(unsigned)(ns/1000);
            waited[slept]++;
            if(us>peak[slept])peak[slept]=us;
            if(us>50000)slow[slept]++;
            total[slept]+=us;
        }""")
sub('printf("hakios-touch: delivered pid=%d type=%u\n", proc_selfpid(), t.type);'.replace('\n',r'\n'),r"""if(t.type==HAKIOS_TOUCH_UP){
                lck_mtx_lock(&touch_lock);
                unsigned a=waited[1],b=slow[1],c=peak[1],d=total[1],e=waited[0],f=slow[0],g=peak[0],h=total[0];
                lck_mtx_unlock(&touch_lock);
                printf("manet-c30: sched37 slept=%u late=%u peak=%u sum=%u queued=%u late=%u peak=%u sum=%u\n",a,b,c,d,e,f,g,h);
            }""")
sub("static unsigned reports;", """static unsigned reports,probes;
    bool probe=cmd==_IOW('H',38,touch_stats37);""")
sub("|| cmd != _IOW('H', 37, touch_stats37)", "|| (!probe && cmd != _IOW('H', 37, touch_stats37))")
sub("reports < 16;\n    if (allow) reports++;","(probe ? probes<16 : reports<16);\n    if (allow) { if(probe)probes++;else reports++; }")
sub('    printf("manet-c30: ack37',r"""    if(probe){
        printf("manet-c30: reg37 pid=%d n=%u type=%u list=%d page=%d usage=%d props=%u errno=%u us=%u made=%u open=%u age=%u queue=%u\n",
            pid,a[0],a[1],(int)a[2],(int)a[3],(int)a[4],a[5],a[6],a[7],a[8],a[9],a[10],a[11]);
        return 0;
    }
""" + '    printf("manet-c30: ack37')
p.write_text(s)
