from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
a='        assert(y5_reserve());'
assert s.count(a)==1
s=s.replace(a,'''        bank_words[0]=0x3ffde71e;
        assert(y5_reserve());''')
a='            assert(y5_check());'
assert s.count(a)==1
s=s.replace(a,'''            assert(bank_words[0]==0x3ffde71e && y5_check());''')
p.write_text(s)
