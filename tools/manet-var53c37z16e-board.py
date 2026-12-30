"""Extend timer accounting and distinguish the causes of an unaccepted batch.
Changes only the isolated copy made for z16e. No changes to timer deadlines."""
from pathlib import Path
from hashlib import sha256

work=Path.home()/'manet-build/var53c37z16e-clean'
if Path.cwd().resolve()!=work: raise ValueError(Path.cwd())
tools=Path(__file__).resolve().parent
wake=work/'hk/kernel/patches/0011-manet-wake.patch'
gpu=work/'hk/drivers/board/manet-var53c23-batches.h'
def read(p,h):
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=h:raise ValueError(str(p))
    return raw.decode()
def change(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)

s=read(wake,'1b72d2d44ce938c4dfd061a3cd7ca361724bd017ed7483fb999660a37c0c0fc0')
for a,b in (
    ('manet_timers[3]','manet_timers[5]'),
    ('manet_timer_n[3]','manet_timer_n[5]'),
    ('if (p != 5 &&','if (p != 2 && p != 3 && p != 5 &&'),
    ('unsigned b = (p - 5) / 2;', 'unsigned b = p == 2 ? 0 : (p - 1) / 2;'),
    ('b < 3; b++','b < 5; b++'),
    ('unsigned p = 5 + 2 * b,','unsigned p = b ? 1 + 2 * b : 2,'),
):
    s=change(s,a,b)
body=read(gpu,'406149a2673c504b50dafdcf7c383e6ebe328834e73cdfbf6d9fce61318e8f95')
old=(tools/'manet-z16d-worker.inc').read_text()
new=(tools/'manet-z16e-worker.inc').read_text()
body=change(body,old,new)
key='    hakios_say("manet-z16b: rows='
body=change(body,key,r'''    hakios_say("manet-z16e: io idle=%u invalid=%u busy=%u order=%u accepted=%u missing=%u split=%u\n",
        ZE_READ(ze_idle),ZE_READ(ze_invalid),ZE_READ(ze_busy),ZE_READ(ze_order),
        ZE_READ(ze_accepted),ze_missing,ze_split);
''' +key)
wake.write_text(s)
gpu.write_text(body)
print('z16e: immutable z16d base, timer phases 2,3,5,7,9 and mailbox counters')
