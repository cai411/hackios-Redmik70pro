"""Report clear-before-BUSY sleep diagnostics without inferring resource cleanup."""
from pathlib import Path
import re
import sys
from manet_var53b5l_log import check as previous
from manet_var53b5n_log import diagnose as n_diagnose

FIELDS=("first_n","first_last","phase","req_before","busy_before","clear_sent","req_after",
        "busy_ok","busy_n","busy_last","final_status","ok")

def diagnose(text):
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b5o [^\r\n]+",text)))
    results=[]
    report=[]
    for event in events:
        try:
            raw=dict(part.split("=",1) for part in event.split()[2:])
            assert tuple(raw)==FIELDS
            v={k:int(val,0) for k,val in raw.items()}
            assert 1<=v["first_n"]<=1000 and 0<=v["phase"]<=4
            assert all(v[k] in (0,1) for k in ("clear_sent","busy_ok","ok"))
            assert all(0<=v[k]<=0xffffffff for k in ("first_last","req_before","busy_before","req_after","busy_last","final_status"))
            assert v["first_last"]!=0xffffffff and (v["first_last"]&0x10000)
            assert 0<=v["busy_n"]<=1000
            assert bool(v["busy_ok"])==bool(v["busy_n"] and v["busy_last"]==0)
            assert not v["clear_sent"] or (v["phase"]>=2 and v["req_before"]==1)
            assert (v["phase"]>=3)==bool(v["busy_n"])
            assert v["phase"]<3 or v["req_after"]==0
            assert not v["ok"] or (v["phase"]==4 and v["busy_ok"] and v["final_status"]!=0xffffffff and
                                 (v["final_status"]&0x10000))
            if v["phase"]<2:
                outcome="pre-clear guard or register check stopped"
            elif v["phase"]==2:
                outcome="request clear not verified or post-clear guard stopped"
            elif not v["busy_ok"]:
                outcome="BUSY invalid read after release" if v["busy_last"]==0xffffffff else "BUSY timeout after release"
            elif not v["ok"]:
                outcome="post-BUSY state check failed"
            elif v["busy_before"]!=0 and v["clear_sent"]:
                outcome="sleep handshake passed; BUSY released after clear"
            else:
                outcome="sleep handshake passed"
            results.append((bool(v["ok"]),outcome))
            report.extend((event,outcome))
        except (AssertionError,KeyError,ValueError):
            report.extend((event,"Invalid o diagnostic record; no conclusion"))
    if not events:report.append("No o clear-before-BUSY observation")
    return results,report

if __name__=="__main__":
    data=Path(sys.argv[1]).read_text("utf8",errors="replace")
    success,rollback,rows=previous(data)
    _,n_report=n_diagnose(data)
    results,report=diagnose(data)
    print("\n".join(rows+n_report+report))
    sys.exit(0 if success and any(ok for ok,_ in results) else 1)
