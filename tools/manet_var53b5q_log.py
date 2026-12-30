"""Report IFPC and HWSCHED separately despite identical message ID 11."""
from pathlib import Path
import re
import sys
from manet_var53b5i_log import check as tables
from manet_var53b5j_log import check as old_core
from manet_var53b5p_log import diagnose as p_diag
from manet_var53b5o_log import diagnose as o_diag
from manet_var53b5n_log import diagnose as n_diag

EXPECTED=((11,0x40040b),(11,0x50040b),(14,0x60020e))
def features(text, prerequisites=True):
    raw=list(dict.fromkeys(re.findall(r"manet-gpu: b5i reply id=(?:11|14) [^\r\n]+",text)))
    parsed=[]
    for row in raw:
        m=re.fullmatch(r"manet-gpu: b5i reply id=(\d+) head=(0x[0-9a-f]+) echo=(0x[0-9a-f]+) status=(0x[0-9a-f]+|[0-9]+)",row)
        if not m:return False,False,False
        i,head,echo,status=(int(x,0) for x in m.groups())
        parsed.append((i,echo,status==0 and head&255==i and ((head>>8)&4095) in (0x103,0x104)))
    if len({echo for _,echo,_ in parsed})!=len(parsed):return False,False,False
    marks=list(dict.fromkeys(re.findall(r"manet-gpu: b5q ifpc=[^\r\n]+",text)))
    if len(marks)!=1:return False,False,False
    m=re.fullmatch(r"manet-gpu: b5q ifpc=([01]) sched=([01]) core=([01]) cmd=(\d+)/(\d+) msg=(\d+)/(\d+) live_gx_off=([01])",marks[0])
    if not m:return False,False,False
    ifpc,sched,core,cr,cw,mr,mw,safe=map(int,m.groups())
    ordered=lambda n:len(parsed)>=n and all(row==(EXPECTED[k][0],EXPECTED[k][1],True) for k,row in enumerate(parsed[:n]))
    # Any feature/core ACK preceding power-ready or the two-table checkpoint is invalid.
    checkpoint=text.find("manet-gpu: b5i tables=2 ")
    first=text.find(raw[0]) if raw else -1
    pre=text.find("manet-gpu: b5j power_ready=1")
    config=bool(prerequisites and ifpc and ordered(1) and 0<=pre<checkpoint<first<text.find(marks[0]))
    schedule=bool(config and sched and ordered(2))
    start=bool(schedule and core and ordered(3) and len(parsed)==3 and cr==cw==228 and mr==mw==24 and safe
               and text.find(marks[0])<text.find("manet-gpu: b5f reset=1 "))
    return config,schedule,start

if __name__=="__main__":
    text=Path(sys.argv[1]).read_text("utf8",errors="replace")
    perf,bw,drain,rows=tables(text)
    rows=rows[:-1]
    _,_,power,_,_=old_core(text)
    ifpc,sched,core=features(text,perf and bw)
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b5(?:q|j|k) [^\r\n]+",text)))
    _,n=n_diag(text);o_results,o=o_diag(text);_,p=p_diag(text)
    print("\n".join(rows+events+[f"IFPC ACK={ifpc}",f"HWSCHED ACK={sched}",f"CORE_FW_START ACK with GX off={core}",
        f"RSC sleep and sequencer restoration={power}","No HFI START or rendering requested"]+n+o+p))
    sys.exit(0 if ifpc and sched and core and power and drain and any(ok for ok,_ in o_results) else 1)
