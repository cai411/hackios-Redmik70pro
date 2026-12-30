/* Offline only. Find curved-edge test points where the two FP32
 * offsets, one ULP apart, reach different signed 16-bit coverage.
 * Candidates still need independent ARM verification. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
static unsigned seed=1606007;
static float random01(void){
    seed=1664525u*seed+1013904223u;
    return (seed>>8)*0x1p-24f;
}
static inline float h(float f){return (float)(_Float16)f;}
int main(void){
    const float k=1.5286649465560913f;
    unsigned found=0;
    for(unsigned j=0;j<3000000 && found<24;j++){
        float r=10+random01()*60,a=random01(),b=random01();
        float x=100+(random01()-.93f)*r,y=150+(random01()-.93f)*r;
        float dx=x-100,dy=y-150,outer=r*k;
        float rim=fmaf(-.5286649465560913f*r,fmaxf(a,b),outer);
        float base=fminf(0,fmaxf(h(dx+rim),h(dy+rim)));
        float fx=fmaxf(0,(dx+outer)*(1.f/outer)),fy=fmaxf(0,(dy+outer)*(1.f/outer));
        float hi=fmaxf(fx,fy),t=hi?fminf(fx,fy)/hi:0,s=fx<fy?1.f:-1.f;
        float mix=fmaxf(0,fminf(1,fmaf(t,s,-s)+.5f));
        float len=sqrtf(fx*fx+fy*fy);
        float p=fmaf(t,.926054f,-3.15600991249f);
        p=fmaf(p,t,3.64122009277f);
        p=fmaf(p,t,-1.26803004742f);
        p=fmaf(p,t,-.26853099465f);
        p=fmaf(t*t*fminf(len,1),p,1);
        float curve=(len+1)+(-1.f)/p;
        int result[2];
        for(int i=0;i<2;i++){
            float off=i?-.5286650061607361f:-.5286649465560913f;
            float ax=fmaxf(0,fmaf(fx,k,off)),ay=fmaxf(0,fmaf(fy,k,off));
            float edge=fmaf(sqrtf(ax*ax+ay*ay),.65416556597f,.34583443403f-curve);
            float d=edge*a;
            float blend=fmaf(fmaf(edge,b,-d),mix,(curve-1)+d);
            result[i]=(int)h(h(base+h(outer*h(blend)))*127);
        }
        if(result[0]!=result[1]){
            found++;
            printf("%.9g %.9g %.9g %.9g %.9g %d %d\n",x,y,a,b,r,result[0],result[1]);
        }
    }
    return found?0:1;
}
