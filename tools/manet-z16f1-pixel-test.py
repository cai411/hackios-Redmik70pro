"""Offline unit-step RGBAh rows against the pinned 24B119 CPU sampler.

Run in addition to manet-z16f-pixel-test.py. This suite always calls the
unmodified reference, including when the candidate comes from the final link.
"""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import random
import runpy
import struct


base = runpy.run_path(str(Path(__file__).with_name('manet-z16f-pixel-test.py')))
from unicorn import UC_PROT_READ, UC_PROT_EXEC

PAGE = 4096
UNIT = 65536
CENTER = UNIT // 2
CODE, DONE, STACK = 0x1000000, 0x1200000, 0x1800000
SD, INFO = 0x2000000, 0x2000200
REF, OUT = 0x4100000, 0x4200000
SRC = 0x5000000
GUARD = b'\xd5' * (3 * PAGE)


def setup(stage, linked):
    # Share the z16f cache, object parser, hardware model and function pins.
    read = base['e']['renderer_bytes']()
    native, size, pin = base['refs'][0]
    for address, length, digest in (
        (native, size, pin),
        (0x1845ba5c8, 244, '356304eff2d7c96de3517f2c0fb16471f385f5835f657557923a50bb68bf4386'),
        (0x1845655cc, 80, '0103b161f155f26892faed9e7eb4cef96f8353343e9d9ef6cd30a21208a75a32'),
    ):
        assert sha256(read(address, length)).hexdigest() == digest
    assert read(0x1846fcfd8, 8) == struct.pack('<II', 8, 16)
    image = stage / ('libhakios26.dylib' if linked else 'pixelcheck.dylib')
    data, symbols, sections = base['e']['image'](image)
    text, size, offset = sections['__text']
    assert offset == text and text <= symbols['_zf_half'] < text + size
    print(image.name, sha256(data).hexdigest(), flush=True)
    em = base['Uc'](base['UC_ARCH_ARM64'], base['UC_MODE_ARM'])
    em.ctl_set_cpu_model(base['UC_CPU_ARM64_MAX'])
    pages = (len(data) + PAGE - 1) & -PAGE
    assert CODE + pages < DONE
    em.mem_map(CODE, pages, UC_PROT_READ | UC_PROT_EXEC)
    em.mem_write(CODE, data)
    for addr in (0x184564000, 0x1845a0000, 0x1845b8000, 0x1846fc000):
        em.mem_map(addr, 0x4000, UC_PROT_READ | UC_PROT_EXEC)
        em.mem_write(addr, read(addr, 0x4000))
    # Same constant value and pointer used by z16f's system reference.
    em.mem_map(0x1e0172000, PAGE, UC_PROT_READ)
    em.mem_write(0x1e0172190, struct.pack('<QQ', 0x1e0172198, 12345))
    em.mem_map(STACK - 0x10000, 0x10000)
    em.mem_map(SD, PAGE, UC_PROT_READ)
    for addr in (REF, OUT):
        em.mem_map(addr, len(GUARD))
    # Up to three individually guarded source rows and a separate compact
    # texture to allow unaligned byte strides. No adjacent mapped padding.
    for i in range(3):
        em.mem_map(SRC + i * 65536, 6 * PAGE, UC_PROT_READ)
    em.mem_map(SRC + 4 * 65536, 16 * PAGE, UC_PROT_READ)

    def call(pc, *args):
        for k, arg in enumerate(args):
            em.reg_write(base['UC_ARM64_REG_X0'] + k, arg)
        em.reg_write(base['UC_ARM64_REG_SP'], STACK)
        em.reg_write(base['UC_ARM64_REG_X30'], DONE)
        em.emu_start(pc, DONE, count=3000000)
        assert em.reg_read(base['UC_ARM64_REG_PC']) == DONE
        assert em.reg_read(base['UC_ARM64_REG_SP']) == STACK
        return em.reg_read(base['UC_ARM64_REG_X0']) & 0xffffffff

    return em, call, native, CODE + symbols['_zf_half']


