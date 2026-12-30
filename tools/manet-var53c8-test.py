from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('1895u+67u*(f-18)','f<=21?1895u+67u*(f-18):f==22?2102u:f==23?2622u:2633u+64u*(f-24)')
s=s.replace('f>=18?f+16:', 'f>=22?f+20:f>=18?f+16:').replace('if(f>=19){','if(f>=19 && f<=21){')
at=s.index('    if(f==16){')
s=s[:at]+'''    if(f>=22){
        assert(gx[0x3cc0]==15);
        assert(gx[0x3cc2]==(direct_case==50?0x164e4f55u:0x17164e4fu));
        if(f==23)for(unsigned i=0;i<512;i++)ptr[1280+i]=ring[2105+i];
        if(f==24){
            assert(ring[2624]==0x61048600 && ring[2626]==0x61049400);
            if(direct_case!=51)for(unsigned i=0;i<512;i++)ptr[1280+i]=ptr[384+i];
        }
        if(f>=25){
            unsigned *p=ring+pos-64;
            assert(p[31]==0x61049400 && p[29]==(f>=27?0x4bu:0x30u));
            assert(p[47]==(f%2?0x70100001u:0x702c0001u));
            if(f%2==0 && direct_case!=52)
                for(unsigned i=0;i<512;i++)ptr[1280+i]=f==26?0xff269126:0xff73b84d;
            if(f==26 && direct_case==53)ptr[1792]=1;
        }
    }
'''+s[at:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=41','direct_case<=53').replace('direct_case==41?20u:', 'direct_case==53?26u:direct_case==51?24u:direct_case>=50?28u:direct_case==49?21u:direct_case>=42?direct_case-20:direct_case==41?20u:').replace('==7?5u:21u','==7?5u:28u')
s=s.replace('        gx[0x8e1a]=7;', '''        unsigned initial=direct_case==49?15:direct_case==50?1:0;
        gx[0x3cc0]=initial;gx[0x3cc2]=0x55;
        gx[0x8e1a]=7;''').replace('assert(gx[0x8e1a]==7);','assert(gx[0x8e1a]==7 && gx[0x3cc0]==initial && gx[0x3cc2]==0x55);')
# A c7 color miss still permits the bus comparison if guards and ACKs passed.
p.write_text(s.replace('direct_case==40?21u:', 'direct_case==40?28u:').replace('c7: 42','c8: 54'))
