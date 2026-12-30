"""Resolve current, full-panel CA texture coordinates before the z72 guard."""
from pathlib import Path
def attach(parts):
    def edit(name,old,new):
        k='manet-z'+name+'.inc'
        if parts[k].count(old.encode())!=1:raise ValueError((k,old))
        parts[k]=parts[k].replace(old.encode(),new.encode())
    parts['manet-z73-uv.inc']=Path(__file__).with_name('manet-z73-uv.inc').read_bytes()
    k='41-plane'
    edit(k,'static unsigned c53_job,c53_applied;',"""#include "manet-z73-uv.inc"
static unsigned c53_job,c53_applied;""")
    edit(k,'unsigned sid,unsigned serial,unsigned token){','unsigned sid,unsigned serial,unsigned token,const struct c73_plan *map){')
    edit(k,'    uint64_t start=c23_time();',"""    c73_mapped=0;
    if(map && (!full || !c73_map(map)))goto skip;
    uint64_t start=c23_time();""")
    edit(k,'        memcpy(c23_src+o,(const void *)(src+(y+top-y0)*pitch+4*(l-x)),4*rw);',
         """        if(map)c73_fill(c23_src+o,src,pitch,y);
        else memcpy(c23_src+o,(const void *)(src+(y+top-y0)*pitch+4*(l-x)),4*rw);""")
    edit('53-operand','0,0,c40_token);','0,0,c40_token,NULL);')
    key='manet-z41-plane.inc'
    src=parts[key].decode()
    a=src.index('    if(!(v[0].x>=-828')
    b=src.index('    ZB_ADD(c41_geom);',a)
    block=src[a:b]
    # Use the original integer crop path for partial, shifted and clipped jobs.
    block=block.replace('    int clip[4];memcpy(clip,state+0x110,16);\n','')
    block=block.replace('int x=(int)v[0].x,y0=','x=(int)v[0].x;y0=').replace('int l=x>','l=x>').replace(',top=y0>', ';top=y0>')
    block=block.replace('unsigned rw=r-l,rh=bottom-top,rp=', 'rw=r-l;rh=bottom-top;rp=')
    parts[key]=(src[:a]+"""    int clip[4];memcpy(clip,state+0x110,16);
    int x=0,y0=0,l=0,top=0;
    unsigned rw=828,rh=1792,rp=832;
    struct c73_plan plan;
    int projected=panel && !clip[0] && !clip[1] && clip[2]==828 && clip[3]==1792 &&
        c73_project(v,sw,&plan);
    if(!projected){
"""+''.join('    '+line for line in block.splitlines(True))+'    }\n'+src[b:]).encode()
    edit(k,'rw,rh,rp,sid,serial,0);','rw,rh,rp,sid,serial,0,projected?&plan:NULL);')
    edit(k,'    memcpy(dst,c23_dst+i,4*n);',"""    if(c72_on){
        c73_over+=n;
        if(c23_overlap(fg+lo,bg+lo,n))c73_mix_used++;
    }
    memcpy(dst,c23_dst+i,4*n);""")
    edit(k,'    memcpy(d,result,n*4);c44_mark(off,n);used=1;',
         '    memcpy(d,result,n*4);c44_mark(off,n);used=1;if(c72_on)c73_copy+=n;')
    edit(k,'static void c41_dump(void){','static void c41_dump(void){\n    c73_dump();')
    # Preserve the exact sampler fallback, including non-affine or out-of-range spans.
    edit('46-nearest',"""    if(u>>16!=x || v>>16!=y || (u+du*(n-1))>>16!=x+n-1 ||
       (v+dv*(n-1))>>16!=y)goto unlock;
    ZB_ADD(c46_same);
    const uint32_t *result=c23_dst+off/4;
    if(memcmp(result,(const void *)(c44_source+y*c44_stride+4*x),4*n))goto unlock;""",
    """    const uint32_t *result=c23_dst+off/4;
    if(c73_mapped && c72_on){
        for(unsigned i=0;i<n;i++){
            if(((u+du*i)>>16)!=c73_col[x+i] || ((v+dv*i)>>16)!=c73_row[y]){
                c73_step_miss++;goto unlock;
            }
        }
        const uint32_t *line=(const uint32_t *)(c44_source+c73_row[y]*c44_stride);
        for(unsigned i=0;i<n;i++)if(result[i]!=line[c73_col[x+i]]){c73_value_miss++;goto unlock;}
    }else{
        if(u>>16!=x || v>>16!=y || (u+du*(n-1))>>16!=x+n-1 ||
           (v+dv*(n-1))>>16!=y){c73_step_miss++;goto unlock;}
        if(memcmp(result,(const void *)(c44_source+y*c44_stride+4*x),4*n)){c73_value_miss++;goto unlock;}
    }
    if(c72_on)c73_copy+=n;
    ZB_ADD(c46_same);""")
    edit('40-context',"""    int job=learned && c53_submit();
    if(!job && blend)job=c41_begin(state,vertices,n);""",
         """    int panel=blend && c24_word(state+32)==828 && c24_word(state+36)==1792;
    int job=panel && c41_begin(state,vertices,n);
    if(!job && learned)job=c53_submit();
    if(!job && blend && !panel)job=c41_begin(state,vertices,n);""")
    return parts
