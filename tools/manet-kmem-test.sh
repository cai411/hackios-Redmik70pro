#!/bin/bash
# Exercise the exact failure sampler in 0005-vm.patch on a synthetic, sorted VM map.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp)
trap 'rm -f "$out"' EXIT
{
cat <<'C'
#include <stdio.h>
#include <stdbool.h>
#include <assert.h>
#include <stdint.h>
typedef unsigned long long vm_map_offset_t, vm_map_size_t, vm_size_t;
typedef int vm_map_t, kma_flags_t, kern_return_t;
typedef struct entry { uint64_t vme_start, vme_end; struct entry *vme_next; } *vm_map_entry_t;
struct mach_vm_range { uint64_t min_address,max_address; };
static struct mach_vm_range ranges[] = {{1024,9216},{10240,20480}};
enum { KMEM_RANGE_ID_DATA_PRIVATE, KMEM_RANGE_ID_DATA_SHARED };
enum { KMA_DATA=1, KMA_DATA_SHARED=2, startup_phase=1, STARTUP_SUB_KMEM=1, kernel_map=1 };
static int locked;
static struct entry nodes[65537];
#define TUNABLE(t,n,k,v) t n=v
#define os_atomic_inc(p,order) (++*(p))
#define kmem_range(i) (&ranges[i])
#define mach_vm_range_size(r) ((r)->max_address-(r)->min_address)
#define MAX(a,b) ((a)>(b)?(a):(b))
#define vm_map_to_entry(m) NULL
#define vm_map_ilk_lock(m) assert(!locked++)
#define vm_map_ilk_unlock(m) assert(!--locked)
#define vm_map_store_lookup_entry(m,c,next) nodes
#define printf(...) do {assert(!locked); fprintf(stdout,__VA_ARGS__);} while(0)
C
sed -n '/^+static TUNABLE(int, manet_kmem_trace/,/^+}$/s/^+//p' hk/kernel/patches/0005-vm.patch
cat <<'C'
int main(void) {
    nodes[0]=(struct entry){0,2048,&nodes[1]};
    nodes[1]=(struct entry){4096,5120,&nodes[2]};
    nodes[2]=(struct entry){8192,10240,NULL};
    manet_kmem_failed(1,4096,KMA_DATA,23,3,true);
    manet_kmem_trace=1;
    manet_kmem_failed(2,4096,KMA_DATA,23,3,true);
    manet_kmem_failed(1,4096,KMA_DATA,23,3,true);
    nodes[0]=(struct entry){12288,14336,NULL};
    manet_kmem_failed(1,8192,KMA_DATA_SHARED,20,3,true);
    manet_kmem_failed(1,4096,KMA_DATA,23,6,false);
    ranges[0].max_address=1024+65537*16384ULL;
    for(unsigned i=0;i<65537;i++){
        uint64_t start=1024+i*16384ULL;
        nodes[i]=(struct entry){start,start+16384,i<65536?&nodes[i+1]:NULL};
    }
    manet_kmem_failed(1,4096,KMA_DATA,23,3,true);
    assert(!locked);
}
C
} | cc -Wall -Werror -x c -o "$out" -
"$out" | awk '
NR==1 && /private va n=1 .*spanKB=8 freeKB=5 maxKB=3 entries=3 complete=1/ {ok++}
NR==2 && /shared va n=1 .*spanKB=10 freeKB=8 maxKB=6 entries=1 complete=1/ {ok++}
NR==3 && /private pages n=1 .*entries=0 complete=0/ {ok++}
NR==4 && /private va n=2 .*entries=65536 complete=0/ {ok++}
END {if (NR!=4 || ok!=4) exit 1; print "kmem sampler tests passed"}'
