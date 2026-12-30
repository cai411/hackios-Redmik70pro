"""Report HWSCHED and CORE_FW_START separately from RSC and GBIF exit."""
from pathlib import Path
import re,sys
from manet_var53b5i_log import check as tables

def check(text):
    perf,bw,drain,rows=tables(text)
    rows=rows[:-1]
    events=list(dict.fromkeys(re.findall(r'manet-gpu: b5[jk] [^\r\n]+',text)))
    def ordered(*patterns):
        positions=[text.find('manet-gpu: '+s) for s in patterns]
        return min(positions)>=0 and positions==sorted(positions)
    def ack(code,echo):
        m=re.findall(fr'manet-gpu: b5i reply id={code} head=(0x[0-9a-f]+) echo={echo} status=0\r?\n',text)
        return bool(m and len(set(m))==1 and (int(m[0],16)>>8)&4095 in (0x103,0x104))
    sched=bool(perf and bw and ack(11,"0x40040b") and ordered("b5j power_ready=1",
        "b5i tables=2 ","b5i reply id=11 ","b5j sched=1 "))
    core=bool(sched and ack(14,"0x50020e") and ordered("b5i reply id=11 ","b5i reply id=14 ",
        "b5j sched=1 core=1 cmd=224/224 msg=20/20 gx_off=1","b5f reset=1 "))
    sleep=re.findall(r"manet-gpu: b5j sleep=1 status=(0x[0-9a-f]+) done=1",text)
    power=bool(sleep and all(int(x,16)&65536 and int(x,16)!=0xffffffff for x in sleep)
        and ordered("b5f reset=1 ","b5j sleep=1 ","b5j power_restore=1 gx_off=1"))
    if "manet-gpu: b5k " in text:
        initial=set(re.findall(r"b5j initial=\w+ busy=0 pdc=(\w+) start=0",text))
        restored=set(re.findall(r"b5k restored=(\w+) gate=",text))
        power=bool(power and len(initial)==1 and initial==restored and
            ordered("b5j initial=","b5k enabled=","b5j power_ready=1","b5j sleep=1 ",
                    "b5k restored=","b5j power_restore=1 "))
    return sched,core,power,drain,rows+events+[f"HWSCHED ACK={sched}",f"CORE_FW_START ACK with GX off={core}",
        f"RSC sleep and sequencer restoration={power}","No HFI START or rendering requested"]
if __name__=="__main__":
    s,c,p,d,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if s and c and p and d else 1)
