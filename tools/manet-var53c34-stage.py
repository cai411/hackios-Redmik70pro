from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c23-batches.h'
s=p.read_text()
k='static unsigned c31_latest;'
assert s.count(k)==1 and s.count('    if(match)hakios_say')==1
p.write_text(s.replace(k,k+"""
static unsigned c34_cached;
unsigned manet_cached34(unsigned);
unsigned manet_cached34(unsigned frame)
{
    return frame && __atomic_load_n(&c34_cached,__ATOMIC_ACQUIRE)==frame;
}""").replace('    if(match)hakios_say','    if(match)__atomic_store_n(&c34_cached,q->frame,__ATOMIC_RELEASE);\n    if(match)hakios_say'))
