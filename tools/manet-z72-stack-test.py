"""Run four ordered full-screen transparent layers through the compiled client fixture."""
from pathlib import Path
path=Path(__file__).with_name('manet-z72-integration.py')
src=path.read_text()
def edit(old,new):
    global src
    if src.count(old)!=1:raise ValueError(old)
    src=src.replace(old,new)
edit("ca23_done==20", "ca23_done==23")
edit("c23_sent==20","c23_sent==23")
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r"""
    assert(!c41_consume(bottom,bottom,top,828));
    for(unsigned k=1;k<4;k++){
        unsigned before=c70_last;
        for(unsigned y=0;y<1792;y++)for(unsigned x=0;x<828;x++){
            unsigned i=840*y+x;
            unsigned alpha=1+(17*x+31*y+47*k)%254;
            top[i]=(alpha<<24)|((alpha/2)<<(8*(k-1)));
            expect[i]=oracle(top[i],expect[i]);
        }
        assert(c41_begin(state,quad,4) && !c52_partial && !c53_job);
        assert(c70_last==before+1);
        for(unsigned y=0;y<1792;y++){
            assert(c41_consume(bottom+y*832,bottom+y*832,top+y*840,828));
            assert(!memcmp(bottom+y*832,expect+y*840,3312));
        }
        c41_finish();
        assert(c72_whole==k+1 && c72_equal==k+1 && c72_mixed==k+1);
    }
    assert(c72_used==4*828*1792 && c70_done==4 && !c70_fallback);
    assert(!c41_begin(state,quad,4) && !c23_gate && c72_skip[11]);
    assert(c72_allowed(0));
    puts("PASS 4 ordered translucent foregrounds over one backdrop, 5935104 pixels, fifth declined, local budget available");
    mapped=0;""")
edit('c41_equal==2 && c52_complete==2 && c41_whole==1 && c52_area==828*1792+807*53',
     'c41_equal==5 && c52_complete==5 && c41_whole==4 && c52_area==4*828*1792+807*53')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
