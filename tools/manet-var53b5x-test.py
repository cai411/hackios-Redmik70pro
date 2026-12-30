from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('v_requested=1;', 'v_requested=1;cc[0x905c/4]=0xf8222800;').replace('v_release=1;', 'v_release=1;cc[0x905c/4]=1;')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('    unsigned mask_before=', '''    static uint32_t gx[1024];
    x5_gx=gx;
    unsigned mask_before=''')
p.write_text(s)
