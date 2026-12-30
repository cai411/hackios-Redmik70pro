"""Exercise the actual sparse store/fetch helpers without an XNU link tree."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "hk/fs/ramfs/ramfs.c").read_text(encoding="utf-8")


def extract(start):
    pos = SOURCE.index(start)
    return SOURCE[pos:SOURCE.index("\n}", pos) + 2] + "\n"


STUBS = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
#define PAGE_SIZE 16384u
#define PAGE_MASK (PAGE_SIZE - 1)
#define bzero(p,n) memset(p,0,n)
#define os_atomic_inc(p,order) (++*(p))
#define os_atomic_dec(p,order) (--*(p))
typedef int kern_return_t;
struct ramfs_mount { uint64_t rm_pages, rm_max_pages, rm_alloc_failures; };
struct ramfs_node {
    struct ramfs_mount *rn_mount;
    uint64_t rn_ino, rn_nslots, rn_nalloc, rn_size;
    void **rn_pages;
};
static int ramfs_pages_in_use, freed, grows;
static void ramfs_page_free(void *p) { assert(p); ++freed; }
static int ramfs_grow_slots(struct ramfs_node *n, uint64_t index, bool wait) {
    ++grows;
    return index < n->rn_nslots ? 0 : (wait ? ENOMEM : ENOSPC);
}
"""

CHECKS = r"""
int main(void) {
    uint8_t zeros[PAGE_SIZE + 2] = {0}, buf[PAGE_SIZE], page[PAGE_SIZE] = {0};
    struct ramfs_mount mount = {.rm_max_pages=1};
    struct ramfs_node n = {.rn_mount=&mount};
    void *spare = NULL, *slots[1] = {NULL};
    for (int wait=0; wait<=1; ++wait) {
        uint64_t off = (100u + wait) * PAGE_SIZE;
        assert(ramfs_store(&n, off, zeros+1, PAGE_SIZE, ramfs_zeros(zeros+1, PAGE_SIZE), &spare, wait)==0);
        assert(n.rn_size==off+PAGE_SIZE && grows==0 && n.rn_nalloc==0);
        memset(buf, 42, sizeof(buf));
        ramfs_fetch(&n, off, buf, sizeof(buf));
        assert(!memcmp(buf, zeros, sizeof(buf)));
    }
    uint64_t size = n.rn_size;
    n.rn_nslots=1; n.rn_pages=slots;
    uint8_t bytes[2] = {7, 8};
    assert(!ramfs_zeros(bytes, 2));
    assert(ramfs_store(&n, 7, bytes, 2, false, &spare, false)==ENOSPC);
    assert(mount.rm_alloc_failures==1 && !mount.rm_pages);
    spare=page;
    assert(!ramfs_store(&n, 7, bytes, 2, false, &spare, true));
    assert(!spare && ramfs_pages_in_use==1 && mount.rm_pages==1);
    assert(!ramfs_store(&n, 7, zeros, 1, true, &spare, true));
    ramfs_fetch(&n, 7, buf, 2);
    assert(buf[0]==0 && buf[1]==8 && !freed);
    assert(!ramfs_store(&n, 8, zeros, 1, true, &spare, false));
    assert(freed==1 && !slots[0] && !n.rn_nalloc && !ramfs_pages_in_use && !mount.rm_pages);
    assert(n.rn_size==size);
    for (int i=0; i<5; ++i) ramfs_slab_failure(RAMFS_KMEM, false, 3);
    ramfs_slab_failure(RAMFS_KMEM, true, 3);
    return 0;
}
"""


