"""Inspect manet clock snapshots, ignoring duplicate loader replay."""
from pathlib import Path
import re
import sys


def series(text, name, baseline=None):
    rows = set(tuple(int(x, 0) for x in match) for match in re.findall(
        rf"manet-gpu: {name} sample=(\d+) us=(\d+) a=(0x[\da-f]+|0) b=(0x[\da-f]+|0)\b", text))
    if not rows:
        return
    rows = sorted(rows)
    if ([r[0] for r in rows] != list(range(11)) or
            any(y[1] < x[1] for x, y in zip(rows, rows[1:]))):
        yield f"{name} incomplete or conflicting series"
        return
    yield f"{name} samples=11 first_us={rows[0][1]} last_us={rows[-1][1]}"
    if name == "GMU":
        yield f"GMU distinct reset values={len({r[2] for r in rows})} counter values={len({r[3] for r in rows})}"
    elif baseline is not None:
        last_diff = max((i for i, _, a, b in rows if (a, b) != baseline), default=-1)
        if last_diff == 10:
            yield "CX final sample differs from baseline"
        else:
            yield f"CX matches baseline from sample={last_diff+1} us={rows[last_diff+1][1]} through last sample"


def ao_series(text):
    rows = sorted(set(tuple(map(int, row)) for row in re.findall(
        r"manet-gpu: AO sample=(\d+) us=(\d+) ticks=(\d+)\b", text)))
    if not rows:
        return
    for i, us, ticks in rows:
        yield f"AO sample={i} us={us} ticks={ticks}"
    if [r[0] for r in rows] != list(range(11)) or any(
            b[1] <= a[1] or b[2] < a[2] for a, b in zip(rows, rows[1:])):
        yield "Incomplete, conflicting or nonmonotonic AO series"
        return
    dt = rows[-1][1]-rows[0][1]
    delta = rows[-1][2]-rows[0][2]
    yield f"AO elapsed_us={dt} delta={delta} observed_MHz={delta/dt:.5f}"


def tcm_report(text):
    summaries = set(re.findall(
        r"manet-gpu: TCM status=([\w-]+) read=(\d+) compared=(\d+) freed=(\d+)\b", text))
    rows = set(re.findall(r"manet-gpu: TCM bank=(\d+) zero=(\d+) ones=(\d+) diff=(\d+)\b", text))
    for message in dict.fromkeys(re.findall(r"manet-gpu: TCM [^\r\n]+", text)):
        yield message
    if len(summaries)!=1 or len(rows)!=2 or {r[0] for r in rows}!={"0","1"}:
        yield "Missing or conflicting TCM records"
        return
    status, read, compared, freed = summaries.pop()
    yield f"TCM status={status} read_words={read} compared_words={compared} freed={freed}"
    good = (status, read, compared, freed)==("stable","8192","8192","1")
    for row in sorted(rows):
        bank, zero, ones, diff = map(int,row)
        good &= zero+ones<=4096 and diff==0
        label = ("ITCM","DTCM")[bank]
        yield f"{label} zero_words={zero} all_ones_words={ones} differences={diff}"
        if zero==4096 or ones==4096:
            yield f"{label} uniform readback; contents not independently verified"
    yield f"TCM duplicate reads match and backup released={good}"
    if "manet-gpu: together " in text:
        records = set(re.findall(r"manet-gpu: together [^\r\n]+", text))
        yield from sorted(records)
        expected = ("manet-gpu: together written=135 matched=135 unchanged=8057 "
                    "restored=135 retries=0 checked=8192 diff=0 reset=1")
        passed = (good and all(r[1:]==("0","0","0") for r in rows)
                  and records=={expected} and "manet-gpu: block skipped" not in text
                  and "manet-gpu: TCM skipped" not in text and "manet-gpu: TCM allocation failed" not in text)
        yield f"TCM 540 bytes together verified and restored without retries={passed}"
    if "manet-gpu: block " in text:
        for message in dict.fromkeys(re.findall(r"manet-gpu: block [^\r\n]+", text)):
            yield message
        results = set(tuple(map(int, row)) for row in re.findall(
            r"manet-gpu: block n=(\d+) written=(\d+) matched=(\d+) restored=(\d+) "
            r"retries=(\d+) checked=(\d+) diff=(\d+) reset=(\d+)\b", text))
        counts = (10, 6, 119)
        passed = (good and len(results)==3 and {r[0] for r in results}=={0,1,2} and
                  "manet-gpu: block skipped" not in text and all(
                      r[1:4] == (counts[r[0]],)*3 and r[4] <= counts[r[0]] and
                      r[5:] == (8192,0,1) for r in results))
        yield f"TCM 540 bytes in three separate trials verified and restored={passed}"
    if "manet-gpu: word " in text:
        for message in dict.fromkeys(re.findall(r"manet-gpu: word [^\r\n]+", text)):
            yield message
        results = set(re.findall(
            r"manet-gpu: word bank=(\d+) match=(\d+) peer=(\d+) restored=(\d+) "
            r"tries=(\d+) checked=(\d+) diff=(\d+) reset=(\d+)\b", text))
        passed = (good and len(results)==2 and {r[0] for r in results}=={"0","1"} and
                  "manet-gpu: word skipped" not in text and all(
                      r[1:4]==("1","1","1") and r[4] in ("1","2") and
                      r[5:]==("8192","0","1") for r in results))
        yield f"TCM two word trials and full restoration verified={passed}"


