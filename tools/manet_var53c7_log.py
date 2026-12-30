"""Verify RB completion independently from color and teardown."""
import re,sys
from pathlib import Path
from manet_var53c6a_log import check as previous

def check(text):
    r=previous(text)
    r.update(reverse=False,verified=False,mask=0)
    lines=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c1 fence=(?:1[78]|19|2[01]) |c4 stage=(?:9|1[012]) |c7 )[^\r\n]+)',text)))
    it=iter(lines)
    def take(pattern):
        return bool(re.fullmatch(pattern,next(it,'')))
    if not r['copy']:return r
    for n,p in enumerate((1884,1895,1962,2029,2096),17):
        if not take(fr'c1 fence={n} actual={n} r={p} w={p} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'):break
        if n==17:continue
        if n==18:
            r['reverse']=take('c7 reverse=512 distinct=512')
            if not r['reverse'] or not take(r'c4 stage=9 match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+'):break
            continue
        k=n-19
        c=('0xff377c37','0xff49ad49','0xff6be26b')[k]
        event=next(it,'')
        if not re.fullmatch(fr'c7 path={k} ack=1 marker=0x7507000{k} diff=\d+ blocks=\d+ hit=\d+ read=\d+ write=\d+ drop=\d+',event):break
        row=next(it,'')
        if not re.fullmatch(fr'c4 stage={10+k} match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+',row):break
        if ' diff=512 ' in event and row==f'c4 stage={10+k} match=512 changed=512 nz=512 rows=0xff extra=0 first={c} last={c}':
            r['mask']|=1<<k
    else:
        r['verified']=bool(r['mask'] and take(f"c7 mask={hex(r['mask'])}") and 'c6 restored=1 verified=1' in text)
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[14567] |c6a |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if all(r.get(k) for k in ('verified','restore','halt','off','clean')) else 1)
