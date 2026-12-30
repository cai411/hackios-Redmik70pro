"""Report measured GBIF beats without assigning a bus width or inferring color."""
import re,sys
from pathlib import Path
from manet_var53c7_log import check as previous

def check(text):
    old=previous(text)
    result={key:old[key] for key in ('copy','reverse','restore','clean','halt','off')}
    result.update(bus=False,rgba=False,uint=False,complete=False)
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: ((?:c1 fence=2[2-8] |c4 stage=1[3-9] |c8 )[^\r\n]+)',text)))
    it=iter(rows)
    config=re.fullmatch(r'c8 en=(\w+) sel=(\w+) cfg=(\w+) mask=(\w+) count=([1-4])',next(it,''))
    if not config or not old['reverse']:return result
    en,sel,cfg,mask,count=[int(x,0) for x in config.groups()]
    if mask!=(~en&15) or mask.bit_count()!=count:return result
    events=iter((79,78,22,23))
    for i in range(4):
        expected=next(events) if mask&(1<<i) else (sel>>(8*i))&255
        if (cfg>>(8*i))&255!=expected:return result
    result['channels']=count
    beats=[]
    for k,pos in enumerate((2102,2622,2633,2697,2761,2825,2889)):
        n=k+22
        if not re.fullmatch(fr'c1 fence={n} actual={n} r={pos} w={pos} shadow=\d+ fault=0 intr=0 prot=0 fsr=(?:0|0x400)',next(it,'')):return result
        row=re.fullmatch(fr'c8 step={k} done=1 wb=(\d+) rb=\d+ w0=\d+ w1=\d+ ccu=\d+',next(it,''))
        if not row:return result
        beats.append(int(row[1]))
        scan=next(it,'')
        if not re.fullmatch(fr'c4 stage={13+k} match=\d+ changed=\d+ nz=\d+ rows=\w+ extra=0 first=\w+ last=\w+',scan):return result
        if k in (4,6):
            color='0xff269126' if k==4 else '0xff73b84d'
            result['rgba' if k==4 else 'uint']=scan==f'c4 stage={13+k} match=512 changed=512 nz=512 rows=0xff extra=0 first={color} last={color}'
    result['wb']=beats
    result['bus']=beats[2]>beats[0] and beats[1]>beats[0]
    result['rgba_delta']=beats[4]-beats[3]
    result['uint_delta']=beats[6]-beats[5]
    end=re.fullmatch(r'c8 restored=1 complete=1 pixels_mask=(\w+)',next(it,''))
    result['complete']=bool(end and int(end[1],0)==(16*result['rgba']+64*result['uint']))
    return result

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c[145678] |c6a |c53 |b5[yxwv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if (r['rgba'] or r['uint']) and all(r[k] for k in ('complete','bus','restore','halt','off','clean')) else 1)
