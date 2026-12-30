"""Check a single boot with three distinct renders and two detachments."""
import re,sys
from pathlib import Path
from manet_var53c17_log import DETACHED
from manet_var53c16_log import HEADER,check as first_two,cycle,frames

RESTORE=['c18 detached=1 tables=2 pinned=1',
    'c18 roots=1','c18 roots=2','c18 roots=3','c18 cb=0 sync=1','c18 cb=2 sync=1',
    'c18 cb=0 enabled=1','c18 cb=2 enabled=1','c18 sid=0 cb=0','c18 sid=1 cb=0',
    'c18 sid=5 cb=2','c18 rebound=1 reset=1 gx_off=1']
SLEEP='c17b sleep=0x1010006 busy=0x1 cx=0x71000000,0x112'
# Require the measured 1/3 activity profile. Flag different silicon behavior for review.
STOP=[SLEEP,'c17 samples=4096 seen=0xa base=0x3','c17 req=1 ack=0x3 hit=1',
    'c17 req=2 ack=0x3 hit=1','c17 quiet=32 low=0x2',
    'c17a stable=32 client_level_only=1 arb_activity=1',
    'c17 fault_mask=0x2','c17 fault_mask=0x3','c17 fault_mask=0x23',
    'c17 cb=0 sync=1 status=0','c17 cb=2 sync=1 status=0',
    'c17 cleared=1','c17 cleared=2','c17 cleared=3',
    'c17 detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1']
WAKE=['c15a begin=2 status=0x1010006 busy=0x1 ack=0x1',
      'c15a end=2 hit=1 reply=0x3 req=0 status=0x1000000 busy=0 valid=1']
THIRD='c16 pass=3 release=1'
def hashes():
    for i in range(32):
        h=2166136261
        x=(370+53*i)%760
        row=[0xff3870a0+i]*828
        row[x:x+64]=[0xffe44c27]*64
        for y in range(32):
            if y==31:row[-1]=0xff2873dc
            for v in row+list(range(0xa5cc0000+y*4,0xa5cc0004+y*4)):
                h=((h^v)*16777619)&0xffffffff
        yield h

def trace(lines):
    return ''.join('manet-gpu: '+line+'\n' for line in lines)

def check(text):
    out=dict(rebound=False,verified=False,pages_released=False)
    for piece in reversed(text.replace(r'\n','\n').split('manet-gpu: '+HEADER)[1:]):
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',piece)
        end=next((i for i,v in enumerate(rows) if v.startswith('b5f end ')),None)
        if end is not None and end+1<len(rows):
            rows=rows[:end+2]
            break
    else:return out
    out['events']=[v for v in rows if v.startswith(('c18 ','c16 ','c17 detached','b5f end','b5f state'))]
    if rows.count(SLEEP)!=2 or rows.count(THIRD)!=1 or rows[-2]!=DETACHED:return out
    if rows[-1]!='b5f state ctrl=0 global=0 cb=0x400 irq=0 route=0x20000 halt=0 ack=0x3 cm3=0x1':return out
    i=rows.index(SLEEP)
    j=rows.index(THIRD)
    k=len(rows)-len(STOP)-2
    if rows[i:j-2]!=STOP+RESTORE+WAKE or rows[k:-2]!=STOP or not i<j<k:return out
    if not re.fullmatch(r'c16 wake=1 retained=\w+ init=0x100 hfi=0x1/0x1',rows[j-2]):return out
    if rows[j-1]!='c16 staged=1 init=0 hfi=0/0x1 ctrl=0x1 gfx=0x3':return out
    if [v for v in rows if v.startswith('c18 ')]!=RESTORE:return out
    # The only terminal line belongs to this same boot, after the final detach.
    prev=first_two(trace([HEADER,*rows[:i],rows[-2]]),terminal=DETACHED)
    if not prev['restart']:return out
    out.update(rebound=True,passes=prev['passes'])
    part=rows[j:k]
    markers=[v for v in part if v.startswith(('c16 ','b5f cm3_reset=','b5u start=','c16a ',
        'c1 setup=','c1 dma=','b5f reset=','c15a cycle='))]
    if markers!=[THIRD,'b5f cm3_reset=0 init=0x100 ready=1 hfi_before=0x1',
        'c16 query=1 echo=0x90030c value=0x1',
        'b5u start=1 alloc=0 next=0x60040000 cmd=224/224 msg=20/20 gx_off=1',
        'c16a warm=2 sqe=0x61000000,0 r=0 w=0 ctl=0 fault=0 intr=0',
        'c1 setup=1','c1 dma=1 value=0xa7500003','b5f reset=1 hfi=1 ack=1 value=0x1 status=0x1',
        'c15a cycle=1 reset=1 off=1 req=0 rsc=0x1010006 busy=0x1 hold=1']:
        out['observed']=markers
        return out
    idx=[n for n,v in enumerate(part) if v.startswith('c14 frame=')]
    if len(idx)!=32:return out
    for n,new,old in zip(idx,hashes(),frames()):
        if f' hash={new:#x} ' not in part[n]:return out
        part[n]=part[n].replace(f'hash={new:#x}',f'hash={old:#x}')
    r=cycle(trace([HEADER,*part,rows[-2]]),terminal=DETACHED)
    out['passes'].append({key:v for key,v in r.items() if not isinstance(v,list)})
    out['verified']=r['cycle'] and all(p['frames']==32 and p['fences']==69 for p in out['passes'])
    return out

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
