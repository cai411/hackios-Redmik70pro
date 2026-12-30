"""Validate sleep, wake and final sleep independently from memory reclamation."""
import re,sys
from pathlib import Path
from manet_var53c15_log import check as previous

def check(text, *, terminal=None):
    r=previous(text)
    r.update(cycle=False,wake=False)
    if not r['prepared']:return r
    rows=iter(dict.fromkeys(re.findall(r'manet-gpu: c15a ([^\r\n]+)',text)))
    for i in (1,2,3):
        start=re.fullmatch(fr'begin={i} status=(\w+) busy=([01]|0x1) ack=(\w+)',next(rows,''))
        end=re.fullmatch(fr'end={i} hit=1 reply=(\w+) req=0 status=(\w+) busy=([01]|0x1) valid=1',next(rows,''))
        if not start or not end:return r
        before,prior,ack=map(lambda x:int(x,0),start.groups())
        reply,status,busy=map(lambda x:int(x,0),end.groups())
        if 0xffffffff in (before,ack,reply,status):return r
        if bool(before&65536)!=(i==2) or bool(status&65536)==(i==2):return r
        if i==2:
            if ack&2 or not reply&2 or busy:return r
            r['wake']=True
        elif prior:return r
    m=re.fullmatch(r'cycle=1 reset=1 off=1 req=0 rsc=(\w+) busy=(\w+) hold=1',next(rows,''))
    if m and int(m[1],0)==status and int(m[2],0)==busy and not next(rows,''):
        r['cycle']=r['sleep']=(terminal in text) if terminal else bool(re.search(r'b5f end phase=\d+ fw=1 hfi=1 ack=1 reset=1 drain=0 removed=0 hold=1',text))
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c1 |c14a |c14 |c15a? |c9a |c9 |c53 |b5[vpoxjn] |b5f (?:reset|end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if r['cycle'] else 1)