def smmu_report(text):
    def records(pattern):
        return {tuple(int(x, 0) for x in row)
                for row in re.findall("manet-gpu: SMMU "+pattern+r"\b", text)}

    ids = records(r"IDR0=(0x[\da-f]+|0) IDR1=(0x[\da-f]+|0)")
    glob = records(r"IDR2=(0x[\da-f]+|0) SCR0=(0x[\da-f]+|0) GFSR=(0x[\da-f]+|0)")
    slots = records(r"slot=(\d+) smr=(0x[\da-f]+|0) s2cr=(0x[\da-f]+|0)")
    end = records(r"valid=(\d+) sid5=(\d+) changed=(\d+) endfault=(0x[\da-f]+|0) reset=(\d+)")
    if (ids != {(0x4c017e18, 0x40000016)} or len(glob)!=1 or
            len(slots)!=24 or {v[0] for v in slots}!=set(range(24)) or
            "manet-gpu: SMMU skipped" in text):
        yield "SMMU incomplete or conflicting probe"
        return
    id2, ctrl, fault = glob.pop()
    live = [(i, s, r) for i,s,r in sorted(slots) if s>>31]
    hits = [i for i,s,r in live if not ((s^5) & ~(s>>16) & 0x7fff)]
    busy = [i for i,s,r in live if (r & 0x300ff)==2]
    if id2!=0x5511 or fault or end!={(len(live),len(hits),0,0,1)}:
        yield "SMMU unstable, faulted or unexpected probe"
        return
    yield "SMMU stable slots=24 contexts=22 IAS=36 OAS=36 4KiB=True"
    yield f"SMMU active={len(live)} SID5_matches={hits} CB2_routes={busy}"
    yield f"SMMU ArmSmmu4K global policy matches={(ctrl & 0x40f)==0x406}"
    yield f"SMMU inactive fault slots={[i for i,s,r in sorted(slots) if not s>>31 and r==0x20000]}"


def field_report(text, match):
    lines = set(re.findall(r"manet-gpu: fields [^\r\n]+",text))
    if not lines:
        return
    data = re.fullmatch(r"manet-gpu: fields type=([0-3]) va64=([01]) ttbr0_groups=(\d+) ttbr1_groups=(\d+)",
                        next(iter(lines)))
    if len(lines)!=1 or not match or not data:
        yield "TTBR classification inconsistent"
        return
    kind, va64, a, b = map(int,data.groups())
    if (kind != (int(match[2],0)>>16)&3 or va64 != int(match[3],0)&1 or
            max(a,b)>15 or (not (a|b)) != (match[4]=="1")):
        yield "TTBR classification inconsistent"
        return
    target = kind==1 and va64==1
    yield f"CB2 type={kind} VA64={va64} matches proposed stage-1 mode={target}"
    for i, group in enumerate((a,b)):
        labels = ("11:0", "35:12", "47:36", "63:48")
        bits = [label for j,label in enumerate(labels) if group & (1<<j)]
        yield f"TTBR{i} nonzero groups={','.join(bits) or 'none'}"
    if not target:
        yield "TTBR groups are raw bit ranges only, no stage-1 ASID or address inferred"


