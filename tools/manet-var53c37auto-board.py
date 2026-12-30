"""Test-only queue producer. No taps, buttons or changes to device permissions."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c35c-clean/hk'
for name in ['drivers/board/goodix.c','drivers/iokit/MiniIOMobileFramebuffer.cpp','arch/arm64/kernel/loader_return.c']:
    p=d.parent.parent/name
    assert p.read_bytes()==(base/name).read_bytes()
    s=p.read_text()
    def sub(a,b):
        global s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if name.endswith('loader_return.c'):
        sub('unsigned manet_link27;', 'unsigned manet_link27,manet_reader37;')
        sub('loader_keep_line[loader_keep_line_len] = 0;',r'''loader_keep_line[loader_keep_line_len] = 0;
    const char prefix37[]="manet-c30: hid36 reader=";
    if(!strncmp(loader_keep_line,prefix37,sizeof(prefix37)-1)){
        char v=loader_keep_line[sizeof(prefix37)-1];
        if(v=='0' || v=='1')__atomic_store_n(&manet_reader37,v=='1'?1u:2u,__ATOMIC_RELEASE);
    }''')
    elif name.endswith('cpp'):
        s='extern "C" unsigned manet_phase37,manet_frames37,manet_link27;\n'+s
        k='manet_c21_capture(fSwapsShown + 1, sid, s->pixels(), s->info.bytesPerRow);'
        sub(k,r'''if(__atomic_load_n(&manet_link27,__ATOMIC_ACQUIRE)){
                    unsigned n=__atomic_add_fetch(&manet_frames37,1u,__ATOMIC_RELAXED);
                    unsigned phase=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
                    if(phase && !(n%3)){
                        const uint8_t *src37=(const uint8_t *)s->pixels();
                        unsigned h=2166136261u;
                        for(unsigned y=256;y<1664;y+=48){
                            const uint32_t *row=(const uint32_t *)(src37+(size_t)y*s->info.bytesPerRow);
                            for(unsigned x=32;x<820;x+=32)h=(h^row[x])*16777619u;
                        }
                        IOLog("manet-c30: probe37 phase=%u frame=%u hash=%u at=%llu\n",phase,fSwapsShown+1,h,(unsigned long long)mach_absolute_time());
                    }
                }
                '''+k)
    else:
        sub('static void\nmanet_axis_loop(unsigned duration_ms)',r'''unsigned manet_phase37,manet_frames37;
extern unsigned manet_link27,manet_reader37;
static void
manet_axis_loop(unsigned duration_ms)''')
        sub('unsigned ms = 0, next = 5000, valid = 0, bad = 0;',r'''unsigned ms = 0, next = 5000, valid = 0, bad = 0;
    unsigned enable37=0,arm37=0,seq37=0,step37=0,due37=0,x37=0,y37=0;
    PE_parse_boot_argn("manet_auto",&enable37,sizeof(enable37));''')
        k='manet_input_sample(&s, ms, peaks, ok ? xy : NULL);'
        sub(k,k+r'''
        if(enable37==37 && seq37<3){
            unsigned reader=__atomic_load_n(&manet_reader37,__ATOMIC_ACQUIRE);
            if(s.downs || ms+1500>=duration_ms){
                if(step37)hakios_touch_post(HAKIOS_TOUCH_UP,9,x37,y37);
                printf("manet-c30: auto37 stop=%u step=%u reader=%u ms=%u\n",seq37,step37,reader,ms);
                step37=0;seq37=3;
                __atomic_store_n(&manet_phase37,0,__ATOMIC_RELEASE);
            }else if(!arm37 && reader && __atomic_load_n(&manet_link27,__ATOMIC_ACQUIRE) &&
                     __atomic_load_n(&manet_frames37,__ATOMIC_ACQUIRE)>=12 && ms+18000<duration_ms){
                arm37=ms;due37=ms+2000;
                __atomic_store_n(&manet_phase37,1,__ATOMIC_RELEASE);
                printf("manet-c30: auto37 armed=%u reader=%u\n",ms,reader);
            }else if(arm37 && ms>=due37){
                if(step37==0){
                    __atomic_store_n(&manet_phase37,2+seq37*2,__ATOMIC_RELEASE);
                    x37=seq37==0?32768:seq37==1?53000:12500;
                    y37=seq37==0?64700:34500;
                    hakios_touch_post(HAKIOS_TOUCH_DOWN,9,x37,y37);
                }else if(step37<=24){
                    if(!seq37)y37=64700-2200*step37;
                    else x37=seq37==1?53000-1687*step37:12500+1687*step37;
                    hakios_touch_post(HAKIOS_TOUCH_MOVE,9,x37,y37);
                    __atomic_fetch_add(&manet_moves35,1u,__ATOMIC_RELEASE);
                }else{
                    hakios_touch_post(HAKIOS_TOUCH_UP,9,x37,y37);
                    printf("manet-c30: auto37 up=%u ms=%u count=26\n",seq37,ms);
                    __atomic_store_n(&manet_phase37,3+seq37*2,__ATOMIC_RELEASE);
                    seq37++;step37=0;due37=ms+2200;
                    continue;
                }
                step37++;due37=ms+(seq37?30:60);
            }
        }else if(seq37==3 && ms>=due37)__atomic_store_n(&manet_phase37,0,__ATOMIC_RELEASE);''')
        sub('manet_lift(&s, ms, false);\n\tprintf("goodix: observed', 'if(step37)hakios_touch_post(HAKIOS_TOUCH_UP,9,x37,y37);\n\tmanet_lift(&s, ms, false);\n\tprintf("goodix: observed')
    p.write_text(s)
