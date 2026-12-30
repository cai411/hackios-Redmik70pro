"""Run four ordered full-screen transparent layers through the compiled client fixture."""
from pathlib import Path
path=Path(__file__).with_name('manet-z73-integration.py')
src=path.read_text()
def edit(old,new):
    global src
    if src.count(old)!=1:raise ValueError(old)
    src=src.replace(old,new)
edit("ca23_done==20", "ca23_done==23")
edit("c23_sent==20","c23_sent==23")
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r"""
    assert(!c41_consume(bottom,bottom,top,828));
    struct c73_plan bad73;
    quad[3].w=0;
    assert(c73_quad(quad,sw,&bad73,NULL)==1);quad[3].w=1;
    quad[3].uv[0]=0.003;
    assert(c73_quad(quad,sw,&bad73,NULL)==4);quad[3].uv[0]=0;
    quad[2].x+=1;
    assert(c73_quad(quad,sw,&bad73,NULL)==3);quad[2].x-=1;
    assert(!c73_axis(0,828,0,1.02,828,&bad73,0));
    assert(!c73_axis(0,828,0,__builtin_nanf(""),828,&bad73,0));
    for(unsigned k=1;k<4;k++){
        unsigned before=c70_last;
        for(unsigned y=0;y<1792;y++)for(unsigned x=0;x<828;x++){
            unsigned i=840*y+x;
            unsigned alpha=1+(17*x+31*y+47*k)%254;
            top[i]=(alpha<<24)|((alpha/2)<<(8*(k-1)));

        }
        struct c40_vertex proj[4];memcpy(proj,quad,sizeof(proj));
        float m[4]={1,1,0,0};
        if(k==1){
            for(unsigned j=0;j<4;j++){proj[j].x+=0.25f;proj[j].y-=0.125f;}
            m[0]=1.00000012f;m[3]=0.00000001f;
        }else if(k==2){m[0]=m[1]=-1;m[2]=m[3]=1;}
        else {m[0]=m[1]=0.5f;m[2]=m[3]=0.25f;}
        memcpy(sw+0x60,m,16);
        assert(c41_begin(state,proj,4) && !c52_partial && !c53_job);
        assert(c73_mapped==(k!=1));
        assert(c70_last==before+1);
        for(unsigned y=0;y<1792;y++){
            uint32_t fg73[828];
            unsigned sy=k==1?y:k==2?1791-y:448+y/2;
            for(unsigned x=0;x<828;x++){
                unsigned sx=k==1?x:k==2?827-x:207+x/2;
                fg73[x]=top[840*sy+sx];
                expect[y*840+x]=oracle(fg73[x],expect[y*840+x]);
            }
            if(y==27){
                fg73[17]^=1;
                assert(!c41_consume(bottom+y*832,bottom+y*832,fg73,828));
                fg73[17]^=1;
            }
            assert(c41_consume(bottom+y*832,bottom+y*832,fg73,828));
            assert(!memcmp(bottom+y*832,expect+y*840,3312));
        }
        c41_finish();
        assert(c72_whole==k+1 && c72_equal==k+1 && c72_mixed==k+1);
    }
    memcpy(sw+0x60,scale,16);
    assert(c73_resampled==2 && c73_identity==2);
    assert(c73_over==4*828*1792 && c73_mix_used==4*1792);
    puts("PASS subpixel XY, UV rounding, inversion, scaled crop, invalid corner, NaN, stale texel");
    assert(c72_used==4*828*1792 && c70_done==4 && !c70_fallback);
    assert(!c41_begin(state,quad,4) && !c23_gate && c72_skip[11]);
    assert(c72_allowed(0));
    puts("PASS 4 ordered translucent foregrounds over one backdrop, 5935104 pixels, fifth declined, local budget available");
    mapped=0;""")
edit('c41_equal==2 && c52_complete==2 && c41_whole==1 && c52_area==828*1792+807*53',
     'c41_equal==5 && c52_complete==5 && c41_whole==4 && c52_area==4*828*1792+807*53')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
