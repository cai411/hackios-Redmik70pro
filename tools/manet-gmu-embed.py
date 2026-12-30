"""Generate a local read-only data array from the exact var52f GMU input."""
from pathlib import Path
import hashlib
import struct
import sys

def tcm_only(data):
    parts = []
    for offset, address, size in ((176, 0, 476), (78492, 0x10007f98, 40), (78548, 0x10007fdc, 24)):
        if struct.unpack_from("<4I", data, offset) != (address, size, 0xefbeadde, 0xefbeadde):
            raise ValueError("Unexpected TCM block header")
        parts.append(data[offset+16:offset+16+size])
    if sum(map(len, parts)) != 540:
        raise ValueError("Truncated TCM data")
    return b"".join(parts)

if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(data).hexdigest() != "9685f62c42543befcaee68d25355e16bf55cdb0d573bddcc9f6633f59eec3f72":
        raise ValueError("Unexpected manet GMU firmware")
    if sys.argv[3:] == ["--tcm-only"]:
        data = tcm_only(data)
    elif sys.argv[3:]:
        raise ValueError("Unexpected embedding mode")
    with Path(sys.argv[2]).open("x", encoding="ascii") as out:
        print("static const uint8_t manet_gmu_file[] = {", file=out)
        for i in range(0, len(data), 32):
            print(",".join(map(str, data[i:i+32])) + ",", file=out)
        print("};", file=out)
