"""Validate the terminal route lockdown and both bank synchronizations."""
import sys,re
from pathlib import Path
from manet_var53c16_log import check as render, HEADER, END
DETACHED=END.replace('drain=0 removed=0','drain=1 removed=1')
def check(text):
    result=dict(detached=False,pages_released=False)
    pieces=text.replace(r'\n','\n').split('manet-gpu: '+HEADER)
    for piece in reversed(pieces[1:]):
        lines=re.findall(r'manet-gpu: ([^\r\n]+)',piece)
        last=next((i for i,v in enumerate(lines) if v.startswith('b5f end ')),None)
        if last is None or last+1>=len(lines):continue
        lines=lines[:last+2]
        break
    else:return result
    rows=[v[4:] for v in lines if v.startswith('c17 ')]
    result.update(events=rows,end=lines[-2:],render=render(''.join('manet-gpu: '+v+'\n' for v in [HEADER,*lines]),
        terminal=DETACHED if lines[-2]==DETACHED else END))
    if not result['render']['restart'] or lines[-2]!=DETACHED:return result
    if not re.fullmatch(r'b5f state ctrl=0 global=0 cb=(?:0x400|0) irq=0 route=0x20000 halt=0 ack=(?:0|0x[123]) cm3=0x1',lines[-1]):return result
    extra=[v for v in lines if v.startswith('c17a ')]
    sleep=[v for v in lines if v.startswith('c17b ')]
    if sleep:
        result['post_sleep']=sleep
        if sleep!=['c17b sleep=0x1010006 busy=0x1 cx=0x71000000,0x112'] or not extra:return result
    ordered=['c17 '+v for v in rows]
    if extra:ordered[4:4]=extra
    if len(extra)>1 or len(rows)!=13 or lines[-len(ordered)-2:-2]!=ordered:return result
    start=re.fullmatch(r'samples=4096 seen=(0x[1-9a-f]) base=(0|0x[123])',rows[0])
    if not start or rows[1] not in ('req=1 ack=0x1 hit=1','req=1 ack=0x3 hit=1') or rows[2] not in ('req=2 ack=0x2 hit=1','req=2 ack=0x3 hit=1'):return result
    seen,base=map(lambda v:int(v,0),start.groups())
    high=base
    for i in range(4):
        if seen&(1<<i):high&=i
    level=bool(high&1)
    if high&2 and 'ack=0x1 ' not in rows[1]:return result
    if level and (not extra or seen!=10 or base!=3 or not all('ack=0x3 ' in x for x in rows[1:3])):return result
    if extra and extra!=[f'c17a stable=32 client_level_only={int(level)} arb_activity=1']:return result
    result['client_level_only']=level
    if rows[3:-1]!=['quiet=32 low=0x2' if level else 'quiet=32 low=0x3','fault_mask=0x2','fault_mask=0x3','fault_mask=0x23',
                     'cb=0 sync=1 status=0','cb=2 sync=1 status=0','cleared=1','cleared=2','cleared=3']:return result
    if rows[-1]!='detached=1 fault_mask=0x23 halt=0 ack='+lines[-1].split('ack=')[1].split()[0]+' pinned=1':return result
    result['detached']=True
    return result

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['detached']))
