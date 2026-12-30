"""Observe GX MMIO and request release independently of collapse."""
import re
from pathlib import Path
import sys
from manet_var53b5w_log import core_ack,start,power,assess,features,tables,observation

def access(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: b5x [^\r\n]+',text)))
    if not rows or not observation(text):return False,False
    m=re.fullmatch(r'manet-gpu: b5x status=(\w+) status3=(\w+) valid=1',rows[0])
    read=bool(m and all(0<=int(x,0)<0xffffffff for x in m.groups()) and
              text.find("manet-gpu: b5w request=1")<text.find(rows[0]))
    release=bool(len(rows)==2 and 'b5x release_sent=1 ' in rows[1] and
                 text.find(rows[0])<text.find(rows[1])<text.find("manet-gpu: b5v before="))
    return read,release

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    perf,bw,_,_=tables(text)
    safe,_,reason=assess(text,features(text,perf and bw))
    on,off=power(text)
    read,release=access(text)
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:b5[xwvt] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    print(f'core={core_ack(text)} start={start(text)} gx_observed={observation(text)} rbbm={read} release_sent={release} released_off={off} reset_hold={safe}')
    sys.exit(0 if core_ack(text) and start(text) and read and release and on and off and safe else 1)
