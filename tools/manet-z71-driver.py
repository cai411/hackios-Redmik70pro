"""Keep z70 byte limits and track slot, byte, and backing failures independently."""
from pathlib import Path
from hashlib import sha256
t=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
rel=Path('hk/drivers/iokit/MiniIOMobileFramebuffer.cpp')
src=base/'var53c37z70-clean'/rel
dest=base/'var53c37z71-clean'
def generate(data):
    if sha256(data).hexdigest()!='2547c6ac983b718af2ec56c364044a462a71d9fb0c83970ea0ca7f3d0fe2ee2c':
        raise ValueError('different framebuffer input')
    s=data.decode()
    def edit(k,v):
        nonlocal s
        if s.count(k)!=1:raise ValueError((k,s.count(k)))
        s=s.replace(k,v)
    edit('#define Z18_SLOTS 32u','#define Z18_SLOTS 128u')
    k='    uint32_t access69[Z18_SLOTS];'
    edit(k,(t/'manet-z71-pressure.inc').read_text()+k)
    edit('sequence69=fence69=0;', 'memset(counts71,0,sizeof(counts71));sequence69=fence69=0;')
    edit('if(slot==Z18_SLOTS)return kIOReturnNoResources;',
         'if(slot==Z18_SLOTS)return fail71(Slots71,in[1],kIOReturnNoResources);')
    a=s.index('    IOReturn allocate(const uint64_t *in,void *out)')
    b=s.index('    IOReturn memoryOp(',a)
    code=s[a:b]
    for reason,rc in [('Invalid','BadArgument'),('Slots','NoResources'),('Client','NoResources'),
                      ('Global','NoResources'),('Backing','NoMemory')]:
        k='return kIOReturn'+rc+';'
        if k not in code:raise ValueError(reason)
        code=code.replace(k,'return fail71('+reason+'71,in[0],kIOReturn'+rc+');',1)
    s=s[:a]+code+s[b:]
    a=s.index('if(rc)IOLog("manet-z10k: rejected=')
    b=s.index('return rc;',a)
    s=s[:a]+r"""if(rc && !extended18)IOLog("manet-z10k: rejected=%u rc=%x\n",hdr[1],rc);
            if(rc && extended18 && hdr[1]!=2 && note71(Other71))
                IOLog("manet-z71: method=%u rc=%x n=%u\n",hdr[1],rc,counts71[Other71]);
            """+s[b:]
    for prefix in ('z10k: free=', 'z10k: alloc=', 'z20k: import=', 'z20k: drop='):
        k='IOLog("manet-'+prefix
        edit(k,'if(!extended18 || note71(Trace71))'+k)
    edit('else if(!live)IOLog("manet-z18k: released=', 'else if(!live && note71(Trace71))IOLog("manet-z18k: released=')
    # Stop scanning every pixel on teardown in the live queue. Retain the
    # diagnostic digest for the four-buffer legacy client.
    a=s.index('                // Digest the kernel alias')
    b=s.index('                b.token=0;',a)
    s=s[:a]+'                if(!extended18){\n'+s[a:b]+'                }\n'+s[b:]
    return s.encode()

if __name__=='__main__':
    if Path.cwd()!=dest:raise ValueError('requires separate z71 tree')
    data=src.read_bytes()
    new=generate(data)
    if rel.read_bytes() not in (data,new):raise ValueError('different driver')
    rel.write_bytes(new)
    print('z71',sha256(new).hexdigest())
