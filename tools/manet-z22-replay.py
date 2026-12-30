"""Exercise the actual stripe planner on logged geometry. No captured content.
The log has bounds in texels but omits the low 16 bits of the plane limits.
Use standard full-texel limits and print the assumption, never a device score.
"""
from pathlib import Path
import re,subprocess,tempfile,sys
tools=Path(__file__).resolve().parent
dist=tools.parent/'dist'
program=r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "manet-z22b-phase.h"
static void measure(unsigned g,unsigned id,unsigned stage,unsigned n,struct z22_view v){
    struct z22_key *k=&v.key;
    printf("g%u.%u stage=%u span=%u image=%ux%u",g,id,stage,n,k->w,k->h);
    if(!k->w || !k->h || k->w>4096 || k->h>4096 ||
       n<513 || n>828 || k->dx<=0 || v.dy || z22_float(v.dw)!=0 ||
       (int64_t)k->x+827LL*k->dx>2147483647 ||
       !(z22_float(k->weight)>=.0001f && z22_float(k->weight)<=10000.f)){
        puts(" unsupported");
        return;
    }
    k->lx=65536*k->w-1;k->ly=65536*k->h-1;
    v.inv=1.f/z22_float(k->weight);
    struct za_strip p={.io={.tag=1,.input=0x1000000,.output=0x2000000}};
    struct za_strip legacy=p;
    int old=za_plan(&legacy,&v,n);
    int reason=zbp_plan(&p,&v,n);
    unsigned qx=0;
    unsigned tail=reason?0:zbp_tail(&v,n,&qx);
    printf(" step=%.7f clamp=%.8g..%.8g Qy=%u z22a=%d z22b=%d edge=%u",
       k->dx*v.inv/65536.,z22_float(k->minx),z22_float(k->maxx),v.qy,old,reason,tail);
    struct ca22_req *r=&p.io;
    if((!reason || reason==4) && r->width){
        unsigned gaps=0,peak=0,earliest=n,last=0;
        for(unsigned i=0;i<n-tail;i++){
            int x=z22_q((int)((int64_t)k->x+(int64_t)i*k->dx),v.inv,
                   z22_float(k->minx)*k->lx,z22_float(k->maxx)*k->lx,k->w);
            int a=(int)z22_axis(i+p.off,828,r->x0,r->x1,r->width)+256*p.left;
            if(a<0)a=0;
            if(a>(int)(k->w-1)*256)a=(int)(k->w-1)*256;
            unsigned d=x>=a?x-a:a-x;
            if(d>1){gaps++;if(i<earliest)earliest=i;last=i;}
            if(d>peak)peak=d;
        }
        printf(" xPeak=%u xReject=%u",peak,gaps);
        if(gaps)printf(" first=%u last=%u",earliest,last);
    }
    if(!reason){
        unsigned cover=0,all=0;
        // Same scale on both axes is a hypothesis, not recorded row order.
        for(unsigned i=0;i<r->rows;i++){
            int64_t y=v.y+(int64_t)i*k->dx;
            if(y>2147483647)break;
            int q=z22_q((int)y,v.inv,0,(float)k->ly,k->h);
            if(q<0 || q>(int)v.qy+(int)(r->rows-1)*1024)continue;
            cover+=zbp_line(&p,(unsigned)q)>=0;all++;
        }
        printf(" target=%ux%u Qx=%u..%u Qy=%u..%u predicted=%u/%u",
          828,r->rows,r->x0,r->x1,r->y0,r->y1,cover,all);
    }
    putchar('\n');
}
int main(void){
    unsigned g,id,stage,n;
    struct z22_view v={0};
    struct z22_key *k=&v.key;
    while(scanf("%u%u%u%u%u%u%d%d%d%d%u%u%u%u%u",&g,&id,&stage,&n,
          &k->w,&k->h,&k->x,&k->dx,&v.y,&v.dy,&k->weight,&v.dw,&v.qy,
          &k->minx,&k->maxx)==15)measure(g,id,stage,n,v);
}
"""
def rows(path):
    for line in path.read_bytes().decode('utf8','replace').splitlines():
        if not line.startswith('manet-ca22a: shape='):continue
        fields=dict(re.findall(r'(\w+)=(-?\d+)',line))
        yield ' '.join(fields[f] for f in 'shape id stage n w h x dx y dy W dW q lo hi'.split())

if __name__=='__main__':
    version=sys.argv[1] if len(sys.argv)>1 else 'z22a'
    if version=='fixture':
        data=['0 0 0 588 828 1772 7897088 65535 6586368 0 1065353216 0 25600 0 1065353216',
              '1 0 0 828 414 896 16384 32768 16384 0 1065353216 0 0 0 1065353216',
              '1 1 4 828 828 1792 32768 65536 32768 0 1065353216 0 0 0 1056964608']
    else:
        if not re.fullmatch('z22[a-z]',version):raise SystemExit('unknown version')
        log,=dist.glob(f'xnu-var53c37{version}-auto-startup-ram2c-container-t351*.log')
        data=list(rows(log))
        if not data:raise SystemExit('no recorded geometry')
    with tempfile.TemporaryDirectory() as directory:
        exe=Path(directory)/'geometry.exe'
        source=Path(directory)/'geometry.c'
        source.write_text(program)
        subprocess.run(['clang' if sys.platform=='win32' else 'gcc','-std=c11','-O2',
                        '-ffp-contract=off','-I',tools,'-o',exe,source],check=True)
        print('Offline only. Assuming full-texel limits and equal X/Y scale.',flush=True)
        subprocess.run([exe],input='\n'.join(data)+'\n',text=True,check=True)
