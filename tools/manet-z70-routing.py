"""Bind the known, synchronized C23 full image pair to NativeMetal once."""
from pathlib import Path
tools=Path(__file__).resolve().parent

def attach(parts):
    def edit(k,old,new):
        if parts[k].count(old.encode())!=1:raise ValueError((k,old))
        parts[k]=parts[k].replace(old.encode(),new.encode())
    parts['manet-z70-live.inc']=(tools/'manet-z70-live.inc').read_bytes()
    k='manet-z23-client.inc'
    edit(k,'static void c23_init(void){','#include "manet-z70-live.inc"\nstatic void c23_init(void){')
    edit(k,"""    c23_src=calloc(3*C23_CAP,sizeof(uint32_t));
    if(!c23_src)return;
    c23_base=c23_src+C23_CAP;c23_dst=c23_base+C23_CAP;""","""    if(c70_submit){
        c23_src=c70_owned[0];c23_base=c70_owned[1];c23_dst=c70_owned[2];
    }else{
        c23_src=calloc(3*C23_CAP,sizeof(uint32_t));
        if(!c23_src)return;
        c23_base=c23_src+C23_CAP;c23_dst=c23_base+C23_CAP;
    }""")
    edit(k,'c23_rc=!c23_window() || ioctl(zd_fd,_IOWR(\'H\',51,struct ca23_req),&r)!=0;',
         """c23_rc=!c23_window() ||
        (!c70_issue(&r) && ioctl(zd_fd,_IOWR('H',51,struct ca23_req),&r)!=0);""")
    edit(k,'    c55_times();',r"""    c55_times();
    say("manet-z70: pair attempts=%u done=%u fallback=%u last=%u\n",
        c70_attempts,c70_done,c70_fallback,c70_last);""")
    # Avoid allocating three desktop surfaces in competition with an active
    # system compositor. Use only the explicit NativeMetal fallback.
    edit('probe25.m','            if(!present || !manet_zf1_queue_ready()){',r"""            if(present && !system){
                typedef uint32_t (*PairCall)(const uint32_t *,const uint32_t *,uint32_t *);
                extern int manet_c70_registration(uint32_t **,PairCall);
                int32_t (*bindImages)(id<MTLCommandQueue>,uint32_t **)=dlsym(h,"manet_z70_bind");
                PairCall submitImages=dlsym(h,"manet_z70_submit");
                uint32_t *images[3]={};
                int status=bindImages && submitImages?bindImages(q,images):-99;
                int registered=!status && manet_c70_registration(images,submitImages);
                log("manet-z70: bind=%d registered=%d\n",status,registered);
            }
            if(!present || !manet_zf1_queue_ready()){""")
    return parts
