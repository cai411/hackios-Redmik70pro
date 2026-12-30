"""Rebuild z61 with a single managed CoreAnimation preference in the RAM seed."""
from pathlib import Path
import hashlib
import plistlib
import runpy
import stat
import struct
import zlib

tools = Path(__file__).resolve().parent
prior = runpy.run_path(str(tools / 'manet_var53c37z61_image.py'))
base = prior['base']
root = base['root']
client = runpy.run_path(str(tools / 'manet-z64-user.py'))
parts = client['stage']
pins = dict(prior['pins'])
lib = base['lib']
pins[lib] = ('libhakios26.dylib', 6, client['library_pin'])
mk, apfs, files, sha = (base[n] for n in ('mk', 'apfs', 'files', 'sha'))
source = root / 'tmp/var53c37z61/system.apfs'
folder = root / 'tmp/var53c37z64'
source_hash = 'e73314804b1daa6a84f4ada47036867d79e4dfd2431314f8034b966f3301250d'
skel = 'private/etc/var.skel'
seed = 'hakios/var/ca64.plist'
pref = 'CAEnableDeepFramebuffer'
managed = '/private/var/Managed Preferences/mobile/.GlobalPreferences.plist'
user = 'hakios/var/mobile/Library/Preferences/.GlobalPreferences.plist'
qc = 'System/Library/Frameworks/QuartzCore.framework/default.metallib'
qc_hash = '342e3ee16a83e7b04837dcdadf4a786020711e3179afcf0ca50a461e7331218b'
skel_hash = 'beaf26be06af912d4b406f4a0466cda6c60c11b518bb5903b76c356b72c8cabc'


def seed_files(original):
    if hashlib.sha256(original).hexdigest() != skel_hash or not original.endswith(b'\n'):
        raise ValueError('unexpected z61 var.skel')
    rows = [line.split('\t') for line in original.decode().splitlines()]
    parents = ['/private/var/Managed Preferences', managed.rsplit('/', 1)[0]]
    if any(['d', '755', '0', '0', name] not in rows for name in parents):
        raise ValueError('managed directories missing')
    if any(managed in row for row in rows):
        raise ValueError('keep existing managed preferences')
    # The image is attached at /hakios. init copies this file before launchd.
    line = f'f\t644\t0\t0\t{managed}\t/hakios/{seed}\n'.encode()
    if len(original) + len(line) >= 16384 or len(b'/hakios/' + seed.encode()) >= 256:
        raise ValueError('init buffer size')
    return {skel: original + line, seed: plistlib.dumps({pref: False}, fmt=plistlib.FMT_BINARY)}


def checked_inputs():
    check = base['layout']['checked_inputs']
    check.__globals__.update(PARTS=parts, PINS=pins)
    return {**check(), **seed_files(files(source, [skel])[skel])}


class Volume(base['common']['Snapshot']):
    def collect(self):
        self.collect_existing()
        nodes = {node.oid: node for node, parent in self.items}
        client_node = nodes[self.src.lookup('/' + lib)[0]]
        template = nodes[self.src.lookup('/' + skel)[0]]
        if (client_node.oid not in self.data or template.oid not in self.inline
                or self.src.lookup('/' + seed) or self.src.lookup(managed)):
            raise ValueError('unexpected z61 storage')
        client_node.size = len(self.inputs[lib])
        self.data[client_node.oid] = ('file', str(client['library']), client_node.size)
        new = mk.Node('ca64.plist', stat.S_IFREG | 0o644)
        new.oid, new.uid, new.gid = self.new_oid(), 0, 0
        self.items.append((new, self.src.lookup('/hakios/var')[0]))
        for node, key in ((template, skel), (new, seed)):
            node.size = len(self.inputs[key])
            attr = struct.pack('<IIQ', mk.DECMPFS_MAGIC, mk.DECMPFS_ZLIB_ATTR, node.size)
            attr += zlib.compress(self.inputs[key], 9)
            if len(attr) > mk.XATTR_MAX_EMBEDDED:
                raise ValueError('oversize decmpfs attribute')
            self.inline[node.oid] = attr


def build():
    if folder.exists():
        raise FileExistsError(folder)
    for key, (name, kind, digest) in pins.items():
        if key != lib:
            data = client['base']['pinned'](prior['parts'] / name, digest)
            if not (parts / name).exists():
                with (parts / name).open('xb') as f:
                    f.write(data)
    expected = checked_inputs()
    before = files(source, [*pins, user, qc, skel])
    if (source.stat().st_size != base['layout']['SIZE'] or sha(source) != source_hash
            or sha(client['library']) != client['library_pin']
            or hashlib.sha256(before[lib]).hexdigest() != prior['pins'][lib][2]
            or hashlib.sha256(before[qc]).hexdigest() != qc_hash
            or any(before[k] != expected[k] for k in pins if k != lib)):
        raise ValueError('input drift')
    print('z61 image, backend and QuartzCore verified', flush=True)
    inventory = runpy.run_path(str(tools / 'check-var49y.py'))['inventory']
    want = inventory(source)
    for key in (lib, skel):
        want[key] = want[key][:3] + (len(expected[key]),)
    want[seed] = (stat.S_IFREG | 0o644, 0, 0, len(expected[seed]))
    folder.mkdir()
    partial = folder / 'building.apfs'
    with source.open('rb') as stream:
        archive = apfs.Container(str(source))
        try:
            volume = Volume(0, 'system', mk.Node('', 0), True, 1794542400000000000, stream, ['hakios'])
            volume.src = apfs.pick_volume(archive, None)
            volume.inputs = expected
            image = mk.Container([volume], 0, 'system.apfs')
            volume.collect()
            image.block_count = source.stat().st_size // mk.BS
            free = image.block_count - image._layout(image.block_count)
            if free <= 0:
                raise ValueError('RAM2c overflow')
            print('RAM2c free blocks', free, flush=True)
            image.write(str(partial))
        finally:
            archive.close()
    if partial.stat().st_size != source.stat().st_size or inventory(partial) != want:
        raise ValueError('inventory changed')
    expected.update({user: before[user], qc: before[qc]})
    if files(partial, expected) != expected:
        raise ValueError('APFS readback mismatch')
    digest = sha(partial)
    partial.rename(folder / 'system.apfs')
    with (folder / 'verified.sha256').open('x') as f:
        f.write(digest + '\n')
    print('z64 verified entries', len(want), 'sha256', digest, flush=True)


if __name__ == '__main__':
    build()
