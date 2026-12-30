#include <assert.h>
#include <thread>
#include <atomic>
#include "manet-var53c35-plan.h"
int main(){
 for(unsigned g=0;g<=26;g++)for(unsigned n=1;n<=8;n++){
    std::atomic<unsigned> seen[128]={};
    unsigned cursor=0;
    std::thread t[8];
    for(unsigned i=0;i<n;i++)t[i]=std::thread([&]{
        for(;;){
            unsigned h=0,y=manetChunk35(g,&cursor,&h);
            if(y==3200)return;
            assert(y<3200 && !(y%25));
            assert(y+h<=3200); for(unsigned a=y;a<y+h;a+=25)assert(seen[a/25].fetch_add(1)==0);
        }
    });
    for(unsigned i=0;i<n;i++)t[i].join();
    assert(cursor==76+n);
    for(auto &a:seen)assert(a.load()==1);
    cursor=0;
    for(unsigned i=0;i<76;i++){
        unsigned h=0,y=manetChunk35(g,&cursor,&h);
        assert(h==(i<52?50u:25u));
        assert((y>=100*g && y+h<=100*g+600)==(i>=52));
    }
 }
}