"""Correlate two MTLBuffer objects, unpublished translations and kernel CPU aliases."""
import json
import re
import sys
from pathlib import Path
from manet_var53c37z8_log import records
from manet_var53c37z9_log import check as baseline


def digest(seed):
    value=2166136261
    for j in range(32768):
        value=((value^(seed^j))*16777619)&0xffffffff
    return f'{value:08x}'


def buffers(s,*,destination_after=None):
    report=dict(verified=False,dma_published=False if destination_after is None else None)
    try:
        user=records(s,'manet-z10:')
        kernel=records(s,'manet-z10k:')
        report.update(user=user,kernel=kernel)
        hashes=[digest(seed) for seed in (0x53100000,0x75100000)]
        if len(user)!=4 or user[0]!='begin bytes=131072' or user[2:]!=[
            'words=65536 dirty=0 bad=0 hash='+','.join(hashes),'objects_released=1,1']:
            raise ValueError('incomplete or mismatched CPU check')
        m=re.fullmatch(r'a=1 b=1 cpu=1 va=([0-9a-f]+),([0-9a-f]+)',user[1])
        if not m:raise ValueError('missing CPU pointers or VA')
        va=[int(x,16) for x in m.groups()]
        if abs(va[0]-va[1])<131072 or any(x&4095 or not 0x100000000<=x<=0x1001e0000 for x in va):
            raise ValueError('overlap or invalid GPU VA')
        create=[]
        for h,addr in enumerate(va,1):
            create.extend([f'alloc={h} bytes=131072 span=131072',
                           f'stage={h} va={addr:x} pages=32 published=0'])
        if kernel[:4]!=create:
            raise ValueError('descriptor staging mismatch')
        report['staged_pages']=64
        if destination_after is not None:
            hashes[1]=destination_after
        def retire(h):
            return f'unmap={h} lookups=2 hash={hashes[h-1]}'
        if len(kernel)!=9 or kernel[4] not in (retire(1),retire(2)):
            raise ValueError('missing IOKit map/unmap or first CPU digest')
        h=1 if kernel[4]==retire(1) else 2
        if kernel[5:]!=[f'free={h} auto=0 live=1 refs=1',retire(3-h),
                        'tables_released=1 remaining=0',f'free={3-h} auto=0 live=0 refs=1']:
            raise ValueError('kernel cleanup, reference count or second CPU digest')
        order=[]
        for line in s.splitlines():
            hit=re.search(r'manet-z10(k?):\s*(.*)',line)
            if hit and not re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$',line[:hit.start()]):
                order.append(hit[2].strip())
        if order[:7]!=[user[0],*create,user[1],user[2]]:
            raise ValueError('missing or out of order primary transcript')
        report.update(verified=True,words=65536,live=0,hashes=hashes)
    except ValueError as error:
        report['error']=str(error)
    return report


def check(s):
    report=baseline(s,262144)
    report['buffers_z10']=buffers(s)
    report['verified_z10']=report['verified_z9'] and report['buffers_z10']['verified']
    return report


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