def preflight_report(text, rows):
    cb = set(re.findall(r"manet-gpu: CB2 [^\r\n]+",text))
    perms = set(re.findall(r"manet-gpu: private [^\r\n]+",text))
    checkpoints = list(dict.fromkeys(re.findall(r"manet-gpu: checkpoint [^\r\n]+",text)))
    yield from checkpoints
    complete = checkpoints == [f"manet-gpu: checkpoint pass={i} {field}"
                               for i in range(2) for field in ("streams=24","context=1")]
    panics = set(re.findall(r"panic\(cpu [^\r\n]+", text))
    unexpected = [p for p in sorted(panics) if "return_panic: the panic that was asked for" not in p]
    yield from unexpected
    yield from sorted(cb | perms)
    cb.discard("manet-gpu: CB2 begin read-only")
    match = re.fullmatch(
        r"manet-gpu: CB2 control=(0x[\da-f]+|0) cbar=(0x[\da-f]+|0) cba2r=(0x[\da-f]+|0) "
        r"roots_zero=([01]) changed=0 fsr=0 global=0 reset=1", next(iter(cb),""))
    quiet = len(cb)==1 and match is not None and not (int(match[1],0)&1) and all(
        int(v,0)!=0xffffffff for v in match.groups()[:3])
    fields = list(field_report(text, match if quiet else None))
    yield from fields
    stable = quiet
    if quiet and match[4]=="0":
        yield "CB2 disabled and stable, TTBR fields nonzero, ownership unknown"
        quiet=False
    reset = set(re.findall(r"manet-gpu: GMU sample=(\d+) us=\d+ a=(\w+)",text))
    initial = set(re.findall(r"manet-gpu: GMU reset=(\w+)",text))
    ao = [float(r.split("observed_MHz=")[1]) for r in rows if r.startswith("AO elapsed_us=")]
    required = {"SMMU active=0 SID5_matches=[] CB2_routes=[]",
                "SMMU ArmSmmu4K global policy matches=True",
                f"SMMU inactive fault slots={list(range(24))}",
                "software map audit passed=True","GMU RAM audit passed=True",
                "XO all ready and enable bits restored=True","CX power-on confirmed=True",
                "CX power-off acknowledged=True","CX collapse request restored=True"}
    checks = (stable and not unexpected and (not checkpoints or complete) and
          "TTBR classification inconsistent" not in fields and
          required.issubset(rows) and initial=={"0x1"} and
          "GMU incomplete or conflicting series" not in rows and
          "manet-gpu: SMMU IDR2=0x5511 SCR0=0x290406 GFSR=0" in rows and
          perms=={"manet-gpu: private RX=19 RW_XN=119 published=0"} and
          reset=={(str(i),"0x1") for i in range(11)} and
          len(ao)==1 and 19.0<=ao[0]<=19.4 and
          any(r.startswith("CX matches baseline") for r in rows))
    if fields:
        yield f"GMU reset, clocks, private firmware and stable probe verified={checks and complete}"
        yield "Hardware context ownership unverified, no translation published or GMU release tested"
    ok = checks and quiet
    yield f"CB2 disabled, stable and roots zero={quiet}"
    if not cb:
        yield "CB2 probe incomplete, context state unknown"
    if quiet and not any(int(v,0) for v in match.groups()[:3]):
        yield "CB2 all-zero readback cannot exclude read-as-zero registers"
    yield f"Read-only and private RAM checks passed={ok} (ownership unverified)"


