"""Require every matching manet KGSL frequency list to agree on levels."""
from pathlib import Path
import re,sys
text=(Path(__file__).resolve().parents[1]/'dump/manet.dts').read_text('utf8')
gpu=text.split('qcom,kgsl-3d0@3d00000 {',1)[1].split('kgsl-smmu@3da0000 {',1)[0]
def values(s,key):
    raw=re.search(r'qcom,'+key+r'\s*=\s*<([^>]+)>;',s)[1]
    return [int(x,0) for x in raw.split()]
def groups(s,name):
    for block in re.split(r'qcom,'+name+r'\s*\{',s)[1:]:
        depth=1
        for i,ch in enumerate(block):
            depth+=(ch=='{')-(ch=='}')
            if not depth:
                yield block[:i]
                break
measured=[903,834,770,720,680,629,578,500,422,366,310,231]
matched=[]
for b in groups(gpu,r'gpu-pwrlevels-\d+'):
    opp=list(groups(b,r'gpu-pwrlevel@[\da-f]+'))
    if [values(o,"gpu-freq")[0] for o in opp]==[f*1000000 for f in measured]:
        matched.append(b)
assert matched and values(gpu,'chipid')==[0x43051401]
b=matched[0]
levels=[values(o,'level')[0] for o in groups(b,r'gpu-pwrlevel@[\da-f]+')]
assert all([values(o,'level')[0] for o in groups(m,r'gpu-pwrlevel@[\da-f]+')]==levels for m in matched)
ddr=values(gpu,'bus-table-ddr')
assert len(ddr)==10 and ddr[0]==0 and ddr==sorted(set(ddr))
assert values(gpu,'bus-table-cnoc')==[0,100]
assert values(text.split('qcom,gmu@3d69000 {',1)[1],'gmu-freq-table')==[260000000,64,625000000,128]
with Path(sys.argv[1]).open('x') as out:
    for k,v in [('khz',[0]+[x*1000 for x in measured[::-1]]),('gfx',[0]+levels[::-1]),('ddr',ddr)]:
        print('static const uint32_t i5_'+k+'[]={'+','.join(map(str,v))+'};',file=out)
