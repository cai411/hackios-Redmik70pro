"""Cross-check offscreen scheduling against the actual SID, draw, copy and presentation."""
import json,re,sys
from pathlib import Path
from manet_var53c33_log import check as pipe,trace,HEADER,distribution

def plans(part,frames):
    rows=re.findall(r'manet-c30: plan=(\d+) sid=(\d+) group=(\d+) mode=(\d+) cached=(\d+) workers=(\d+) stride=(\d+) setup_us=(\d+)',part)
    times={int(f):tuple(map(int,v)) for f,*v in re.findall(r'manet-c28: frame=(\d+) scaled=1 filter=1 upper=0 base_us=(\d+) over_us=0 copy_us=(\d+) total_us=(\d+)',part)}
    out={}
    for row in rows:
        f,sid,g,mode,cached,w,stride,setup=map(int,row)
        if f not in frames:continue
        v=frames[f]
        if f in out or f not in times or sid!=v['sid'] or g!=v['group']:return
        if not 1<=w<=8 or stride<5760 or mode>3 or cached!=int(f!=v['original']):return
        if cached and mode:return
        base,copy,total=times[f]
        if mode in (1,3) and not copy or mode==2 and copy:return
        if not base or total+2<base+copy or setup>base+1:return
        out[f]=dict(mode=mode,workers=w,stride=stride,setup_us=setup,base_us=base,copy_us=copy,total_us=total)
    if out.keys()==frames.keys():return out

def check(text):
    r=pipe(text,raw=True)
    if not r['verified']:return r
    for part in reversed(text.replace(r'\n','\n').split('manet-gpu: '+HEADER)[1:]):
        parsed=trace(part,raw=True)
        if not parsed or parsed[0]!=r['frames32']:continue
        out=plans(part,parsed[0])
        if not out:continue
        r['plans']=out
        fs=[f for f,v in parsed[0].items() if f==v['original']]
        r['reordered']=sum(out[f]['mode']!=0 for f in fs)
        r['fresh_rows']=[sum(parsed[0][f]['used'][i] for f in fs) for i in range(4)]
        r['fresh_draw_ms']={k:distribution([out[f][k+'_us']/1000 for f in fs]) for k in ('base','copy','total')}
        r['verified']=r['reordered']==len(fs)
        return r
    r['verified']=False
    return r

if __name__=='__main__':
    r=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(json.dumps(r,indent=2))
    sys.exit(int(not r['verified']))
