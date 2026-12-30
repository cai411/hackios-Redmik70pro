from pathlib import Path
import sys
d=Path(sys.argv[1])
for file,changes in [('test',[('seq<=0x2920','seq<=0x2930')]),('cases',[
('v31->usable==392','v31->usable==588'),('v31->ready32==31','v31->ready32==127'),
('v31->ready32=31','v31->ready32=127'),('n32<4','n32<6'),('j32<4','j32<6'),
('t32<4','t32<6'),('16,6,901','16,6,1101'),('candidate31.ref[223]','candidate31.ref[335]'),
('gpu33,c33_raw[3]','gpu33,c33_raw[5]'),('candidate31,3,gpu33','candidate31,5,gpu33'),
('candidate31,4,gpu33','candidate31,6,gpu33')])]:
    p=d/('manet-var53b5f-'+file+'.h')
    s=p.read_text()
    for a,b in changes:
        assert a in s,a
        s=s.replace(a,b)
    p.write_text(s)