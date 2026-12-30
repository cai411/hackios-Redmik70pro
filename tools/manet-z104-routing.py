"""Recover an audited asynchronous row batch after one long completion."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z103-routing.py'))['attach'](parts)
    def edit(key,a,b):
        key='manet-z'+key+'.inc'
        if parts[key].count(a.encode())!=1:raise ValueError((key,a))
        parts[key]=parts[key].replace(a.encode(),b.encode())
    anchor='static unsigned c23_active,c23_wide,c23_closed,c23_slow,c23_direct_sent;'
    edit('23-client',anchor,anchor+'''
/* Publish before c23_ready. Readers must finish c23_collect first. */
static uint64_t c104_end;
static unsigned c104_job,c104_delay,c104_after[2],c104_first,c104_blocked;''')
    anchor='''    return 1;
}
static int c23_collect(void);'''
    edit('23-client',anchor,'''    if(c23_pending==1 && !c72_current && c23_slow==1 && c23_elapsed>8000 &&
       !c23_failed && !c23_bad && r->width==256 && r->height==128 &&
       c23_sent && c23_sent<=CA23_LIMIT && c55_time[c23_sent-1].queued){
        c104_end=c55_time[c23_sent-1].start+c23_elapsed;
        c104_job=c23_sent;
    }
'''+anchor)
    anchor='static int c48_span('
    edit('48-spans',anchor,'''/* An unrelated foreground draw cannot push the cooldown forward.
 * Keep normal row quotas, drain, touch guard, output audit and hard stops. */
static int c104_batch_ok(unsigned group,uint64_t now){
    if(group<1 || group>2 || c23_failed || c23_bad || c23_slow>=2)return 0;
    if(!c23_slow)return 1;
    if(!c104_end)return c61_batch_ok(group,c23_slow,
        c23_sent?c55_time[c23_sent-1].start+c55_time[c23_sent-1].elapsed:0,now);
    if(now<c104_end || now-c104_end<120000){c104_blocked++;return 0;}
    return 1;
}
'''+anchor)
    edit('48-spans','!c61_batch_ok(g,c23_slow,c23_sent?c55_time[c23_sent-1].start+c55_time[c23_sent-1].elapsed:0,now)',
         '!c104_batch_ok(g,now)')
    anchor='        if(c23_begin(g-1,256,128)){'
    edit('48-spans',anchor,anchor+'''
            if(c104_end && c23_slow==1){
                if(!c104_first){c104_first=c23_sent;c104_delay=(unsigned)(now-c104_end);}
                c104_after[g-1]++;
            }''')
    anchor='    c55_times();'
    edit('23-client',anchor,anchor+r'''
    say("manet-z104: slow=%u first=%u delay=%u early=%u down=%u blocked=%u stops=%u\n",
        c104_job,c104_first,c104_delay,c104_after[0],c104_after[1],c104_blocked,c23_slow);''')
    return parts
