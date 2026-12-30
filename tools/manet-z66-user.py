"""Keep z61 scheduling. Sample CA targets and compile a QuartzCore BGRA8 pipeline."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z65-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z66-final-parts'
library=stage/'libhakios26.dylib'
library_pin='ecc368af42c9ab14cc08d60381bbcfe4ff3a9a9b7aba1999c148ee3169639afb'
discovery_pin='c6805b1e8fbd9a790e97f0ec3a0f00fca98cc4bfbf52a3adff57f1eed7d8c28b'
def inputs():
    parts=prior['inputs']()
    for name in ('manet-z66-discovery.m','manet-z66-system.inc'):
        parts[name]=(tools/name).read_bytes()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    edit('display.c','    c65_pref(nameL,1);',"""    c65_pref(nameL,1);
    if(!strcmp(nameL,"bb")){
        extern void early66(void (*)(const char *,...));
        early66(say);
    }""")
    k='probe25.m'
    edit(k,'static void inspect_native(io_service_t service, Log log) {',
         '#include "manet-z66-system.inc"\nstatic void inspect_native(io_service_t service, Log log, id<MTLDevice> system) {')
    edit(k,'    void *h=dlopen(path,RTLD_NOW|RTLD_LOCAL);',
         '    void *h=dlopen(path,RTLD_NOW|RTLD_LOCAL|(system?RTLD_NOLOAD:0));')
    edit(k,'    NmV2Device *device=NULL;', '    if(!system){\n    NmV2Device *device=NULL;')
    edit(k,'    __weak id weakDev=nil, weakQueue=nil;', '    }\n    __weak id weakDev=nil, weakQueue=nil;')
    edit(k,'id<MTLDevice> d=(id<MTLDevice>)[(id<ManetNativeInit>)',
         'id<MTLDevice> d=system?: (id<MTLDevice>)[(id<ManetNativeInit>)')
    edit(k,'        weakQueue=q;',r"""        weakQueue=q;
        log("manet-c30: queue66 system=%d same=%d matched=%d\n",!!system,
            q && q.device==d,haveID && registry==d.registryID);""")
    edit(k,'    system_metal_check(log);','    id<MTLDevice> found=system66(log);')
    edit(k,'inspect_native(s,log);','inspect_native(s,log,found);')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

