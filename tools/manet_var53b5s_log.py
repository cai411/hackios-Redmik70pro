"""Static config readback; not a sequencer execution or teardown assertion."""
import re
import sys
from pathlib import Path
from manet_var53b5q_log import features
from manet_var53b5i_log import check as tables
from manet_var53b5j_log import check as old_core
from manet_var53b5o_log import diagnose as o_diag
from manet_var53b5r_log import diagnose as r_diag,context_valid as r_context
FULL=0x1ffff
EXPECTED=(1,0,0x82204514,0,0x82204510,0x80000021,0x82204520,0,
          0x4520,0x4510,0x4514,0xeaaae5a0,0xe1a1ebab,0xa2e0a581,0xecac82e2,0x0020edad,0)
def diagnose(text):
    rows=list(dict.fromkeys(re.findall(r"manet-gpu: b5s [^\r\n]+",text)))
    groups={}
    invalid=set()
    malformed=False
    report=[]
    for row in rows:
        stage=None
        try:
            pairs=[x.split("=",1) for x in row.split()[2:]]
            fields=dict(pairs)
            stage=int(fields["stage"],0)
            assert stage in (0,1,2) and len(pairs)==len(fields)
            g=groups.setdefault(stage,{})
            if "part" in fields:
                assert tuple(fields)==("stage","part","raw")
                k=int(fields["part"],0)
                assert k in (0,1,2) and k not in g
                raw=tuple(int(x,0) for x in fields["raw"].split(","))
                assert len(raw)==(6 if k<2 else 5) and all(0<=x<=0xffffffff for x in raw)
                g[k]=(row,raw)
            else:
                assert int(fields["expected_reset"],0)==int(stage!=0) and "head" not in g
                obs=int(fields["observed"],0)
                assert obs in (0,1)
                if obs:
                    assert tuple(fields)==("stage","expected_reset","observed","valid","match")
                    v,m=int(fields["valid"],0),int(fields["match"],0)
                    assert 0<=m<=FULL and 0<=v<=FULL
                    g["head"]=(row,v,m)
                else:
                    assert tuple(fields)==("stage","expected_reset","observed")
                    g["head"]=(row,)
        except (ValueError,KeyError,AssertionError):
            if stage in (0,1,2):invalid.add(stage)
            else:malformed=True
            report.append("Invalid/conflicting config record; unavailable")
    result={}
    for stage,g in sorted(groups.items()):
        if stage in invalid:continue
        try:
            h=g["head"]
            if len(h)==1:
                assert len(g)==1
                result[stage]=None
                report.append(f"Stage {stage}: guard skipped; unavailable")
                continue
            assert set(g)=={"head",0,1,2}
            pos=[text.find(g[k][0]) for k in ("head",0,1,2)]
            assert min(pos)>=0 and all(a<b for a,b in zip(pos,pos[1:]))
            raw=g[0][1]+g[1][1]+g[2][1]
            v,m=h[1:]
            assert v==sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff)
            assert m==sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff and x==EXPECTED[i])
            result[stage]=(v,m,raw)
            report.append(f"Stage {stage}: valid={v:#07x} match={m:#07x} mismatch={v&~m:#07x} invalid={FULL&~v:#07x}")
            report.append("Raw: "+",".join(hex(x) for x in raw))
        except (ValueError,KeyError,AssertionError):
            report.append(f"Stage {stage}: incomplete/conflicting/out-of-order config record")
    return ({} if malformed else result),report
def context_valid(text,stages,rs,verified_features):
    if not r_context(text,rs,verified_features) or set(stages)!={0,1,2}:
        return False
    if any(stages[i] is None or rs[i] is None or rs[i][0]!=0x3ff for i in range(3)):
        return False
    def unique(pattern):
        hits=list(dict.fromkeys(re.findall(pattern,text)))
        return text.find(hits[0]) if len(hits)==1 else -1
    reset=unique(r"manet-gpu: b5f reset=1 [^\r\n]+")
    sleep=unique(r"manet-gpu: b5o first_n=[^\r\n]+")
    q=unique(r"manet-gpu: b5q ifpc=1 sched=1 core=1 cmd=228/228 msg=24/24 live_gx_off=1[^\r\n]*")
    order=[q]
    for i in range(3):
        order.extend([unique(fr"manet-gpu: b5p stage={i} expected_reset={int(i!=0)} observed=1 valid=1 [^\r\n]+"),
                      unique(fr"manet-gpu: b5r stage={i} expected_reset={int(i!=0)} observed=1 [^\r\n]+"),
                      unique(fr"manet-gpu: b5s stage={i} expected_reset={int(i!=0)} observed=1 [^\r\n]+")])
        order.extend(unique(fr"manet-gpu: b5s stage={i} part={j} raw=[^\r\n]+") for j in range(3))
        if i==0:order.append(reset)
        if i==1:order.append(sleep)
    return min(order)>=0 and all(a<b for a,b in zip(order,order[1:]))
def compare(stages):
    result=[]
    for i in (0,1):
        a,b=stages.get(i),stages.get(i+1)
        if a is None or b is None:continue
        comparable=a[0]&b[0]
        changed=sum(1<<j for j,(x,y) in enumerate(zip(a[2],b[2])) if comparable&(1<<j) and x!=y)
        result.append((i,i+1,comparable,changed))
    return result
def classify(stages):
    if not all(i in stages and stages[i] is not None and stages[i][0]==FULL for i in range(3)):
        return "Incomplete config evidence; no full cross-stage conclusion"
    if all(stages[i][1]==FULL for i in range(3)):
        return "All sampled static config values match; not proof of dynamic handshake or microcode execution"
    return "Static readback differs from expected; association only, not confirmed cause"
if __name__=="__main__":
    text=Path(sys.argv[1]).read_text("utf8",errors="replace")
    perf,bw,drain,_=tables(text)
    _,_,power,_,_=old_core(text)
    o_results,_=o_diag(text)
    f=features(text,perf and bw)
    rs,_=r_diag(text)
    stages,report=diagnose(text)
    print("\n".join(report))
    context=context_valid(text,stages,rs,f)
    complete=context and all(stages[i][0]==FULL for i in range(3))
    print(f"IFPC/HWSCHED/CORE ACKs={f}, diagnostic_complete={complete}")
    if context:
        for a,b,v,c in compare(stages):
            print(f"Stage {a}->{b}: comparable={v:#07x} changed={c:#07x}")
        print(classify(stages))
    else:
        print("Feature/snapshot order not verified; no cross-stage conclusion")
    teardown=power and drain and any(ok for ok,_ in o_results)
    print(f"RSC sleep and sequencer restoration={power}, GBIF drain and removal={drain}, teardown={teardown}")
    sys.exit(0 if complete and teardown else 1)
