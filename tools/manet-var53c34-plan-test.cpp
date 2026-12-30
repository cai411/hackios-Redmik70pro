#include <stdint.h>
#include <assert.h>
#include "manet-var53c34-plan.h"
int main(){
    ManetSpan34 spans[3];
    assert(!manetPlan34(29,0,1,spans));
    assert(!manetPlan34(0,0,0,spans));
    assert(!manetPlan34(0,2,2,spans));
    for(int g=0;g<=28;g++)for(unsigned w=1;w<=8;w++){
        int seen[3200]={};
        for(unsigned i=0;i<w;i++){
            unsigned n=manetPlan34(g,i,w,spans);
            assert(n>=2 && n<=3);
            for(unsigned j=0;j<n;j++){
                auto s=spans[j];
                assert(s.lo>=0 && s.lo<s.hi && s.hi<=3200);
                for(int y=s.lo;y<s.hi;y++){
                    assert((y>=g*100 && y<g*100+400)==(j==n-1));
                    assert(++seen[y]==1);
                }
            }
        }
        for(auto count:seen)assert(count==1);
    }
}