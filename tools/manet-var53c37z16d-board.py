"""Add a bounded two-span mailbox to a private copy of the pinned z16b tree."""
from pathlib import Path
from hashlib import sha256
import sys

root=Path.home()/'manet-build'
d=Path(sys.argv[1]).resolve()
tools=Path(__file__).resolve().parent
if d!=root/'var53c37z16d-clean/hk/drivers/board': raise ValueError(d)
old=root/'var53c37z16b-clean/hk/drivers/board'
gpu='manet-var53c23-batches.h'
fb='../iokit/MiniIOMobileFramebuffer.cpp'
pins={gpu:'c12a023842cb77db6344baa715dedfca1a51a051029c50e71419912e8347d0bc',
      'input.c':'6e987b94b3086519caf155ff3d37dfea4de15306d06c16a7e374e9121fe332c1',
      fb:'997f49b7b1cd254c0aa264cdd6c938740119e6f853abadb89fa36cfe2d7fa722'}
for k,h in pins.items():
    data=(d/k).read_bytes()
    if data!=(old/k).read_bytes() or sha256(data).hexdigest()!=h: raise ValueError(k)
src={k:(d/k).read_text() for k in pins}
def edit(k,a,b):
    if src[k].count(a)!=1: raise ValueError((k,a))
    src[k]=src[k].replace(a,b)
def between(k,start,stop,b):
    i=src[k].index(start)
    edit(k,src[k][i:src[k].index(stop,i)],b)

row=(tools/'manet-z16d-row.h').read_text().replace(
    '#include "manet-z16b-row.h"',(tools/'manet-z16b-row.h').read_text())+'\n'
marker='/* One contiguous premultiplied BGRA span.'
between('input.c',marker,'typedef unsigned touch_stats37[12];',row+'''extern int manet_zb_send(const struct zd_batch *);
extern int manet_zb_recv(struct zd_reply *);
''')
between('input.c',"    if (cmd==_IOW('H',42,", "    if (cmd==_IOR('H',41,", """    if (cmd==_IOW('H',44,struct zd_batch) || cmd==_IOR('H',45,struct zd_reply)){
        if(!manet_z16_reader())return EPERM;
        unsigned window=__atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE);
        if(cmd==_IOW('H',44,struct zd_batch)){
            if(window!=1)return EPERM;
            return manet_zb_send((const struct zd_batch *)data)?0:EBUSY;
        }
        /* Once the last UP closes input, only an already retired reply
         * remains readable by the original registered touch reader. */
        if(window!=1 && window!=2)return EPERM;
        return manet_zb_recv((struct zd_reply *)data)?0:EAGAIN;
    }
""")
between(gpu,marker,'static unsigned x_jobs;',row+(tools/'manet-z16d-worker.inc').read_text()+'\n')
edit(gpu,'    unsigned frame, sid, ok, done;', '    unsigned frame, sid, ok, done;\n    uint64_t begin,end;')
for suffix in (';', '\n{'):
    key='unsigned manet_v_begin(unsigned frame, unsigned sid, const uint8_t *pixels, unsigned stride)'
    edit(gpu,key+suffix,key[:-1]+', uint64_t begin, uint64_t end)'+suffix)
edit(gpu,'    slot->frame = frame;', '    slot->begin=begin; slot->end=end;\n    slot->frame = frame;')
edit(gpu,'(const uint8_t *)image,3312)==seq);', '(const uint8_t *)image,3312,0,0)==seq);')
edit(gpu,'zb_stage(texture,background);',
     'zb_stage(texture,background,seq,slot->frame,slot->sid,slot->begin,slot->end);')
edit(gpu,'if(layerB)for(unsigned t=0;t<ZB_N;t++)background',
     'if(layerB)for(unsigned t=0;t<zb_out.job.count*ZB_N;t++)background')
edit(fb,'manet_v_begin(unsigned,unsigned,const uint8_t *,unsigned);',
     'manet_v_begin(unsigned,unsigned,const uint8_t *,unsigned,uint64_t,uint64_t);')
edit(fb,'manet_v_begin(job.frame27,job.sid27,job.pixels,job.stride);',
     'manet_v_begin(job.frame27,job.sid27,job.pixels,job.stride,beginL,submittedK);')
for name,body in src.items(): (d/name).write_text(body)
print('z16d: two bounded Sover spans with source intervals, registered reader drain')
