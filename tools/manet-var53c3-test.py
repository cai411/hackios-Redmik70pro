from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('24u:78u','24u:f==3?142u:196u')
s=s.replace('if(f==3){','if(f==3)assert(ring[24]==0x408e0701);\n    if(f==4){')
s=s.replace('ring[51]','ring[169]').replace('ring[65]','ring[183]')
s=s.replace('direct_case!=f','(direct_case!=f || f==4)')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('?2u:3u','?2u:direct_case==3?3u:4u')
p.write_text(s)
