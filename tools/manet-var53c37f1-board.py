"""Test-only separate device name. Keep credentials, open and write rules."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'input.c'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37e-clean/hk/drivers/board/input.c').read_bytes()
s=p.read_text()
assert s.count('0666, "hakios-touch"')==1
p.write_text(s.replace('0666, "hakios-touch"','0666, "manet-touch"'))
