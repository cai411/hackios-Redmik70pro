"""Check the full per-worker split in addition to the c34 frame/slot checks."""
import re,sys,json
from pathlib import Path
from manet_var53c34_log import check as ordered,HEADER,trace

def splits(part,plans):
    rows=re.findall(r'manet-c30: chunks=(\d+) cursor=(\d+) split=(\d+(?:,\d+){7})\b',part)
    result={}
    for f,c,counts in rows:
        f=int(f)
        if f not in plans:continue
        n=plans[f]['workers']
        values=list(map(int,counts.split(',')))
        if f in result or not plans[f]['mode'] or int(c)!=128+n:return
        if sum(values)!=128 or any(values[n:]):return
        result[f]=values
    if result.keys()=={f for f,v in plans.items() if v['mode']}:return result

def check(text):
    r=ordered(text)
    if not r['verified']:return r
    for part in reversed(text.replace(r'\n','\n').split('manet-gpu: '+HEADER)[1:]):
        parsed=trace(part,raw=True)
        if not parsed or parsed[0]!=r['frames32']:continue
        jobs=splits(part,r['plans'])
        if jobs:
            r.update(chunks=jobs)
            return r
    r['verified']=False
    return r

if __name__=='__main__':
    r=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(json.dumps(r,indent=2))
    sys.exit(int(not r['verified']))
