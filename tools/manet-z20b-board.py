from pathlib import Path
from hashlib import sha256
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
old=base/'var53c37z20a7-clean/hk/drivers'
assert Path.cwd()==base/'var53c37z20b-clean'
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
    ('\tfStatFrames++;','''    if(fManetReadback && fGraphics && (layers&1)){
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
