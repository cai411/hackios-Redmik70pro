from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c15a-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s='static unsigned warm_mock,warm_fault;\n'+p.read_text()
s=s.replace('ring[18]==0xa7500001','ring[18]==(warm_mock?0xa7500002u:0xa7500001u)')
s=s.replace('h[212]==0x10030c','h[212]==(warm_mock?0x80030cu:0x10030cu)')
s=s.replace('f_inj==11 ? 1 : h[212]', 'warm_mock && warm_fault==1?0x10030c:f_inj==11 ? 1 : h[212]')
s=s.replace('if(f_inj!=7)g[0x16070/4]=0x100;', 'if(f_inj!=7 && !(warm_mock && warm_fault==2))g[0x16070/4]=0x100;')
s=s.replace('g[0x16340/4]==1);','(g[0x16340/4]&1));')
s=s.replace('if(direct_case==64 && f==69)','if((direct_case==64 || (warm_mock && warm_fault==3)) && f==69)')
s=s.replace('if(r==g+0x16000/4 && !v){','if(r==g+0x16000/4 && !v){g[0x163b0/4]=0;')
s+='''static void c16_mock_restart(void){
    assert(!warm_mock && f_bells==7 && commands==1256 && submits==69 && sleep_calls==2);
    warm_mock=1;v_requested=v_release=f_bells=commands=submits=0;

}
'''
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('run<=74;run++){','''run<=77;run++){
        warm_mock=0;warm_fault=run>74?run-74:0;''').replace('sl_case=run<=64?0:run-64;', 'sl_case=run<=64 || warm_fault?0:run-64;')
s=s.replace('        f5_finish(&a);','''        f5_finish(&a);
        assert(warm_mock==(!direct_case && !sl_case));
        if(warm_fault){
            assert(!c15_prepared && !c15_retired && sleep_calls==2);
            assert(f_released==2 && submits==(warm_fault==3?69u:0u));
            goto restore_case;
        }
        if(warm_mock)assert(f_released==2 && sleep_calls==4);''')
s=s.replace('sl_case?1u:2u','sl_case?1u:4u').replace('        w->latched=0;masked=mask_before;', 'restore_case: cc[0x905c/4]=1;\n        w->latched=0;masked=mask_before;')
p.write_text(s.replace('c15a: 75','c16: 78'))
