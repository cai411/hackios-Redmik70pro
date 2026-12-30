from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c22-pair.h'
s=p.read_text()
a=s.index('    uint64_t tick;')
b=s.index('#endif',a)
s=s[:a]+'''    uint64_t ns;
    absolutetime_to_nanoseconds(mach_absolute_time(),&ns);
    return ns;
'''+s[b:]
s=s.replace(r'timed=%u\\n',r'timed=%u\n')
s=s.replace('c22 hz=19200000','c22 hz=1000000000')
assert 'cntvct' not in s
p.write_text(s)
