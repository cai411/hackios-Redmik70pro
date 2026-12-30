"""Keep one owned three-band snapshot across a busy queue, without waiting."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z107-routing.py'))['attach'](parts)
    sample='manet-z82-sample.inc'
    s=parts[sample].decode()
    def edit(old,new):
        nonlocal s
        if s.count(old)!=1:raise ValueError((sample,old))
        s=s.replace(old,new)

    # Share the entire slot publication sequence between immediate and
    # deferred packets. c78_work remains the only completion path.
    i=s.index('    l->ready=0;l->phase=g;')
    j=s.index('    return 0;\nend:',i)
    body=s[i:j].replace('if(packed)','if(l->packed)')
    edit(s[i:j], '    c108_publish(l,s,strip,g,k,tag,now);\n')
    hook='static int c78_sample('
    edit(hook,'''static void c108_publish(struct c78_lane *l,struct c78_stat *s,struct za_strip strip,
                         unsigned g,unsigned k,unsigned tag,uint64_t now){
    unsigned mask=k>=3,slot=mask+2*s->submitted;
    struct c78_lane *owner=c78_lanes+mask;
    int rank=g==4 && !mask;
'''+body+'}\n'+(t/'manet-z108-queue.inc').read_text(encoding='utf8')+'\n'+hook)
    edit('    s->eligible++;','''    if(rank && ZB_GET(c108_pending) && !ZB_GET(c23_gate) && c108_retry())return 0;
    s->eligible++;''')
    edit('        if(packed)c106_repeat++;','''        if(packed){
            c106_repeat++;
            if(c108_offer(&v,k,tag,flags,now))return 0;
            goto end;
        }''')
    edit('    if(second && (now<c105_start', '''    if(rank && ZB_GET(c108_pending))goto end;
    if(second && (now<c105_start''')
    edit('int reason=packed?c106_plan(&strip,&v):compact?', 'int reason=compact?')
    edit('        if(packed){c106_selected++;c107p.selected_flag=!!flags;}\n','')
    edit('''    l->packed=packed;
    if(packed)c106_snapshot(l,&strip,&v);
    else if(mask)c78_mask_snapshot''','''    l->packed=0;
    if(mask)c78_mask_snapshot''')
    edit('if(l->packed)c106_verified[band]++;','''if(l->packed){
                    c106_verified[band]++;
                    if(!c108.check)c108.check=c108_relative(c23_time());
                }''')
    edit('if(l->packed)c106_used[band]++;','''if(l->packed){
                c106_used[band]++;
                if(!c108.use)c108.use=c108_relative(c23_time());
            }''')
    edit('c97_dump();c106_dump();','c97_dump();c106_dump();c108_dump();')
    parts[sample]=s.encode()
    sample='manet-z50-dispatch.inc'
    s=parts[sample].decode()
    anchor='    unsigned gpu=whole?c100_finish(slot->tag):live?c76_finish(slot->tag):0;'
    edit(anchor,anchor+'\n    c108_drain();')
    parts[sample]=('static void c108_drain(void);\n'+s).encode()
    return parts
