"""Keep RB activity, verified output, and teardown independent."""
from pathlib import Path
import sys,re
from manet_var53c5_log import check as previous

def check(text):
    r=previous(text)
    r['c5_retired']=r.pop('retired')
    r['halt']=bool(re.search(r'c1 halt=0x3 init=1 dma=1 fill=[01]',text))
    r['restore']='c6 restored=1 ' in text
    lines=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c1 fence=1[234] |c6 path=|c4 stage=[567] )[^\r\n]+)',text)))
    seq=iter(lines)
    for i,(pos,color,name) in enumerate(((1216,'0xff398039','repeat'),(1280,'0xff489d48','direct'),(1289,'0xff72e372','ib'))):
        n=12+i
        if not re.fullmatch(fr'c1 fence={n} actual={n} r={pos} w={pos} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)',next(seq,'')):break
        markers='0,0' if i<2 else '0x6b01,0x6b02'
        if not re.fullmatch(fr'c6 path={i} done=1 busy=\d+ alive=\d+ valid=\d+ in=\d+ out=\d+ ib={markers}',next(seq,'')):break
        row=next(seq,'')
        if not re.fullmatch(fr'c4 stage={5+i} match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+',row):break
        r[name]=r['seed'] and r['c5_retired'] and row==f'c4 stage={5+i} match=512 changed=512 nz=512 rows=0xff extra=0 first={color} last={color}'
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[1456] |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if all(r.get(k) for k in ('ib','restore','halt','off','clean')) else 1)
