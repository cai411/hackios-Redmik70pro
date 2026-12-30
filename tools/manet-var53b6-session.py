"""Stage the b6 host session in a fresh build directory. Preserve var53b."""
from pathlib import Path
import sys
out=Path(sys.argv[1])
tools=Path(__file__).parent
source=(tools/'manet-a750-session.h').read_text()
def edit(a,b):
    global source
    if source.count(a)!=1:
        raise ValueError(a)
    source=source.replace(a,b)
edit('    bool (*ready)(void);','''    bool (*ready)(void);
    /* Still own the reset line, powered and clocked, even if an SMMU
     * fault prevents normal I/O. Never infer this from a fault alone. */
    bool (*owns_reset)(void);
    size_t alias_bytes;
    bool all_queues_checked;''')
edit('static bool b53_query(','''/* Full 72 KiB must have been checked before switching to this alias.
 * Headers and rings 0 and 1 span only the first 9040 bytes. */
static bool b6_alias_ok(struct b53 *b)
{
    if(!b->all_queues_checked || b->alias_bytes!=16384) return false;
    const volatile uint32_t *h=b->hfi;
    if(h[0] || h[1]!=210 || h[2]!=6 || h[3]!=12 || h[4]!=17 || h[5]!=17)
        return false;
    for(unsigned i=0;i<17;i++){
        const volatile uint32_t *q=h+6+12*i;
        unsigned pr=(i>=7)+(i>=11)+(i>=14)+(i>=16);
        if(q[0]!=1 || q[1]!=0x60020350u+4096*i ||
            q[2]!=(i|(pr<<8)) || q[3]!=1024) return false;
        for(unsigned k=4;k<12;k++) if(q[k]) return false;
    }
    for(unsigned i=210;i<4096;i++) if(h[i]) return false;
    return true;
}
static bool b53_query(''')
edit('!manet_hfi_valid(b->hfi)','!b->owns_reset || !b->owns_reset() || !b6_alias_ok(b)')
edit('    if(!b53_set(b,g+0x16000/4,1)) return B53_HOLD;', '''    if(!b->owns_reset()) return B53_HOLD;
    g[0x16000/4]=1;
    b->sync();
    if(g[0x16000/4]!=1 || !b->ready()) return B53_HOLD;''')
edit('    cmd[11]=4;', '''    if(!b->ready()) return false;
    cmd[11]=4;''')
edit('    b->gmu[0x16650/4]=1;', '''    if(!b->ready()) return false;
    b->gmu[0x16650/4]=1;''')
with (out/'manet-a750-session.h').open('x') as f:
    f.write(source)
