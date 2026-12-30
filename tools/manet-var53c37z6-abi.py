"""Check the reference ABI, independent of whether manet publishes a service."""
import re
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
rust = (root/'ref/NativeMetal-z6/rust/backend-xnu-adreno/src/abi.rs').read_text()
hdr = Path(sys.argv[1] if len(sys.argv)>1 else 'D:/ios/work/ref-adreno740/NativeAdrenoABI.h').read_text()
def methods(pattern,text):
    return {k.lower().replace('_',''):int(v) for k,v in re.findall(pattern,text)}
a = methods(r'NativeAdrenoMethod(\w+)\s*=\s*(\d+)', hdr)
b = methods(r'pub const (\w+): u32 = (\d+);', rust.split('pub mod method {')[1].split('}')[0])
if a!=b or len(a)!=21:
    raise ValueError(a.items() ^ b.items())
if 'NativeAdrenoAbiVersion = 2,' not in hdr or 'NATIVE_ADRENO_ABI_VERSION: u32 = 2;' not in rust:
    raise ValueError('Expected ABI v2')
sizes = {}
for name,n in re.findall(r'sizeof\((NativeAdrenoAbi\w+)\) == (\d+),',hdr):
    match = re.search(r'size_of::<'+name+r'>\(\) == (\d+)\)',rust)
    if match:
        if match[1]!=n: raise ValueError(name)
        sizes[name]=int(n)
if sizes.get('NativeAdrenoAbiDeviceInfo')!=64 or sizes.get('NativeAdrenoAbiSubmitManifestFlexHdr')!=48:
    raise ValueError(sizes)
print('Reference ABI v2:',len(a),'method IDs and',len(sizes),'shared size assertions matched')
