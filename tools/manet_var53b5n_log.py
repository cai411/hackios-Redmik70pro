"""Separate RSC status/ACK polling from sequence-BUSY polling; never infer full cleanup."""
from pathlib import Path
import re
import sys
from manet_var53b5l_log import check as previous
FIELDS=("sleep","first_ok","first_n","first_last","busy_checked","busy_ok","busy_n","busy_last",
        "guard","clear_sent","final_status","ok")
BOOLS=("sleep","first_ok","busy_checked","busy_ok","guard","clear_sent","ok")
def diagnose(text):
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b5n [^\r\n]+",text)))
    report=[]
    results=[]
    for event in events:
        try:
            raw=dict(part.split("=",1) for part in event.split()[2:])
            assert tuple(raw)==FIELDS
            v={k:int(val,0) for k,val in raw.items()}
            assert all(v[k] in (0,1) for k in BOOLS)
            assert 1<=v["first_n"]<=1000 and 0<=v["busy_n"]<=1000
            assert all(0<=v[k]<=0xffffffff for k in ("first_last","busy_last","final_status"))
            mask=0x10000 if v["sleep"] else 2
            assert bool(v["first_ok"]) == (v["first_last"]!=0xffffffff and (v["first_last"]&mask)==mask)
            assert bool(v["busy_checked"])==bool(v["busy_n"])==bool(v["first_ok"])
            assert bool(v["busy_ok"]) == bool(v["busy_checked"] and v["busy_last"]==0)
            assert v["guard"]==v["clear_sent"]
            assert not v["ok"] or (v["first_ok"] and v["busy_ok"] and v["guard"])
            if not v["first_ok"]:
                outcome="status/ACK invalid read" if v["first_last"]==0xffffffff else "status/ACK poll timeout"
            elif not v["busy_ok"]:
                outcome="BUSY invalid read" if v["busy_last"]==0xffffffff else "BUSY poll timeout"
            elif not v["guard"]:
                outcome="post-poll clock/reset guard failed"
            elif not v["ok"]:
                outcome="post-poll status/request/state check failed"
            else:
                outcome="handshake passed"
            results.append((bool(v["sleep"]),outcome))
            report.extend((event,f"{'Sleep' if v['sleep'] else 'Wake'} diagnosis: {outcome}"))
        except (AssertionError,KeyError,ValueError):
            report.extend((event,"Invalid diagnostic record; no conclusion"))
    if not events:report.append("No b5n handshake observation")
    return results,report
if __name__=="__main__":
    data=Path(sys.argv[1]).read_text("utf8",errors="replace")
    success,rollback,rows=previous(data)
    observations,report=diagnose(data)
    print("\n".join(rows+report))
    sleep_ok=any(sleep and result=="handshake passed" for sleep,result in observations)
    sys.exit(0 if success and sleep_ok else 1)
