from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
s=edit(s,'    puts("b5q: 66', '''    /* Read-only diagnostic helper: independent address list and sentinels. */
    const unsigned expected[]={0x34a,0x3f2,0x49a,0x542,0x5ea,0x692,0x73a,0x7e2,0x88a,0x932};
    for(unsigned i=0;i<10;i++)j5_r[expected[i]]=1u | (i<<4);
    struct r5_tcs_sample t=r5_tcs_read(j5_r);
    assert(t.valid==0x3ff && t.complete==0x3ff);
    for(unsigned i=0;i<10;i++)assert(t.raw[i]==(1u | (i<<4)));
    j5_r[expected[2]]=0; j5_r[expected[7]]=0xffffffffu;
    t=r5_tcs_read(j5_r);
    assert(t.valid==0x37f && t.complete==0x37b && t.raw[2]==0 && t.raw[7]==0xffffffffu);
    assert(j5_r[expected[2]]==0 && j5_r[expected[7]]==0xffffffffu);
    puts("b5r: TCS address, complete, pending, invalid and read-only checks passed");
    puts("b5q: 66''')
p.write_text(s)
