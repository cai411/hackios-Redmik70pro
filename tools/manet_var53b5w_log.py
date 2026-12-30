"""Separate observed GX power from complete shutdown."""
import re
from pathlib import Path
import sys
from manet_var53b5v_log import core_ack,start,power,assess,features,tables

def observation(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: b5w request=[^\r\n]+',text)))
    if len(rows)!=1:return False
    m=re.fullmatch(r'manet-gpu: b5w request=1 before=(\w+) prior=(\w+) ack=1 irq=(\w+) live=(\w+) second=(\w+)',rows[0])
    if not m:return False
    pre,prior,irq,live,second=[int(x,0) for x in m.groups()]
    return bool(pre&1 and pre!=0xffffffff and prior<0x80000000 and
        0x80000000<=irq<0xffffffff and not ((live|second)&3) and
        0<=text.find("manet-gpu: b5v vote=1 cmd=284/284 msg=80/80")<text.find(rows[0]))

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    perf,bw,_,_=tables(text)
    safe,_,reason=assess(text,features(text,perf and bw))
    on,off=power(text)
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:b5[wvt] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    print(f'core={core_ack(text)} start={start(text)} gx_observed={observation(text)} released_off={off} reset_hold={safe}')
    sys.exit(0 if core_ack(text) and start(text) and observation(text) and on and off and safe else 1)
