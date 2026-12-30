from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s='static unsigned remap_fault;\n'+p.read_text()
def edit(old,new):
    global s
    assert old in s,old
    s=s.replace(old,new)
edit('warm_mock?0xa7500002u','warm_mock==2?0xa7500003u:warm_mock?0xa7500002u')
edit('warm_mock?0x80030cu','warm_mock==2?0x90030cu:warm_mock?0x80030cu')
edit('warm_mock && warm_fault==1?', 'warm_mock==2 && remap_fault==5?0x80030c:warm_mock && warm_fault==1?')
edit('(!v && f_bus[0]==2 && f_sync==2)', '(!v && f_bus[0]==2 && (f_sync==2 || f_sync==4)) || (v && f_sync==2 && !f_bus[0] && !bank_words[0x2000/4])')
edit('    if(f_inj==1 && v', '    if(remap_fault==1 && f_sync==2 && v)return;\n    if(f_inj==1 && v')
edit('f_sync==1 && g[0x16000/4]', '(f_sync==1 || f_sync==3) && g[0x16000/4]')
edit('if(sleep_calls==4){','if(sleep_calls==4 || sleep_calls==6){')
edit('warm_mock && sleep_calls==4 &&', 'warm_mock && (sleep_calls==4 || sleep_calls==6) &&')
edit('if(f_released==2 && r==s+0xc14/4)assert', '''if(f_sync==2 && r==bank_words+0x7f0/4 && remap_fault==2)bank_words[0x7f4/4]=1;
    if(f_sync==3 && r==c && v && remap_fault==3)return;
    if(f_sync==3 && r==s+0xc04/4 && !v && remap_fault==4)return;
    if(f_sync==3 && r==s+0xc14/4 && v==2)assert(bank_words[0]==0x27 && !s[0xc00/4] && !s[0xc04/4]);
    if(f_released>=2 && r==s+0xc14/4 && v!=2)assert''')
edit('if(v==2 && sl_case!=9', 'if(v==2 && sleep_calls==4){g[0x26c30/4]=0;g[0x26c34/4]=0;}\n        if(v==2 && sl_case!=9')
edit('assert(!warm_mock && f_bells==7 && commands==1256 && submits==69 && sleep_calls==2);','assert(warm_mock<2 && f_bells==7 && commands==1256 && submits==69 && sleep_calls==2+2*warm_mock);')
edit('warm_mock=1;v_requested','warm_mock++;v_requested')
p.write_text(s)
p=d/'manet-var53b5f-cases.h'
s=p.read_text()
edit('run<=89;run++){','run<=94;run++){\n        remap_fault=run>89?run-89:0;')
edit('stop_fault=run>79?', 'stop_fault=!remap_fault && run>79?')
edit('warm_fault=!stop_fault', 'warm_fault=!remap_fault && !stop_fault')
edit('run<=64 || warm_fault || stop_fault?', 'run<=64 || warm_fault || stop_fault || remap_fault?')
edit('assert(warm_mock==(!direct_case && !sl_case));','''assert(!!warm_mock==(!direct_case && !sl_case));
        if(remap_fault){
            assert(!a.removed && !a.drained && sleep_calls==4);
            assert(f_released==(remap_fault==5?3u:2u));
            if(remap_fault<5)assert(s[0xc14/4]==0x20000 && g[0x16000/4]==1);
            else assert(!submits && !a.ack);
            goto restore_case;
        }''')
edit('if(warm_mock)assert(f_released==2 && sleep_calls==4);','''if(warm_mock){
            if(!stop_fault || stop_fault==9)assert(f_released==3 && sleep_calls==6 && warm_mock==2);
            else assert(f_released==2 && sleep_calls==4);
        }''')
edit('c17_cleared==3 && f_sync==2','c17_cleared==3 && f_sync==4')
edit('sl_case?1u:4u','sl_case?1u:6u')
edit('c17b: 90','c18: 95')
p.write_text(s)
