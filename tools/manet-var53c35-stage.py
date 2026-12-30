"""Six strips in the same two DMA slots, with a bounded motion-triggered capture."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(file,changes):
    p=d/('manet-var53c'+file+'.h')
    s=p.read_text()
    for old,new in changes:
        assert old in s,old
        s=s.replace(old,new)
    p.write_text(s)
edit('24-inbox',[
('ref[224]', 'ref[336]'),('y<224','y<336'),('j<=28','j<=26'),
('score[j+3];','score[j+3]+score[j+4]+score[j+5];'),
('static uint64_t c32_window;', 'static uint64_t c32_window;\nstatic unsigned fixed35;'),
('        q->band=group+1;',"""        /* Freeze coordinates across the run so comparisons describe real changes. */
        if(!fixed35)fixed35=group+1;
        group=fixed35-1;
        q->band=fixed35;""")])
edit('23-batches',[
('mask[16]','mask[24]'),('[224][828]','[336][828]'),('y<224','y<336'),
('data[392]','data[588]'),('q->band>29','q->band>27'),
('==31 && v->usable','==127 && v->usable'),('tile>=4','tile>=6'),
('c33_raw[4]','c33_raw[6]'),('tile<4 &&','tile<6 &&'),('group>28','group>26'),
('notes[4]','notes[6]'),('prior[4]','prior[6]'),('tasks[4]','tasks[6]'),
('b?4u:1u','b?6u:1u'),('(b-1)*4:0','(b-1)*6:0'),('b && tile<3','b && tile<5'),
('&view->ready32,31,','&view->ready32,127,'),
('        unsigned total=0;', '        unsigned total=0,changed35=0;'),
('        if(b>1 && c33_same',"""        if(b>1 && memcmp(&old->input[56*tile],&c24.ref[56*tile],56*3312))
            changed35|=1u<<tile;
        if(b>1 && c33_same"""),
('        if(b)hakios_say("manet-gpu: c32 batch=',r'''        if(b)hakios_say("manet-gpu: c35 frame=%u changed=%u\n",frame,changed35);
        if(b)hakios_say("manet-gpu: c32 batch=''')])
edit('22-pair',[
('static unsigned c25_window;',"""static unsigned c25_window,first35,visible35;
unsigned manet_trace35(unsigned);
unsigned manet_trace35(unsigned frame)
{
    unsigned f=__atomic_load_n(&first35,__ATOMIC_ACQUIRE);
    return f && frame>=f && frame-f<64;
}"""),
('    unsigned j=c22_state(0)==3,empty=0;',"""    unsigned j=c22_state(0)==3,empty=0;
#ifndef B53_HOST
    if(!j && !c22_state(0))__atomic_store_n(&first35,frame,__ATOMIC_RELEASE);
#endif""")])
edit('20-worker',[
('    if(__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)){',"""#ifndef B53_HOST
    __atomic_store_n(&visible35,shown,__ATOMIC_RELEASE);
    if(!__atomic_load_n(&c25_window,__ATOMIC_ACQUIRE))return;
#endif
    if(__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)){"""),
('    hakios_say("manet-gpu: c26 window=',r'''    /* Wait before GPU acquisition. Keep the original absolute service deadline. */
    extern unsigned manet_moves35;
    uint64_t limit=c22_now()+235000000000ULL;
    uint64_t until=limit-5000000000ULL;
    unsigned armed=0,baseline=0,moved=0;
    while(c22_now()<until){
        unsigned visible=__atomic_load_n(&visible35,__ATOMIC_ACQUIRE);
        unsigned moves=__atomic_load_n(&manet_moves35,__ATOMIC_ACQUIRE);
        if(visible && !armed){
            armed=visible;baseline=moves;
            uint64_t deadline=c22_now()+22000000000ULL;
            if(deadline<until)until=deadline;
        }
        if(armed && moves!=baseline){moved=1;break;}
        assert_wait_timeout((event_t)&delay,THREAD_UNINT,10,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
    }
    hakios_say("manet-gpu: c35 armed=%u motion=%u\n",armed,moved);
    hakios_say("manet-gpu: c26 window='''),
('    uint64_t limit=c22_now()+235000000000ULL;\n    while(c22_now()<limit','    while(c22_now()<limit')])
