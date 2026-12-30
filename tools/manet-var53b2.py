"""Generate a separate MMIO-compatible preflight from the frozen b1 header."""
import sys
from pathlib import Path
src = Path(__file__).with_name("manet-var53b-platform.h").read_text()
def change(a,b,n=1):
    global src
    if src.count(a)!=n:
        raise ValueError(a)
    src=src.replace(a,b)
change("struct b53_ro {", """#ifdef B53_HOST
static __attribute__((noinline)) uint32_t manet_stream_read(volatile const uint32_t *p)
{
    return *p;
}
#endif
/* Read disabled-bank fields only. Two 32-bit reads are not a live TTBR accessor. */
static uint64_t b53_pair(volatile const uint32_t *p)
{
    uint32_t lo=manet_stream_read(p);
    uint32_t hi=manet_stream_read(p+1);
    return lo|((uint64_t)hi<<32);
}
struct b53_ro {""")
for addr in ("0x800","0xc00"):
    change("p->global["+addr+"/4+i]","manet_stream_read(p->global+"+addr+"/4+i)")
for index in ("8","10"):
    change("*(volatile const uint64_t *)(c+"+index+")","b53_pair(c+"+index+")")
change("*v=p->global[off/4];","*v=manet_stream_read(p->global+off/4);")
change("g[0x5000/4+i]","manet_stream_read(g+0x5000/4+i)",2)
change("    for(unsigned i=0;i<24;i++)",'''    hakios_say("manet-gpu: b2 scan pass=%u reads=%u\\n",(unsigned)compare,p->reads);
    for(unsigned i=0;i<24;i++)''')
change("    const volatile uint32_t *c=p->cb;",'''    hakios_say("manet-gpu: b2 streams pass=%u\\n",(unsigned)compare);
    const volatile uint32_t *c=p->cb;''')
change("    if(!b53_routes(&p,saved,false) || !b53_walk(manet_pool.mem)) goto done;",'''    if(!b53_routes(&p,saved,false)) goto done;
    hakios_say("manet-gpu: b2 snapshot complete\\n");
    if(!b53_walk(manet_pool.mem)) goto done;''')
with Path(sys.argv[1]).open("x",newline="\n") as f:
    f.write(src.replace("manet-gpu: b1 ","manet-gpu: b2 ").replace("var53b1.","var53b2."))
