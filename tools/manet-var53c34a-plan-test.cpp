#include <assert.h>
#include <thread>
#include <atomic>
#include "manet-var53c34a-plan.h"
int main(){
 for(unsigned g=0;g<=28;g++)for(unsigned n=1;n<=8;n++){
    std::atomic<unsigned> seen[128]={};
    unsigned cursor=0;
    std::thread t[8];
    for(unsigned i=0;i<n;i++)t[i]=std::thread([&]{
        for(;;){
            unsigned y=manetChunk34(g,&cursor);
            if(y==3200)return;
            assert(y<3200 && !(y%25));
            assert(seen[y/25].fetch_add(1)==0);
        }
    });
    for(unsigned i=0;i<n;i++)t[i].join();
    assert(cursor==128+n);
    for(auto &a:seen)assert(a.load()==1);
    cursor=0;
    for(unsigned i=0;i<128;i++){
        unsigned y=manetChunk34(g,&cursor);
        assert((y>=100*g && y<100*g+400)==(i>=112));
    }
 }
}