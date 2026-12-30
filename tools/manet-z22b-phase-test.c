/* Count matched rows across a scroll when the first requested row is
 * clamped. Inputs are synthetic. All reads must stay within the snapshot. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "manet-z22b-phase.h"

static uint32_t pixels[CA22_PIXELS],saved[CA22_PIXELS];
static struct za_strip start(void){
    return (struct za_strip){.io={.input=(uintptr_t)saved,.output=(uintptr_t)pixels,.tag=1}};
}
int main(void){
    unsigned all=0,previous=0,current=0,extra=0,cases=0;
    for(unsigned i=0;i<CA22_PIXELS;i++)pixels[i]=i*534187177u;
    int scales[]={65536,65535,32768,16384,8192};
    for(unsigned s=0;s<5;s++)for(int first=1024;first<=32768;first+=1024){
        int dx=scales[s];
        unsigned w=(828*dx+65535)/65536;
        struct z22_view v={.key={.w=w,.h=1792,.lx=w*65536-1,.ly=1792*65536-1,
                   .weight=1065353216,.x=dx/2,.dx=dx,.maxx=1065353216},
                   .src=(const uint8_t*)pixels,.stride=828*4,.y=first,.inv=1.f};
        struct za_strip a=start(),b=start();
        assert(!za_plan(&a,&v,828));
        assert(!zbp_plan(&b,&v,828));
        assert(ca22_valid(&b.io));
        za_snapshot(&b,&v,saved);
        unsigned before=0,after=0;
        for(int j=0;j<220;j++){
            int y=first+j*dx;
            v.qy=(unsigned)z22_q(y,1,0,v.key.ly,v.key.h);
            before+=za_line(&a,v.qy)>=0;
            int row=zbp_line(&b,v.qy);
            if(row>=0){
                assert((unsigned)row<b.io.rows);
                int t=(int)z22_axis(row,b.io.rows,b.io.y0,b.io.y1,b.io.height)+b.top*256;
                if(t<0)t=0;
                assert(t<=(int)v.qy+1 && t+1>=(int)v.qy);
                assert(za_same(&b,&v,row,saved));
                unsigned sample=(v.qy>>8)*828;
                pixels[sample]^=1;
                assert(!za_same(&b,&v,row,saved));
                pixels[sample]^=1;
                after++;
            }
            all++;
        }
        if(after<before)printf("regression step=%d first=%d old=%u new=%u\n",dx,first,before,after);
        assert(after>=before);
        extra+=after>before;
        previous+=before;current+=after;cases++;
    }
    printf("predicted only cases=%u improved=%u rows=%u before=%u after=%u\n",
           cases,extra,all,previous,current);
    assert(current>previous && extra>0);
}
