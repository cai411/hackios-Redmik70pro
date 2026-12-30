"""Fixed A750 sysmem stream, VFD passthrough and red fragment from NativeMetal."""
from pathlib import Path
import hashlib
import re
import struct

root = Path(__file__).resolve().parents[1]
parts = root/'out/z14-parts'
assets = root/'ref/NativeMetal-z6/rust/harness-host/src'


def shader(name, source):
    text = (assets/source).read_text(encoding='utf8')
    body = text.split(f'const {name}: [u8; 128] = [')[1].split('];')[0]
    data = bytes(int(v,16) for v in re.findall(r'0x[0-9a-f]{2}',body))
    assert len(data)==128
    return data


def array(name, data):
    words = struct.unpack('<%dI'%(len(data)//4), data)
    rows = [','.join(f'0x{v:08x}u' for v in words[i:i+8]) for i in range(0,len(words),8)]
    return 'static const uint32_t '+name+'[]={\n'+',\n'.join(rows)+'\n};\n'


def profile():
    a,b = [(parts/(cc+'.words')).read_bytes() for cc in ('clang++-21','g++')]
    if a!=b or hashlib.sha256(a).hexdigest()!='b9a3d143f53b443ff60ab8a7c4b4e37c0fcb4aee62fdaa4b318fef39bc8c4c1c':
        raise ValueError('unexpected A750 stream')
    words = [int(x,16) for x in a.splitlines()]
    assert len(words)==995 and words[969:973]==[0x70388003,0x184,1,3]
    assert words[379:381]==words[456:459:2]==[0x1c4000,1]
    assert words[952:954]==[0x1e4000,1]
    assert words[697:700:2]==[0x61047000,0] and words[720:723:2]==[0x61047100,0]
    ib = struct.pack('<995I',*words)
    vs = shader('F2_VS_VFD_VAR_IR3','smoke_frame2.rs')
    fs = shader('SMOKE_FS_RED_IR3','smoke_3d.rs')
    assert vs==bytes.fromhex('0000000000000003')+bytes(120)
    assert fs==b''.join(struct.pack('<II',v,0x204cc000+i) for i,v in
                         enumerate((0x3f800000,0,0,0x3f800000)))+vs[:96]
    vertices=struct.pack('<12f',0,.75,0,1,-.75,-.75,0,1,.75,-.75,0,1)
    return ib,vs,fs,vertices


if __name__=='__main__':
    ib,vs,fs,vertices = profile()
    print('A750 3D',len(ib),'bytes',hashlib.sha256(ib).hexdigest())
    for name,data in [('draw.bin',ib),('fixed.h',array('z14_ib',ib).encode()),
                      ('shaders.h',(array('z14_vs',vs)+array('z14_fs',fs)+array('z14_vertex',vertices)).encode())]:
        p=parts/name
        if not p.exists():
            with p.open('xb') as f:f.write(data)
        assert p.read_bytes()==data
