"""Exercise the z3 capture window, including right-edge and large texture crops."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from manet_var53c37z2_display import C, strong, widen
from manet_var53c37z3_display import stage


def emitted():
    # Generate the real capture function independently from the APFS build.
    s = widen(C + 'if(seq<=4096)z2_capture\n    say("manet-z2: done calls=')
    s = strong('static void manet_y1_touch(unsigned, unsigned);\n' +
               s.split('if(seq<=262144)z2_capture')[0] +
               'static unsigned y1_armed,y1_ups,y1_stop,y1_dumped;\n'
               '            if (ups >= 4)\n                manet_y1_dump(NULL);')
    return stage(s.split('static unsigned y1_armed')[0])


class Capture(unittest.TestCase):
    def test_no_atlas(self):
        s = emitted()
        self.assertNotIn('if(packed)', s)
        self.assertIn('manet-z3: crop x=%u w=%u', s)
        self.assertEqual(s.count('memcpy(&z2_selected,&z2_data,'), 1)

    @unittest.skipIf(os.name == 'nt', 'Host C compilers run in WSL')
    def test_coords(self):
        s = emitted()
        # Replace device I/O and unused ARM-only radial instruction on host.
        s = (s[:s.index('    struct z2_desc d=')] + '(void)arg; z2_state=3;\n}\n' +
             s[s.index('static uint32_t z2_coord'):])
        a = s.index('__asm__(')
        s = s[:a] + 'b=1.f/sqrtf(b);' + s[s.index('\n', a):]
        s = r'''
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "manet-var53c37z2-row.h"
#define say printf
#define dispatch_async_f(q,a,f) f(a)
''' + s + r'''
static uint8_t mask[512*176];
static void run(unsigned width, unsigned x, unsigned want){
    uint8_t sd[128]={0},info[64]={0};
    uint64_t pitch=512;
    uint32_t limit[]={(width<<16)-1,(176<<16)-1};
    float w[4]={0,0,0,2},dw[4]={0};
    const void *v=info; memcpy(sd,&v,8);
    v=w; memcpy(sd+16,&v,8);
    v=dw; memcpy(sd+24,&v,8);
    v=mask; memcpy(info,&v,8);
    memcpy(info+16,&pitch,8);
    memcpy(info+32,limit,8);
    uint32_t dst[256];
    for(unsigned i=0;i<256;i++)dst[i]=(3+(i+1)/2)*0x01010101u;
    memset(mask,0,sizeof(mask));
    for(unsigned j=0;j<176;j++)for(unsigned i=x;i<width;i++)
        mask[j*pitch+i]=(uint8_t)(i-x+4*j);
    z2_best=z2_state=0;
    /* Reject changing y, reverse x, too narrow, and spans not fitting 230. */
    uint32_t bad[][4]={{98304,65536,163840,1024},{6553600,-2048,163840,0},
                       {98304,128,163840,0},{98304,131072,163840,0}};
    for(unsigned k=0;k<(width>256?4u:3u);k++){
        memcpy(sd+52,bad[k],16);
        z2_capture(sd,256,dst,7);
        assert(!z2_best && !z2_state);
    }
    uint32_t q[]={98304+x*131072,65536,163840,0};
    memcpy(sd+52,q,16);
    z2_capture(sd,256,dst,8);
    assert(z2_choice.crop==want && z2_best==128 && z2_choice.mismatch==0);
    z2_flush(NULL);
    assert(z2_state==3);
    for(unsigned i=0;i<256;i++){
        uint32_t uv=z2_selected.uv[i];
        assert(z2_valid(uv) && (uv&65535)==(x-want)*256+64+i*128 && (uv>>16)==192);
        assert(z2_model(z2_selected.mask,uv)==dst[i] && z2_selected.native[i]==dst[i]);
    }
}
int main(void){
    run(227,0,0); run(230,32,0); run(440,0,0);
    run(440,180,130); run(440,310,210);
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            for cc in ('gcc', 'clang-21'):
                exe = Path(tmp)/cc
                subprocess.run([cc, '-O2', '-I', str(Path(__file__).parent), '-x', 'c',
                                '-', '-lm', '-o', str(exe)], input=s, text=True, check=True)
                subprocess.run([str(exe)], check=True, stdout=subprocess.DEVNULL)
