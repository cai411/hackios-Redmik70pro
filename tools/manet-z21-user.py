"""Stage z21 on Windows. Run with --verify after manet-z21-link.sh in Kali."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys

tools = Path(__file__).resolve().parent
root = tools.parent
old = root / 'out/z16f1-parts'
stage = root / 'out/z21-parts'
library = stage / 'libhakios26.dylib'


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Unexpected input {path}')
    return data


def once(src, key, replacement):
    if src.count(key) != 1:
        raise ValueError(f'Unexpected number of matches for {key!r}')
    return src.replace(key, replacement)


def inputs():
    display = pinned(old / 'display.c', '5920c14e7af873becf5628296450ffdfa79f98af5de6aa2eceab2e81c73f51c2')
    pixels = pinned(old / 'pixels.o', '8659669c7f7b9f382bd8638ca856cb0fce1440d73d3fc843aebeb1335fa170bb')
    client = pinned(tools / 'manet-z16f1-client.inc', '17fad4330f51f34131471adb8dc9d563843f53a0e3cc0f6e384b06642dc2be40').decode()
    ready = pinned(tools / 'manet-z16f1-ready.inc', '96107d9cba4e608a9f8063883d66811c63ac1dd4da6ec089b067936321c6ef26').decode()
    render = pinned(tools / 'manet-z16f-render.inc', '93dd832739ad31edbc262838b9cf5c551ae61fb6e513eab78cf3d0497264bdff')
    pinned(tools / 'manet-z16f-24B119.inc', 'ba4b8d3a6d3dbdab34774e0f6329e7c4d82b0a8d03b195d6174fcb3dcc5481b1')
    pinned(tools / 'manet-z16e-render.inc', '2664a73c95d0123fb4f127ddd755f7dd848a46eca469e5d593337aab725248eb')
    # Four times as many independent SDF lines. Include both shape
    # dimensions and both steps, retain the complete key comparison.
    render = once(render, b'ZF_SIZE=1024', b'ZF_SIZE=4096')
    render = once(render, b'zf_lines[hash>>22]', b'zf_lines[hash>>20]')
    render = once(render,b'    x=(x^(x>>16))*0x7feb352du;',b'''    unsigned e,f;
    memcpy(&e,q->shape+1,4);memcpy(&f,q->step+1,4);
    x^=e*0x27d4eb2du+f*0xc2b2ae35u;
    x=(x^(x>>16))*0x7feb352du;''')
    # Run the packed version in the original reference comparisons as
    # well as on qualified variable-width rows. Never skip verification.
    render = once(render, b'static unsigned zf_accept,', b'#include "manet-z21-over.h"\nstatic unsigned zf_accept,')
    assert render.count(b'zf_over((const void *)fg') == 2
    render = render.replace(b'zf_over((const void *)fg', b'ca21_over((const void *)fg')
    client = once(client, 'static bool zd_change(',
                  'static unsigned ca21_served;\n#include "manet-z21-client.inc"\nstatic bool zd_change(')
    client = once(client, '    unsigned n=ZB_ADD(zb_attempts);',
                  '''    unsigned n=ZB_ADD(zb_attempts);
    if(ca21_blend(a->data,b->data,out->data,n)){
        ZB_ADD(ca21_served);
        return 0;
    }''')
    client = once(client, '        ze_polls++;', '        ze_polls++;\n        ca21_poll();')
    # A row actually returned by z21 never entered the legacy z16 CPU/reuse path.
    # Preserve the old sample ordinal and exclude that row from both legacy totals.
    client = once(client, '    unsigned attempts=ZB_GET(zb_attempts),hits=ZB_GET(zb_hits);',
                  '''    unsigned served=ZB_GET(ca21_served);
    unsigned attempts=ZB_GET(zb_attempts)-served,hits=ZB_GET(zb_hits);''')
    ready = once(ready, '    zf_dump();', '    zf_dump();\n    ca21_dump();')
    return {
        'display.c': display,
        'manet-z21-over.h': (tools / 'manet-z21-over.h').read_bytes(),
        'pixels.o': pixels,
        'manet-z16f1-client.inc': client.encode(),
        'manet-z16f1-ready.inc': ready.encode(),
        'manet-z16f-render.inc': render,
        'manet-z21-client.inc': (tools / 'manet-z21-client.inc').read_bytes(),
        'manet-z21-planes.h': (tools / 'manet-z21-planes.h').read_bytes(),
    }


def prepare():
    if library.exists():
        raise FileExistsError(library)
    stage.mkdir(exist_ok=True)
    sources = inputs()
    for name, data in sources.items():
        path = stage / name
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f'Conflicting staged input {path}')
    for name, data in sources.items():
        path = stage / name
        if not path.exists():
            with path.open('xb') as stream:
                stream.write(data)
    subprocess.run(['clang', '-target', 'arm64e-apple-ios27.2',
                    '-isysroot', 'D:/ios/work/sdk/iPhoneOS27.2.sdk',
                    '-ffp-contract=off', '-c', '-I', tools, '-I', root / 'tmp/libsrc',
                    '-fblocks', '-O2', stage / 'display.c', '-o', stage / 'display.o'],
                   cwd=root, check=True)
    print(stage.name+' display.o', sha256((stage / 'display.o').read_bytes()).hexdigest(), flush=True)


expected_library='79376c2a2f29d1a9f69dee9f5478270739bfaf0618f8a73505534eeac957b742'

def verify(full=False):
    for name, data in inputs().items():
        if (stage / name).read_bytes() != data:
            raise ValueError(f'Changed staged input {name}')
    data = library.read_bytes()
    pages = runpy.run_path(str(tools / 'test_tramp_signature.py'))['checked_pages'](data)
    print(stage.name+' library', len(data), sha256(data).hexdigest(), pages, 'signed pages', flush=True)
    # The expanded CA cache extends past the z16f test's 2 MiB return address.
    # Keep all reference pins and checks. Move the synthetic return and stack
    # into the unused gap immediately below the first fixture at 0x2000000.
    path = tools / 'manet-z16f-pixel-test.py'
    src = pinned(path, '200e79d2177e69234af944e268a39e4b01958b3bf24fe92226ac74f897aa615d').decode()
    src = once(src, '0x1000000,0x1200000,0x1800000', '0x1000000,0x1e00000,0x1f00000')
    suite = {'__name__': 'z21_pixels', '__file__': str(path)}
    exec(compile(src, str(path), 'exec'), suite)
    suite['test'](stage, True, not full)
    if full:
        path=tools/'manet-z16e-pixel-test.py'
        src=pinned(path,'7e754449969e2394ebb9dbbc3381c17eff54d4ee856680d6bf18b54f8433bd30').decode()
        src=once(src,'0x1000000,0x1200000,0x1800000','0x1000000,0x1e00000,0x1f00000')
        extended={'__name__':'z21_extended','__file__':str(path)}
        exec(compile(src,str(path),'exec'),extended)
        old_args=sys.argv
        try:
            sys.argv=[str(path),'--stage',str(stage),'--linked','--expect-sha256',
                      expected_library]
            extended['main']()
        finally:
            sys.argv=old_args
    edges = pinned(root / 'dist/z16f-boundary.txt', '59e81b3d8e7af26440ef0d25990b846b60385d63640235b0e2b2196ecd88bb15')
    rows = [list(map(float, line.split())) for line in edges.decode('utf-8-sig').splitlines()]
    assert len(rows) == 24 and suite['test'](stage, True, True, rows) == 0
    print('24/24 supercircle boundary rows exact', flush=True)
    runpy.run_path(str(tools / 'manet-z16f1-pixel-test.py'))['test'](stage, True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--verify', action='store_true')
    cli.add_argument('--full', action='store_true', help='Run all linked sampler and matrix comparisons')
    args = cli.parse_args()
    verify(args.full) if args.verify or args.full else prepare()
