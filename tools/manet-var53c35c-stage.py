from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c20-worker.h'
s=p.read_text()
a=s.index('            uint64_t deadline=c22_now()+35000000000ULL;')
b=s.index('        }',a)
assert 'until=limit-5000000000ULL' in s
p.write_text(s[:a]+s[b:])
