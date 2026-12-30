from pathlib import Path
from hashlib import sha256
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
old=base/'var53c37z20a7-clean/hk/drivers'
assert Path.cwd()==base/'var53c37z20c-clean'
def patch(name,pin,changes):
    data=(old/name).read_bytes()
    assert sha256(data).hexdigest()==pin
    text=data.decode()
    for a,b in changes:
        if text.count(a)!=1:raise ValueError(a)
        text=text.replace(a,b)
    dst=Path('hk/drivers')/name
    if dst.read_bytes() not in (data,text.encode()):raise ValueError(dst)
    dst.write_bytes(text.encode())
patch('iokit/MiniIOMobileFramebuffer.cpp','162ecd88aede2a1377f6ab14c66c8df411e94b1f630795d369a4c86957e93094',[
    
    ('            if(equalK(line,dst,3312)){bounds[y]={1440,0};continue;}\n            while(l<h && equalK(line+l*184,dst+l*184,184))l++;',
     '''            // Locate the first dirty block without rescanning the row prefix.
            while(l+3<=h && equalK(line+l*184,dst+l*184,552))l+=3;
            if(l==h){bounds[y]={1440,0};continue;}
            while(l<h && equalK(line+l*184,dst+l*184,184))l++;'''),
    ('extern "C" struct z16_input *manet_z16_input(unsigned);',
     'extern "C" unsigned manet_idle29(void);\nextern "C" struct z16_input *manet_z16_input(unsigned);'),
    ('unsigned request,unsigned *applied,unsigned *waitX)', 'unsigned &request,unsigned *applied,unsigned *waitX)'),
    ('    if(input)memset(input->now,0,sizeof(input->now));',
     '    bool sent29=false; unsigned last29=0;\n    if(input)memset(input->now,0,sizeof(input->now));'),
    ('        if(input && n<Z16_N){','        if(input && !sent29 && n<Z16_N){'),
    ('                span[n++]=y*18+l;', '                last29=y; span[n++]=y*18+l;'),
    ('                    input->n=n;', '                    sent29=true; input->n=n;'),
    ('            if(l==h){bounds[y]={1440,0};continue;}', """            if(l==h){
                bounds[y]={1440,0};
                // Dispatch a complete island while scanning the rest of the frame.
                // Never write the published slot. Later dirty rows use the CPU.
                if(input && !sent29 && n && y-last29>=32){
                    input->n=n; sent29=true; manet_z16_publish(request);
                }
                continue;
            }"""),
    ('        if(!n){\n            // No dirty spans.', """        if(!n && request>1 && reuse && manet_idle29()){
            // No publish, so the next swap can reuse this reservation and fence.
            IOLog("manet-z29: duplicate=%u sid=%u next=%u\\n",frame,sid,request);
            request=0; *waitX=0;
            return 0;
        }
        if(!n){
            // No dirty spans."""),
    ('        if(n<Z16_N){','        if(!sent29){'),
    ('\tfStatFrames++;' ,'''    if(fManetReadback && fGraphics && (layers&1)){
        static uint64_t last28,start28,cost28,gap28;
        static unsigned samples28,late28,dirty28,shown28;
        if(!last28 || drawn<=last28 || micros(drawn-last28)>500000 || fSwapsShown!=shown28+1){
            start28=drawn;samples28=late28=dirty28=0;cost28=gap28=0;
        }else{
            samples28++;
            late28+=micros(drawn-last28)>18000;
            dirty28+=activeK && pixelsK>0 && !requestV;
            cost28+=drawn-shown;
            if(submittedK>last28)gap28+=submittedK-last28;
            if(samples28==120){
                IOLog("manet-c30: desktop28 n=%u us=%llu late18=%u driver=%llu gap=%llu dirty=%u flips=%u\\n",
                    fSwapsShown,(unsigned long long)micros(drawn-start28),late28,
                    (unsigned long long)micros(cost28),(unsigned long long)micros(gap28),dirty28,fFlipCount);
                start28=drawn;samples28=late28=dirty28=0;cost28=gap28=0;
            }
        }
        last28=drawn;shown28=fSwapsShown;
    }
    fStatFrames++;''')])

# Keep the presenter load window and 1.5s timeout. Allow the cold Metal
# queue another 4s before arm. Still require user inactivity and readiness.
patch('board/goodix.c','e0ace57f6b1041a2e19beccf83ff8abdcf3ab0a82f009e937d7547b46d27345e',[
    ('!arm37 && ms>=241000 && reader','!arm37 && ms>=245000 && reader')])

patch('board/manet-var53c23-batches.h','69f0100af11ca7bd5ec4b5078a48a8653036e744f983379e7a2735437b33e535',[
    ('if(!c53_ready(a)||pos>8187||','if(from>=8192||!c53_ready(a)||pos>8187||'),
    ('    else FlushPoC_DcacheRegion((vm_offset_t)ring,32768);','''    else {
        // Ace5-lab 8ddb28df: synchronize the two written ranges on wrap.
        FlushPoC_DcacheRegion((vm_offset_t)(ring+from),(8192-from)*4);
        FlushPoC_DcacheRegion((vm_offset_t)ring,pos*4);
    }'''),
    ('static inline unsigned zb_at(unsigned i)', '''unsigned manet_idle29(void);
unsigned manet_idle29(void) {
    return __atomic_load_n(&zb_state,__ATOMIC_ACQUIRE)==0;
}
static inline unsigned zb_at(unsigned i)''')])
