"""Use z67b's two queues and collect in-process Metal evidence before the late shader test."""
from pathlib import Path
import runpy,hashlib
t=Path(__file__).resolve().parent
g=runpy.run_path(str(t/'manet-z67b-native.py'))
old=g['stage']
out=old.with_name('z68-native')

def generate():
    s=g['inputs']()[g['mm']].decode().replace('\r\n','\n')
    def once(old,new):
        nonlocal s
        if s.count(old)!=1: raise ValueError((old,s.count(old)))
        s=s.replace(old,new)
    def after(key,added):
        once(key,key+'\n    '+added)
    key='static void nm_v2_diag_logf(const char *fmt, ...) {'
    once(key,(t/'manet-z68-trace.inc').read_text()+'\n'+key)
    after('static void nm_v2_oslog_err(const char *fmt, ...) {','m68::inc(m68::ERROR);')
    after('    // Driver messages carry formats, sizes, selectors and error text only, so they are public.',
          'm68::note(0,"driver",seq,0,0,0,msg);')
    after('static NSError *nm_make_error(NSInteger code, NSString *msg) {',
          'm68::note(1,"error",0,0,0,(int)code,msg.UTF8String);')
    after('    const int32_t crc = nm_v2_batch_commit(_dev, batch, outFence);',
          'm68::issued(crc,0,outFence);')
    after('    const int32_t crc = nm_v2_batch_commit_with_seeds(_dev, batch, ptr, count, outFence);',
          'm68::issued(crc,count,outFence);')
    after('- (void)commit {\n    [self _waitForActiveEncodersBeforeCommit];','m68::inc(m68::COMMIT);')
    after('    NM_CPUPROF_SCOPE(kNmProfRenderEnc);','''m68::inc(m68::PASS);
    if(m68::get(m68::PASS)<=7){
        id<MTLTexture> color=desc.colorAttachments[0].texture;
        m68::note(4,"pass",color.width,color.height,color.pixelFormat,0,"");
    }''')
    after('    NM_CPUPROF_SCOPE(kNmProfNewTex);','''m68::inc(m68::TEX);
    m68::note(3,"texture",desc.width,desc.height,desc.pixelFormat,(int)desc.usage,"");''')
    after('    NM_CPUPROF_SCOPE(kNmProfNewTexIOS);','''m68::inc(m68::SURFACE);
    m68::note(2,"surface",desc.width,desc.height,desc.pixelFormat,(int)desc.usage,"");''')
    after('    NM_CPUPROF_SCOPE(kNmProfNewPSO);','''m68::inc(m68::PSO);
    if(m68::get(m68::PSO)<=8)
        m68::note(5,"pipeline",descriptor.colorAttachments[0].pixelFormat,
            descriptor.colorAttachments[0].blendingEnabled,0,0,descriptor.fragmentFunction.name.UTF8String);''')
    after('    const int32_t rc = nm_v2_batch_commit_draw_bundle(_cmdBuf->_batch, &bnd);',
          'm68::inc(m68::BUNDLE);')
    after('- (id<MTLCommandQueue>)newCommandQueue {','m68::inc(m68::QUEUE);')
    after('- (id<MTLLibrary>)newLibraryWithData:(dispatch_data_t)data error:(NSError **)error {','m68::inc(m68::LIB);')
    after('    tex->_iosurfaceShadowRoot = p0ShadowRoot;', 'if(p0ShadowRoot || p1ShadowRoot)m68::inc(m68::SHADOW);')
    once('    return [self _newOwnedBufferWithLength:length initialBytes:nullptr options:options];',
         '    m68::inc(m68::BUF);\n    return [self _newOwnedBufferWithLength:length initialBytes:nullptr options:options];')
    a=s.index('static void nm_v2_log_nil_tex(')
    b=s.index('    char errBuf[384];',a)
    s=s[:b]+'''    m68::inc(m68::NIL_TEX);
    m68::note(7,"niltex",desc.width,desc.height,desc.pixelFormat,rc,reason);
'''+s[b:]
    for token,kind in [('_cmdBuf->_diagDrawCount += 1u;','DRAW'),
                       ('st->_diagDirectIoSurfaceImports.fetch_add(1ULL, std::memory_order_relaxed);','DIRECT')]:
        if not s.count(token):raise ValueError(token)
        s=s.replace(token,'{ '+token+' m68::inc(m68::'+kind+'); }')
    return s.encode()

if __name__=='__main__':
    files={g['mm']:generate()}
    if (out/'NativeAdrenoMetal').exists():raise FileExistsError(out)
    files['native.pac.o']=(old/'native.pac.o').read_bytes()
    assert hashlib.sha256(files['native.pac.o']).hexdigest()=='8eedfed0df48541d6cb02c5f1405f1034475391edfc880381ae7f441f0bec7e9'
    files['symbols']=(old/'symbols').read_bytes()+b'_manet_z68_report\n'
    for key,data in files.items():
        p=(out/'src' if key==g['mm'] else out)/key
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(data)
        print(p.name,hashlib.sha256(data).hexdigest())
