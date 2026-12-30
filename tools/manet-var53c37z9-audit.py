"""Cross-check private z9 against the local 24B119 cache. No device access."""
import json
import struct
from manet_sigbus import CACHE, DEFAULT_DIR, mappings
from manet_var53c37z9_image import checked_inputs, PLUGIN, LIB


def inspect(binary,cache):
    deps=[]
    defined,imports=set(),set()
    auths=0
    offset=32
    for _ in range(struct.unpack_from('<I',binary,16)[0]):
        cmd,length=struct.unpack_from('<II',binary,offset)
        if cmd in (0x0c,0x80000018):
            name=binary[offset+24:offset+length].rstrip(b'\0').decode()
            if name not in cache:
                raise ValueError('Missing image '+name)
            deps.append(name)
        if cmd==2:
            sym,count,names,limit=struct.unpack_from('<4I',binary,offset+8)
            for j in range(count):
                index,typ=struct.unpack_from('<IB',binary,sym+16*j)
                name=binary[names+index:binary.index(0,names+index,names+limit)].decode()
                (defined if typ&0xe else imports).add(name)
        if cmd==0x80000034:  # LC_DYLD_CHAINED_FIXUPS
            start=struct.unpack_from('<I',binary,offset+8)[0]
            base=start+struct.unpack_from('<I',binary,start+4)[0]
            count=struct.unpack_from('<I',binary,base)[0]
            for rel in struct.unpack_from(f'<{count}I',binary,base+4):
                if not rel:
                    continue
                pos=base+rel
                size,page,fmt,segment,limit,n=struct.unpack_from('<IHHQIH',binary,pos)
                if fmt!=1 or page!=16384 or limit!=0 or size<22+n*2:
                    raise ValueError('Expected arm64e userspace chains')
                for i,head in enumerate(struct.unpack_from(f'<{n}H',binary,pos+22)):
                    if head==0xffff:
                        continue
                    while True:
                        if head+8>page:
                            raise ValueError('Relocation outside its page')
                        ptr=struct.unpack_from('<Q',binary,segment+i*page+head)[0]
                        auths+=ptr>>63
                        hop=(ptr>>51)&0x7ff
                        if not hop:
                            break
                        head+=hop*8
        offset+=length
    if not auths or not deps or any(k.startswith('_nm_') for k in imports):
        raise ValueError('Check arm64e linkage')
    return dict(authenticated_pointers=auths,images=deps,defined=sorted(defined),
                io_imports=sorted(k for k in imports if k.startswith(('_IOConnect','_IOService'))))


def audit():
    main,regions=mappings(DEFAULT_DIR)
    off,count=struct.unpack_from('<II',main,448)
    cache={}
    for i in range(count):
        base,pos=struct.unpack_from('<Q16xI',main,off+i*32)
        cache[main[pos:main.index(0,pos)].decode()]=base
    files=checked_inputs()
    result={key:inspect(files[key],cache) for key in [PLUGIN,LIB]}
    if set(result[PLUGIN]['defined'])!={
            '_nm_v2_device_create','_nm_v2_device_get_info','_nm_v2_device_destroy',
            '_OBJC_CLASS_$_NativeAdrenoMetalDevice','_OBJC_METACLASS_$_NativeAdrenoMetalDevice'}:
        raise ValueError('Discovery export list differs')
    if not {'_IOConnectCallStructMethod','_IOServiceOpen','_IOServiceClose'}<=set(result[PLUGIN]['io_imports']):
        raise ValueError('Expected real IOKit imports')
    # Presence of a literal is not evidence the framework opened the plugin.
    addr=cache['/System/Library/Frameworks/Metal.framework/Metal']
    def read(address,n):
        for begin,end,where,suffix in regions:
            if begin<=address and address+n<=end:
                with (DEFAULT_DIR/(CACHE+suffix)).open('rb') as f:
                    f.seek(where+address-begin)
                    return f.read(n)
        raise ValueError('Unknown dyld cache range')
    header=read(addr,16384)
    strings=set()
    offset=32
    for _ in range(struct.unpack_from('<I',header,16)[0]):
        cmd,size=struct.unpack_from('<II',header,offset)
        if cmd==0x19:
            for j in range(struct.unpack_from('<I',header,offset+64)[0]):
                sec,at,n=struct.unpack_from('<16s16xQQ',header,offset+72+j*80)
                if sec.rstrip(b'\0')==b'__cstring':
                    strings.update(read(at,n).split(b'\0'))
        offset+=size
    result['metal_literals']=[s for s in ('IOAcceleratorES','MetalPluginName','MetalPluginClassName',
                               '/System/Library/Extensions','%s/%s.bundle') if s.encode() in strings]
    return result


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
