"""Check only the pinned 24B119 k1 and k2 BGRA samplers, offline on z106."""
from pathlib import Path
import runpy
import sys


def main():
    if not __debug__:
        raise RuntimeError('requires assertions')
    tools=Path(__file__).resolve().parent
    client=runpy.run_path(str(tools/'manet-z106-user.py'))
    path=tools/'manet-z16e-pixel-test.py'
    fixture=client['base']['pinned'](
        path,'7e754449969e2394ebb9dbbc3381c17eff54d4ee856680d6bf18b54f8433bd30').decode()
    # Reuse its pinned source verification, linked return stubs, emulator
    # setup and unmapped guard pages. Keep this experiment independent of z107.
    fixture=fixture.replace('0x1000000,0x1200000,0x1800000','0x1000000,0x1e00000,0x1f00000')
    fixture=fixture[:fixture.index('    hits=Counter()')]+r'''
    for k in (1,2):
        addr,count,_=renderers[k]
        ops=list(decoder.disasm(read(addr,count),addr))
        assert len(ops)*4==count and ops[-1].mnemonic=='ret'
        branches=[op for op in ops if op.mnemonic.startswith(('b','cb','tb','ret'))]
        assert [op.mnemonic for op in branches]==['cbz','cbnz','ret']
        assert branches[0].op_str.startswith('w1,') and branches[0].operands[1].imm==ops[-1].address
        assert addr<branches[1].operands[1].imm<branches[1].address
        arg={'w3','x3'}
        reads=[];writes=[]
        for op in ops:
            r,w=op.regs_access()
            if arg.intersection(op.reg_name(i) for i in r):reads.append(op.address-addr)
            if arg.intersection(op.reg_name(i) for i in w):writes.append(op.address-addr)
        if k==1:
            assert not reads and not writes
        else:
            assert reads==[0x60,0xb0,0xb4] and writes==[0x38,0xa8]
            assert ops[0x38//4].mnemonic=='add' and ops[0x38//4].op_str.startswith('w3, w13,')
            assert ops[0xa8//4].mnemonic=='and' and ops[0xa8//4].op_str.startswith('x3, x16,')
        print('PASS k%d pinned %d instructions, incoming x3 unused' % (k,len(ops)),flush=True)

    # Verify output and guard bytes against the unchanged original with
    # flags zero, then check the fast CPU kernel and all four source taps.
    flags=(0,1,2,3,0xff,0x100,0x80000000,0xffffffff,0x12345678,0x55aa55aa)
    cases=Counter()
    def check(k,w,h,stride,n,x,y,dx):
        tex=src+0x40000-h*stride
        assert tex>=src
        setup(w,h,stride,x,y,dx,0,0,1.,0.,tex)
        offset=4096-n*4
        prepare()
        call(renderers[k][0],sd,n,ref+offset,0)
        expected=bytes(em.mem_read(ref,4096))
        assert expected[:offset]==guard[:offset]
        assert call(code+fn['_zd_pixels'],sd,n,out+offset,k) in (1,2,3)
        assert bytes(em.mem_read(out,4096))==expected,(k,w,h,n,x,y,dx)
        if dx==65536 and (x&65535)==32768 and (y&65535)==32768:
            if 0<=(x>>16)<=w-n and 0<=(y>>16)<h:
                raw=em.mem_read(tex+stride*(y>>16)+4*(x>>16),4*n)
                assert expected[offset:]==raw
                cases['copy']+=1
        for flag in flags:
            em.mem_write(out,guard)
            call(native[k],sd,n,out+offset,flag)
            assert bytes(em.mem_read(out,4096))==expected,(k,w,h,n,x,y,dx,flag)
            cases['comparisons']+=1
            cases['pixels']+=n
        cases['rows']+=1

    for k in (1,2):
        for weight in range(256):
            # Match the 623-wide source and 256-wide unit-step spans.
            check(k,623,16,2492+(weight%4)*4,256,255*65536+32768,
                  14*65536+32768+(weight<<8),65536)
        for n in (1,7,16,96,128,255,256):
            for pad in (0,3,16):
                for x0 in (0,1):
                    check(k,n+2,2,(n+2)*4+pad,n,x0*65536+32768,32768,65536)
            if k==2:
                # Last row and column abut the guard page. Include clamps.
                for x,y,dx in ((32768,98304,65536),(-65536,-65536,65536),
                               (n*65536,3*65536,-65536)):
                    check(k,n,2,4*n,n,x,y,dx)
    print('PASS k1/k2 nonzero flags, original vs linked, Q8 weights, guards, odd pitch and edges',
          dict(cases),flush=True)
'''
    env={'__file__':str(path),'__name__':'flags107'}
    exec(compile(fixture,str(path),'exec'),env)
    old=sys.argv
    try:
        sys.argv=[str(path),'--stage',str(client['stage']),'--linked','--expect-sha256',client['library_pin']]
        env['main']()
    finally:
        sys.argv=old


if __name__=='__main__':
    main()
