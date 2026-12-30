"""An ordered, single-run proof of a fixed CP_MEMCPY between two MTLBuffers."""
import json
import re
import sys
from pathlib import Path
from manet_var53c37z9_log import check as baseline
from manet_var53c37z10_log import buffers


def expected_digest():
    h=2166136261
    for j in range(32768):
        seed=0x53100000 if 4096<=j<28672 else 0x75100000
        h=((h^(seed^j))*16777619)&0xffffffff
    return f'{h:08x}'


def normalize(text):
    # The first compiled z11 ring uses literal backslash-n for these two markers.
    return re.sub(r'(manet-z11: (?:kick=24 [^\n\\]*prior=\d+|retired=5 r=\d+ w=\d+))\\n',r'\1\n',text)


def copy_evidence(text, *, metal=False):
    rows=[line for line in normalize(text).splitlines() if not re.search(r'\[\s*\d+\.\d+\]:\s*manet-',line)]
    main='\n'.join(rows)
    digest=expected_digest()
    steps=[
        'manet-z10: a=1 b=1 cpu=1 va=1001e0000,1001c0000',
        'manet-z10: words=65536 dirty=0 bad=0 hash=e59e1dc5,219e1dc5',
        'manet-z11: after=0 src_bad=0 dst_bad=0 guard_bad=0',
        'manet-z11: staged=48 guards=16 detached=1',
        'manet-gpu: c19 submit=5 bg=0xff317091 previous=4',
        'manet-gpu: c18 cb=0 sync=1','manet-gpu: c18 cb=2 sync=1',
        'manet-gpu: c18 rebound=1 reset=1 gx_off=1',
        'manet-z11: kick=24 words=24576 src=1001e4000 dst=1001c4000 prior=4',
        'manet-gpu: c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400',
        'manet-z11: retired=5 r=382 w=382',
        'manet-gpu: c14 idle=8 r=1415 w=1415 shadow=1415 final=69 draw=68',
        'manet-gpu: c17 cb=0 sync=1 status=0','manet-gpu: c17 cb=2 sync=1 status=0',
        'manet-gpu: c17 detached=1 fault_mask=0x23 halt=0',
        'manet-z11: after=1 src_bad=0 dst_bad=0 guard_bad=0',
        'manet-z11: ticket=5 fence=5 reset=1 drain=1 removed=1 branch=0 irq=0',
        'manet-z11k: fixed_copy=1',
        'manet-z11u: rc=0 close=0 src_bad=0 dst_bad=0 guard_bad=0 hash='+digest,
        'manet-z10: objects_released=1,1','manet-z10k: tables_released=1 remaining=0',
        'manet-z9: freed_device=1 freed_queue=1']
    if metal:
        steps.remove('manet-z11u: rc=0 close=0 src_bad=0 dst_bad=0 guard_bad=0 hash='+digest)
    index=0
    report=dict(verified=False,expected_dst=digest,rows=[l[l.index('manet-z11'):] for l in rows if 'manet-z11' in l])
    for n,step in enumerate(steps):
        match=re.search(re.escape(step)+r'(?=\s|$)',main[index:])
        if not match:
            report.update(completed=n,missing=step)
            return report
        index+=match.end()
    if report['rows']!=[s for s in steps if s.startswith('manet-z11')]:
        report['error']='duplicate or conflicting transfer markers'
        return report
    report.update(verified=True,pages=48,bytes=98304,fence=5,guard_bytes_each_end=16384)
    return report


def check(text):
    text=normalize(text)
    report=baseline(text,262144)
    copy=copy_evidence(text)
    bo=buffers(text,destination_after=expected_digest())
    if copy['verified']:
        bo['dma_published']=True
    report.update(copy_z11=copy,buffers_z11=bo,verified_z11=(
        copy['verified'] and bo['verified'] and report['verified_z9']))
    return report


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
