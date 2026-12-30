"""Inspect/verify the locally assembled manet RAM loader without device access."""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT/'dist/resident-manet-usb.img'
ORIGINAL_SHA = 'af7c2c59c0de8bb1b20600b770c3e4cc58a22420daa70330cccc4fa9f6afa253'
FW = ROOT/'hk/firmware/manet/uefi'
OUTPUT = ROOT/'dist/startup-ram1'
BOOT = 'resident-manet-startup-ram1.img'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(path):
    data = path.read_bytes()
    require(4096 < len(data) <= 16 << 20 and not len(data) % 4096, 'boot image size')
    magic, n, rd, osver, hsize, reserved, version = struct.unpack_from('<8sIIII16sI', data)
    require((magic, rd, osver, hsize, reserved, version) ==
            (b'ANDROID!', 0, 0, 1584, bytes(16), 4) and not any(data[44:4096]), 'boot v4 header')
    require(4096 + n <= len(data) < 8192 + n and not any(data[4096+n:]), 'boot v4 padding')
    image = zlib.decompressobj(31)
    raw = image.decompress(data[4096:4096+n], 16 << 20)
    require(image.eof and not image.unconsumed_tail, 'boot gzip')
    shim, fd, dtb = ((FW/f).read_bytes() for f in ('BootShim.bin','SILICIUM_UEFI.fd','device-tree.dtb'))
    require(raw.startswith(shim + fd) and image.unused_data == dtb, 'wrong board firmware')
    require(len(shim)==112 and len(fd)==0x300000 and shim[56:60]==b'ARMd' and
            struct.unpack_from('<QQ', shim, 8)==(0xa7100000, len(fd)), 'shim/FD layout')
    p = raw[len(shim)+len(fd):]
    require(p[:4] == b'XNUP' and len(p) >= 32, 'no XNUP')
    end = 8 + struct.unpack_from('<I', p, 4)[0]
    require(end<=len(p)<end+16 and not any(p[end:]), 'XNUP length')
    at, entries = 8, {}
    while at+24<=end and p[at]:
        key, size, flags = struct.unpack_from('<16sII',p,at)
        name = key.rstrip(b'\0').decode('ascii')
        at += 24
        following = at + ((size+15)&~15)
        require(name not in entries and not flags and following<=end and
                not any(p[at+size:following]), 'invalid XNUP entry')
        entries[name]=p[at:at+size]
        at=following
    require(set(entries)=={'loader.efi','usb'} and entries['usb']==b'1\0'
            and at+24==end and not any(p[at:end]), 'expected USB-only XNUP entries')
    efi=entries['loader.efi']
    pe=struct.unpack_from('<I',efi,60)[0]
    require(efi[:2]==b'MZ' and pe+160<=len(efi) and efi[pe:pe+4]==b'PE\0\0','PE')
    machine=struct.unpack_from('<H',efi,pe+4)[0]
    optional=pe+24
    require(machine==0xaa64 and struct.unpack_from('<H',efi,optional)[0]==0x20b and
            struct.unpack_from('<Q',efi,optional+24)[0]==0xa1000000 and
            struct.unpack_from('<H',efi,optional+68)[0]==10 and
            not any(efi[optional+120:optional+128]), 'not standalone ARM64 EFI_APPLICATION')
    meta=dict(bytes=len(data), sha256=sha(data), header_version=version, android_ramdisk_bytes=rd,
              fd_sha256=sha(fd), dtb_sha256=sha(dtb), shim_sha256=sha(shim),
              loader_bytes=len(efi), loader_sha256=sha(efi), xnup=list(entries))
    return meta,efi


def verify(directory=OUTPUT, *, creating=False):
    original, old=inspect(ORIGINAL)
    require(original['sha256']==ORIGINAL_SHA,'the original resident image changed')
    new, efi=inspect(directory/BOOT)
    require(efi!=old and efi==(directory/'loader.efi').read_bytes(),'embedded loader mismatch')
    for marker in (b'HackiOS Startup',b'iOS 27.2',b'Android',b'Fastboot Diagnostics',
                   b'manet-ram1',b'oem startup menu',b'manet: RAM boot only'):
        require(marker in efi,'missing '+repr(marker))
    for unwanted in (b'Loader manet  -  Preview', b'watchdog test: not petting',b'written to logdump',
                     b'oem dsu patch','logdump'.encode('utf-16le')):
        require(unwanted not in efi,'unexpected '+repr(unwanted))
    meta={'original':original, 'startup':new}
    manifest=directory/'verified.json'
    if creating:
        with manifest.open('x',encoding='utf8') as f:
            json.dump(meta,f,indent=2)
            f.write('\n')
    else:
        require(json.loads(manifest.read_text(encoding='utf8'))==meta,'startup build changed')
    return meta


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record',type=Path,help='Make a new build record in a fresh staging directory')
    opts=ap.parse_args()
    print(json.dumps(verify(opts.record or OUTPUT, creating=opts.record is not None),indent=2))
