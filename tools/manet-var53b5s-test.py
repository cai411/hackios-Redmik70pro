from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
a='    puts("b5q: 66'
assert s.count(a)==1
s=s.replace(a,'''    /* Independent reference word offsets and board-specific expected values. */
    const unsigned config_words[]={11,14,13,16,15,18,17,256,8,9,10,340,341,342,343,344};
    const uint32_t config_values[]={1,0,0x82204514,0,0x82204510,0x80000021,0x82204520,0,
        0x4520,0x4510,0x4514,0xeaaae5a0,0xe1a1ebab,0xa2e0a581,0xecac82e2,0x0020edad};
    for(unsigned i=0;i<16;i++)j5_r[config_words[i]]=config_values[i];
    j5_p[0x1148]=0;
    struct s5_config_sample c=s5_config_read(j5_r,j5_p);
    assert(c.valid==0x1ffff && c.match==0x1ffff);
    for(unsigned i=0;i<16;i++)assert(c.raw[i]==config_values[i]);
    assert(c.raw[16]==0);
    j5_r[config_words[2]]=0xffffffffu; j5_r[config_words[8]]=0x4521; j5_p[0x1148]=1;
    c=s5_config_read(j5_r,j5_p);
    assert(c.valid==0x1fffb && c.match==0xfefb);
    assert(c.raw[2]==0xffffffffu && c.raw[8]==0x4521 && c.raw[16]==1);
    assert(j5_r[config_words[2]]==0xffffffffu && j5_r[config_words[8]]==0x4521 && j5_p[0x1148]==1);
    puts("b5s: RSCC/PDC reference addresses, raw, match, invalid and read-only checks passed");
    puts("b5q: 66''')
p.write_text(s)
