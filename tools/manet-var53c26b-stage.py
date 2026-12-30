from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text()
a=s.index('static unsigned row26')
b=s.index('static void c24_capture')
s=s[:a]+"""/* 23 tiles per packed row. First eight rows cover 184 scanlines.
 * x is bounded by 22*36+35, y by 64+183*9+4. */
static void grid26(uint32_t *dst,const unsigned char *p,unsigned stride,unsigned y)
{
#ifdef B53_HOST
    memcpy(dst,p+(uint64_t)y*stride,3312);
#else
    for(unsigned t=0;t<23;t++){
        unsigned k=23*(y&7)+t;
        unsigned x=((t*7+y*3)%23)*36;
        unsigned line=64+k*9+(y>>3)*4;
        memcpy(dst+t*36,p+(uint64_t)line*stride+4*x,144);
    }
#endif
}
"""+s[b:]
p.write_text(s.replace('memcpy(q->ref[y],p+(uint64_t)row26(y)*stride,3312)','grid26(q->ref[y],p,stride,y)'))
p=d/'manet-var53c22-pair.h'
s=p.read_text().replace('memcpy(s->ref[y],p+(uint64_t)row26(y)*stride,3312)','grid26(s->ref[y],p,stride,y)')
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text()
a=s.index('static unsigned c23_mask')
b=s.index('static bool c22_copy')
s=s[:a]+"""/* Moving 48-column bar, with full frame number at x=0. */
static uint32_t pattern26(unsigned frame,unsigned b,unsigned x,unsigned y)
{
    if(!x)return (frame<<4)|b;
    unsigned left=1+(frame%779);
    return (x>=left && x<left+48?0xffd00000u:0xff100000u)|(b<<12)|(y<<8)|(frame&255);
}
"""+s[b:]
for a,b in [
('delta+=c22[slot].ref','delta+=c22[slot^1u].ref'),
('base=j*C22_WORDS,mask=c23_mask(b,j)','base=j*C22_WORDS'),
('src[at+x]=c22[j].ref[y][x]^mask','src[at+x]=pattern26(previous,b,x,y)'),
('v^=c23_mask(b,j);','v=pattern26(previous,b,i%832,i/832);'),
('if(i<half && i%832<828','if(b && i<half && i%832<828'),
('        if(live){\n            taken++;',r"""        if(b){
            unsigned test=slot^1u;
            if(previous>0x0fffffffu || out[test][0]!=((previous<<4)|b) || src[test*C22_WORDS]!=((previous<<4)|b))return false;
            hakios_say("manet-gpu: c26 pattern=%u frame=%u target=%u actual=%u\n",b,previous,test,out[test][0]);
        }
        if(live){
            taken++;""")]:
    assert s.count(a)==1,a
    s=s.replace(a,b)
p.write_text(s)
