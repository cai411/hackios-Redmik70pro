"""Build a private untimed Metal runtime for the manet RAM driver."""
from pathlib import Path
import hashlib, runpy, sys

root = Path(__file__).resolve().parents[1]
old = root/'out/z18-bridge'
work = root/'out/z19b-bridge'
parts = root/'out/z19b-parts'

def patch(work, previous):
    runtime = work/'metal2vulkan/crates/metal2vulkan-runtime/src'
    stamp = hashlib.sha256(previous.encode())
    def edit(name, digest, edits):
        path = runtime/name
        original = (old/path.relative_to(work)).read_bytes()
        if hashlib.sha256(original).hexdigest() != digest:
            raise ValueError(name)
        text = original.decode().replace('\r\n', '\n')
        for before, after in edits:
            if text.count(before) != 1:
                raise ValueError((name, before))
            text = text.replace(before, after)
        data = text.encode()
        if path.read_bytes() == original:
            path.write_bytes(data)
        if path.read_bytes() != data:
            raise ValueError('unexpected private source ' + name)
        stamp.update(data)

    # This service has no persistent GPU clock. Do not enable the extension,
    # emit timestamp queries, or return synthetic GPU time. Keep queue fences.
    edit('floor.rs','03bb0078a524e049be7841d9d60458ff336d6bd8136e13f93ea3e443a35a7e3c',[
        ('    ash::ext::calibrated_timestamps::NAME,\n',''),
        ('pub const TIME_DOMAINS: [vk::TimeDomainKHR; 2] =\n    [vk::TimeDomainKHR::DEVICE, crate::times::HOST_DOMAIN];',
         'pub const TIME_DOMAINS: [vk::TimeDomainKHR; 0] = [];'),
        ('\n        | vk::MemoryPropertyFlags::HOST_CACHED.as_raw(),',
         ', // Host caching is optional, visibility and coherence are mandatory.'),
    ])
    edit('times.rs','2f853c79bf74a0b440b25dcbf22040d5346c3a6b437ca858a18685ad4b8a7cdb',[
        ('        let infos = [','        if crate::floor::TIME_DOMAINS.is_empty() { return None; }\n        let infos = ['),
        ('        if let Some(pair) = state.free.pop() {','        if crate::floor::TIME_DOMAINS.is_empty() { return None; }\n        if let Some(pair) = state.free.pop() {'),
    ])
    # Round dedicated shared buffers to an XNU page. The allocator still
    # takes max(granule, device.bufferImageGranularity) for suballocation.
    edit('memory.rs','9a0b2488cbca0ab30f399874acc648a66d296160ae2ae75cd0fdaf127efd68e0',[
        ('pub(crate) const GRANULE: u64 = 64 << 10;', 'pub(crate) const GRANULE: u64 = 16 << 10;'),
    ])
    key = stamp.hexdigest()[:32]
    print('manet runtime', key, flush=True)
    return key

if __name__ == '__main__':
    if sys.argv[1:] != ['--ir']:
        raise SystemExit('expected --ir')
    (work/'build').mkdir(parents=True,exist_ok=True)
    lock = work/'build/Cargo.lock'
    if not lock.exists():
        lock.write_bytes((old/'build/Cargo.lock').read_bytes())
    if hashlib.sha256(lock.read_bytes()).hexdigest() != '26af452c7d3b29eb9070272b451e7464d9753ce3772deee0f3599f69db237059':
        raise ValueError('dependency lock')
    main = runpy.run_path(str(root/'tools/manet-z18-bridge.py'))['main']
    main.__globals__['WORK'] = work
    main(port=patch, parts=parts, cargo_home=old/'cargo-home')
