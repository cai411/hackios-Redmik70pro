"""Bounded metadata for the auto reader's create-virtual-service RPC only."""
from pathlib import Path
import sys
board=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c37g-clean'
p=board/'input.c'
q=Path('xnu27-cc/osfmk/ipc/mach_msg.c')
for x in [p,q]:
    assert x.read_bytes()==(base/x).read_bytes(),x
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('static int touch_reader;',r"""static int touch_reader;
extern void manet_hid37_reader(int pid);
extern void manet_hid37_report(int pid);""")
sub('touch_reader = me;', 'touch_reader = me;\n        if (manet_input_trace) manet_hid37_reader(me);')
sub('touch_reader = 0;', 'touch_reader = 0;\n    manet_hid37_reader(0);')
sub('    if(probe){','    if(probe){\n        manet_hid37_report(pid);')
p.write_text(s)
s=q.read_text()
sub('static mach_msg_return_t\nmach_msg_trap_send(',r"""
/* c37j RAM test. No port names or payloads are retained. */
#include <kern/clock.h>
static int manet_reader_j;
struct manet_rpc_j {
    uint64_t at;
    unsigned pid, id, size, result, nonzero, transport, ready;
};
static struct manet_rpc_j manet_rows_j[32];
static unsigned manet_count_j;
void manet_hid37_reader(int);
void manet_hid37_report(int);
void manet_hid37_reader(int pid)
{
    __atomic_store_n(&manet_reader_j,pid,__ATOMIC_RELEASE);
}
void manet_hid37_report(int pid)
{
    for(unsigned i=0;i<32;i++){
        struct manet_rpc_j *r=&manet_rows_j[i];
        if (__atomic_load_n(&r->ready,__ATOMIC_ACQUIRE)!=1 || r->pid!=(unsigned)pid) continue;
        if (__atomic_exchange_n(&r->ready,2,__ATOMIC_ACQ_REL)!=1) continue;
        printf("manet-c30: rpc37 pid=%d i=%u id=%u size=%u result=%u valid=%u transport=%u at=%llu\n",
            pid,i,r->id,r->size,r->result,r->nonzero,r->transport,(unsigned long long)r->at);
    }
}
static struct manet_rpc_j *
manet_hid37_record(ipc_kmsg_t msg, mach_msg_send_uctx_t *ctx)
{
    int pid=__atomic_load_n(&manet_reader_j,__ATOMIC_ACQUIRE);
    if(pid<=0 || task_pid(current_task())!=pid)return NULL;
    unsigned id=ctx->send_header.msgh_id, size=ctx->send_msg_size;
    bool complex=(ctx->send_header.msgh_bits & MACH_MSGH_BITS_COMPLEX)!=0;
    if(id==70026){
        if(!complex || size!=56 || ctx->send_dsc_count!=1)return NULL;
    }else if(id!=70126 || complex || (size!=36 && size!=44))return NULL;
    unsigned n=__atomic_load_n(&manet_count_j,__ATOMIC_RELAXED);
    do {
        if(n>=32)return NULL;
    }while(!__atomic_compare_exchange_n(&manet_count_j,&n,n+1,false,__ATOMIC_RELAXED,__ATOMIC_RELAXED));
    struct manet_rpc_j *r=&manet_rows_j[n];
    r->pid=(unsigned)pid;r->id=id;r->size=size;r->at=mach_absolute_time();
    if(id==70126){
        /* Simple MIG reply has NDR, RetCode, optional nonzero service ID. */
        const unsigned char *body=ikm_udata_from_header(msg);
        __builtin_memcpy(&r->result,body+8,4);
        if(size==44 && r->result==0){
            uint64_t service=0;
            __builtin_memcpy(&service,body+12,8);
            r->nonzero=service!=0;
        }
    }
    return r;
}
static mach_msg_return_t
mach_msg_trap_send(""")
sub('mr = ipc_kmsg_send(kmsg, options, msg_timeout);',r"""struct manet_rpc_j *row_j=NULL;
    if(send_uctx->send_header.msgh_id==70026 || send_uctx->send_header.msgh_id==70126)
        row_j=manet_hid37_record(kmsg,send_uctx);
    mr = ipc_kmsg_send(kmsg, options, msg_timeout);
    if(row_j){
        row_j->transport=(unsigned)mr;
        __atomic_store_n(&row_j->ready,1,__ATOMIC_RELEASE);
    }""")
import difflib
patch=Path('hk/kernel/patches/0004-mach.patch')
assert patch.read_bytes()==(base/patch).read_bytes()
rel='osfmk/ipc/mach_msg.c'
diff=''.join(difflib.unified_diff(q.read_text().splitlines(True),s.splitlines(True),'a/'+rel,'b/'+rel))
assert diff and rel not in patch.read_text()
with patch.open('a') as f:f.write('\ndiff --git a/'+rel+' b/'+rel+'\n'+diff)
