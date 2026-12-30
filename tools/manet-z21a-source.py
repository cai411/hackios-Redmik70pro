"""Build the three-plane variant independently of the unchanged z21 image."""
from pathlib import Path
tools=Path(__file__).resolve().parent
def read(name):return (tools/('manet-'+name)).read_text()
def once(s,a,b):
    if s.count(a)!=1:raise ValueError((s.count(a),a))
    return s.replace(a,b)

def abi():
    s=once(read('z21-planes.h'),'    uint32_t output[CA21_N];',
           '    uint32_t output[CA21_N];\n    uint32_t third,outer[CA21_N];')
    return once(s,'==3088','==4116')+'\n'+read('z21a-stack.h')

def worker():
    s=once(read('z21-worker.inc'),'static struct ca21_live ca21_job;',
        'static struct ca21_live ca21_job;\nstatic unsigned ca21a_stacks,ca21a_pixels;')
    s=once(s,'!ca21_valid(&p->layers) ||','p->third>1 || (p->third && !ca21a_overlap(p)) || !ca21_valid(&p->layers) ||')
    s=once(s,'    ca21_job.tag=p->tag;', '''    ca21_job.third=p->third;
    if(p->third)memcpy(ca21_job.outer,p->outer,sizeof(ca21_job.outer));
    else memset(ca21_job.outer,0,sizeof(ca21_job.outer));
    ca21_job.tag=p->tag;''')
    s=once(s,'    unsigned fence=0x5100+ca21_job.seq;', '''    unsigned words=72;
    if(ca21_job.third){
        /* A second fixed, aligned texture in the existing exclusive scratch
         * range. Execute the two draws on one destination in source order. */
        _Static_assert(4096+CA21_N<V_WORDS,"scratch limit");
        memcpy((void *)(src+4096),ca21_job.outer,width*4);
        c30_sync(src+4096,width);
        memcpy(p+72,p,72*sizeof(*p));
        p[72+45]=0x610a4000u;
        words+=72;
    }
    unsigned fence=0x5100+ca21_job.seq;''')
    s=once(s,'from+72,fence','from+words,fence')
    s=s.replace('from+77','from+words+5')
    s=once(s,'    ca21_served++;','    if(ca21_job.third){ca21a_stacks++;ca21a_pixels+=ca21a_overlap(&ca21_job);}\n    ca21_served++;')
    return s
if __name__=='__main__':
    board=read('z21-board.py').replace('var53c37z21-clean','var53c37z21a-clean')
    board=once(board,"(tools/'manet-z21-planes.h').read_text()","abi_text")
    board=once(board,"(tools/'manet-z21-worker.inc').read_text()","worker_text")
    assert board.count("_IOWR('H',46,struct ca21_live)")==2
    board=board.replace("_IOWR('H',46,struct ca21_live)","_IOWR('H',49,struct ca21_live)")
    board=once(board,'void manet_ca21_dump(void){',r'''void manet_ca21_dump(void){
    hakios_say("manet-c30: CA21A k stacks=%u shared=%u\n",ca21a_stacks,ca21a_pixels);''')
    exec(compile(board,'manet-z21a-board.py','exec'),dict(__file__=__file__,abi_text=abi(),worker_text=worker()))
