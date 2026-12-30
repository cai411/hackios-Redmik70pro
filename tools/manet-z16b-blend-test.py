"""Run from Kali with python3 -B tools/manet-z16b-blend-test.py.

Compile the real NEON header for arm64e. On x86, execute that same header
against a scalar model of just the intrinsics it uses, with ASan and UBSan.
No device, SDK, or external simulator is required.
"""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


TOOLS = Path(__file__).resolve().parent
WRAPPER = r'''
#include "manet-z16b-blend.h"
void over(const uint8_t *t, const uint8_t *b, uint8_t *d, unsigned w) {
    z16b_over(t,b,d,w);
}
'''

# The shim lives only in a temporary host include directory. Cross-compilation
# does not see it. The test oracle below uses division, not the NEON shifts.
SHIM = r'''
#include <stdint.h>
#include <string.h>
typedef uint8_t uint8x16_t __attribute__((vector_size(16)));
typedef uint8_t uint8x8_t __attribute__((vector_size(8)));
typedef uint16_t uint16x8_t __attribute__((vector_size(16)));
typedef struct { uint8x16_t val[4]; } uint8x16x4_t;
#define ROW(i,n) for (unsigned i=0; i<(n); ++i)
static uint8x16x4_t vld4q_u8(const uint8_t *p) {
    uint8x16x4_t x;
    ROW(i,16) ROW(c,4) x.val[c][i]=p[4*i+c];
    return x;
}
static void vst4q_u8(uint8_t *p, uint8x16x4_t x) {
    ROW(i,16) ROW(c,4) p[4*i+c]=x.val[c][i];
}
static uint8x16x4_t vld1q_u8_x4(const uint8_t *p) {
    uint8x16x4_t x; memcpy(&x,p,64); return x;
}
static void vst1q_u8_x4(uint8_t *p, uint8x16x4_t x) { memcpy(p,&x,64); }
static uint8x16_t vld1q_u8(const uint8_t *p) {
    uint8x16_t x; memcpy(&x,p,16); return x;
}
static void vst1q_u8(uint8_t *p, uint8x16_t x) { memcpy(p,&x,16); }
static uint8_t vminvq_u8(uint8x16_t x) {
    uint8_t m=255; ROW(i,16) if (x[i]<m) m=x[i]; return m;
}
static uint8_t vmaxvq_u8(uint8x16_t x) {
    uint8_t m=0; ROW(i,16) if (x[i]>m) m=x[i]; return m;
}
static uint8x16_t vorrq_u8(uint8x16_t a,uint8x16_t b) { return a|b; }
static uint8x16_t vmvnq_u8(uint8x16_t a) { return ~a; }
static uint8x16_t vqtbl1q_u8(uint8x16_t a,uint8x16_t k) {
    uint8x16_t r; ROW(i,16) r[i]=k[i]<16?a[k[i]]:0; return r;
}
static uint8x8_t vget_low_u8(uint8x16_t a) {
    uint8x8_t r; ROW(i,8) r[i]=a[i]; return r;
}
static uint16x8_t vmull_u8(uint8x8_t a,uint8x8_t b) {
    uint16x8_t r; ROW(i,8) r[i]=a[i]*b[i]; return r;
}
static uint16x8_t vmull_high_u8(uint8x16_t a,uint8x16_t b) {
    uint16x8_t r; ROW(i,8) r[i]=a[i+8]*b[i+8]; return r;
}
static uint16x8_t vrsraq_n_u16(uint16x8_t a,uint16x8_t b,unsigned n) {
    ROW(i,8) a[i]+=(b[i]+(1u<<(n-1)))>>n;
    return a;
}
static uint8x8_t vrshrn_n_u16(uint16x8_t a,unsigned n) {
    uint8x8_t r; ROW(i,8) r[i]=(a[i]+(1u<<(n-1)))>>n; return r;
}
static uint8x16_t vrshrn_high_n_u16(uint8x8_t lo,uint16x8_t a,unsigned n) {
    uint8x8_t hi=vrshrn_n_u16(a,n);
    uint8x16_t r;
    ROW(i,8) { r[i]=lo[i]; r[i+8]=hi[i]; }
    return r;
}
static uint8x16_t vqaddq_u8(uint8x16_t a,uint8x16_t b) {
    ROW(i,16) { unsigned s=a[i]+b[i]; a[i]=s>255?255:s; }
    return a;
}
'''

