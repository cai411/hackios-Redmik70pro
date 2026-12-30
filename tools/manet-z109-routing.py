"""Down gesture: measure actual callback overlap, qualify reusable strips."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z108-routing.py'))['attach'](parts)
    def edit(part,old,new):
        key='manet-z'+part+'.inc'
        if parts[key].count(old.encode())!=1:raise ValueError((key,old))
        parts[key]=parts[key].replace(old.encode(),new.encode())

    sample='82-sample'
    anchor='static int c78_sample('
    edit(sample,anchor,(t/'manet-z109-workers.inc').read_text()+'\n'+
         (t/'manet-z109-reuse.inc').read_text()+'\n'+anchor)
    edit(sample,'if(!c95_geometry(l,&v,k,n))continue;',
         'if(l->packed?!c109_geometry(l,&v,k,n):!c95_geometry(l,&v,k,n))continue;')
    # The active desktop serial is a hint only. A changed serial alone may
    # indicate a coalesced update, so also require elapsed time.
    anchor='        if(!c106_wait)c106_wait=now;'
    edit(sample,anchor,anchor+'''
        if(c50_current.task && !ZB_GET(c108_pending) &&
           !c109_recur(&v,k,n,now,c106_wait,ZB_GET(c47_serial),0,packed)){
            if(packed)c109.blocked++;
            goto end;
        }''')
    anchor='    if(rank && ZB_GET(c108_pending))goto end;'
    edit(sample,anchor,anchor+'''
    if(rank && s->submitted==1 && c50_current.task && !ZB_GET(c97_hold) &&
       !c109_recur(&v,k,n,now,c106_wait,ZB_GET(c47_serial),1,0))goto end;''')
    edit(sample,'c106_dump();c108_dump();','c106_dump();c108_dump();c109_dump_reuse();c109_dump_workers();')
    dispatch='50-dispatch'
    anchor='    zc_ref15(block,index);'
    edit(dispatch,anchor,'''    struct c109_span *span109=NULL;
    if(c109_track(t)){
        struct c109_group *g109=c109_groups+(c50_slot_for(state)-c50_slots);
        if(index<C109_N)span109=g109->span+index;
        else ZB_SET(g109->overflow,1);
    }
    if(span109)span109->a=mach_absolute_time();
'''+anchor+'''
    if(span109){span109->b=mach_absolute_time();span109->pixels=batch106.covered;}''')
    anchor='    zc_ref10(v,n,state);'
    edit(dispatch,anchor,'''    struct c109_group *q109=slot && c109_track(slot->tag)?c109_groups+(slot-c50_slots):NULL;
    if(q109)memset(q109,0,sizeof(*q109));
'''+anchor)
    anchor='    if(q93)c93_join(q93,slot->tag.phase76,a93,mach_absolute_time());'
    edit(dispatch,anchor,anchor+'''
    if(q109)c109_join(q109,whole?2:slot->tag.width==828 && slot->tag.height==1792);''')
    # Preserve every byte comparison. Distinguish rows that differ between
    # the three old hash samples, without increasing storage or lock count.
    mat='59-cache'
    anchor='    struct c59_entry *e=c59_entries+((hash*2654435761u)>>22);'
    edit(mat,anchor,'''    hash^=s[n/4]*0x85ebca77u ^ s[3*n/4]*0x9e3779b1u;
'''+anchor)
    return parts
