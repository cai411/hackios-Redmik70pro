"""Compare generated direct-panel code to the original bilinear drawRows."""
from pathlib import Path
import subprocess,tempfile
def read(tag):
    return (Path.home()/('manet-build/var53c37'+tag+'-clean/hk/drivers/iokit/MiniIOMobileFramebuffer.cpp')).read_text()
s=read('k1')
ref=read('j')
def cut(s,a,b):
    i=s.index(a)
    return s[i:s.index(b,i)]
def rows(src,name):
    return cut(src,'IOMobileFramebuffer::drawRows(', '/*\n * Share ').replace('IOMobileFramebuffer::drawRows(', 'void '+name+'(')
test=r"""
#include <cstdint>
#include <cstring>
#include <cassert>
#include <cstdio>
#include <random>
static uint32_t fPanelHeight=3200, fRowBytes=5760, fColumn[1440];
static uint16_t fColumnWeight[1440];
static bool fDiff=false;
static unsigned fDiffPixels,fDiffLeft,fDiffRight,fDiffTop,fDiffBottom,fScanLate;
static uint8_t *fBackBuffer,*fBase;
#define manet_strip27(a,b,c) nullptr
#define manet_row30(a,b,c,d) false
#define scanWaitRows(a,b,c) true
#define scanInTime(a,b) true
#define absolutetime_to_nanoseconds(a,b) ((void)0)
""" + cut(s,'static inline uint32_t\nblend(', 'void\nIOMobileFramebuffer::drawRows(')+rows(ref,'original')+rows(s,'optimized')+r"""
alignas(64) static uint8_t saved[3312*1792],src[3360*1792];
alignas(64) static uint8_t panel[5760*3200],want[5760*3200];
static SpanK bounds[1792+3200];
int main(){
    uint8_t a[3328]={}, b[3328]={};
    for(unsigned offset=0;offset<=4;offset+=4){
        for(unsigned size: {184u,3312u}){
            assert(equalK(a+offset,b,size));
            for(unsigned i=0;i<size;i++){
                b[i]=1;assert(!equalK(a+offset,b,size));b[i]=0;
            }
        }
    }
    std::mt19937 rnd(37);
    for(unsigned x=0;x<1440;x++){
        unsigned at=sample_at(x,828,1440);
        fColumn[x]=at>>8;
        fColumnWeight[x]=fColumn[x]<827?at&255:0;
    }
    RowJob job={};
    job.window32=32;job.sw=828;job.sh=1792;job.cx1=job.px1=1440;
    job.cy1=job.py1=3200;job.filter=true;
    uint32_t blendRow[828];
    for(int n=0;n<42;n++){
        if(n%10==0)for(auto &c:src)c=rnd();
        else if(n==1 || n==2)src[3333]++;
        else if(n<8)src[(n%2?1791:0)*3360+(n%3?3311:0)]++;
        else if(n<30)for(int j=0;j<18;j++)src[(rnd()%1792)*3360+j*184+(n%2?0:183)]++;
        else if(n!=39)for(unsigned j=0;j<2000;j++)src[rnd()%sizeof(src)]++;
        bool reuse=n && n!=39;
        unsigned px=snapshotK(saved,src,3360,bounds,reuse);
        if(n==1 || n==2)assert(!px);
        if(!reuse)assert(px==1440*3200);
        for(int y=0;y<1792;y++)assert(!memcmp(src+3360*y,saved+3312*y,3312));
        job.pixels=src;job.stride=3360;job.spansK=nullptr;fBase=want;
        original(&job,0,3200,blendRow);
        job.pixels=saved;job.stride=3312;job.spansK=bounds+1792;fBase=panel;
        for(int y=3160;y>=0;y-=40)optimized(&job,y,y+40,blendRow);
        assert(!memcmp(want,panel,sizeof(panel)));
    }
    puts("42 full frames, exact pixel comparison passed");
}
"""
with tempfile.TemporaryDirectory() as t:
    for cc in ['g++','clang++-21']:
        out=Path(t)/'rows'
        subprocess.run([cc,'-std=c++17','-O2','-x','c++','-','-o',out],input=test,text=True,check=True)
        subprocess.run([out],check=True)
