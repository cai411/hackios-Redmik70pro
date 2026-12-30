from pathlib import Path
import subprocess,sys
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c11-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('p[4]==0x6104a000','p[4]==0x6104a000+8192*(((f-7)/2)&1)').replace('ptr[2048+i]','ptr[2048+2048*(((f-7)/2)&1)+i]').replace('ptr[2048]^=1','ptr[2048+2048*(((f-7)/2)&1)]^=1')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
p.write_text(p.read_text().replace('c11: 62','c12: 62'))
