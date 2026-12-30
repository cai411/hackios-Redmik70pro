from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c20-worker.h'
s=p.read_text()
k='if(visible && !armed){'
assert s.count(k)==1 and 'if(deadline<until)until=deadline;' in s
p.write_text(s.replace(k,'if(visible && !armed && __atomic_load_n(&manet_link27,__ATOMIC_ACQUIRE)){').replace('90000000000ULL','35000000000ULL'))