def test(stage, linked):
    em, call, reference, candidate = setup(stage, linked)
    rng = random.Random(530016061)
    count = Counter()
    pixels = Counter()

    def compare(tag, n, w, h, x, y, *, pad=None, left=False, limits=(65535, 65535), rows=None):
        assert 1 <= n <= 2048 and 1 <= h <= 3 and 0 < 8 * w <= 6 * PAGE
        if pad is None:
            pitch = 65536
            src = SRC if left else SRC + 6 * PAGE - w * 8
        else:
            pitch = w * 8 + pad
            size = (h - 1) * pitch + 8 * w
            assert size <= 16 * PAGE
            src = SRC + 4 * 65536 + (0 if left else 16 * PAGE - size)
        for j in range(h):
            row = rng.randbytes(w * 8) if rows is None else rows[j]
            assert len(row) == w * 8
            em.mem_write(src + j * pitch, row)
        em.mem_write(INFO, struct.pack('<QQQIIII', src, 0, pitch, w, h,
                                      (w - 1) * UNIT + limits[0], (h - 1) * UNIT + limits[1]))
        em.mem_write(SD, struct.pack('<Q44x4i', INFO, x, UNIT, y, 0))
        pos = len(GUARD) - 4 * n
        em.mem_write(REF, GUARD)
        em.mem_write(OUT, GUARD)
        case = (tag, n, w, h, x, y, pitch, limits, left)
        try:
            call(reference, SD, n, REF + pos, 0)
            assert call(candidate, SD, n, OUT + pos) == 1, case
        except Exception as exc:
            raise AssertionError(('row execution', case)) from exc
        a, b = (em.mem_read(p, len(GUARD)) for p in (REF, OUT))
        assert a[:pos] == b[:pos] == GUARD[:pos], ('prefix', case)
        if a != b:
            i = next(j for j in range(pos, len(a)) if a[j] != b[j]) & ~3
            raise AssertionError((case, (i - pos) // 4, a[i:i+4].hex(), b[i:i+4].hex()))
        count[tag] += 1
        pixels[tag] += n

    phases = (0, 1, 255, 256, 257, 0x3fff, 0x4000, 0x7fff, 0x8000, 0xff00, 65535)
    # Every short tail, plus lengths around common vector, page and display boundaries.
    lengths = list(range(1, 258)) + [511, 512, 513, 827, 828, 829, 1023, 1024, 1025, 2045, 2046, 2047, 2048]
    for i, n in enumerate(lengths):
        fx, fy = phases[i % len(phases)], phases[-1 - i % len(phases)]
        compare('exact', n, n, 1, CENTER, CENTER)
        compare('horizontal', n, n + 1, 1, CENTER + fx, CENTER)
        compare('vertical', n, n + 3, 2, CENTER + 3 * UNIT, CENTER + fy)
        compare('bilinear', n, n + 1, 2, CENTER + fx, CENTER + fy)
        compare('last-row', n, n + 1, 3, CENTER + fx, CENTER + 2 * UNIT + fy,
                pad=(0, 1, 7, 8, 16, 31)[i % 6])
        compare('two-edges', n, max(1, n - 4), 2, CENTER - 2 * UNIT + fx, CENTER + fy,
                left=bool(i % 2), limits=(rng.randrange(UNIT), rng.randrange(UNIT)))
    for w in (1, 2, 3, 7, 8, 15, 16, 17, 63, 128, 256):
        for x in (-3 * UNIT, -1, 0, CENTER - 1, (w - 1) * UNIT + CENTER - 1, (w + 1) * UNIT):
            for y in (-UNIT, CENTER - 1, 3 * UNIT):
                compare('clamp', w + 5, w, 2, x, y, left=x < CENTER)
    # Exercise every 16-bit pattern in each of R,G,B,A, first as an exact
    # sample then combined with unrelated channels and a second source row.
    for start in range(0, 65536, 2048):
        row = b''.join(struct.pack('<4H', k, k ^ 0x7fff, k ^ 0x8000, k ^ 0xffff)
                       for k in range(start, start + 2048))
        compare('all-half', 2048, 2048, 1, CENTER, CENTER, rows=[row], pad=0)
        compare('mixed-half', 2048, 2049, 2, CENTER + 0x8100, CENTER + 0x7700,
                rows=[row + row[:8], rng.randbytes(2049 * 8)])
    for tag in count:
        print(tag, count[tag], 'rows', pixels[tag], 'pixels exact')
    print('RGBAh unit step, constant y:', sum(count.values()), 'rows', sum(pixels.values()),
          'pixels exact, guards intact', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stage', required=True, type=Path)
    cli.add_argument('--linked', action='store_true')
    args = cli.parse_args()
    if not __debug__:
        raise ValueError('checks require assertions')
    test(args.stage, args.linked)
