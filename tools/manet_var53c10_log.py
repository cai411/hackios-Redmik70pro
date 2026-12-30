"""Independently rasterize half-open rectangles and check ordered GPU witnesses."""
import re,sys
from pathlib import Path

def frames():
    pixels=[0]*512
    def paint(x,y,w,h,color):
        for row in range(y,y+h):
            i=64*row+x
            pixels[i:i+w]=[color]*w
    for f in range(16):
        if f==0:paint(0,0,64,8,0xff269126)
        elif f==1:paint(3,1,33,5,0xff54af54)
        elif f==2:paint(20,3,44,5,0xff398039)
        elif f==3:paint(63,0,1,1,0xff72e372)
        else:
            paint(0,0,64,8,0xff000000+(24+f)*65793)
            x,y=(7*f)%44,f%4
            paint(x,y,20,4,0xff369ce4)
            paint(x+6,y+2,8,3,0xffe47029)
        h=2166136261
        for v in pixels:h=((h^v)*16777619)&0xffffffff
        yield h

def expected():
    def fence(n,p):
        return fr'c1 fence={n} actual={n} r={p} w={p} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'
    def pas(n):
        yield f'c9a request={n}'
        yield f'c9a cmd={n} status=0 reply=0'
    yield r'c9 zap managed=0 avail=0x1f rc=0 pas13=0x1 auth=0'
    yield fence(1,15)
    yield fence(2,24)
    yield from pas(1)
    yield from pas(2)
    yield 'c9a payload=1'
    yield from pas(5)
    yield fence(3,31)
    yield fence(4,40)
    yield fence(5,158)
    pos=158
    for i,h in enumerate(frames()):
        n=1 if i<4 else 3
        pos+=59*n+5
        yield fence(6+2*i,pos)
        pos+=11
        yield fence(7+2*i,pos)
        yield f'c10 frame={i} rects={n} src=512 copy=512 extra=0 hash={h:#x} irq=0'
    yield r'c1 halt=\w+ init=1 dma=1 fill=1'
    yield from pas(6)
    yield r'c53 final fsr=(?:0|0x400) global=0 irq=0 info=\w+'

def check(text):
    rows=iter(dict.fromkeys(re.findall(r'manet-gpu: ((?:c9 zap |c9a |c10 |c1 fence=|c1 halt=|c53 final )[^\r\n]+)',text)))
    result=dict(frames=0,fences=0,validated=False,halt=bool(re.search(r'c1 halt=(?:0x[23]|[23]) ',text)),
                off=bool(re.search(r'b5v before=[^\r\n]* off=1\b',text)))
    for pat in expected():
        row=next(rows,'')
        if not re.fullmatch(pat,row):
            result.update(expected=pat,observed=row)
            return result
        result['frames']+=row.startswith('c10 frame=')
        result['fences']+=row.startswith('c1 fence=')
    result['validated']=not next(rows,'')
    return result

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c1 |c10 |c9a |c9 |c53 |b5v |b5f (?:end|state))[^\r\n]+',text)):print(row)
    result=check(text)
    print(result)
    sys.exit(0 if result['validated'] and result['halt'] and result['off'] else 1)
