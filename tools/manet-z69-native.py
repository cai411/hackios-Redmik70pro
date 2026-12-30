"""Keep the z68 queues, align the texture paths with the manet BO contract."""
import hashlib,runpy
from pathlib import Path

t=Path(__file__).resolve().parent
z68=runpy.run_path(str(t/'manet-z68-native.py'))
origin=z68['out']
out=origin.with_name('z69-native')
mm=z68['g']['mm']

def generate():
    s=z68['generate']().decode()
    if s!=(origin/'src'/mm).read_text(encoding='utf8'):
        raise ValueError('unexpected z68 renderer')
    def once(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError((s.count(a),a))
        s=s.replace(a,b)
    # The manet queue requires a CPU token and a completed memory lookup before
    # mapping a writable owned BO. Storage mode remains private at the Metal API.
    once('const uint32_t texGpuMaskNoCpu = isPrivOrMem ? (texGpuMaskBase | 0x20u) : texGpuMaskBase;',
         'const uint32_t texGpuMaskNoCpu = texGpuMaskBase; // manet owned BO contract')
    # Ask the upstream shadow cache for an owned linear backing only after a
    # validated direct import fails. Do not broaden plane, alias or stride bounds.
    once('        if (!root && !wantRo && !wantUbwc4 && aliasConflict) {','''
        const BOOL fallback69 = !root && !wantRo && !wantUbwc4 && !didTagUbwc4 &&
            rootRc == NM_V2_ERR_BACKEND && !bindBiPlanarYCbCr && !planeCount && !plane &&
            !p0RotMode && !planeRelToSurf && fmt==80 && desc.pixelFormat==MTLPixelFormatBGRA8Unorm &&
            desc.width==828 && desc.height==1792 && planeWidth==828 && planeHeight==1792 &&
            bpr>=828*4 && bpr<=4096 && !(bpr&3) && (uint64_t)bpr*1792<=planeBytes &&
            (uint64_t)bpr*1792<=allocSize &&
            (desc.usage & MTLTextureUsageRenderTarget);
        if(!root)m68::note(8,"import",bpr,(unsigned)allocSize,surfFourCC,rootRc,
                           fallback69?"shadow-eligible":"direct-unavailable");
        if (!root && !wantRo && !wantUbwc4 && (aliasConflict || fallback69)) {''')
    # Reserve separate slots so startup mip failures cannot hide the first
    # IOSurface failures. The report contains no addresses or pixel contents.
    once('heads[8];','heads[9];')
    once('limit[8]={9,8,10,6,7,8,8,8};','limit[9]={6,7,6,5,7,7,8,8,10};')
    once('if(g>=8 || heads[g]', 'if(g>=9 || heads[g]')
    once('m68::note(0,"driver",seq,0,0,0,msg);',
         'if(!strstr(msg," -> nil ("))m68::note(0,"driver",seq,0,0,0,msg);')
    once('m68::note(7,"niltex",desc.width,desc.height,desc.pixelFormat,rc,reason);',
         '''if(method && strstr(method,"iosurface:"))
        m68::note(7,"nilsurface",desc.width,desc.height,desc.pixelFormat,rc,reason);
    else
        m68::note(3,"niltex",desc.width,desc.height,desc.pixelFormat,rc,reason);''')
    return s.encode()

if __name__=='__main__':
    if (out/'NativeAdrenoMetal').exists():raise FileExistsError(out)
    rust=(origin/'native.pac.o').read_bytes()
    if hashlib.sha256(rust).hexdigest()!='8eedfed0df48541d6cb02c5f1405f1034475391edfc880381ae7f441f0bec7e9':
        raise ValueError('z67b rust')
    for name,data in [('src/'+mm,generate()),('native.pac.o',rust),('symbols',(origin/'symbols').read_bytes())]:
        p=out/name
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(data)
        print(p.name,hashlib.sha256(data).hexdigest())
