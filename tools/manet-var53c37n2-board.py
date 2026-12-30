"""Keep automated gestures in the retained log even on fast starts."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'goodix.c'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37n-clean'/p).read_bytes()
s=p.read_text()
k='else if(!arm37 && reader &&'
assert s.count(k)==1
p.write_text(s.replace(k,'else if(!arm37 && ms>=195000 && reader &&'))
