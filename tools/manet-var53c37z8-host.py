"""Exercise the z8 client directly using the z7 host IOKit stand-ins."""
from pathlib import Path
import tempfile,subprocess
tools=Path(__file__).resolve().parent
base=(tools/'manet-var53c37z7-host.cpp').read_text().split('#include "manet-var53c37z7-info.inc"')[0]
source=base+r'''
enum { kIOReturnNotReady=3 };
extern "C" void manet_z8_status(uint64_t *p) { p[0]=0; p[1]=3; }
#include "manet-var53c37z8-info.inc"
int main(){
    AGXAccelerator gpu;
    ManetInfoClient x,y;
    uint32_t req[4]={0x4e544e4c,0,0,0};
    uint64_t out[9];
    IOExternalMethodArguments a{};
    auto call=[&](ManetInfoClient& c, unsigned method, unsigned size,
                  uint64_t payload=0, unsigned in=8){
        memset(out,0xa5,sizeof(out));
        req[1]=method;
        memcpy(req+2,&payload,8);
        a.structureInput=req; a.structureInputSize=in;
        a.structureOutput=size?out:nullptr; a.structureOutputSize=size;
        int rc=c.externalMethod(0,&a,nullptr,nullptr,nullptr);
        for(unsigned i=rc?0:size;i<sizeof(out);i++)assert(((uint8_t*)out)[i]==0xa5);
        return rc;
    };
    for(auto c:{&x,&y}){
        assert(!c->initWithTask(nullptr,nullptr,0,nullptr));
        assert(c->initWithTask(nullptr,nullptr,0x4147,nullptr));
        assert(c->start(&gpu));
        assert(!call(*c,0xffffffff,0));
        for(unsigned i=0;i<=22;i++)for(unsigned n=0;n<=68;n++){
            bool ok=(i==1 && n==24)||(i==15 && n==64);
            assert((call(*c,i,n)==0)==ok);
        }
        assert(call(*c,11,8,1,16));
        assert(call(*c,11,7,0,16));
        assert(call(*c,11,8,0,15));
        assert(call(*c,12,0,0,16));
        assert(call(*c,8,16));
    }
    assert(!call(x,11,8,0,16));
    uint64_t first=out[0];
    assert(first && call(x,11,8,0,16));
    assert(!call(y,11,8,0,16));
    uint64_t second=out[0];
    assert(second && second!=first);
    assert(call(x,12,0,second,16) && call(y,12,0,first,16));
    assert(!call(x,8,16) && out[0]==0 && out[1]==3);
    assert(!call(x,12,0,first,16));
    assert(call(x,12,0,first,16) && call(x,8,16));
    assert(!call(x,11,8,0,16) && out[0]!=first && out[0]!=second);
    assert(!x.clientClose() && !x.clientClose());
    assert(call(x,11,8,0,16) && call(x,1,24));
    assert(!call(y,8,16) && !y.clientClose());
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'client'
    for c in ('g++','clang++-21'):
        subprocess.run([c,'-std=c++17','-Wall','-Werror','-fsanitize=address,undefined',
                        '-include','initializer_list','-I',tools,'-x','c++','-','-o',exe],
                       input=source,text=True,check=True)
        subprocess.run([exe],check=True)
        print(c,'queue isolation, ownership, sizes and cleanup passed')
