"""Check the CCU trace and GPU copies separately from verified rendering."""
import re,sys
from pathlib import Path
from manet_var53c5_log import check as previous

def check(text):
    r=previous(text)
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c1 fence=1[2-7] |c6 path=|c4 stage=[56789] |c6a )[^\r\n]+)',text)))
    it=iter(rows)
    def take(pattern):
        return bool(re.fullmatch(pattern,next(it,'')))
    r.update(copy=False,alt=False,reverse=False)
    r['restore']='c6 restored=1 ' in text
    if not (r['seed'] and r['retired']):return r
    for n,p in enumerate((1216,1280,1289,1300,1364,1375),12):
        if not take(fr'c1 fence={n} actual={n} r={p} w={p} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)'):break
        if n<=14:
            markers='0,0' if n<14 else '0x6b01,0x6b02'
            if not take(fr'c6 path={n-12} done=1 blocks=\d+ hit=\d+ read=\d+ write=\d+ drop=\d+ ib={markers}'):break
            if not take(fr'c4 stage={n-7} match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+'):break
        elif n==15:
            r['copy']=take(r'c6a copy equal=512 seed=\d+ ib=\d+ first=\w+ last=\w+')
            if not r['copy']:break
        elif n==16:
            r['alt']=take(r'c6a alt same=0 pixels=512 extra=0 blocks=\d+ hit=\d+ read=\d+ write=\d+ drop=\d+')
            if not take(r'c4 stage=8 match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+'):break
        else:
            r['reverse']=take('c6a reverse equal=512')
            r['verified']=r['alt'] and r['reverse'] and take('c4 stage=9 match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff168516 last=0xff168516')
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[1456] |c6a |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if all(r.get(k) for k in ('verified','restore','halt','off','clean')) else 1)
