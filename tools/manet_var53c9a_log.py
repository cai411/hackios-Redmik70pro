"""Distinguish authenticated firmware, CP witnesses, color readback and teardown."""
import re,sys
from pathlib import Path
from manet_var53c9_log import check as baseline

def check(text):
    marker=r'c8 restored=1 complete=1 pixels_mask=0x80(?=\r?$)'
    r=baseline(re.sub(marker,'c8 restored=1 complete=1 pixels_mask=0',text,flags=re.M))
    r.update(auth=False,dma=False,colors=False,shutdown=False)
    rows=dict.fromkeys(re.findall(r'manet-gpu: ((?:c9a |c4 stage=3[012] |c1 fence=(?:29|3[0-3]) )[^\r\n]+)',text))
    it=iter(rows)
    def take(pattern):
        return re.fullmatch(pattern,next(it,''))
    def pas(n):
        return take(f'c9a request={n}') and take(f'c9a cmd={n} status=0 reply=0')
    if not (r.get('pas_supported') and r.get('managed')==0 and pas(1) and pas(2) and take('c9a payload=1') and pas(5)):return r
    r['auth']=True
    writes=[]
    hits=[]
    for n,pos in enumerate((2896,2905,2969,3033,3097),29):
        if not take(fr'c1 fence={n} actual={n} r={pos} w={pos} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'):return r
        if n==30:
            if not take('c9a dma=0x75090001'):return r
            r['dma']=True
        if n<31:continue
        k=n-31
        row=next(it,'')
        if not k:
            if row!='c4 stage=30 match=0 changed=0 nz=512 rows=0 extra=0 first=0x5a000000 last=0x5a0001ff':return r
        else:
            color=('0xff269126','0xff54af54')[k-1]
            hits.append(row==f'c4 stage={30+k} match=512 changed=512 nz=512 rows=0xff extra=0 first={color} last={color}')
        step=take(fr'c9a step={k} wb=(\d+) rb=\d+ scan=([12]) irq=0')
        if not step or (step[2]=='2')!=bool(k and hits[-1]):return r
        writes.append(int(step[1]))
    r['post_wb']=writes
    r['colors']=all(hits) and r['complete'] and bool(re.search(marker,text,re.M))
    r['shutdown']=bool(pas(6) and not next(it,''))
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[1456789] |c9a |c6a |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if all(r[k] for k in ('colors','clean','halt','off','shutdown')) else 1)
