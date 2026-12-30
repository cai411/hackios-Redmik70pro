from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c14-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('pos+(draw?101:0)','pos')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
p.write_text(p.read_text().replace('c14: 65','c14a: 65'))
