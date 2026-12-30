"""Use contiguous transfers for the cacheable staging slots. Keep exact comparisons."""
from pathlib import Path
import sys

p=Path(sys.argv[1])/'manet-var53c23-batches.h'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37x-clean/hk/drivers/board'/p.name).read_bytes()
s=p.read_text()
a=s.index('#ifndef B53_HOST\n    extern int hakios_bind_slow_core')
b=s.index('    for (unsigned f=1;',a)
s=s[:a]+"""    int x_cpu=-1;
#ifdef B53_HOST
"""+s[b:]
s=s.replace('#ifndef B53_HOST\n    if (x_cpu>=0) manet_draw_unbind();\n#endif\n','')
a=s.index('    uint32_t hash=2166136261u;',s.index('static bool v_job('))
b=s.index('    for (unsigned i=V_WORDS;',a)
s=s[:a]+"""    static uint32_t texture[V_WORDS];
    memset(texture,0,sizeof(texture));
    for (unsigned y=0;y<X_SIDE;y++)
        memcpy(texture+(y+4)*V_W+left,x_dot[y],X_SIDE*4);
    memcpy((void *)fg,texture,sizeof(texture));
    memcpy((void *)out,slot->bg,sizeof(slot->bg));
"""+s[b:]
a=s.index('    for (unsigned y=0;y<X_SIDE;y++) {',s.index('if (!c33_kick(a,ring,from,from+72,0x3800+seq)'))
s=s[:a]+"""    uint32_t hash=2166136261u;
    for (unsigned i=0;i<V_WORDS;i++) hash=(hash^slot->bg[i])*16777619u;
"""+s[a:]
a=s.index('    uint32_t digest=2166136261u;',s.index('static bool v_job('))
b=s.index('    for (unsigned i=V_WORDS;',a)
s=s[:a]+"""    // The fence and both cache invalidations precede any CPU reads.
    guard += memcmp((const void *)fg,texture,sizeof(texture)) != 0;
    memcpy(slot->result,(const void *)out,sizeof(slot->result));
    for (unsigned y=0;y<V_H;y++) {
        const uint32_t *pixels=slot->result+y*V_W;
        const uint32_t *bg=slot->bg+y*V_W;
        if (y<4 || y>=4+X_SIDE) {
            bad+=memcmp(pixels,bg,V_W*4)!=0;
            continue;
        }
        bad+=memcmp(pixels,bg,left*4)!=0;
        unsigned right=left+X_SIDE;
        bad+=memcmp(pixels+right,bg+right,(V_W-right)*4)!=0;
        for (unsigned x=0;x<X_SIDE;x++) {
            bad+=pixels[left+x]!=x_over[y-4][x];
            changed+=pixels[left+x]!=bg[left+x];
        }
    }
    uint32_t digest=2166136261u;
    for (unsigned i=0;i<V_WORDS;i++) digest=(digest^slot->result[i])*16777619u;
"""+s[b:]
assert 'manet_draw_unbind' not in s
p.write_text(s)
