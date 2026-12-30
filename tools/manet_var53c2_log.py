"""Require both IB markers and the c2 ring position before accepting pixels."""
import re
import sys
from pathlib import Path

def phases(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: (c1 |c2 )([^\r\n]+)',text)))
    def fence(n,pos):
        return fr'c1 fence={n} actual={n} r={pos} w={pos} shadow=\d+ fault=0 intr=0 prot=0 fsr=(0|0x400)'
    patterns=['c1 setup=1',fence(1,15),fence(2,24),'c1 dma=1 value=0xa7500001',fence(3,70),
              'c2 ib=0x75000011,0x75000022 done=1',
              'c1 fill=1 pixels=512 extra=0 first=0xff398039 last=0xff398039',
              'c1 halt=0x3 init=1 dma=1 fill=1']
    k=0
    for r,p in zip(rows,patterns):
        if not re.fullmatch(p,''.join(r)):break
        k+=1
    return k>=2,k>=4,k>=6,k>=7,k==len(patterns)==len(rows)

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[12] |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    init,dma,ib,fill,halt=phases(text)
    clean=bool(re.search(r'c53 final fsr=(0|0x400) global=0 irq=0 info=',text))
    off=bool(re.search(r'b5v before=.* release=1 after=\w+ off=1',text))
    print(f'init_fence={init} dma={dma} ib={ib} fill={fill} halt={halt} clean={clean} off={off}')
    sys.exit(0 if halt and clean and off else 1)
