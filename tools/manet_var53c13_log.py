"""Reconstruct 32 BGRA rows including 128 padding words and check ordered GPU witnesses."""
import re,sys
from pathlib import Path

def frames():
    for i in range(16):
        line=[0xff112030+i]*828
        x=(370+53*i)%760
        line[x:x+64]=[0xffe44c27]*64
        words=[]
        for y in range(32):
            words.extend(line)
            if y==31:words[-1]=0xff2873dc
            words.extend(range(0xa5cc0000+4*y,0xa5cc0004+4*y))
        h=2166136261
        for v in words:h=((h^v)*16777619)&0xffffffff
        yield h

def expected():
    def fence(n,p):
        return fr'c1 fence={n} actual={n} r={p} w={p} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'
    def pas(n):
        yield f'c9a request={n}'
        yield f'c9a cmd={n} status=0 reply=0'
    yield 'c13 surfaces=3 width=828 rows=32 stride=3328 bgra=1'
    yield r'c9 zap managed=0 avail=0x1f rc=0 pas13=0x1 auth=0'
    yield fence(1,15)
    yield fence(2,24)
    yield from pas(1)
    yield from pas(2)
    yield 'c9a payload=1'
    yield from pas(5)
    yield fence(3,31)
    yield fence(4,40)
    yield fence(5,382)
    pos=382
    for i,h in enumerate(frames()):
        n=3
        pos+=59*n+5
        yield fence(6+2*i,pos)
        pos+=101
        yield fence(7+2*i,pos)
        yield fr'c13 async={7+2*i} slot={i%2} seen=\d+ ready=[01] polls=\d+ ok=1'
        yield f'c13 frame={i} seq={7+2*i} src=26496 copy=26496 pad=128 extra=0 hash={h:#x} irq=0'
    yield r'c1 halt=\w+ init=1 dma=1 fill=1'
    yield from pas(6)
    yield r'c53 final fsr=(?:0|0x400) global=0 irq=0 info=\w+'

def check(text):
    text=text.replace(r'\n','\n')
    rows=iter(dict.fromkeys(re.findall(r'manet-gpu: ((?:c9 zap |c9a |c13 |c1 fence=|c1 halt=|c53 final )[^\r\n]+)',text)))
    result=dict(pending=0,not_ready=0,frames=0,fences=0,validated=False,halt=bool(re.search(r'c1 halt=(?:0x[23]|[23]) ',text)),
                off=bool(re.search(r'b5v before=[^\r\n]* off=1\b',text)))
    for pat in expected():
        row=next(rows,'')
        if not re.fullmatch(pat,row):
            result.update(expected=pat,observed=row)
            return result
        if row.startswith('c13 async='):
            fields=dict(x.split('=') for x in row.split()[1:])
            seq,seen,ready=map(int,(fields['async'],fields['seen'],fields['ready']))
            if seen not in (seq-1,seq) or (seen==seq and not ready):return result
            result['pending']+=seen==seq-1
            result['not_ready']+=not ready
            count=int(row.split('polls=')[1].split()[0])
            if not 1<=count<=2000:return result
            result.setdefault('polls',[]).append(count)
        result['frames']+=row.startswith('c13 frame=')
        result['fences']+=row.startswith('c1 fence=')
    result['validated']=not next(rows,'')
    return result

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    text=text.replace(r'\n','\n')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c1 |c13 |c9a |c9 |c53 |b5v |b5f (?:end|state))[^\r\n]+',text)):print(row)
    result=check(text)
    print(result)
    sys.exit(0 if result['validated'] and result['halt'] and result['off'] else 1)
