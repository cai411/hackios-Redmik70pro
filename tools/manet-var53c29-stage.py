from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text().replace('ref[8][828]','ref[14][828]').replace('y<8;y++)grid26','y<14;y++)grid26')
s=s.replace('if(b==8)__atomic_store_n(&c24.state,5,__ATOMIC_RELEASE);\n    else ','(void)b;\n    ')
assert 'ref[14]' in s and 'y<14' in s and 'if(b==8)' not in s
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text()
assert s.count('    c24_close();')==1
s=s.replace('    c24_close();','    if(!c29_run(a,ring,src,out))return false;\n    c24_close();')
p.write_text('static uint32_t c28_reg(unsigned,unsigned);\n'+(Path(__file__).parent/'manet-var53c29-scale.h').read_text()+s)
