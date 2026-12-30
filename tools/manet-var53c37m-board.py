"""Keep the existing UI recommendation through the animation tail of settling."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'cpufreq.c'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37l5-clean'/p).read_bytes()
s=p.read_text()
key='if(enableL==1300 && all==15 && big==12)nanoseconds_to_absolutetime(1300ULL*NSEC_PER_MSEC,&spanL);'
assert s.count(key)==1
p.write_text(s.replace(key,key.replace('enableL==1300','(enableL==1300 || enableL==2300)').replace('1300ULL','(uint64_t)enableL')))
