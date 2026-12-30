from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(name,pairs):
    p=d/name
    s=p.read_text()
    for a,b in pairs:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    p.write_text(s)
edit('manet-var53c22-pair.h',[
 ('static unsigned c22_state', '#include "manet-var53c24-inbox.h"\nstatic unsigned c22_state'),
 ('    unsigned j=c22_state(0)==3,empty=0;', '''    if(c22_state(1)==3 && frame>c22[1].frame){
        c24_capture(frame,sid,p,stride);
        return;
    }
    unsigned j=c22_state(0)==3,empty=0;''')])
edit('manet-var53c20-worker.h',[
 ('        __atomic_store_n(&c20_latest,shown,__ATOMIC_RELEASE);','''        __atomic_store_n(&c20_latest,shown,__ATOMIC_RELEASE);
        c24_present(shown,base);'''),
 ('    bool ok=c19_submit(4,0xff2655b0u);','''    bool ok=c19_submit(4,0xff2655b0u);
    c24_close();'''),
 ('        hakios_say("manet-gpu: c20 timeout', '        c24_close();\n        hakios_say("manet-gpu: c20 timeout')])
edit('manet-var53c23-batches.h',[
 ('    unsigned pos=160,prev=40,changed=0;', '''    unsigned pos=160,prev=40,changed=0,taken=0,previous=c22[1].frame;
    __atomic_store_n(&c24.phase,3,__ATOMIC_RELEASE);'''),
 ('        uint64_t begin=c22_now();','''        bool live=b && c24_take(a,b);
        uint64_t begin=c22_now();
        if(!c53_ready(a))return false;
        unsigned delta=0;
        if(live){
            if(c24.frame<=previous || !c24.sid || c24.start>c24.present || c24.present>begin)return false;
            previous=c24.frame;
            for(unsigned y=0;y<8;y++){
                for(unsigned x=0;x<828;x++)delta+=c22[b-1].ref[y][x]!=c24.ref[y][x];
                memcpy(c22[b-1].ref[y],c24.ref[y],3312);
            }
        }'''),
 ('            if(!b)c13_sync(out[j]);','''            bool update=live && j==b-1;
            if(!b || update)c13_sync(out[j]);'''),
 ('                if(b){','                if(b && !update){'),
 ('            if(!b){\n                for(unsigned i=0;i<half;', '''            if(!b || update){
                for(unsigned i=0;i<half;'''),
 ('                for(unsigned i=half;i<28672;i++)out[j][i]', '                if(!b)for(unsigned i=half;i<28672;i++)out[j][i]'),
 ('        if(!b){\n            c13_sync(src);','''        if(live){
            for(unsigned i=0;i<half;i++)
                if(out[b-1][i]!=~src[(b-1)*C22_WORDS+i])return false;
        }
        if(!b){
            c13_sync(src);'''),
 ('if(i<half && i%832<828)v^=', 'if(i<half && i%832<828 && !(live && j==b-1))v^='),
 ('        prev=pos;',r'''        if(live){
            taken++;
            hakios_say("manet-gpu: c24 live=%u slot=%u shown=%u sid=%u phase=%u delta=%u\n",
                b,b-1,c24.frame,c24.sid,c24.active,delta);
            hakios_say("manet-gpu: c24 ns=%u present=%llu queue=%llu retire=%llu checked=%llu\n",
                b,(unsigned long long)(c24.present-c24.start),(unsigned long long)(begin-c24.present),
                (unsigned long long)(retired-c24.start),(unsigned long long)(end-c24.start));
            c24_release(b);
        }
        prev=pos;'''),
 ('    for(unsigned j=0;j<2;j++){\n        struct c22_slot',r'''    unsigned closing=__atomic_load_n(&c24.state,__ATOMIC_ACQUIRE);
    c24_close();
    hakios_say("manet-gpu: c24 consumed=%u drops=%u closing=%u\n",
        taken,__atomic_load_n(&c24.drops,__ATOMIC_RELAXED),closing);
    for(unsigned j=0;j<2;j++){
        struct c22_slot'''),
 ('c23 pairs=3 jobs=6 raw=26496 transformed=26496 changed=%u\\n",changed','c24 pairs=3 jobs=6 raw=%u transformed=%u changed=%u\\n",26496+6624*taken,26496-6624*taken,changed')])
