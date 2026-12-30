"""Separate the private GPU table and CP observations from hardware shutdown."""
import re
import sys
from pathlib import Path
from manet_var53b5x_log import access, core_ack, start, power, assess, features, tables

def staging(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: b5y [^\r\n]+',text)))
    if len(rows)<2:return False,False
    hdr=re.fullmatch(r'manet-gpu: b5y private=1 cb0=(0|0x[0-9a-f]{1,8}) fsr=(0|0x400) sid0_blocked=1 published=0',rows[0])
    gate=list(dict.fromkeys(re.findall(r'manet-gpu: b5z [^\r\n]+',text)))
    if hdr and (int(hdr[1],0)&1):return False,False
    if gate or (hdr and int(hdr[1],0)):
        if gate!=['manet-gpu: b5z built=1 stable=1 enabled=0'] or text.find(gate[0])>text.find(rows[0]):
            return False,False
    image='manet-gpu: b5y leaves=41 shared=10 sqe=85296 aqe=33172 scratch=1 plan=0x61000000,0x61020000'
    ok=bool(hdr and rows[1]==image and
            0<=text.find('manet-gpu: b5u start=1 alloc=4 ')<text.find(rows[0])<text.find(image))
    if len(rows)!=3:return ok,False
    cp=re.fullmatch(r'manet-gpu: b5y cp_base=(\w+),(\w+) aqe0=(\w+),(\w+) wrote=0 guard=1',rows[2])
    return ok,bool(ok and cp and all(0<=int(v,0)<0xffffffff for v in cp.groups()) and
                   text.find(image)<text.find('manet-gpu: b5w request=1')<text.find(rows[2])<text.find('manet-gpu: b5x status='))

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    private,cp=staging(text)
    mmio,sent=access(text)
    on,off=power(text)
    perf,bw,_,_=tables(text)
    safe,_,_=assess(text,features(text,perf and bw))
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:b5[zyxwvt] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    passed=all((core_ack(text),start(text),private,cp,mmio,sent,on))
    print(f'private_stage_and_read={passed} private={private} cp_read={cp} published=False release_sent={sent} released_off={off} reset_hold={safe}')
    sys.exit(0 if passed and off and safe else 1)
