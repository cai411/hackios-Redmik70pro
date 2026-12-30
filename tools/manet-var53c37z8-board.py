from pathlib import Path
import sys
board=Path(sys.argv[1])
tools=Path(__file__).resolve().parent
old=Path.home()/'manet-build/var53c37z7-clean/hk/drivers'
fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
svc=board/'manet-var53c19-service.h'
for path in [fb,svc,board/'manet-var53b5y.h',board/'manet-var53c.h']:
    if path.read_bytes()!=(old/path.parent.name/path.name).read_bytes():
        raise ValueError(path)
def edit(s,old,new):
    if s.count(old)!=1: raise ValueError(old)
    return s.replace(old,new)
y=(board/'manet-var53b5y.h').read_text()
if any(k not in y for k in ('if(i==1)want=y5_pa(1)|3;', 'if(p[i]!=want','pa>>36','p[1]=y5_pa(1)|3;')):
    raise ValueError('CB0 layout')
s=svc.read_text()
s=edit(s,'static struct c19_service c19;', '''static struct c19_service c19;
/* Published by the single owner after the hardware idle check. */
static uint64_t z8_sleeps, z8_failures;
void manet_z8_status(uint64_t *snapshot);
void manet_z8_status(uint64_t *snapshot) {
    snapshot[0]=__atomic_load_n(&z8_failures,__ATOMIC_ACQUIRE);
    snapshot[1]=__atomic_load_n(&z8_sleeps,__ATOMIC_ACQUIRE);
}''')
s=edit(s,'    c19.done=ticket;', '''    c19.done=ticket;
    __atomic_add_fetch(&z8_sleeps,1,__ATOMIC_RELEASE);''')
s=edit(s,'    c19.failed=1;', '''    c19.failed=1;
    __atomic_add_fetch(&z8_failures,1,__ATOMIC_RELEASE);''')
svc.write_text(s)
def code(name):
    return (tools/('manet-var53c37'+name+'-info.inc')).read_text().split('static void publishManetInfo')[0].rstrip().replace('MANET_DT_CHIP','0x43051401u')
fb.write_text(edit(fb.read_text(),code('z7'),code('z8')))
