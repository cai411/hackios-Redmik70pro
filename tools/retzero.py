"""Make a Mach-O's entry function return 0 without running its body.

The tool finds the LC_MAIN entry, walks its prologue (so that every callee
saved register and the stack canary are in place), then replaces the first
`bl` after the prologue with a branch to the `mov w0, #0` that precedes the
`add sp, sp, #<frame>; ... retab` epilogue.  The embedded code signature is
left alone: its blob still says the binary is a platform binary, which is all
the kernel and launchd look at on this machine.

usage: retzero.py MACHO [--dry]
"""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
dry = '--dry' in sys.argv
d = bytearray(open(path, 'rb').read())

ncmds = struct.unpack_from('<I', d, 16)[0]
o = 32
va_text = None
size_text = None
file_text = None
entry = None
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, o)
    if cmd == 0x19:
        name = d[o + 8:o + 24].rstrip(b'\0')
        if name == b'__TEXT':
            va_text, size_text, file_text = struct.unpack_from('<QQ', d, o + 24)[0], \
                struct.unpack_from('<Q', d, o + 32)[0], struct.unpack_from('<Q', d, o + 40)[0]
    elif cmd == 0x80000028:
        entry = struct.unpack_from('<Q', d, o + 8)[0]
    o += size
if va_text is None or entry is None:
    sys.exit('retzero: no __TEXT or no LC_MAIN')

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
code = bytes(d[file_text + entry:file_text + size_text])
ins = list(md.disasm(code, va_text + entry))

frame = None
pro = None
for i, x in enumerate(ins):
    if x.mnemonic == 'sub' and x.op_str.startswith('sp, sp, #'):
        frame = int(x.op_str.split('#')[1], 16)
        pro = i
        break
if frame is None:
    sys.exit('retzero: no frame in the entry function')

call = None
for x in ins[pro + 1:]:
    if x.mnemonic == 'bl':
        call = x
        break
if call is None:
    sys.exit('retzero: the entry function makes no call')

want = 'sp, sp, #0x%x' % frame
epi = None
for i, x in enumerate(ins):
    if x.mnemonic == 'add' and x.op_str == want:
        for j in range(max(0, i - 12), i):
            if ins[j].mnemonic == 'mov' and ins[j].op_str == 'w0, #0':
                epi = ins[j]
        break
if epi is None:
    sys.exit('retzero: no mov w0, #0 before the epilogue')

delta = epi.address - call.address
if delta % 4 or not -0x8000000 <= delta < 0x8000000:
    sys.exit('retzero: branch out of range: %d' % delta)
word = 0x14000000 | ((delta >> 2) & 0x03FFFFFF)
off = file_text + (call.address - va_text)
old = struct.unpack_from('<I', d, off)[0]

print('retzero: entry 0x%x, frame 0x%x, prologue at 0x%x, first call at 0x%x (%s %s)' %
      (va_text + entry, frame, ins[pro].address, call.address, call.mnemonic, call.op_str))
print('retzero: epilogue returns 0 at 0x%x, branch offset %+d' % (epi.address, delta))
print('retzero: file offset 0x%x: %08x -> %08x' % (off, old, word))
if not dry:
    struct.pack_into('<I', d, off, word)
    open(path, 'wb').write(bytes(d))
    print('retzero: %s patched (%d bytes)' % (path, len(d)))
