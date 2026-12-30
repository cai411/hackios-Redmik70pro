"""The first-slot reservation expires even under continuous 621-wide traffic."""
from pathlib import Path
p=Path(__file__).with_name('manet-z109-dual-test.py')
src=p.read_text().split('# Start again')[0]
anchor='''            if(s){
                assert(c97_hold'''
assert src.count(anchor)==1
src=src.replace(anchor,'''            if(!s){
                assert(!c78_sample(1,reference78,desc,621,out,0) && !pending && c106_wait);
                uint64_t deadline=c106_wait+100000;
                stamp=deadline-1000;
                assert(!c78_sample(1,reference78,desc,621,out,0) && !pending && c106_defer>=2);
                stamp=deadline;
            }
'''+anchor)
src=src.replace('stamp+=500000;c76_held=4;', 'stamp+=500000;c56_phase=4;c76_held=4;')
src=src.replace('        c76_held=0;', '''        assert(c106_age>=100000 && c106_age<100200 && !c106_selected && c97.paired==1);
        c76_held=0;c56_phase=0;''')
src=src.replace('621 same geometry alternates both GPU strips, rejects stale rows and decoy width',
                '100ms preference expires, both original GPU bands verified after fallback')
exec(compile(src,str(p),'exec'),dict(__file__=str(p)))
