"""Build the scoped IOSurface import in a new, offline z19b-derived runtime."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

tools = Path(__file__).resolve().parent
out = tools.parent / 'out'
work = out / 'z20a5-bridge'
parts = out / 'z20a5-parts'


def port(directory, previous):
    patch = runpy.run_path(str(tools / 'manet-z19b-runtime.py'))['patch']
    runtime = patch(directory, previous)
    src = directory / 'drivers/AdrenoMetal/bridge/NativeMetalResources.rs'
    original = (out / 'z19b-bridge' / src.relative_to(directory)).read_bytes()
    if sha256(original).hexdigest() != 'cdafe8b6209f9ffbbae7b18f341314d61c8105c7d3d8aa0c358ec5fe2d0d1717':
        raise ValueError(src)
    anchor = b'let imported = mapping.page_pointer();'
    if original.count(anchor) != 1:
        raise ValueError('unexpected import path')
    data = original.replace(anchor, b"""// The retained, non-planar IOSurface has a stable pixel mapping.
            // Keep the alias for permissions and lifetime, but give the KMD the
            // exact registered address. Ordinary no-copy imports still use aliases.
            unsafe extern "C" {
                fn manet_retained_pixels(base: *mut u8, bytes: u64) -> bool;
            }
            let direct = release.is_some() && !requested_read_only && mapping.is_writable()
                && options.storage_mode() == StorageMode::Shared
                && mapping.offset() == 0 && mapping.page_length() == length
                // SAFETY: only compares against the current synchronous surface call.
                && unsafe { manet_retained_pixels(pointer.as_ptr(), length) };
            let imported = if direct { pointer } else { mapping.page_pointer() };""")
    if src.read_bytes() not in (original, data):
        raise ValueError('unexpected private bridge')
    src.write_bytes(data)
    return sha256(runtime.encode() + data).hexdigest()[:32]


if __name__ == '__main__':
    if sys.argv[1:] == ['--object']:
        build = runpy.run_path(str(tools / 'manet-z19-bridge-object.py'))['build']
        build.__globals__.update(work=parts, release=parts/'target/arm64e-apple-ios/release')
        build(work)
    elif sys.argv[1:] == ['--ir']:
        lock = work/'build/Cargo.lock'
        lock.parent.mkdir(parents=True, exist_ok=True)
        data = (out/'z18-bridge/build/Cargo.lock').read_bytes()
        if sha256(data).hexdigest() != '26af452c7d3b29eb9070272b451e7464d9753ce3772deee0f3599f69db237059':
            raise ValueError('dependency lock')
        if not lock.exists():
            lock.write_bytes(data)
        if lock.read_bytes() != data:
            raise ValueError(lock)
        main = runpy.run_path(str(tools / 'manet-z18-bridge.py'))['main']
        main.__globals__['WORK'] = work
        main(port=port, parts=parts, cargo_home=out/'z18-bridge/cargo-home')
    else:
        raise SystemExit('expected --ir or --object')
