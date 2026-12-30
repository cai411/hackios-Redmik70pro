from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c20-worker.h'
s=p.read_text()
k='uint64_t deadline=c22_now()+22000000000ULL;'
assert s.count(k)==1 and 'if(deadline<until)until=deadline;' in s
p.write_text(s.replace(k,'uint64_t deadline=c22_now()+90000000000ULL;'))
