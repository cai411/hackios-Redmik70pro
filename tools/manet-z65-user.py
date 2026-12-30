"""Keep z61 scheduling. Sample CA targets and compile a QuartzCore BGRA8 pipeline."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z64-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z65-final-parts'
library=stage/'libhakios26.dylib'
library_pin='8ba3e1b3087955b826bd59bb8ee855d8e4c670c8c28c5949d69260488de22da0'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    # Retain the same prewarm phase and stop at its boundary.
    k='manet-z16f1-ready.inc'
    edit(k,'ZF1_BYTES=1605107','ZF1_BYTES=13352082')
    edit(k,'i<128 && n<ZF1_BYTES','i<1024 && n<ZF1_BYTES')
    # The separate late Vulkan smoke test is not used in this native-only build.
    k='probe25.m'
    anchor=b'extern void manet_z25_report(void);'
    if parts[k].count(anchor)!=1:raise ValueError('probe layout')
    parts[k]=parts[k].split(anchor)[0]+anchor+b'\nvoid z6_probe(Log log){ prior_probe(log); manet_z25_report(); }\n'
    k='manet-z64-targets.inc'
    edit(k,'static void c64_preferences(const char *proc){',r"""
static unsigned c65_early;
static void c65_pref(const char *proc,int initial){
""")
    edit(k,r'    say("manet-z64: proc=%s deep=%d forced=%d\n",proc,deep,forced);',r"""
    if(initial){ZB_SET(c65_early,((unsigned)(deep+3)<<1)|(forced?1u:0u));return;}
    unsigned snapshot=ZB_GET(c65_early);
    int installed=-1;
    int fd=open("/private/var/Managed Preferences/mobile/.GlobalPreferences.plist",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd>=0){
        unsigned char buf[512];
        ssize_t n=read(fd,buf,sizeof(buf));close(fd);
        if(n>0 && n<(ssize_t)sizeof(buf)){
            CFDataRef bytes=CFDataCreate(NULL,buf,n);
            CFPropertyListRef plist=bytes?CFPropertyListCreateWithData(NULL,bytes,kCFPropertyListImmutable,NULL,NULL):NULL;
            if(plist && CFGetTypeID(plist)==CFDictionaryGetTypeID()){
                const void *val=CFDictionaryGetValue((CFDictionaryRef)plist,key);
                if(val && CFGetTypeID(val)==CFBooleanGetTypeID())installed=CFBooleanGetValue((CFBooleanRef)val);
            }
            if(plist)CFRelease(plist);
            if(bytes)CFRelease(bytes);
        }
    }
    say("manet-z65: proc=%s uid=%u installed=%d initial=%d managed=%u\n",
        proc,(unsigned)getuid(),installed,(int)(snapshot>>1)-3,snapshot&1u);
    say("manet-z64: proc=%s deep=%d forced=%d\n",proc,deep,forced);
""")
    edit(k,'static void c64_dump(void){','static void c64_dump(void){\n    c65_pref("bb",0);')
    edit('display.c','    c64_preferences(nameL);','    c65_pref(nameL,1);')
    edit('manet-z60-pacing.inc','    c60_closed=1;','    c60_closed=1;\n    c65_pref("sb",0);')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

