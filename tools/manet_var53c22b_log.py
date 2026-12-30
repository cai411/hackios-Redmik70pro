"""Check both independent sample times, in either host observation order."""
import re,sys
from pathlib import Path
from manet_var53c22a_log import check as verified_pair,HEADER,MARK

def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        end=re.search(r'manet-gpu: c20 complete=[^\r\n]*',part)
        if not end:continue
        part=part[:end.end()]
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',part)
        late=[l for l in rows if l.startswith('c22b ')]
        if len(late)!=1 or MARK not in rows or rows.index(late[0])!=rows.index(MARK)+1:continue
        m=re.fullmatch(r'c22b last_seen=(\d+) first_late=([01])',late[0])
        t=re.search(r'c22 hz=19200000 stage=\d+ post=(\d+) first=(\d+) both=(\d+)',part)
        if not m or not t:continue
        post,first,both=map(int,t.groups())
        last=int(m[1])
        if last<post or max(first,last)!=both or (first>last)!=bool(int(m[2])):continue
        out=verified_pair(prefix+part.replace('manet-gpu: '+late[0],''))
        if not out['verified']:continue
        out['us']['last_observed']=round(last/19.2,2)
        return dict(out,first_observed_late=first>last)
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
