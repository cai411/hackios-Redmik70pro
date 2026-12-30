from pathlib import Path
import re,sys
def timeline(p):
 s=p.read_text(errors='replace')
 ev=set()
 for m in re.finditer(r'\[\s*(\d+\.\d+)\]: (MiniIOMobileFramebuffer: (?:swap 1 layer 0|backboardd\[\d+\] selector (?:8|5|72|25) )|manet-frame: shown=1 |manet-gpu: c20 (?:armed|complete|timeout)|manet-gpu: c24a pair=\d+|ustacks: (?:SpringBoard|backboardd)\[(\d+)\] (\d+) threads, shared cache slide (0x\w+)[^\n]*\n)',s):
  time=float(m[1])
  if not m[3]:
   ev.add((time,m[2].strip()))
   continue
  rows=[]
  for l in s[m.end():].splitlines()[:int(m[4])]:
   t=re.search(r'ustacks:  thread (0x\w+).*?: ((?:0x\w+ ?)+)',l)
   if not t:break
   a=tuple(int(x,16)-int(m[5],16) for x in t[2].split())
   sig='LS-lock' if a[:4]==(0x23cbe9ae8,0x18c81e058,0x186cdfcd4,0x186ce0720) else 'mach' if a[0]==0x23cbe9cd4 else hex(a[0])
   rows.append(f'{t[1]}={sig}')
  ev.add((time,m[3]+' '+','.join(rows)))
 return sorted(ev)
if __name__=='__main__':
 for arg in sys.argv[1:]:
  print(Path(arg).name,*timeline(Path(arg)))
