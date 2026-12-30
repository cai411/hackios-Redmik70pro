"""Generate a separate z45-based board with a typed source-over operation."""
from pathlib import Path
from hashlib import sha256
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
stage=base/'var53c37z69-clean'
src=base/'var53c37z45-clean'/'hk/drivers'

def replace(s,key,new):
    if s.count(key)!=1:raise ValueError((s.count(key),key[:90]))
    return s.replace(key,new)

def include(name):
    return (tools/name).read_text().replace('#pragma once','')+'\n'

def driver(s):
    pre=include('manet-z69-reservation.h')+include('manet-z69-texture.h')
    decl='static uint64_t manet_z8_serial;'
    s=replace(s,decl,pre+'''
extern "C" unsigned manet_over69(const uint8_t *,const uint8_t *,uint8_t *);
extern "C" int manet_z16_reader(void);
'''+decl)
    a=s.index('    IOReturn stage18(')
    b=s.index('    IOReturn copy18(',a)
    s=s[:a]+include('manet-z69-map.inc')+include('manet-z69-texture.inc')+s[b:]
    s=replace(s,'memset(imports20,0,sizeof(imports20));',
              'sequence69=fence69=0;memset(access69,0,sizeof(access69));memset(imports20,0,sizeof(imports20));')
    s=replace(s,'        auto &surface=imports20[&b-buffers];',
              '        access69[&b-buffers]=0;\n        auto &surface=imports20[&b-buffers];')
    s=replace(s,'if(!b.va || !b.token || !b.lookups || b.bytes!=Z18_STORAGE)',
              'if(!usable69(b,b.handle==q[2]) || !b.token || !b.lookups || b.bytes!=Z18_STORAGE)')
    s=replace(s,'if(b.handle!=dst || !s->memory','if(!usable69(b,true) || b.handle!=dst || !s->memory')
    # The old one-shot copy and paint protocol keeps its own fence space.
    s=replace(s,'if(hdr[1]==Z18_COPY)return copy18(a);',
              'if(hdr[1]==Z18_COPY)return sequence69?kIOReturnNotReady:copy18(a);')
    s=replace(s,'if(extended18 && (hdr[1]==21 || hdr[1]==6))return method27(hdr[1],a);',
        '''if(extended18 && (hdr[1]==21 || hdr[1]==6)){
            if(used18)return method27(hdr[1],a);
            return hdr[1]==21?texture69(a):wait69(a);
        }''')
    return s

def mailbox(s):
    # The source is selected only by the kernel call site, never by an ioctl
    # argument. Kernel aliases come from validated, live BOs under the guard.
    s=replace(s,'static int ca23_transfer(struct ca22_req *r,uint64_t back){',
              '''struct pair69 {
    const uint8_t *front,*back;
    uint8_t *out;
};
unsigned manet_over69(const uint8_t *,const uint8_t *,uint8_t *);
static int transfer69(struct ca22_req *r,uint64_t back,const struct pair69 *pair){
    if(pair && (!back || !pair->front || !pair->back || !pair->out ||
        r->width!=CA23_WIDTH || r->pitch!=CA23_PITCH ||
        r->height!=CA23_HEIGHT || r->rows!=CA23_HEIGHT))return 0;''')
    s=replace(s,'''if(prior>=CA22_LIMIT || copyin(r->input,src,4*input) ||
       (back && copyin(back,dst,4*output))){''',
        '''if(prior>=CA22_LIMIT || (!pair && (copyin(r->input,src,4*input) ||
       (back && copyin(back,dst,4*output))))){''')
    k='    if(!back)memset(dst,0,4*output);'
    s=replace(s,k,'''    if(pair){
        memcpy(src,pair->front,4*input);
        memcpy(dst,pair->back,4*output);
    }
'''+k)
    s=replace(s,'ok=copyout(dst,r->output,4*output)==0;',
              'if(pair)memcpy(pair->out,dst,4*output);\n        else ok=copyout(dst,r->output,4*output)==0;')
    k='int manet_ca22_submit(struct ca22_req *r){'
    return replace(s,k,'''static int ca23_transfer(struct ca22_req *r,uint64_t back){
    return transfer69(r,back,NULL);
}
unsigned manet_over69(const uint8_t *front,const uint8_t *back,uint8_t *out){
    struct pair69 pair={front,back,out};
    struct ca22_req job={
        .width=CA23_WIDTH,.height=CA23_HEIGHT,.pitch=CA23_PITCH,.rows=CA23_HEIGHT,
        .x1=(CA23_WIDTH-1)<<8,.y1=(CA23_HEIGHT-1)<<8,.tag=1
    };
    return transfer69(&job,1,&pair)?job.fence:0;
}
'''+k)

if __name__=='__main__':
    if Path.cwd()!=stage:raise ValueError('isolated build tree required')
    for rel,edit in [('iokit/MiniIOMobileFramebuffer.cpp',driver),('board/manet-var53c23-batches.h',mailbox)]:
        original=(src/rel).read_text()
        if edit==mailbox and sha256(original.encode()).hexdigest()!='f810bea66f87db34d95e97451e96d9334b94b7fc22b753cd94bd769904a93b27':
            raise ValueError('unexpected worker')
        new=edit(original)
        path=stage/'hk/drivers'/rel
        if path.read_text() not in (original,new):raise ValueError('keep '+rel)
        path.write_text(new)
        print(rel,sha256(new.encode()).hexdigest())
