"""Check the c4 ring, pixel data and teardown independently."""
import re
import sys
from pathlib import Path

POS=(15,24,544,662,716,726,900)

def phases(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c1 |c4 stage=)[^\r\n]+)',text)))
    it=iter(rows)
    def accept(pattern):
        return bool(re.fullmatch(pattern,next(it,'')))
    result=dict(seed=False,baseline=False,flush=False,br=False,halt=False)
    if not accept('c1 setup=1'): return result
    for n,pos in enumerate(POS,1):
        if not accept(fr'c1 fence={n} actual={n} r={pos} w={pos} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'):break
        if n==2 and not accept('c1 dma=1 value=0xa7500001'):break
        if n==3:
            result['seed']=accept('c4 stage=0 match=512 changed=0 nz=512 rows=0 extra=0 first=0x5a000000 last=0x5a0001ff')
            if not result['seed']:break
        if n>=5:
            row=next(it,'')
            if not re.fullmatch(fr'c4 stage={n-4} match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+',row):break
            color='0xff27b427' if n==7 else '0xff398039'
            result[('baseline','flush','br')[n-5]]=row==f'c4 stage={n-4} match=512 changed=512 nz=512 rows=0xff extra=0 first={color} last={color}'
    else:
        result['halt']=accept('c1 halt=0x3 init=1 dma=1 fill=1')
    return result

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[14] |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=phases(text)
    r['clean']=bool(re.search(r'c53 final fsr=(0|0x400) global=0 irq=0 info=',text))
    r['off']=bool(re.search(r'b5v before=.* release=1 after=\w+ off=1',text))
    print(r)
    sys.exit(0 if r['br'] and r['halt'] and r['clean'] and r['off'] else 1)