def report(text):
    rows = list(component_report(text))
    yield from rows
    probe = []
    if "manet-gpu: CB2 " in text or "manet-gpu: private RX=" in text:
        probe = list(preflight_report(text,rows))
        yield from probe
    if "manet-gpu: pool " in text:
        events = list(dict.fromkeys(re.findall(r"manet-gpu: pool [^\r\n]+",text)))
        yield from events
        expected = ["manet-gpu: pool begin live=17 pages=48 denied=127",
                    "manet-gpu: pool returned live=17 stable=1 published=0",
                    "manet-gpu: pool end released=17 retained=0 hold=0"]
        ordered = [text.find(token) for token in (
            expected[0], "manet-gpu: checkpoint pass=0 streams=24",
            "manet-gpu: checkpoint pass=1 context=1", "manet-gpu: XO ready=8",
            "manet-gpu: GPUCC complete", expected[1], expected[2], "manet-gpu: map status=pass")]
        passed = (events==expected and min(ordered)>=0 and ordered==sorted(ordered) and
                  "GMU reset, clocks, private firmware and stable probe verified=True" in probe)
        yield f"Private pool stable across read-only probe and released={passed}"
        if "manet-gpu: cache " in text or "manet-gpu: guard " in text:
            events = list(dict.fromkeys(re.findall(r"manet-gpu: (?:cache|guard) [^\r\n]+",text)))
            yield from events
            required = ["manet-gpu: cache regions=14 pages4=144 root_last=1",
                        "manet-gpu: guard global=8 bank=4 faults=0 passes=2 stable=1",
                        "manet-gpu: guard local=1 lease=0 irq=0 drain=unavailable publish=0"]
            ok = (passed and events==required and
                  ordered[0]<text.find(required[0])<ordered[1] and
                  ordered[4]<text.find(required[1])<text.find(required[2])<ordered[5])
            yield f"Cache maintenance and read-only fault polling verified={ok}"
            if "manet-gpu: HFI " in text:
                hfi = list(dict.fromkeys(re.findall(r"manet-gpu: HFI [^\r\n]+", text)))
                yield from hfi
                marker = "manet-gpu: HFI queues=17 offset=848 bytes=73728 stable=1 published=0"
                verified = (ok and hfi == [marker] and
                            text.find(required[2]) < text.find(marker) < ordered[5])
                yield f"Private HFI layout stable and unpublished={verified}"
                if "manet-gpu: loop " in text:
                    loops = list(dict.fromkeys(re.findall(r"manet-gpu: loop [^\r\n]+", text)))
                    yield from loops
                    token = "manet-gpu: loop cpu=1 wrap=1 full=255 ack=2 restored=1 published=0"
                    valid = (verified and loops == [token] and
                             0 <= text.find("manet-gpu: stage file=") < text.find(token) < ordered[0])
                    yield f"CPU-only HFI loopback verified={valid}"
                    if "manet-gpu: GBIF " in text:
                        yield from gbif_report(text, valid)


def gbif_report(text, prior_ok):
    rows = list(dict.fromkeys(re.findall(r"manet-gpu: GBIF [^\r\n]+", text)))
    yield from rows
    begin = "manet-gpu: GBIF begin read-only"
    field = r"(0x[0-9a-f]{1,8}|0)"
    sample = re.fullmatch(
        f"manet-gpu: GBIF halt={field} ack={field} halt2={field} ack2={field} writes=0",
        rows[-1] if rows else "")
    ok = False
    if prior_ok and len(rows)==2 and rows[0]==begin and sample:
        h,a,h2,a2 = (int(v,0) for v in sample.groups())
        ok = (h==h2 and a==a2 and max(h,a)<0xffffffff and
              0 <= text.find("manet-gpu: checkpoint pass=0 context=1") <
              text.find(begin) < text.find(rows[1]) <
              text.find("manet-gpu: checkpoint pass=1 streams=24"))
        if ok:
            yield f"GBIF bit 1 request={(h>>1)&1} ack={(a>>1)&1}"
            if a&2:
                yield "GBIF ACK bit 1 already set before request, reject level-only drain"
    yield f"GBIF read-only pair stable={ok}, hardware drain unverified"
    if "manet-gpu: bus " in text:
        lines = list(dict.fromkeys(re.findall(r"manet-gpu: bus [^\r\n]+", text)))
        yield from lines
        trace = []
        for line in lines:
            m = re.fullmatch(r"manet-gpu: bus sample=(\d+) ticks=(\d+) " +
                             f"halt={field} ack={field}", line)
            if m:
                trace.append(tuple(int(v,0) for v in m.groups()))
        stable = (ok and len(lines)==len(trace)==11 and
                  text.find(rows[1]) < text.find(lines[0]) < text.find(lines[-1]) <
                  text.find("manet-gpu: checkpoint pass=1 streams=24") and
                  all(i==j and (x,y)==(h,a) and ticks<=0xffffffff
                      for j,(i,ticks,x,y) in enumerate(trace)) and
                  all(v[1]>u[1] for u,v in zip(trace,trace[1:])))
        if stable:
            span = trace[-1][1]-trace[0][1]
            yield f"GBIF AO span ticks={span} nominal_us={span/19.2:.1f}"
            yield f"GBIF client request={h&1} ack={a&1} other_halt_bits={h&~3:#x}"
            stable = 380000 <= span <= 960000
        yield f"GBIF timed pre-request baseline verified={stable}"
        if "manet-gpu: pll " in text:
            yield from pll_report(text, stable)


