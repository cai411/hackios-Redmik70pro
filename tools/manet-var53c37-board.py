from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c35c-clean'/p).read_bytes()
s='extern "C" unsigned manet_moves35;\n'+p.read_text()
def edit(k,v):
    global s
    assert s.count(k)==1,k
    s=s.replace(k,v)
edit('uint32_t        fManetReadback;',"""uint32_t        fManetReadback;
    unsigned moves37, left37, serial37, workers37;
    uint64_t last37;""")
edit('fManetReadback = 0;', 'moves37=left37=serial37=workers37=0;last37=0;\n    fManetReadback = 0;')
edit('    if(job.workers34==1){',"""    /* Compare only ordinary fullscreen base jobs outside the GPU
     * region. Never bypass stripe timing, composition or flips. */
    if(job.frame27 && job.window32==32 && filter && !job.over && !fDiff &&
       !job.target && !fBackBuffer && !fFlipCount && px0==0 && py0==0 &&
       px1==1440 && py1==3200 && cx1==1440 && cy1==3200 &&
       !manet_trace35(job.frame27) && left37 && serial37<192){
        if((serial37/8)%2==0)job.workers34=1;
        workers37=job.workers34;
    }
    if(job.workers34==1){""")
edit('fSwapsShown++;',r"""fSwapsShown++;
    if(fManetReadback && serial37<192){
        unsigned motion=__atomic_load_n(&manet_moves35,__ATOMIC_ACQUIRE);
        bool moved=motion!=moves37;
        if(moved){moves37=motion;left37=12;}
        if(left37 && !manet_trace35(fSwapsShown)){
            if(workers37 && !blend28 && layers==1){
                IOLog("manet-c30: cpu37 n=%u frame=%u workers=%u moves=%u changed=%u base=%llu total=%llu interval=%llu\n",
                    serial37++,fSwapsShown,workers37,motion,(unsigned)moved,
                    (unsigned long long)micros(base28),(unsigned long long)micros(drawn-shown),
                    (unsigned long long)(last37?micros(drawn-last37):0));
            }
            left37--;
        }
        last37=drawn;
        workers37=0;
    }""")
p.write_text(s)