class SparseWriteTest(unittest.TestCase):
    def test_bounded_single_pages(self):
        head = STUBS.split("struct ramfs_mount")[0] + r"""
#include <stdlib.h>
#define os_atomic_load(p,o) (*(p))
#define os_atomic_add(p,n,o) (*(p)+=(n))
#define os_atomic_sub(p,n,o) (*(p)-=(n))
#define PAGE_SHIFT 14
#define RAMFS_SLAB_PAGES 128u
#define Z_WAITOK 1
#define Z_NOWAIT 2
#define Z_ZERO 4
typedef unsigned zalloc_flags_t;
typedef uintptr_t vm_offset_t;
static int locked, fail, nodes;
#define lck_mtx_lock(l) do {assert(!locked);locked=1;} while(0)
#define lck_mtx_unlock(l) do {assert(locked);locked=0;} while(0)
#define kalloc_type(t,f) (fail==1 ? NULL : (++nodes,calloc(1,sizeof(t))))
#define kalloc_data(n,f) (fail==2 ? NULL : calloc(1,n))
#define kfree_type(t,p) do {assert(!locked);nodes--;free(p);} while(0)
#define kfree_data(p,n) do {assert(!locked);free(p);} while(0)
#define kmem_free(m,b,n) abort()
#define panic(...) abort()
#define ramfs_slab_of(b,a) NULL
static uint64_t ramfs_slab_bytes;
static uint32_t ramfs_zone_limit, ramfs_nslabs, ramfs_private_count;
static struct ramfs_slab **ramfs_slabs;
"""
        decl = SOURCE[SOURCE.index("static _Atomic uint32_t ramfs_zone_count;"):
                      SOURCE.index("static void *\nramfs_try_one_page(")]
        impl = (extract("struct ramfs_slab {") + ";" + decl +
                extract("static void *\nramfs_try_one_page(") +
                extract("static void\nramfs_page_free("))
        cases = r"""
int main(void) {
    const uint64_t threshold=82ull<<20;
    ramfs_slab_bytes=threshold;
    assert(!ramfs_try_one_page(true));
    ramfs_zone_limit=16385;
    assert(!ramfs_try_one_page(false));
    ramfs_zone_limit=1100;
    assert(!ramfs_try_one_page(true));
    ramfs_zone_active=1;
    for(fail=1;fail<=2;fail++){
        assert(!ramfs_try_one_page(true));
        assert(!ramfs_zone_count && nodes==0 && !locked);
    }
    fail=0;
    void *pages[1100];
    for(int i=0;i<1100;i++){
        pages[i]=ramfs_try_one_page(i%2);
        assert(pages[i] && !locked && ((unsigned char*)pages[i])[42]==0);
        memset(pages[i],1,PAGE_SIZE);
    }
    assert(!ramfs_try_one_page(true) && ramfs_zone_count==1100);
    for(int i=0;i<1100;i++) ramfs_page_free(pages[i]);
    assert(nodes==0 && !locked && ramfs_zone_count==0 && ramfs_slab_bytes==threshold);
}
"""
        with tempfile.TemporaryDirectory(dir=ROOT / "dist") as tmp:
            exe = Path(tmp) / "one.exe"
            subprocess.run(["clang", "-std=c11", "-O2", "-x", "c", "-", "-o", exe],
                           input=(head + impl + cases).encode(), check=True)
            subprocess.run([exe], check=True)

    def test_private_reservation(self):
        reserve = extract("static bool\nramfs_private_reserve(")
        checks = r"""
static _Atomic uint64_t ramfs_slab_bytes;
static _Atomic uint32_t ramfs_private_count;
#define os_atomic_load(p,order) (*(p))
static uint32_t configured;
static int PE_parse_boot_argn(const char *key, uint32_t *out, size_t n) {
    assert(!strcmp(key, "ramfs_private_slabs") && n == sizeof(*out));
    *out = configured;
    return configured != 0;
}
""" + reserve + r"""
int main(void) {
    ramfs_slab_bytes = 96ull << 20;
    assert(!ramfs_private_reserve(true));
    configured = 65;
    assert(!ramfs_private_reserve(true));
    configured = 48;
    assert(!ramfs_private_reserve(false));
    ramfs_slab_bytes--;
    assert(!ramfs_private_reserve(true));
    ramfs_slab_bytes++;
    for (int i=0; i<48; i++) assert(ramfs_private_reserve(true));
    assert(!ramfs_private_reserve(true) && ramfs_private_count == 48);
    ramfs_private_count--;
    assert(ramfs_private_reserve(true) && ramfs_private_count == 48);
}
"""
        with tempfile.TemporaryDirectory(dir=ROOT / "dist") as tmp:
            exe = Path(tmp) / "reserve.exe"
            subprocess.run(["clang", "-std=c11", "-O2", "-x", "c", "-", "-o", exe],
                           input=(STUBS + checks).encode(), check=True)
            subprocess.run([exe], check=True)

    def test_sparse_store(self):
        funcs = "".join(extract(marker) for marker in (
            "enum ramfs_slab_failure {", "static bool\nramfs_zeros(",
            "static int\nramfs_store(", "static void\nramfs_fetch("))
        with tempfile.TemporaryDirectory(dir=ROOT / "dist") as tmp:
            exe = Path(tmp) / "sparse.exe"
            subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-O2",
                            "-x", "c", "-", "-o", exe],
                           input=(STUBS + funcs + CHECKS).encode(), check=True)
            lines = subprocess.check_output([exe], text=True).splitlines()
        self.assertEqual([s for s in lines if "slab failed" in s],
                         [f"ramfs: slab failed stage=kmem wait={w} kr=3 total={n}"
                          for w, n in [(0, 1), (0, 2), (0, 4), (1, 1)]])
        report = runpy.run_path(str(ROOT / "tools/manet-report.py"))["report"]
        result = list(report("\n".join(lines + lines[::-1])))
        self.assertIn("RAMFS slab stage=kmem wait=0 highest logged total=4 kr at that count=3", result)
        self.assertIn("RAMFS slab stage=kmem wait=1 highest logged total=1 kr at that count=3", result)


if __name__ == "__main__":
    unittest.main()
