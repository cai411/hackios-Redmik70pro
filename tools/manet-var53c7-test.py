from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('1364u:1375u','1364u:f==17?1884u:f==18?1895u:1895u+67u*(f-18)')
s=s.replace('f>=15?f+14:', 'f>=18?f+16:f>=15?f+14:').replace('f==15 || f==17','f==15 || f==18').replace('1289:1364','1289:1884')
at=s.index('    if(f==16){')
s=s[:at]+'''    if(f==17){
        assert(ring[1365]==0x61049400 && (ring[1364]&32767)==514);
        for(unsigned i=0;i<512;i++)ptr[1280+i]=ring[1367+i];
        if(direct_case==38)ptr[1280]=0;
    }
    if(f>=19){
        unsigned k=f-19,*p=ring+1895+67*k;
        assert(k<=2 && p[14]==(k==2?0x80041u:0u));
        assert(p[16]==p[18] && p[16]==(k==1?0xf03088u:0xf03080u));
        assert(p[54]==0x8000016 && p[55]==0x61048280+4*k && p[57]==0x75070000+k);
        if(direct_case!=39)ptr[160+k]=p[57];
        if(direct_case!=40)for(unsigned i=0;i<512;i++)ptr[1280+i]=0xff000000|(p[24]<<16)|(p[25]<<8)|p[26];
        if(direct_case==41 && k==1)ptr[1792]=1;
    }
'''+s[at:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=33','direct_case<=41').replace('direct_case==33?16u:', 'direct_case==41?20u:direct_case==40?21u:direct_case==39?19u:direct_case==38?17u:direct_case>=34?direct_case-16:direct_case==33?16u:').replace('==7?5u:17u','==7?5u:21u')
p.write_text(s.replace('c6a: 34','c7: 42'))
