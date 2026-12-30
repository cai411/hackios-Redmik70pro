from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'goodix.c'
ref=Path.home()/'manet-build/var53c34a-clean/hk/drivers'
assert p.read_bytes()==(ref/'board/goodix.c').read_bytes()
s=p.read_text()
assert s.count('s->moves++;')==1
p.write_text('unsigned manet_moves35;\n'+s.replace('s->moves++;','s->moves++;\n        __atomic_fetch_add(&manet_moves35,1u,__ATOMIC_RELEASE);'))
p=d.parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(ref/'iokit'/p.name).read_bytes()
s='extern "C" unsigned manet_trace35(unsigned);\n'+p.read_text()
def sub(a,b,n=1):
    global s
    assert s.count(a)==n,a
    s=s.replace(a,b)
a=s.index('/* Shared cursor visits')
b=s.index('struct RowJob {',a)
s=s[:a]+Path(__file__).with_name('manet-var53c35-plan.h').read_text()+'\n'+s[b:]
sub('mutable unsigned used27,used29;', 'mutable unsigned used27;\n    mutable uint64_t used29;')
sub('reach32[4];','reach32[6];')
sub('job->window32<4','job->window32<6',2)
sub('job.window32<=28','job.window32<=26')
sub('job.used27=job.used29=0;', 'job.used27=0;job.used29=0;')
sub('j<4;j++)job.reach32','j<6;j++)job.reach32')
sub('&job->used29,1u<<','&job->used29,1ULL<<')
sub('unsigned y=manetChunk34(job->window32,&job->cursor34);','unsigned height=0;\n            unsigned y=manetChunk35(job->window32,&job->cursor34,&height);')
sub('y+25,blendRow);','y+(int32_t)height,blendRow);')
sub('job.frame27<=64','job.window32<=26',2)
sub('packed=%u reach=%llu,%llu,%llu,%llu','packed=%llu reach=%llu,%llu,%llu,%llu,%llu,%llu',2)
sub('job.frame27,job.sid27,job.used29,','job.frame27,job.sid27,(unsigned long long)job.used29,',2)
sub('(unsigned long long)job.reach32[3]);','(unsigned long long)job.reach32[3],(unsigned long long)job.reach32[4],(unsigned long long)job.reach32[5]);',2)
sub('fManetReadback && fSwapsShown <= 64','fManetReadback && manet_trace35(fSwapsShown)')
a=s.index('                if(!fComposeBuffer && !fComposeDescriptor){')
b=s.index('                if(fComposeBuffer && fComposeBuffer!=fBase)',a)
alloc=s[a:b].replace('if(fRowBytes>5760)bzero','bzero')
s=s[:a]+s[b:]
k='if (fBackBuffer != NULL && hakios_backlight_soft()) {'
sub(k,r'''if(fManetReadback && !fBackBuffer && fPanelWidth==1440 && fPanelHeight==3200 &&
       fRowBytes>=5760 && fRowBytes<=8192){
        uint64_t start35=mach_absolute_time();
'''+alloc+r'''        IOLog("manet-c30: prealloc=%u bytes=%u us=%llu\n",(unsigned)(fComposeBuffer!=NULL),
            (unsigned)(fRowBytes*fPanelHeight),(unsigned long long)micros(mach_absolute_time()-start35));
    }
    '''+k)
sub('drawShare(&job, 0, fBlendRow);','drawShare(&job, 0, fBlendRow);\n    uint64_t join35=mach_absolute_time();')
k='if(job.mode34)IOLog("manet-c30: chunks='
a=s.rindex(k)
s=s[:a]+r'''if(job.mode34)IOLog("manet-c30: join=%u us=%llu\n",job.frame27,(unsigned long long)micros(mach_absolute_time()-join35));
    '''+s[a:]
p.write_text(s)
