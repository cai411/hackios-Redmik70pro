"""Report GPU state readback separately from A2D pixel and shutdown results."""
import re,sys
from pathlib import Path
from manet_var53c4_log import phases,POS

def check(text):
    result=phases(text)
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c1 fence=|c5 |c4 stage=4 )[^\r\n]+)',text)))
    it=iter(rows)
    def take(p):
        return bool(re.fullmatch(p,next(it,'')))
    result.update(halt=False,sram=False,third=False,retired=False)
    for n,p in enumerate(POS+(937,946,1120,1157),1):
        if not take(fr'c1 fence={n} actual={n} r={p} w={p} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'):break
        if n in (8,11):
            row=next(it,'')
            if not row.startswith(f'c5 regs={n} '):break
            colors='red=0x27 green=0xb4' if n==8 else 'red=0x61 green=0xca'
            result[f'regs{n}']=row.endswith('ctl=0xf03080 fmt=0x30 base=0x61049400 pitch=0x4 br=0x7003f '+colors)
        if n==9:
            result['sram']=take(r'c5 sram=1 before=\w+ after=\w+ status=\w+')
            if not result['sram']:break
        if n==10:
            result['third']=result['seed'] and take('c4 stage=4 match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff61ca61 last=0xff61ca61')
    else:result['retired']=True
    result['halt']='c1 halt=0x3 init=1 dma=1 fill=1' in text
    result['off']=bool(re.search(r'b5v before=.* release=1 after=\w+ off=1',text))
    result['clean']=bool(re.search(r'c53 final fsr=(0|0x400) global=0 irq=0 info=',text))
    return result

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[145] |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if all(r.get(k) for k in ('third','retired','regs8','regs11','halt','off','clean')) else 1)
