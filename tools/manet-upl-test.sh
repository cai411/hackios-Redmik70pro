#!/bin/bash
# Compile the actual vnode page-in routine with a one-window mock UPL.
set -eu
out=$(mktemp)
trap 'rm -f "$out"' EXIT
{
cat <<'C'
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#include <sys/types.h>
typedef unsigned upl_size_t, upl_offset_t;
typedef uintptr_t vm_offset_t;
typedef int kern_return_t, vnode_t;
typedef void *upl_t;
struct vnop_pagein_args { int a_vp; upl_t a_pl; unsigned a_pl_offset; off_t a_f_offset; size_t a_size; int a_flags; };
struct apfs_inode { int dummy; };
struct apfs_lock_proc { unsigned pagein_calls,pagein_bytes,pagein_ticks; };
struct apfs_mount {
    struct apfs_inode an_ino;
    uint64_t an_size;
    struct { int requests; } am_nx;
    int am_vol, an_cf, am_pagein_calls, am_pagein_ticks, am_pagein_bytes;
};
static struct apfs_mount m;
static struct apfs_lock_proc stats;
#define APFS_VP(v) (&m)
#define APFS_VP_MOUNT(v) (&m)
#define lock_proc(x) (&stats)
#define KERN_NO_SPACE 3
#define KERN_SUCCESS 0
#define VM_PROT_DEFAULT 3
#define UPL_NOCOMMIT 1
#define PAGE_SIZE 16384
#define PAGE_MASK (PAGE_SIZE-1)
#define PAGE_MASK_64 PAGE_MASK
#define MIN(x,y) ((x)<(y)?(x):(y))
#define os_atomic_inc(x,o) (++*(x))
#define os_atomic_dec(x,o) (--*(x))
#define os_atomic_inc_orig(x,o) ((*(x))++)
#define os_atomic_add(x,y,o) (*(x)+=(y))
#define apfs_ticks() 0
#define apfs_lock(x) ((void)0)
#define apfs_unlock(x) ((void)0)
#define proc_selfpid() 32
static unsigned char mem[0x80000];
static unsigned active,base,maps,unmaps,commit,abort_count,fail,readerr;
static bool enabled,vec;
static int whole;
static struct vnop_pagein_args a;
#define manet_upl_retry_enabled() enabled
#define vector_upl_is_valid(x) vec
#define upl_get_size(x) sizeof(mem)
#define manet_page_failure(...) ((void)0)
static int map(unsigned b,unsigned n,uintptr_t *addr) {
    assert(!active && n && b+n<=sizeof(mem));
    if (++maps==fail) return 3;
    base=b; active=n; *addr=(uintptr_t)(mem+b); return 0;
}
static int mock_unmap(unsigned b,unsigned n) {
    assert(active && base==b && active==n); unmaps++; active=0; return 0;
}
#define ubc_upl_map(u,d) (whole?whole:map(0,sizeof(mem),d))
#define ubc_upl_map_range(u,b,n,p,d) map(b,n,d)
#define ubc_upl_unmap_range(u,b,n) mock_unmap(b,n)
#define ubc_upl_unmap(u) mock_unmap(0,sizeof(mem))
#define finish(b,n,c) do {assert(!active && (b)==a.a_pl_offset && (n)==a.a_size); c++;} while(0)
#define ubc_upl_commit_range(u,b,n,f) finish(b,n,commit)
#define ubc_upl_abort_range(u,b,n,f) finish(b,n,abort_count)
static int apfs_read_file(void *v,void *i,void *c,uint64_t off,uint8_t *dst,size_t n,size_t *got) {
    assert(dst>=mem+base && dst+n<=mem+base+active && off+n<=m.an_size);
    if (maps==readerr) return EIO;
    *got=MIN(n,12001);
    for(size_t j=0;j<*got;j++) dst[j]=(off+j)%251;
    return 0;
}
C
sed -n '/^apfs_vnop_pagein(struct vnop_pagein_args /,/^}/p' hk/fs/apfs/apfs_vnops.c | sed '1i static int'
cat <<'C'
int main(void) {
    for(int k=0;k<10;k++) {
        a=(struct vnop_pagein_args){1,mem,0x4000,0x1cb8c000,0x70000,k==6?1:0};
        if(k==7) a.a_size=0x44000;
        if(k==8) a.a_pl_offset=0x14000;
        memset(mem,255,sizeof(mem));
        m.an_size=a.a_f_offset+a.a_size-(k==9?80000:319);
        maps=unmaps=commit=abort_count=0;
        enabled=k!=1; vec=k==5; whole=k==0?0:3;
        fail=k==3?3:0; readerr=k==4?2:0;
        int e=apfs_vnop_pagein(&a);
        assert(!active && !m.am_nx.requests);
        if(k==1 || k==3 || k==4 || k==5 || k==8) {
            assert(e==(k==4?EIO:ENOMEM) && !commit && abort_count==1);
            assert(unmaps==((k==3||k==4)?2:0)); continue;
        }
        assert(!e && commit==(k!=6) && !abort_count && maps==unmaps);
        assert(maps==(k==0?1:(a.a_size+65535)/65536));
        for(unsigned j=0;j<sizeof(mem);j++) {
            unsigned off=j-a.a_pl_offset;
            uint64_t pos=a.a_f_offset+off;
            assert(mem[j]==(off>=a.a_size?255:pos>=m.an_size?0:pos%251));
        }
    }
    puts("10 page-in scenarios passed");
}
C
} | cc -x c -std=gnu11 -O1 -g -fsanitize=address,undefined -o "$out" -
"$out"
