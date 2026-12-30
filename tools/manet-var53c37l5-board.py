"""Keep the existing UI recommendation through the first second of settling."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'cpufreq.c'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37l4-clean'/p).read_bytes()
s=p.read_text()
key='if(enableL==300 && all==15 && big==12)nanoseconds_to_absolutetime(300*NSEC_PER_MSEC,&spanL);'
assert s.count(key)==1
p.write_text(s.replace(key,'if(enableL==1300 && all==15 && big==12)nanoseconds_to_absolutetime(1300ULL*NSEC_PER_MSEC,&spanL);'))
