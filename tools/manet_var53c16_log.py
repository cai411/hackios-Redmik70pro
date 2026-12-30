"""Require two independent render passes inside one uninterrupted boot record."""
import re,sys
from pathlib import Path
from manet_var53c14a_log import frames
from manet_var53c15a_log import check as cycle

def warm_frames():
    for i in range(32):
        x=(370+53*i)%760
        h=2166136261
        for y in range(32):
            row=[0xff914060+i]*828
            row[x:x+64]=[0xffe44c27]*64
            if y==31:row[-1]=0xff2873dc
            for v in row+list(range(0xa5cc0000+4*y,0xa5cc0004+4*y)):
                h=((h^v)*16777619)&0xffffffff
        yield h

HEADER='c14 surfaces=3 width=828 rows=32 stride=3328 bgra=1'
END='b5f end phase=9 fw=1 hfi=1 ack=1 reset=1 drain=0 removed=0 hold=1'
def check(text, *, terminal=END):
    result=dict(passes=[],restart=False,released=False)
    rows=re.findall(r'manet-gpu: ([^\r\n]+)',text.replace(r'\n','\n'))
    # Loader and timestamped copies may repeat. Never splice across a new header.
    for i in reversed([i for i,v in enumerate(rows) if v==HEADER]):
        block=[]
        for v in rows[i+1:]:
            if v==HEADER:break
            block.append(v)
            if v.startswith('b5f end '):break
        if block and block[-1].startswith('b5f end '):break
    else:return result
    result['terminal']=block[-1]
    result['warm_hfi']=False
    if 'c16 pass=2 release=1' in block:
        tail=block[block.index('c16 pass=2 release=1'):]
        result['warm_hfi']=('c16 query=1 echo=0x80030c value=0x1' in tail and
            'b5u start=1 alloc=0 next=0x60040000 cmd=224/224 msg=20/20 gx_off=1' in tail)
        result['warm_setup']='c1 setup=1' in tail
        result['warm_frames_seen']=sum(v.startswith('c14 frame=') for v in tail)
    if block[-1]!=terminal:return result
    regs=[v for v in block if v.startswith('c16a ')]
    if regs:
        result['registers']=regs
        if len(regs)!=2:return result
        for n,line in enumerate(regs):
            base='(?:0|0x61000000)' if n else '0'
            if not re.fullmatch(fr'c16a warm={n} sqe={base},0 r=0 w=0 ctl=\w+ fault=0 intr=0',line):return result
    events=[v for v in block if v.startswith(('c16 ','b5f cm3_reset=','b5u start=','c1 dma=','b5f reset=','c15a cycle='))]
    patterns=[]
    for n,echo in ((1,'10030c'),(2,'80030c')):
        patterns.extend([f'c16 pass={n} release=1',r'b5f cm3_reset=0 init=0x100 ready=1 hfi_before=\w+',
            f'c16 query=1 echo=0x{echo} value=0x1',
            'b5u start=1 alloc=0 next=0x60040000 cmd=224/224 msg=20/20 gx_off=1',
            f'c1 dma=1 value=0xa750000{n}',r'b5f reset=1 hfi=1 ack=1 value=0x1 status=\w+',
            r'c15a cycle=1 .* hold=1'])
        if n==1:patterns.extend([r'c16 wake=1 .*',r'c16 staged=1 init=0 .* ctrl=0x1 gfx=\w+'])
    if len(events)!=len(patterns) or not all(re.fullmatch(p,v) for p,v in zip(patterns,events)):
        result['events']=events
        return result
    cut=block.index(events[6])+1
    begin=block.index(events[7])
    span=block[cut:begin]
    if len(span)!=2 or not re.fullmatch(r'c15a begin=2 status=0x1010006 busy=0x1 ack=0x1',span[0]) or not re.fullmatch(
        r'c15a end=2 hit=1 reply=0x3 req=0 status=0x1000000 busy=0 valid=1',span[1]):return result
    for n,part in enumerate((block[:cut],block[block.index(events[9]):-1])):
        if sum(v.startswith('c14 frame=') for v in part)!=32:return result
        # Reuse the c15a ordering checks only after comparing every warm hash.
        if n:
            indexes=[j for j,v in enumerate(part) if v.startswith('c14 frame=')]
            for j,new,old in zip(indexes,warm_frames(),frames()):
                if f' hash={new:#x} ' not in part[j]:return result
                part[j]=part[j].replace(f'hash={new:#x}',f'hash={old:#x}')
        r=cycle(''.join('manet-gpu: '+v+'\n' for v in [HEADER,*part,block[-1]]),terminal=terminal)
        result['passes'].append({k:v for k,v in r.items() if not isinstance(v,list)})
        if not r['cycle']:return result
    result['restart']=True
    return result

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['restart']))
