from pathlib import Path
from hashlib import sha256
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
old=base/'var53c37z20a7-clean/hk/drivers'
assert Path.cwd()==base/'var53c37z20a8-clean'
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
patch('board/manet-var53c1-ring.h','06d279faded594c998f65a2c2fffaa9892b436e56ff5ddbe5734e0841fe48903',[
    ('static bool c11_run(',(tools/'manet-z20a8-stream.inc').read_text()+'\nstatic bool c11_run('),
    ('z20_scene_active.count,\n            (unsigned long long)(c22_now()-begin20),z11_fence);', 'z20_scene_active.count,\n            (unsigned long long)(c22_now()-begin20),z11_fence);\n        if(!stream28(a,ring))return false;')])
patch('iokit/MiniIOMobileFramebuffer.cpp','162ecd88aede2a1377f6ab14c66c8df411e94b1f630795d369a4c86957e93094',[
    ('        unsigned l=0,h=18;', '''        if(reuse && y+2<1792){
            for(unsigned x=0;x<3312;x+=128){
                __builtin_prefetch(src+(size_t)(y+2)*stride+x,0,0);
                __builtin_prefetch(saved+(y+2)*3312+x,0,1);
            }
        }
        unsigned l=0,h=18;'''),
    ('            if(equalK(line,dst,3312)){bounds[y]={1440,0};continue;}\n            while(l<h && equalK(line+l*184,dst+l*184,184))l++;',
     '''            // Locate the first dirty block without rescanning the row prefix.
            while(l+3<=h && equalK(line+l*184,dst+l*184,552))l+=3;
            if(l==h){bounds[y]={1440,0};continue;}
            while(l<h && equalK(line+l*184,dst+l*184,184))l++;'''),
    ('\tfStatFrames++;','''    if(fManetReadback && fGraphics && (layers&1)){
        static uint64_t last28,start28,cost28,gap28;
        static unsigned samples28,late28,dirty28,shown28;
        if(!last28 || drawn<=last28 || micros(drawn-last28)>100000 || fSwapsShown!=shown28+1){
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
