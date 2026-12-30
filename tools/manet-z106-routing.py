"""Pack vertical filter bands into CA22 and avoid duplicate per-span work."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    for step in ('z105-routing','z106-batch','z106-copy'):
        parts=runpy.run_path(str(t/f'manet-{step}.py'))['attach'](parts)
    name='manet-z82-sample.inc'
    src=parts[name]

    def edit(old,new):
        nonlocal src
        if src.count(old.encode())!=1:raise ValueError((name,old))
        src=src.replace(old.encode(),new.encode())

    edit('unsigned validated[ZA_ROWS];','unsigned packed,validated[3*ZA_ROWS];')
    edit('unsigned c79_fixed[4][ZA_ROWS];','unsigned c79_fixed[4][3*ZA_ROWS];')
    hook='static int c78_sample('
    edit(hook,(t/'manet-z106-strips.inc').read_text(encoding='utf8')+'\n'+hook)
    edit('int row=za_line(&l->strip,v.qy);','''int row=l->packed?c106_line(&l->strip,&v,flags):za_line(&l->strip,v.qy);
        if(l->packed && row<0)c106_miss++;''')
    edit('if(c97_outside(&l->strip,v.qy))c97.outside++;else c97.phase++;',
         '''if(l->packed){
                int y=(int)(v.qy>>8)-l->strip.top;
                if(y<0 || (unsigned)y>=3*l->strip.io.rows)c97.outside++;else c97.phase++;
            }else if(c97_outside(&l->strip,v.qy))c97.outside++;else c97.phase++;''')
    edit('''            if(!c78_same(l,&v,(unsigned)row)){if(rank)c98[j-1].stale++;changed=1;continue;}
            uint32_t *out=l->result+row*CA22_PITCH+l->strip.off;''',
         '''            unsigned band=l->packed?(unsigned)row/l->strip.io.rows:0;
            if(l->packed?!c106_same(l,&v,(unsigned)row):!c78_same(l,&v,(unsigned)row)){
                if(l->packed)c106_stale[band]++;
                if(rank)c98[j-1].stale++;changed=1;continue;
            }
            uint32_t *out=l->result+(l->packed?c106_offset(&l->strip,(unsigned)row):
                                     (unsigned)row*CA22_PITCH+l->strip.off);''')
    edit('if(rank)c98[j-1].checked++;','if(l->packed)c106_verified[band]++;\n                if(rank)c98[j-1].checked++;')
    edit('memcpy(dst,out,n*4);s->uses++;','if(l->packed)c106_used[band]++;\n            memcpy(dst,out,n*4);s->uses++;')
    edit('    int second=rank', '''    int prefer=rank && !s->submitted && ZB_GET(c56_phase)==4;
    int packed=prefer && c106_candidate(&v,k,n,flags);
    if(packed)c106_chance++;
    int second=rank''')
    edit('    if(second && (now<c105_start', '''    /* The preference is time limited and never waits on a worker. Start
     * at the first repeating filtered geometry, not at touch-down. */
    if(prefer){
        if(!c106_wait)c106_wait=now;
        if(packed)c106_repeat++;
        else if(now>=c106_wait && now-c106_wait<100000){c106_defer++;goto end;}
    }
    if(second && (now<c105_start''')
    edit('int reason=compact?', 'int reason=packed?c106_plan(&strip,&v):compact?')
    edit('        c95.selected++;','''        c95.selected++;
        if(prefer)c106_age=(unsigned)(now-c106_wait);
        if(packed)c106_selected++;''')
    edit('    if(mask)c78_mask_snapshot', '''    l->packed=packed;
    if(packed)c106_snapshot(l,&strip,&v);
    else if(mask)c78_mask_snapshot''')
    edit('    if(rank && !s->submitted && c97_wide(&strip)){',
         '''    if(packed)owner->next=now+100000;
    if(rank && !s->submitted && c97_wide(&strip)){''')
    edit('    c95_dump();c97_dump();','    c95_dump();c97_dump();c106_dump();')
    parts[name]=src
    return parts
