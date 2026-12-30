"""Recover RAM2c space by recompressing only the dyld symbols resource fork."""
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
import hashlib
from pathlib import Path
import struct
import threading
import zlib
import manet_var53c37z9_image as z

BASE = z.ROOT/'tmp/var53c37z16f1/system.apfs'
SYMBOLS = '/System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64e.symbols'
lib = c.CDLL('libdeflate.so.0')
lib.libdeflate_alloc_compressor.argtypes = [c.c_int]
lib.libdeflate_alloc_compressor.restype = c.c_void_p
lib.libdeflate_zlib_compress.argtypes = [c.c_void_p,c.c_char_p,c.c_size_t,c.c_void_p,c.c_size_t]
lib.libdeflate_zlib_compress.restype = c.c_size_t
lib.libdeflate_free_compressor.argtypes = [c.c_void_p]
lib.libdeflate_free_compressor.restype = None
state = threading.local()
handles = []

def raw(piece):
    return piece[1:] if piece[0] == 255 else zlib.decompress(piece)

def shrink(piece):
    if not hasattr(state, 'codec'):
        state.codec = lib.libdeflate_alloc_compressor(12)
        if not state.codec:
            raise MemoryError()
        handles.append(state.codec)
        state.out = c.create_string_buffer(65536)
    data = raw(piece)
    n = lib.libdeflate_zlib_compress(state.codec,data,len(data),state.out,min(65536,len(piece)-1))
    best = state.out[:n] if n else piece
    if raw(best) != data:
        raise ValueError('lossy recompression')
    return best

def repack(src, dst):
    a = z.apfs.Container(str(src))
    try:
        v=z.common['Snapshot'](0,'system',z.mk.Node('',0),True,1794542400000000000,None,['hakios'])
        v.src=z.apfs.pick_volume(a,None)
        v.collect_existing()
        oid=v.src.lookup(SYMBOLS)[0]
        header,sid=v.decmpfs[oid]
        kind,off,size=v.data[sid]
        if kind!='spool' or header!=struct.pack('<IIQ',z.mk.DECMPFS_MAGIC,z.mk.DECMPFS_ZLIB_RSRC,1247772672):
            raise ValueError('Unexpected resource fork')
        with src.open('rb') as f:
            f.seek(off)
            fork=f.read(size)
    finally:
        a.close()
    data_off,map_off,old_len,map_len=struct.unpack_from('>IIII',fork)
    count=struct.unpack_from('<I',fork,data_off+4)[0]
    if data_off!=256 or map_off+map_len!=len(fork) or map_len!=50 or count!=(1247772672+65535)//65536:
        raise ValueError('resource map')
    base=data_off+4
    table=bytearray(fork[:base+4+8*count])
    rmap=bytearray(fork[map_off:])
    print('original',size,'chunks',count,flush=True)
    start=len(table)
    content=hashlib.sha256()
    def read(i):
        pos,n=struct.unpack_from('<II',fork,base+4+i*8)
        return fork[base+pos:base+pos+n]
    with dst.open('xb') as out, ThreadPoolExecutor(max_workers=6) as pool:
        out.write(table)
        for first in range(0,count,512):
            for i,p in enumerate(pool.map(shrink,map(read,range(first,min(first+512,count)))),first):
                struct.pack_into('<II',table,base+4+i*8,out.tell()-base,len(p))
                content.update(raw(p))
                out.write(p)
            if first%2048==0:
                print('checked',i+1,'saving',sum(struct.unpack_from('<II',fork,base+4+i*8))+base-out.tell(),flush=True)
        new_map=out.tell()
        for buf in [table,rmap]:
            struct.pack_into('>IIII',buf,0,data_off,new_map,new_map-data_off,map_len)
        struct.pack_into('>I',table,data_off,new_map-base)
        out.write(rmap)
        out.seek(0)
        out.write(table)
    print('saved',size-dst.stat().st_size,'original content sha256',content.hexdigest())

if __name__=='__main__':
    try:
        repack(BASE,Path('symbols.z17.rsrc'))
    finally:
        for handle in handles:
            lib.libdeflate_free_compressor(handle)
