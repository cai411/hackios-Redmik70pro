"""Separate first BLIT, idle, clean and second idle from the c8 warm controls."""
import re,sys
from pathlib import Path
from manet_var53c8_log import check as previous

def check(text):
    r=previous(re.sub(r'manet-gpu: c4 stage=2[13] [^\r\n]+','',text))
    r.update(cold=False,first_fill=False)
    zap=re.search(r'c9 zap managed=(\d+) avail=(\w+) rc=(-?\d+) pas13=(\w+) auth=0',text)
    if zap:
        r['managed']=int(zap[1])
        r['pas_supported']=int(zap[2],0)==31 and int(zap[3])==0 and int(zap[4],0)==1
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c9 (?:sample=|first |restored=)|c4 stage=(?:1|2|21|23) |c1 fence=[56] )[^\r\n]+)',text)))
    it=iter(rows)
    if not re.fullmatch(r'c9 first enabled=1 irq=\w+ status=\w+',next(it,'')):return r
    traffic=[]
    hits=[]
    for i,stage in enumerate((1,21,2,23)):
        if i in (0,2):
            n,p=(5,716) if not i else (6,726)
            if not re.fullmatch(fr'c1 fence={n} actual={n} r={p} w={p} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)',next(it,'')):return r
        m=re.fullmatch(fr'c9 sample={i} wb=(\d+) rb=(\d+) w0=(\d+) w1=(\d+) irq=(\w+) status=\w+',next(it,''))
        if not m or int(m[5],0)&(1<<28):return r
        traffic.append(int(m[1]))
        row=next(it,'')
        if not re.fullmatch(fr'c4 stage={stage} match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+',row):return r
        hits.append(row==f'c4 stage={stage} match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff398039 last=0xff398039')
    r['cold']=next(it,'')=='c9 restored=1 ok=1'
    r['cold_wb']=traffic
    r['first_fill']=r['cold'] and hits[-1] and r['copy']
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[1456789] |c6a |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if r['first_fill'] and r['clean'] and r['halt'] and r['off'] else 1)
