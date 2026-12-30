from pathlib import Path
def attach(parts):
    def edit(name,a,b):
        k='manet-z'+name+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z75-actual.inc']=Path(__file__).with_name('manet-z75-actual.inc').read_bytes()
    k='41-plane'
    edit(k,'static int c53_issue(', '#include "manet-z75-actual.inc"\nstatic int c53_issue(')
    edit(k,'    c23_issue(NULL);',"""    unsigned staged=tile && c40_token && full;
    if(staged){
        memset(c75_rows,0,sizeof(c75_rows));
        c75_start=start;c75_started++;
    }else{
    c23_issue(NULL);""")
    edit(k,'    c72_on=full;',"""    }
    c72_on=full;""")
    edit(k,'    ZB_SET(c41_on,1);','    ZB_SET(c75_active,staged);\n    ZB_SET(c41_on,1);')
    edit(k,'    ZB_ADD(c44_blends);',"""    ZB_ADD(c44_blends);
    if(ZB_GET(c75_active))return c75_capture(dst,bg,fg,n);""")
    edit(k,'    if(!ZB_GET(c41_on) || c53_job || c52_partial)goto end;',
         '    if(!ZB_GET(c41_on) || ZB_GET(c75_active) || c53_job || c52_partial)goto end;')
    edit('46-nearest','if(!ZB_GET(c41_on) || c53_job || c52_partial ||',
         'if(!ZB_GET(c41_on) || ZB_GET(c75_active) || c53_job || c52_partial ||')
    edit(k,'        c74_finish();','        if(!ZB_GET(c75_active) || c75_finish())c74_finish();')
    edit(k,'c73_dump();c74_dump();','c73_dump();c74_dump();c75_dump();')
    return parts