def pll_report(text, prior_ok):
    offsets = [0x1000,0x1004,*range(0x1010,0x103c,4),0x9318,0x931c,0x93ec,0x93f0,0x942c]
    lines = list(dict.fromkeys(re.findall(r"manet-gpu: pll [^\r\n]+", text)))
    yield from lines
    order = [text.find(key) for key in ("manet-gpu: SMMU IDR0=", "manet-gpu: pll begin pass=0",
             "manet-gpu: pll end pass=0", "manet-gpu: SMMU IDR2=", "manet-gpu: CB2 control=",
             "manet-gpu: pll begin pass=1", "manet-gpu: pll end pass=1", "manet-gpu: XO ready=8")]
    valid = prior_ok and min(order)>=0 and order==sorted(order) and len(lines)==40
    values = {}
    if valid:
        for p in (0,1):
            chunk = lines[20*p:20*p+20]
            valid &= chunk[0]==f"manet-gpu: pll begin pass={p}"
            valid &= chunk[-1]==f"manet-gpu: pll end pass={p} changed=0 writes=0"
            for off,line in zip(offsets,chunk[1:-1]):
                m = re.fullmatch(f"manet-gpu: pll pass={p} off={off:#x} value=(0x[0-9a-f]{{1,8}}|0)",line)
                if not m:
                    valid=False
                    break
                v=int(m[1],0)
                valid &= v!=0xffffffff and values.setdefault(off,v)==v
    if valid:
        mode,op,usr = (values[x] for x in (0x1000,0x1004,0x1018))
        idle = not (mode & 5 or op or usr & (1<<25) or values[0x931c] or values[0x93f0])
        yield f"PLL1 Ace5 initial mask checks={idle} lock_bit={mode>>31} rail votes unverified"
    yield f"PLL1 and root snapshots identical={valid}"
    if "manet-gpu: update " in text:
        yield from update_report(text, valid and idle)
    if "manet-gpu: clock " in text:
        yield from opclock_report(text, valid and idle)


def opclock_report(text, prior_ok):
    events = list(dict.fromkeys(re.findall(r"manet-gpu: clock [^\r\n]+", text)))
    yield from events
    policies = [e for e in events if e.startswith("manet-gpu: clock rail policy=")]
    locks = [e for e in events if e.startswith("manet-gpu: clock pll1 locked=")]
    ends = [e for e in events if e.startswith("manet-gpu: clock end ")]
    active = [e for e in events if e.startswith("manet-gpu: clock active ")]
    roots = {m[1]: int(m[2]) for e in events
             if (m := re.fullmatch(r"manet-gpu: clock root=(hub-on|gmu-on|gmu-off|hub-off) target=(?:0x[\da-f]+|0) cmd=(?:0x[\da-f]+|0) cfg=(?:0x[\da-f]+|0) polls=\d+ ok=([01])", e))}
    expected_end = "manet-gpu: clock end active_ok=1 gmu_rest=1 hub_rest=1 pll_mismatch=0 vote_ok=1 retained=0 safe=1"
    expected_policy = "manet-gpu: clock rail policy=keep-bootloader rpmh_writes=0 reason=drv3-unreadable"
    lock_ok = len(locks) == 1 and "locked=1 " in locks[0]
    active_ok = len(active) == 1 and active[0].endswith(" ok=1")
    roots_ok = roots == {"hub-on": 1, "gmu-on": 1, "gmu-off": 1, "hub-off": 1}
    end_ok = ends == [expected_end]
    policy_ok = policies == [expected_policy]
    ordered = False
    if policies and ends:
        positions = [text.find(k) for k in (
            "manet-gpu: CB2 control=", policies[0], ends[0], "manet-gpu: pll begin pass=1")]
        ordered = min(positions) >= 0 and positions == sorted(positions)
    passed = prior_ok and policy_ok and lock_ok and active_ok and roots_ok and end_ok and ordered
    yield f"Low-gear clock switch (PLL1 520 / HUB 200 / GMU 260) and full restore={passed}"


