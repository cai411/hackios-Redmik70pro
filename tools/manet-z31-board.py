from pathlib import Path
tools=Path(__file__).resolve().parent
assert Path.cwd()==Path.home()/'manet-build/var53c37z31-clean'
def change(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
abi=(tools/'manet-z31-abi.h').read_text()+'\n'
p=Path('hk/drivers/iokit/MiniIOSurface.cpp')
s=p.read_text()
change('unsigned link20;', 'unsigned link20,link31;')
key='static void track20(task_t task, minisurf_client_ref *ref)\n{'
change(key,abi+(tools/'manet-z31-surface.inc').read_text()+'\n'+key+'\n    ref->link31=0;track31(task,ref);')
change('    if(!ref->link20)return;', '    if(ref->link31){links31[ref->link31-1]={};ref->link31=0;}\n    if(!ref->link20)return;')
i=s.index('IOSurfaceRootUserClient::lockCommon(')
j=s.index('if (!(options & kSurfaceLockReadOnly)) {',i)+len('if (!(options & kSurfaceLockReadOnly)) {')
s=s[:j]+'\n            write31(ref,locking);'+s[j:]
p.write_text(s)
p=Path('hk/drivers/board/input.c')
s=p.read_text()
key='extern int manet_ca23_submit(struct ca23_req *);'
change(key,abi+'extern void manet_ca31_lookup(struct ca31_req *);\n'+key)
key="    if(cmd==_IOWR('H',51,struct ca23_req)){"
change(key,"""    if(cmd==_IOWR('H',52,struct ca31_req)){
        if(!manet_z16_reader() || __atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1)
            return EPERM;
        manet_ca31_lookup((struct ca31_req *)data);
        return 0;
    }
"""+key)
p.write_text(s)
p=p.with_name('manet-var53c20-worker.h')
s=p.read_text()
key='    extern void manet_ca22_dump(void);\n    manet_ca22_dump();'
change(key,'')
change('    manet_d32_dump();','    manet_d32_dump();\n'+key)
p.write_text(s)
