"""Apply only the full-size linear IOSurface import in the private z20a2 tree."""
from pathlib import Path
from hashlib import sha256

tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
if Path.cwd()!=base/'var53c37z20a2-clean':
    raise SystemExit('expected independent z20a2 tree')

def update(old,path,pin,changes):
    data=old.read_bytes()
    if sha256(data).hexdigest()!=pin:raise ValueError(old)
    text=data.decode()
    for before,after in changes:
        if text.count(before)!=1:raise ValueError((before,text.count(before)))
        text=text.replace(before,after)
    if path.read_bytes() not in (data,text.encode()):raise ValueError(path)
    path.write_text(text)
    print(path.name,sha256(text.encode()).hexdigest(),flush=True)

def driver(name,pin,changes):
    p=Path('hk/drivers/iokit')/name
    update(base/'var53c37z20-clean'/p,p,pin,changes)

driver('MiniIOSurface.cpp','a4dc242b9c062073bdcaf703a88e698e02524254f82c4efdd34b800b33f7c8ec',[
    ('struct minisurf_client_ref {','struct minisurf_client_ref {\n\tunsigned link20;'),
    ('class IOSurfaceRootUserClient : public IOUserClient',
     (tools/'manet-z20-surface.inc').read_text()+'\nclass IOSurfaceRootUserClient : public IOUserClient'),
    ('surfaceHold(surface);\n\treturn ref;', 'surfaceHold(surface);\n\ttrack20(fTask,ref);\n\treturn ref;'),
    ('ref->detached = true;', 'untrack20(ref);\n\t\tref->detached = true;'),
    ('OSSafeReleaseNULL(ref->map);','untrack20(ref);\n\tOSSafeReleaseNULL(ref->map);'),
    ('fClosed = true;','fClosed = true;\n\tfor(unsigned i=0;i<fRefCount;i++)untrack20(&fRefs[i]);'),
])

driver('MiniIOMobileFramebuffer.cpp','3e7c2c860d9947c70c2c54bf8cf0f29329ce7f3bc80d8c91a0a0fcc2ceab7e57',[
    ('class ManetInfoClient;', 'MiniIOSurface *manet_surface20(uint64_t,uint64_t);\nclass ManetInfoClient;'),
    ('    unsigned bytes18;', '    unsigned bytes18;\n'+(tools/'manet-z20-import.inc').read_text()+'\n'),
    ('extended18=used18=false;', 'memset(imports20,0,sizeof(imports20));extended18=used18=false;'),
    ('if(!b.token || !b.lookups || b.va || !z18_range(va,b.bytes) ||',
     'if((!imports20[&b-buffers] && (!b.token || !b.lookups)) || b.va || !z18_range(va,b.bytes) ||'),
    ('if(method==13 && queue && !b.token){','if(method==13 && queue && !b.token && !imports20[&b-buffers]){'),
    ('b.mem->release(); // IOKit maps retain their backing until actual unmap',
     '''b.mem->release(); // IOKit maps retain their backing until actual unmap
        auto &surface=imports20[&b-buffers];
        if(surface){
            IOLog("manet-z20k: drop=%llu sid=%u\\n",h,surface->sid);
            MiniIOSurfaceDrop(surface);
            surface=nullptr;
        }'''),
    ('words[4]=extended18?Z18_MAX:limit;', 'words[3]=extended18?1:0;\n            words[4]=extended18?Z18_MAX:limit;'),
    ('if(hdr[1]==Z18_COPY)return copy18(a);',
     'if(hdr[1]==16)return import20(a);\n        if(hdr[1]==Z18_COPY)return copy18(a);'),
])
header=Path('mesa/src/freedreno/vulkan/manet-z17-kmd.h')
update(base/'z18'/header,base/'z20a2'/header,'979d862ae9b01ec19580861d9dd5769be561ab89c4584a14b4fdb195cd50c245',[
    ('!p.flags &&','p.flags == NativeAdrenoParamsHostImport &&'),
    ('case NativeAdrenoMethodBoAlloc:', 'case NativeAdrenoMethodBoImport: return in == 16 && out == 8;\n   case NativeAdrenoMethodBoAlloc:'),
])