TEST = r'''
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "manet-z16b-blend.h"

static unsigned seed=0xb16b00b5u, cases;
static uint8_t rnd(void) {
    seed=1664525u*seed+1013904223u;
    return (uint8_t)(seed>>24);
}
static void check(unsigned w,unsigned mode,unsigned alias,unsigned pad) {
    unsigned offsets[3]={pad%16,(pad*5)%16,(pad*11)%16};
    size_t size[3];
    uint8_t *x[3], *ref[3];
    unsigned bg=(alias>=3?0:1), out=(alias==1||alias==4?0:alias==2?1:2);
    for (unsigned j=0;j<3;j++) {
        size[j]=offsets[j]+4*w+(pad>=16?23:0);
        x[j]=malloc(size[j]); ref[j]=malloc(size[j]);
        if (!x[j]||!ref[j]) abort();
        memset(x[j],0xa5+j,size[j]);
    }
    uint8_t *t=x[0]+offsets[0], *b=x[1]+offsets[1];
    for (unsigned i=0;i<w;i++) {
        uint8_t *p=t+i*4, *q=b+i*4;
        for (unsigned c=0;c<4;c++) { p[c]=rnd(); q[c]=rnd(); }
        if (mode==0) memset(p,0,4);
        if (mode==1) p[3]=255;
        if (mode==2) p[3]=0; /* malformed transparent pixels must saturate */
        if (mode==3) for (unsigned c=0;c<3;c++) {
            p[c]%=p[3]+1u; q[c]%=q[3]+1u;
        }
        if (mode==4) { p[0]=0; p[3]=i>>8; q[0]=(uint8_t)i; }
        if (mode==5) { p[3]=(i%16)==15?1:255; }
    }
    for (unsigned j=0;j<3;j++) memcpy(ref[j],x[j],size[j]);
    b=x[bg]+offsets[bg];
    uint8_t *want=ref[out]+offsets[out];
    for (unsigned i=0;i<w;i++) for (unsigned c=0;c<4;c++) {
        unsigned k=i*4+c;
        unsigned v=t[k]+(b[k]*(255u-t[i*4+3])+127u)/255u;
        want[k]=v>255?255:v;
    }
    z16b_over(t,b,x[out]+offsets[out],w);
    for (unsigned j=0;j<3;j++) {
        if (memcmp(x[j],ref[j],size[j])) {
            fprintf(stderr,"mismatch width=%u mode=%u alias=%u pad=%u buffer=%u\n",
                    w,mode,alias,pad,j);
            abort();
        }
        free(x[j]); free(ref[j]);
    }
    ++cases;
}
int main(void) {
    const unsigned widths[]={79,80,81,127,128,129,255,256,257,384,827,828,829,1440,1792};
    z16b_over(NULL,NULL,NULL,0);
    for (unsigned a=0;a<5;a++) {
        check(65536,4,a,0);
        for (unsigned mode=0;mode<=6;mode++) {
            for (unsigned w=1;w<=65;w++) check(w,mode,a,w%32);
            for (unsigned i=0;i<sizeof(widths)/sizeof(*widths);i++)
                check(widths[i],mode,a,rnd()%32);
        }
    }
    for (unsigned i=0;i<4096;i++) {
        unsigned w=1u+8u*rnd()+rnd()%8;
        unsigned mode=rnd()&1?3:6;
        unsigned a=rnd()%5;
        check(w,mode,a,rnd()%32);
    }
    printf("%u rows OK: 65536 alpha/background pairs, premultiplied and "
           "malformed, exact aliases, alignment, guards, tails\n",cases);
    return 0;
}
'''


def main():
    clang = shutil.which("clang-21") or "clang"
    for opt in ("-Oz", "-O3"):
        cmd = [clang, "-target", "arm64e-apple-ios27.2", opt, "-ffreestanding",
               "-Wall", "-Wextra", "-Werror", "-I", str(TOOLS), "-x", "c",
               "-S", "-o", "-", "-"]
        asm = subprocess.run(cmd, input=WRAPPER, text=True, capture_output=True)
        if asm.returncode:
            raise RuntimeError(asm.stderr)
        for mnemonic in ("ld4", "st4", "umull", "uqadd", "tbl"):
            if not re.search(r"\b" + mnemonic + r"\b", asm.stdout):
                raise RuntimeError(f"missing {mnemonic} in {opt} assembly")
        print(f"arm64e {opt} NEON cross-compile OK", flush=True)
    with tempfile.TemporaryDirectory(prefix="manet-z16b-") as directory:
        tmp = Path(directory)
        (tmp / "arm_neon.h").write_text(SHIM)
        for cc in ("gcc", clang):
            exe = tmp / Path(cc).name
            cmd = [cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                   "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                   "-fno-omit-frame-pointer", "-no-pie", "-I", str(tmp),
                   "-I", str(TOOLS), "-x", "c", "-", "-o", str(exe)]
            subprocess.run(cmd, input=TEST, text=True, check=True)
            print(f"{cc} ASan/UBSan scalar NEON model", flush=True)
            subprocess.run([exe], check=True)


if __name__ == "__main__":
    main()