def update_report(text, prior_ok):
    events = list(dict.fromkeys(re.findall(r"manet-gpu: update [^\r\n]+", text)))
    yield from events
    polls = []
    ok = prior_ok and len(events)==4
    if ok:
        for i,offset in enumerate(("0x93ec","0x9318")):
            begin,end = events[2*i:2*i+2]
            match = re.fullmatch(rf"manet-gpu: update off={offset} polls=(\d+) final=0x2 unchanged=1",end)
            if begin!=f"manet-gpu: update begin off={offset}" or not match or int(match[1])>500:
                ok=False
                break
            polls.append(int(match[1]))
        ok &= 0 <= text.find("manet-gpu: CB2 control=") < text.find(events[0]) < text.find(events[-1]) < text.find("manet-gpu: pll begin pass=1")
    yield f"XO update returned clear and configuration restored={ok}"
    if ok:
        yield f"UPDATE high observed HUB={polls[0]>0} GMU={polls[1]>0}"
    for name in ("cx.lvl","mx.lvl","mxc.lvl"):
        key = re.escape(name)
        headers = set(re.findall(rf"manet-gpu: rail name={key} addr=(0x[0-9a-f]+) count=(\d+)",text))
        rows = sorted(set((int(i),int(v)) for i,v in re.findall(
            rf"manet-gpu: level name={key} index=(\d+) value=(\d+)",text)))
        if (len(headers)!=1 or not 1<=len(rows)<=16 or
                int(next(iter(headers))[1])!=len(rows) or
                [i for i,_ in rows]!=list(range(len(rows)))):
            yield f"{name} missing or conflicting command database"
        else:
            yield f"{name} address={next(iter(headers))[0]} supported={[v for _,v in rows]} live vote unknown"


def component_report(text):
    if "manet-gpu: SMMU IDR2=" in text:
        yield from smmu_report(text)
    if "manet-gpu: map " in text:
        yield from map_report(text)
        if "manet-gpu: GCC " not in text:
            return
    yield from clock_report(text)


def map_report(text):
    if "manet-gpu: map " in text:
        rows = set(re.findall(
            r"manet-gpu: map status=([\w-]+) alloc=(\d+) pages16=(\d+) mapped=(\d+) "
            r"checked=(\d+) descriptors=(\d+) freed=(\d+)\b", text))
        if len(rows) != 1:
            yield "Incomplete or conflicting map report"
            return
        status, *counts = rows.pop()
        alloc, pages, mapped, checked, desc, freed = map(int, counts)
        yield f"map status={status} allocations={alloc} freed={freed} host_pages={pages} KiB={pages*16}"
        yield f"software mapped={mapped} checked={checked} descriptors={desc}"
        ok = (status == "pass" and alloc == freed == 17 and pages == 48 and
              mapped == checked == 138 and desc == 143)
        yield f"software map audit passed={ok}"
        if "manet-gpu: stage " in text or status == "stage":
            stages = set(re.findall(
                r"manet-gpu: stage file=(\d+) blocks=(\d+) verified=(\d+) padding=(\d+) ram-only\b", text))
            if len(stages) != 1:
                yield "Missing or conflicting stage result"
                return
            size, blocks, verified, padding = map(int, stages.pop())
            yield f"GMU RAM only file={size} blocks={blocks} verified={verified} zero_padding={padding}"
            yield f"GMU RAM audit passed={ok and (size, blocks, verified, padding) == (78588, 4, 78348, 577012)}"
        return


