"""Print guarded GMU observations, without inferring idle policy or cleanup."""
from pathlib import Path
import re
import sys
from manet_var53b5l_log import check as previous
from manet_var53b5o_log import diagnose as o_diag
from manet_var53b5n_log import diagnose as n_diag
FIELDS=("stage","expected_reset","observed","valid","rpmh","gfx","cxbusy","cxbusy2",
        "req","ack","rsc","rscbusy","pdc","cmd","msg")

def diagnose(text):
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b5p [^\r\n]+",text)))
    report=[]
    results={}
    conflicts=set()
    for event in events:
        try:
            raw=dict(x.split('=',1) for x in event.split()[2:])
            stage=int(raw["stage"],0)
            assert 0<=stage<=2 and int(raw["expected_reset"],0)==int(stage!=0)
            obs=int(raw["observed"],0)
            assert obs in (0,1)
            if not obs:
                assert tuple(raw)==FIELDS[:3]
                outcome="observation skipped by guard"
            else:
                assert tuple(raw)==FIELDS
                val={k:int(raw[k],0) for k in FIELDS[:-2]}
                assert val["valid"] in (0,1)
                vals=[val[k] for k in FIELDS[4:-2]]
                assert all(0<=x<=0xffffffff for x in vals)
                assert bool(val["valid"]) == all(x!=0xffffffff for x in vals)
                for key in ("cmd","msg"):
                    left,right=raw[key].split("/")
                    assert 0<=int(left)<=0xffffffff and 0<=int(right)<=0xffffffff
                if not val["valid"]:
                    outcome="one or more invalid MMIO reads; no power-state conclusion"
                else:
                    state={0:"ACTIVE",3:"IFPC",15:"SLUMBER"}.get(val["rpmh"],"unknown")
                    outcome=f"RPMh={state} CX bit30={(val['cxbusy']>>30)&1} GX_off={val['gfx']&1} RSC_BUSY={val['rscbusy']:#x} cmd={raw['cmd']} msg={raw['msg']}"
            if stage in results:
                conflicts.add(stage)
            else:
                results[stage]=outcome
            report.extend((event,f"Stage {stage}: {outcome}"))
        except (KeyError,ValueError,AssertionError):
            report.extend((event,"Invalid p diagnostic record; no conclusion"))
    for stage in sorted(conflicts):
        results.pop(stage,None)
        report.append(f"Conflicting stage {stage} records; no conclusion")
    report.append("Observed stage records: "+",".join(str(s) for s in sorted(results)))
    return results,report

if __name__=="__main__":
    text=Path(sys.argv[1]).read_text("utf8",errors="replace")
    success,rollback,rows=previous(text)
    _,n= n_diag(text)
    o_res,o=o_diag(text)
    p_res,p=diagnose(text)
    print("\n".join(rows+n+o+p))
    sys.exit(0 if success and any(ok for ok,_ in o_res) else 1)
