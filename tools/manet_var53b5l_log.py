"""Keep a verified early rollback distinct from GMU/HFI success."""
from pathlib import Path
import re,sys
from manet_var53b5j_log import check as core

def check(text):
    *results,rows=core(text)
    lines=list(dict.fromkeys(re.findall(r"manet-gpu: b5l [^\r\n]+",text)))
    saved={}
    changes={}
    markers={}
    stop=None
    for line in lines:
        fields=dict(k.split("=") for k in line.split()[2:])
        values={k:int(v,0) for k,v in fields.items()}
        if "i" in fields:
            if not values["phase"]:saved[values["i"]]=values
            else:changes[values["phase"],values["i"]]=values
        elif "phase" in fields:markers[values["phase"]]=values
        elif "stop" in fields:stop=values
    report=[]
    if stop:
        i=stop["stop"]
        same=stop["got"]==stop["old"]==saved.get(i,{}).get("old")
        report.append(f"Stopped at index {i}, readback equals original={same}")
    ok=bool(stop and same and set(saved)==set(range(16)) and set(markers)=={0,1,2,3} and
        markers[0]["diff"]==markers[1]["diff"]==markers[3]["diff"]==0 and
        markers[0]["gate"]==markers[3]["gate"] and markers[0]["pdc"]==markers[3]["pdc"] and
        not markers[3]["busy"] and lines[-1]=="manet-gpu: b5l rollback=1" and
        all(p!=3 for p,i in changes))
    if stop:report.append(f"Early rollback verified={ok}")
    return all(results),ok,rows+lines+report
if __name__=="__main__":
    success,rollback,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if success else 1)
