"""Rebuild RAM2c from the verified z16f1 snapshot. Never modify a source volume."""
from pathlib import Path
import hashlib, runpy, stat, struct, tempfile, zlib

layout=runpy.run_path(str(Path(__file__).with_name('manet_var53c37z9_image.py')))
root,common,files,mk,apfs=(layout['ROOT'],layout['common'],layout['builder']['image_files'],
                          layout['mk'],layout['apfs'])
base=root/'tmp/var53c37z16f1/system.apfs'
parts=root/'out/z19-parts'
folder=root/'tmp/var53c37z19'
fork=root/'out/z17/symbols.z17.rsrc'
symbols='System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64e.symbols'
turnip='hakios/libmanetTurnip.dylib'
lib=layout['LIB']
expected_symbols='8b3a1baae452e9a4c604e6b5744b95ee0f1f311945f416bcfdf6e272af67a1dc'
bridge='hakios/ManetMetal19'
pins={
    bridge:('ManetMetal19',8,'5dd0933dea091cade4e344dd21e33f5f333bdb9b1a0b38461c8da30e1ef71de4'),
    lib:('libhakios26.dylib',6,'6e87722e6e22505c83554f7592481ee3502f25a949cec0c709182c2558152ed8'),
    layout['PLUGIN']:('NativeAdrenoMetal-slim',8,'6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'),
    turnip:('libmanetTurnip.dylib',6,'7be3f80244f3924253d44ad0a0aae58cd8c19bdb57d51cc36bb5c9f4bf0fbab4')
}

def checked_inputs():
    check=layout['checked_inputs']
    check.__globals__.update(PARTS=parts,PINS=pins)
    return check()

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def verify_symbols(src,offset,size):
    src.seek(offset)
    data=src.read(size)
    base_pos,map_pos,length,rsize=struct.unpack_from('>IIII',data)
    if base_pos!=256 or map_pos!=base_pos+length or map_pos+rsize!=len(data):
        raise ValueError('symbols map')
    start=base_pos+4
    count=struct.unpack_from('<I',data,start)[0]
    if count!=19040:
        raise ValueError('symbols count')
    h=hashlib.sha256()
    pos=4+count*8
    for i in range(count):
        off,n=struct.unpack_from('<II',data,start+4+8*i)
        if pos!=off or not n or start+off+n>map_pos:
            raise ValueError('symbols chunk')
        piece=data[start+off:start+off+n]
        raw=piece[1:] if piece[0]==255 else zlib.decompress(piece)
        if len(raw)!=min(65536,1247772672-i*65536):
            raise ValueError('symbols length')
        h.update(raw)
        pos+=n
    if start+pos!=map_pos or h.hexdigest()!=expected_symbols:
        raise ValueError('changed symbols')
    print('symbols',count,'pieces',h.hexdigest(),flush=True)

class Volume(common['Snapshot']):
    def collect(self):
        self.collect_existing()
        if self.src.lookup('/'+turnip):
            raise ValueError('ICD already present')
        nodes={n.oid:n for n,parent in self.items}
        client=nodes[self.src.lookup('/'+lib)[0]]
        if client.oid not in self.data or client.oid in self.decmpfs:
            raise ValueError('unexpected client storage')
        client.size=len(self.inputs[lib])
        self.data[client.oid]=('file',str(parts/pins[lib][0]),client.size)
        sid=self.decmpfs[self.src.lookup('/'+symbols)[0]][1]
        if self.data[sid][2]!=198893464:
            raise ValueError('unexpected source fork')
        self.data[sid]=('file',str(fork),fork.stat().st_size)
        for key in (turnip,bridge):
            if self.src.lookup('/'+key):
                raise ValueError('existing file '+key)
            node=mk.Node(key.split('/')[-1],stat.S_IFREG|0o755)
            node.oid=self.new_oid()
            node.size=len(self.inputs[key])
            self.items.append((node,self.src.lookup('/hakios')[0]))
            stream=self.new_oid()
            self.decmpfs[node.oid]=(struct.pack('<IIQ',mk.DECMPFS_MAGIC,mk.DECMPFS_ZLIB_RSRC,node.size),stream)
            path=self.icd if key==turnip else self.icd.with_name('bridge.rsrc')
            path.write_bytes(mk.zlib_rsrc(self.inputs[key]))
            self.data[stream]=('file',str(path),path.stat().st_size)
            print(key,'compressed',path.stat().st_size,flush=True)

def build():
    inputs=checked_inputs()
    if sha(fork)!='613d431a308126a297fe5fa8799775d06fab8866cd74d27ebe2d2ef8062c2a12':
        raise ValueError('wrong symbols recompression')
    folder.mkdir(exist_ok=True)
    target=folder/'system.apfs'
    partial=folder/'building.apfs'
    record=folder/'verified.sha256'
    if any(p.exists() for p in [target,partial,record]):
        raise FileExistsError('keep previous z19')
    if base.stat().st_size!=layout['SIZE'] or sha(base)!='ee7a2adfa870e1f29d46ef402c8ad9406b7e5d615b93304137986a645bd2a44f':
        raise ValueError('wrong z16f1')
    print('verified z16f1',flush=True)
    if files(base,[layout['PLUGIN']])[layout['PLUGIN']]!=inputs[layout['PLUGIN']]:
        raise ValueError('base plugin mismatch')
    inventory=runpy.run_path(str(root/'tools/check-var49y.py'))['inventory']
    old=inventory(base)
    with tempfile.TemporaryDirectory(dir=root/'dist') as tmp,base.open('rb') as src:
        a=apfs.Container(str(base))
        try:
            v=Volume(0,'system',mk.Node('',0),True,1794542400000000000,src,['hakios'])
            v.src=apfs.pick_volume(a,None)
            v.icd=Path(tmp)/'turnip.rsrc'
            v.inputs=inputs
            c=mk.Container([v],0,target.name)
            v.collect()
            c.block_count=layout['SIZE']//mk.BS
            used=c._layout(c.block_count)
            if used>=c.block_count:
                raise ValueError('RAM2c overflow')
            print('RAM2c blocks',c.block_count,'free',c.block_count-used,'ICD compressed',v.icd.stat().st_size,flush=True)
            c.write(str(partial))
        finally:
            a.close()
    if partial.stat().st_size!=layout['SIZE'] or files(partial,inputs)!=inputs:
        raise ValueError('bad APFS readback')
    old[lib]=old[lib][:3]+(len(inputs[lib]),)
    old[bridge]=(stat.S_IFREG|0o755,0,0,len(inputs[bridge]))
    old[turnip]=(stat.S_IFREG|0o755,0,0,len(inputs[turnip]))
    if inventory(partial)!=old:
        raise ValueError('changed inventory')
    a=apfs.Container(str(partial))
    try:
        v=common['Snapshot'](0,'system',mk.Node('',0),True,1794542400000000000,None,['hakios'])
        v.src=apfs.pick_volume(a,None)
        v.collect_existing()
        sid=v.decmpfs[v.src.lookup('/'+symbols)[0]][1]
        with partial.open('rb') as src:
            verify_symbols(src,*v.data[sid][1:])
    finally:
        a.close()
    digest=sha(partial)
    print('inventory and readback',len(old),'sha256',digest,flush=True)
    partial.rename(target)
    with record.open('x') as f:
        f.write(digest+'\n')

if __name__=='__main__':
    build()
