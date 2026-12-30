from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c34-clean'/p).read_bytes()
s=p.read_text()
a=s.index('/* Partition the 2800 CPU rows')
b=s.index('struct RowJob {',a)
s=s[:a]+Path(__file__).with_name('manet-var53c34a-plan.h').read_text()+'\n'+s[b:]
s=s.replace('unsigned mode34,workers34;', 'unsigned mode34,workers34;\n    mutable unsigned cursor34,chunks34[8];')
a=s.index('        ManetSpan34 ranges[3];')
b=s.index('        return;',a)
s=s[:a]+"""        unsigned chunks=0;
        for(;;){
            unsigned y=manetChunk34(job->window32,&job->cursor34);
            if(y>=3200)break;
            drawRows(job,(int32_t)y,(int32_t)y+25,blendRow);
            chunks++;
        }
        job->chunks34[share]=chunks;
"""+s[b:]
s=s.replace('job.mode34=0;',"""job.mode34=0;
    job.cursor34=0;
    for(unsigned j=0;j<8;j++)job.chunks34[j]=0;""")
k='if (job.frame27 && (job.frame27<=64 || job.used29)) IOLog('
assert s.count(k)==2
s=s.replace(k,r"""if(job.mode34)IOLog("manet-c30: chunks=%u cursor=%u split=%u,%u,%u,%u,%u,%u,%u,%u\n",
        job.frame27,job.cursor34,job.chunks34[0],job.chunks34[1],job.chunks34[2],job.chunks34[3],
        job.chunks34[4],job.chunks34[5],job.chunks34[6],job.chunks34[7]);
    """+k)
p.write_text(s)
