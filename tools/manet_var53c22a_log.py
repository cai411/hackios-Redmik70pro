"""Require the marker readback before accepting a c22a capture pair."""
from manet_var53c22_log import check as pair,HEADER
from pathlib import Path
import re,sys

MARK='c22a done=1 first=0x2201 last=5 sampled=1/1'
def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        end=re.search(r'manet-gpu: c20 complete=[^\r\n]*',part)
        if not end:continue
        part=part[:end.end()]
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',part)
        if [l for l in rows if l.startswith('c22a ')]!=[MARK]:continue
        i=rows.index(MARK)
        if not i or i+1>=len(rows) or not rows[i-1].startswith('c1 fence=5 actual=5 r=382 w=382 ') or not rows[i+1].startswith('c22 slot=0 '):continue
        out=pair(prefix+part.replace('manet-gpu: '+MARK,''))
        if out['verified']:return dict(out,marker_readback=True)
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
