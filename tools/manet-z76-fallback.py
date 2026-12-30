"""Replay z73's actual CA vertices over independent synthetic premultiplied pixels."""
from pathlib import Path
import json
path=Path(__file__).with_name('manet-z76-integration.py')
src=path.read_text()
data=json.loads((path.parents[1]/'dist/z73-comparison.json').read_text(encoding='utf8'))['z73']['uv73']
assert not data['errors'] and len(data['quads'])==4
rows=[]
for q in data['quads'].values():
    assert q['mode']==3
    rows.append('{'+','.join('{.x=%s,.y=%s,.w=%s,.uv={%s,%s}}'%tuple(x['xyw']+x['raw']) for x in q['vertices'].values())+'}')
mat=','.join(str(x) for x in data['quads']['0']['transform'])
assert all(q['transform']==data['quads']['0']['transform'] for q in data['quads'].values())
def edit(old,new):
    global src
    if src.count(old)!=1:raise ValueError(old)
    src=src.replace(old,new)
edit("ca23_done==20", "ca23_done==21")
edit("c23_sent==20","c23_sent==21")
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r"""
    assert(!c41_consume(bottom,bottom,top,828));
    struct c40_vertex tiles[4][4]={ROWS74};
    float tilemat[]={MAT74};memcpy(sw+0x60,tilemat,16);sw[16]=3;
    unsigned was=c40_token;
    uint32_t holes[9][268];
    for(unsigned y=0;y<9;y++)memcpy(holes[y],bottom+832*(1741+y)+280,268*4);
    for(unsigned j=0;j<1;j++){
        c40_token=163+j;
        struct c40_vertex *v=tiles[j];
        unsigned l=v[0].x,t=v[0].y,r=v[2].x,b=v[2].y;
        assert(c41_begin(state,v,4) && c74_n==j+1 && c70_done==(j?2:1));
        assert(!c41_consume(bottom+1741*832+280,bottom+1741*832+280,top+1741*840+280,268));
        for(unsigned y=t;y<b;y++){
            uint32_t *d=bottom+832*y+l,*fg=top+840*y+l;
            if(y==t){
                d[0]^=1;assert(!c41_consume(d,d,fg,r-l));d[0]^=1;
            }
            for(unsigned i=0;i<r-l;i++){
                fast[i]=j?fg[i]:(0x80101010u+(i&31));
                expect[y*840+l+i]=oracle(fast[i],d[i]);
            }
            for(unsigned x=0;x<r-l;x+=207){
                unsigned w=r-l-x>207?207:r-l-x;
                assert(c41_consume(d+x,d+x,fast+x,w));
                memset(fast+x,0x4a,4*w);
            }
        }
        assert(!c41_consume(bottom,bottom,top,828));
        assert(c75_conflict==1 && c75_fallback==4);
        c70_submit=NULL;fault=1;
        c41_finish();
        assert(c23_failed==1 && !c74_saved && !c75_active);
        assert(c75_fallback==1741*4 && !c75_abandon && !c75_success);
        fault=0;c23_failed=0;
        for(unsigned y=t;y<b;y++)
            assert(!memcmp(expect+y*840+l,bottom+y*832+l,(r-l)*4));
    }
    puts("PASS overlap resolves and bad fence replays 6964 spans; no missing or stale writes");
    for(unsigned y=0;y<9;y++)assert(!memcmp(holes[y],bottom+832*(1741+y)+280,268*4));
    c40_token++;
    assert(!c41_begin(state,tiles[3],4) && !c74_saved);
    assert(!c41_begin(state,tiles[2],4));
    c74_saved=1;assert(c74_lock());assert(!c74_saved);ZB_SET(c23_gate,0);
    memcpy(sw+0x60,scale,16);sw[16]=0;c40_token=was;
    puts("PASS no tile reuse after failed submission");
    mapped=0;""".replace('ROWS74',','.join(rows)).replace('MAT74',mat))
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
