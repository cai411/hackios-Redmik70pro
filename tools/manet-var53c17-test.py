from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s='static unsigned stop_fault;\n'+p.read_text()
s=s.replace('&& !s[0x800/4]);','&& (!s[0x800/4] || (!v && f_bus[0]==2 && f_sync==2)));')
s=s.replace('if(r==f_bus)assert(v==0);','''if(r==f_bus && v){
        assert(warm_mock && sleep_calls==4 && g[0x16000/4]==1 && submits==69);
        if(stop_fault==1){f_bus[0]=v;f_bus[1]=3;return;}
        if(stop_fault==2 && v==1){f_bus[0]=1;f_bus[1]=0;return;}
        if(stop_fault==3 && v==2){f_bus[0]=2;f_bus[1]=1;return;}
    }
    if(f_released==2 && r==s+0xc04/4 && stop_fault==4)return;
    if(f_released==2 && r==bank_words+0x7f0/4 && stop_fault==5)bank_words[0x7f4/4]=1;
    if(f_released==2 && r==c+0x7f0/4 && stop_fault==6)c[0x7f4/4]=1;
    if(f_released==2 && r==c && stop_fault==7)return;
    if(f_released==2 && r==f_bus && !v && stop_fault==8)return;
    if(r==f_bus && !v && stop_fault==1){f_bus[0]=0;f_bus[1]=3;return;}''')
s=s.replace('if(f_released && r==s+0xc14/4)assert(v==2);','if(f_released==2 && r==s+0xc14/4)assert(v==0x20000 && f_bus[0]==2 && s[0xc00/4]==v && s[0xc04/4]==v);')
p.write_text(s)
p=d/'manet-var53b5f-cases.h'
s=p.read_text().replace('run<=79;run++){','''run<=87;run++){
        stop_fault=run>79?run-79:0;''').replace('warm_fault=run>74?', 'warm_fault=!stop_fault && run>74?').replace('run<=64 || warm_fault?', 'run<=64 || warm_fault || stop_fault?')
s=s.replace('assert(!a.removed && !a.drained);','''if(stop_fault){
            assert(!a.removed && a.drained==(stop_fault>=4));
            assert(c17_cleared==(stop_fault==8?3u:0u));
            if(stop_fault<=3)assert(!s[0xc00/4] && !s[0xc04/4] && s[0xc14/4]==2);
            goto restore_case;
        }
        assert(a.removed==(run==0) && a.drained==(run==0));
        if(!run)assert(c17_cleared==3 && f_sync==2 && !bank_words[0] &&
            !bank_words[0x2000/4] && !f_bus[0] && s[0xc14/4]==0x20000);''')
s=s.replace('&& !s[0xc04/4] && s[0x804/4]', '&& s[0xc04/4]==(run?0:0x20000) && s[0x804/4]')
p.write_text(s.replace('c16a: 80','c17: 88'))
