"""Check actual emitted row capture against synthetic inputs with independent answers."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from manet_var53c37z2_display import C, widen, strong
from manet_var53c37z2_log import scanline
from test_manet_var53c37z2_log import S

class Wide(unittest.TestCase):
    def test_layout(self):
        s=S.replace('seq=64','seq=8100').replace('calls=100','calls=9000')
        self.assertFalse(scanline(s)['verified'])
        s+='manet-z2: source w=440 h=228 stride=448 packed=1 x0=128 y0=64 x1=70021 y1=50\nmanet-z2: filter full=8200 flat=7800 invalid=0\n'
        self.assertTrue(scanline(s)['verified'])
        self.assertTrue(scanline(s+'manet-z2: range span=152 levels=77\n')['interpolated_multilevel'])
        self.assertFalse(scanline(s+'manet-z2: range span=1 levels=2\n')['verified'])
        for a,b in [('packed=1','packed=0'),('stride=448','stride=132'),('x0=128','x0=130000')]:
            self.assertFalse(scanline(s.replace(a,b))['verified'])

    @unittest.skipIf(os.name=='nt','Run with GCC and Clang under WSL')
    def test_native(self):
        self.compile_native(False)
        self.compile_native(True)

    def compile_native(self, ranked):
        # No addresses or code from the device: compile the capture function with
        # a synthetic SamplerData and a synchronous test dispatch target.
        s=C+"""if(seq<=4096)z2_capture
    say("manet-z2: done calls="""
        s=widen(s).split('if(seq<=262144)z2_capture')[0]
        if ranked:
            s=strong('static void manet_y1_touch(unsigned, unsigned);\n'+s+
                'static unsigned y1_armed,y1_ups,y1_stop,y1_dumped;\n            if (ups >= 4)\n                manet_y1_dump(NULL);')
            s=s.split('static unsigned y1_armed')[0]
        s=s[:s.index('    struct z2_desc d=')]+'''    (void)arg; z2_state=3;
}
'''+s[s.index('static uint32_t z2_coord'):]
        # ARM-only reciprocal estimate isn't exercised by these linear rows.
        a=s.index('__asm__(')
        s=s[:a]+'b=1.f/sqrtf(b);'+s[s.index('\n',a):]
        s=r"""
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "manet-var53c37z2-row.h"
#define say printf
#define dispatch_async_f(q,a,f) f(a)
"""+s+r"""
static uint8_t mask[512*176];
static void run(unsigned width) {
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
    uint32_t q[]={98304,65536,163840,0};
    memcpy(sd+52,q,16);
    uint32_t dst[256]={0};
    for(unsigned y=0;y<176;y++)for(unsigned x=0;x<width;x++)
        mask[y*512+x]=x<132?x+4*y:0;
    z2_state=0;
    z2_capture(sd,256,dst,1);
    assert(!z2_state);
    for(unsigned i=0;i<256;i++){
        // x=i/2+0.25, y=0.75, expected=round(x+3)
        dst[i]=(3+(i+1)/2)*0x01010101u;
    }
    z2_capture(sd,256,dst,8192);
    assert(z2_state==3);
    for(unsigned i=0;i<256;i++){
        unsigned uv=z2_data.uv[i];
        assert(z2_valid(uv));
        assert(z2_model(z2_data.mask,uv)==dst[i] && dst[i]==z2_data.native[i]);
        assert((uv&255)==64+(i%2)*128 && ((uv>>16)&255)==192);
    }
}
int main(void){
    run(230); run(440);
}
"""
        if ranked:
            s=s.replace('    z2_state=0;', '    z2_best=0;z2_state=0;')
            s=s.replace('    assert(z2_state==3);', '''    assert(z2_state==0 && z2_best==128);
    uint32_t weak[256]={1};
    z2_capture(sd,256,weak,8193);
    z2_flush(NULL);
    assert(z2_state==3 && z2_choice.seq==8192);
    assert(!memcmp(&z2_selected,&z2_data,sizeof(z2_data)));''')
        with tempfile.TemporaryDirectory() as d:
            for cc in ('gcc','clang-21'):
                exe=Path(d)/cc
                subprocess.run([cc,'-O2','-I',str(Path(__file__).parent),'-x','c','-','-lm','-o',str(exe)],input=s,text=True,check=True)
                subprocess.run([str(exe)],check=True)
