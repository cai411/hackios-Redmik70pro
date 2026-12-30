from pathlib import Path
import sys

p=Path(sys.argv[1])/'manet-var53b5f-test.h'
s=p.read_text()
for a,b in [('seq<=0x3828','seq<=0x3b84'),('p[34]==16','p[34]==24'),
            ('256|(32<<15)','384|(56<<15)'),('65536*slot','98304*slot'),
            ('p[47]==8192','p[47]==12288'),('p[50]==255*256','p[50]==383*256'),
            ('p[52]==31*256','p[52]==55*256'),('0x1f00ff','0x37017f'),
            ('slot*16384','slot*24576'),('i<8192;i++){\n            unsigned fg','i<21504;i++){\n            unsigned fg')]:
    assert s.count(a)==1,a
    s=s.replace(a,b)
p.write_text(s)