def clock_report(text):
    if "manet-gpu: TCM " in text:
        yield from tcm_report(text)
    yield from ao_series(text)
    source = Path(__file__).with_name("manet-a750.h").read_text(encoding="utf8")
    names = re.findall(r'\{0x[0-9a-f]+, "([A-Z0-9_]+)"\}', source)
    values = {key: set() for key in names}
    for key, raw in re.findall(r"manet-gpu: ([A-Z0-9_]+)=(0x[\da-fA-F]+|0)\b", text):
        if key in values:
            values[key].add(int(raw, 0))
    for name, observed in values.items():
        yield name + " " + (", ".join(f"{x:#010x}" for x in sorted(observed)) or "missing")
    for line in dict.fromkeys(re.findall(r"manet-gpu: (?:CX |XO |GMU |SMMU |reading GMU |reading SMMU )[^\r\n]+", text)):
        yield line
    if "manet-gpu: XO " in text:
        clocks = set(re.findall(r"XO ready=(\d+) restore_mismatch=(0x[\da-f]+|0)\b", text))
        counters = set(re.findall(r"GMU reset=(\S+) before=(\d+) after=(\d+) delta=(\d+)\b", text))
        identities = set(re.findall(r"SMMU IDR0=(0x[\da-f]+|0) IDR1=(0x[\da-f]+|0)\b", text))
        yield f"XO all ready and enable bits restored={clocks in ({('8', '0')}, {('8', '0x0')})}"
        if len(counters) == 1:
            _, before, after, delta = counters.pop()
            yield f"Generic GMU +0x16220 counter advanced={0 < int(delta) == ((int(after)-int(before)) & 0xffffffff)}"
        else:
            yield "Missing or conflicting GMU samples"
        if len(identities) != 1:
            yield "Missing or conflicting SMMU IDs"
    complete = all(len(v) == 1 for v in values.values()) and len(values) == 17
    complete &= all(f"manet-gpu: {block} complete" in text for block in ("GCC", "GPUCC"))
    if not complete:
        yield "Incomplete or conflicting snapshot"
        return
    sample = {key: next(iter(v)) for key, v in values.items()}
    cx = sample["CX_GDSCR"]
    yield from series(text, "GMU")
    yield from series(text, "CX", (cx, sample["CX_GDSC_HW_CTRL"]))
    yield f"CX collapse request={cx & 1} hardware control={(cx >> 1) & 1}"
    yield f"CX power acknowledgement={(sample['CX_GDSC_HW_CTRL'] >> 31) & 1}"
    yield f"GMU and HUB root configs zero={sample['GMU_CFG_RCGR'] == sample['HUB_CFG_RCGR'] == 0}"
    if "manet-gpu: CX requesting power" in text:
        active = set(re.findall(r"manet-gpu: CX on=([01]) active=(0x[\da-f]+) hw=(0x[\da-f]+)\b", text))
        final = set(re.findall(r"manet-gpu: CX off=([01]) final=(0x[\da-f]+) hw=(0x[\da-f]+) restored=([01])\b", text))
        if len(active) != 1 or len(final) != 1:
            yield "Incomplete or conflicting CX cycle"
            return
        on, request, ack = (int(x, 0) for x in active.pop())
        off, restored, hw, same = (int(x, 0) for x in final.pop())
        yield f"CX power-on confirmed={bool(on and not (request & 1) and ack >> 31 == 1)}"
        yield f"CX power-off acknowledged={bool(off and hw >> 31 == 0)}"
        yield f"CX collapse request restored={not bool((restored ^ cx) & 1)}"
        yield f"CX immediate full GDSCR restored={bool(same and restored == cx)} xor={restored ^ cx:#010x}"
        yield f"CX immediate HW_CTRL xor={hw ^ sample['CX_GDSC_HW_CTRL']:#010x}"


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print("\n".join(report(Path(path).read_text(encoding="utf8", errors="replace"))))
