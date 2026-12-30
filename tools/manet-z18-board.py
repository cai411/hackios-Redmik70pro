"""Construct only the derived manet z18 kernel source tree."""
from pathlib import Path
from hashlib import sha256

base=Path.home()/'manet-build'
root=base/'var53c37z18-clean/hk/drivers'
tools=Path(__file__).resolve().parent
def put(rel,pin,changes):
    dst=root/rel
    data=(base/'var53c37z16e-clean/hk/drivers'/rel).read_bytes()
    if sha256(data).hexdigest()!=pin:raise ValueError(rel)
    src=data.decode()
    for a,b in changes:
        if src.count(a)!=1:raise ValueError((rel,a,src.count(a)))
        src=src.replace(a,b)
    if dst.read_bytes() not in [data,src.encode()]:raise ValueError('modified '+rel)
    dst.write_bytes(src.encode())
    print(rel,sha256(dst.read_bytes()).hexdigest())

def inc(n):
    return (tools/('manet-z18-'+n)).read_text()

if Path.cwd().resolve()!=root.parents[1]:raise ValueError(Path.cwd())
layout=inc('layout.h').replace('#pragma once','')+'\n'
put('board/manet-var53c1-ring.h','f2f93bfa0fc27fe1a45ca0c8496ff02af58dd8042e330f8d70dac8bdf399f3ba',[
    ('static bool c11_run(',layout+'static bool c11_run('),
    ('    if((c16_warm==4 || c16_warm==5) && z11_branch){',
     inc('transfer.inc')+'    if((c16_warm==4 || c16_warm==5) && z11_branch){')])
put('board/manet-var53c20-worker.h','e556a0f41fcbe3ce0299542e312be7b4e4618a0e64920b5aab4e44ec8854bbbf',[
    ('static void c20_worker(',inc('worker.inc')+'\nstatic void c20_worker('),
    ('if(ok)z11_worker();','if(ok){z11_worker();z18_worker();}')])
put('iokit/MiniIOMobileFramebuffer.cpp','e463abbab6da25b31a53b5c8f76cc5eea0f490a35824a6a789c9d716be9f984a',[
    ('static unsigned z10_active;',layout+'''static unsigned z10_active,z18_total;
extern "C" unsigned manet_z18_copy(uintptr_t,uintptr_t,uintptr_t);'''),
    ('} buffers[4];','} buffers[Z18_SLOTS];\n'+inc('memory.inc')),
    ('guard=nullptr;queue=0;tables=nullptr;', 'extended18=used18=false;bytes18=0;guard=nullptr;queue=0;tables=nullptr;'),
    ('if(hdr[1]==0x5a160001u){','''if(hdr[1]==Z18_OPEN){
            if(extended18 || queue || !z11Task || current_task()!=z11Task ||
               a->structureInputSize!=8 || a->structureOutputSize!=8 || !a->structureOutput)
                return kIOReturnBadArgument;
            extended18=true;
            const uint64_t limits[1]={((uint64_t)Z18_APERTURE<<32)|Z18_MAX};
            memcpy(a->structureOutput,limits,8);
            return kIOReturnSuccess;
        }
        if(hdr[1]==Z18_COPY)return copy18(a);
        if(extended18 && (hdr[1]==6 || hdr[1]==21 || hdr[1]==0x5a160001u))
            return kIOReturnUnsupported;
        if(hdr[1]==0x5a160001u){'''),
    ('words[4]=limit;', 'words[4]=extended18?Z18_MAX:limit;'),
    ('words[8]=0x200000;', 'words[8]=extended18?Z18_APERTURE:0x200000;'),
    ('if(!queue || !in[0] || in[0]>limit ||','if(!queue || !in[0] || in[0]>(extended18?Z18_MAX:limit) ||'),
    ('for(auto &b:buffers)if(!b.mem){slot=&b;break;}','''for(unsigned i=0;i<(extended18?Z18_SLOTS:4u);i++)
            if(!buffers[i].mem){slot=buffers+i;break;}'''),
    ('if(__atomic_add_fetch(&z10_active,1,__ATOMIC_RELAXED)>8){','''uint32_t bytes=(uint32_t)in[0],span=(bytes+16383)&~16383u;
        if(extended18){
            if(queue!=3 || bytes18>Z18_APERTURE-span)return kIOReturnNoResources;
            const unsigned before=__atomic_load_n(&z18_total,__ATOMIC_RELAXED);
            unsigned expected=before;
            if(before>Z18_APERTURE-span ||
               !__atomic_compare_exchange_n(&z18_total,&expected,before+span,false,__ATOMIC_RELAXED,__ATOMIC_RELAXED))
                return kIOReturnNoResources;
        }else if(__atomic_add_fetch(&z10_active,1,__ATOMIC_RELAXED)>8){'''),
    ('uint32_t bytes=(uint32_t)in[0],span=(bytes+16383)&~16383u;\n        auto m=', 'auto m='),
    ('!handle || !ensureTables()', '!handle || (!extended18 && !ensureTables())'),
    ('if(m)m->release();\n            __atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);',
     '''if(m)m->release();
            if(extended18)__atomic_sub_fetch(&z18_total,span,__ATOMIC_RELAXED);
            else __atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);'''),
    ('*slot={m,handle,0,bytes,0,0};','if(extended18)bytes18+=span;\n        *slot={m,handle,0,bytes,0,0};'),
    ('if(method==3 && queue)return stage(b,in,out);','if(method==3 && queue)return extended18?stage18(b,in,out):stage(b,in,out);'),
    ('if(b.va)memset(leaves()', '''if(extended18){
            const unsigned span=(b.bytes+16383)&~16383u;
            bytes18-=span;
            __atomic_sub_fetch(&z18_total,span,__ATOMIC_RELAXED);
        }else if(b.va)memset(leaves()'''),
    ('__atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);\n        IOLog("manet-z10k: free=', '''if(!extended18)__atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);
        else if(!live)IOLog("manet-z18k: released=%u total=%u\\n",bytes18,__atomic_load_n(&z18_total,__ATOMIC_RELAXED));
        IOLog("manet-z10k: free=''')])
