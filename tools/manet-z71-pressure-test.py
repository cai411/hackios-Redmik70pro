"""Compile the modified IOKit allocator against a mock backing allocator."""
from pathlib import Path
import runpy,subprocess,tempfile
m=runpy.run_path(str(Path(__file__).with_name('manet-z71-driver.py')))
s=m['generate'](m['src'].read_bytes()).decode()
start=s.index('    IOReturn allocate(const uint64_t *in,void *out)')
end=s.index('    IOReturn memoryOp(',start)
a=s[start:end]
assert '#define Z18_APERTURE (32u<<20)' in s and '#define Z18_MAX (8u<<20)' in s
assert '#define Z18_SLOTS 128u' in s
assert a.index('fail71(Slots71') < a.index('fail71(Client71') < a.index('fail71(Global71')
assert 'if(!extended18){\n                // Digest the kernel alias' in s
src=r"""
#include <cstdint>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdlib>
enum {Z18_APERTURE=32<<20,Z18_MAX=8<<20,Z18_SLOTS=128,limit=262144,
    kernel_task=1,kIODirectionInOut=2,kIOMemoryKernelUserShared=4,
    kIOReturnSuccess=0,kIOReturnBadArgument=1,kIOReturnNoResources=2,kIOReturnNoMemory=3};
using IOReturn=int;
unsigned z18_total,z10_active,logs;
uint64_t z10_ids;
bool oom;
static void IOLog(const char *,...){++logs;}
struct IOBufferMemoryDescriptor {
    void *p;
    static IOBufferMemoryDescriptor *inTaskWithOptions(int,int,unsigned n,unsigned){
        if(oom)return nullptr;
        return new IOBufferMemoryDescriptor{calloc(1,n)};
    }
    void *getBytesNoCopy(){return p;}
    void release(){free(p);delete this;}
};
struct Test {
    struct Buffer {IOBufferMemoryDescriptor *mem;uint64_t handle,va;uint32_t bytes,token,lookups;} buffers[Z18_SLOTS]={};
    bool extended18=true;
    uint64_t queue=3;
    unsigned bytes18=0;
    bool ensureTables(){return true;}
    ~Test(){for(auto &b:buffers)if(b.mem){z18_total-=(b.bytes+16383)&~16383u;b.mem->release();}}
""" + (m['t']/'manet-z71-pressure.inc').read_text()+a+r"""
    int request(unsigned bytes){
        uint64_t in[]={bytes,14},out=0;
        auto rc=allocate(in,&out);assert(bool(out)==!rc);return rc;
    }
};
int main(){
    {
        Test t{};
        for(unsigned i=0;i<128;i++)assert(!t.request(4096));
        assert(z18_total==128*16384);
        unsigned n=logs;
        for(unsigned i=0;i<25806;i++)assert(t.request(4096)==kIOReturnNoResources);
        assert(t.counts71[Test::Slots71]==25806 && logs-n==15);
    }
    assert(!z18_total);
    {
        Test a{},b{};
        assert(a.request(1)==kIOReturnBadArgument);
        assert(a.request(Z18_MAX+4096)==kIOReturnBadArgument);
        assert(a.counts71[Test::Invalid71]==2);
        oom=true;assert(a.request(4096)==kIOReturnNoMemory && !z18_total);oom=false;
        assert(a.counts71[Test::Backing71]==1);
        for(unsigned i=0;i<4;i++)assert(!a.request(Z18_MAX));
        assert(z18_total==Z18_APERTURE);
        assert(a.request(4096)==kIOReturnNoResources && a.counts71[Test::Client71]==1);
        assert(b.request(4096)==kIOReturnNoResources && b.counts71[Test::Global71]==1);
    }
    assert(!z18_total);
    puts("PASS slots=128 cap=32MiB max=8MiB slot failures=25806 reports=15, rollback, local/global caps");
}
"""
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'check'
    subprocess.run(['clang++-21','-std=c++17','-O1','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=src,text=True,check=True)
    subprocess.run([exe],check=True)
