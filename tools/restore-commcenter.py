"""Add the missing stock CommCenter executable to a separate manet APFS image.

Use only the pinned mkapfs-generated var50a snapshot. Reuse its compressed
streams verbatim and regenerate metadata with mkapfs. No launchd changes.
"""
from pathlib import Path
import hashlib
import runpy
import stat
import struct
import tempfile

builder = runpy.run_path(str(Path(__file__).with_name("container-image.py")))
apfs, mk, root = (builder[k] for k in ("apfs", "mkapfs", "ROOT"))
program = "System/Library/Frameworks/CoreTelephony.framework/Support/CommCenter"
stock = builder["WORK"] / "rootfs" / program
base = root / "tmp/var50a/system.apfs"
output = root / "tmp/var50b"
original_hash = "df104ecbb860794bfc5876dc67daeb2daa3b4d82be5f4a549328650b1d617111"
program_hash = "8370db22b87cfc8e74429773b4b4944ab766599683385c3a342c2a5dfa237cb2"


class Snapshot(mk.Volume):
    def collect_existing(self):
        self.items, self.data, self.decmpfs, self.inline = [], {}, {}, {}
        parents, attrs, entries, extents = {}, {}, {}, {}
        for key, val in self.src.tree.iter_from(lambda _: False):
            x = struct.unpack_from("<Q", key)[0]
            oid, kind = x & apfs.OBJ_ID_MASK, x >> apfs.OBJ_TYPE_SHIFT
            if kind == apfs.TYPE_INODE:
                entries[oid] = apfs.Inode(self.src, oid, val)
            elif kind == apfs.TYPE_DIR_REC:
                child = struct.unpack_from("<Q", val)[0]
                parents[child] = oid, key[12:].split(b"\0", 1)[0].decode("utf8")
            elif kind == apfs.TYPE_FILE_EXTENT:
                length, block = struct.unpack_from("<QQ", val)
                if oid in extents or not block or struct.unpack_from("<Q", key, 8)[0]:
                    raise ValueError("Expected a single plain extent per stream")
                extents[oid] = block * mk.BS, length & apfs.J_FILE_EXTENT_LEN_MASK
            elif kind == apfs.TYPE_XATTR:
                n = key[10:].split(b"\0", 1)[0].decode()
                size = struct.unpack_from("<H", val, 2)[0]
                attrs.setdefault(oid, {})[n] = val[4:4+size]
        self.next_oid = max(max(extents), max(entries)) + 1
        for oid, ino in entries.items():
            if oid == mk.ROOT_DIR_INO:
                self.root.oid, self.root.mode = oid, ino.mode
                self.root.uid, self.root.gid = ino.owner, ino.group
            if oid < mk.MIN_USER_INO:
                continue
            parent, name = parents[oid]
            node = mk.Node(name, ino.mode)
            node.oid, node.uid, node.gid = oid, ino.owner, ino.group
            self.items.append((node, parent))
            attr = attrs.pop(oid, {})
            sid, length = oid, 0
            if ino.is_link:
                node.target = attr.pop("com.apple.fs.symlink").rstrip(b"\0")
            elif ino.is_reg:
                node.size = ino.uncompressed_size or (ino._dstream or (0,))[0]
                if "com.apple.decmpfs" in attr:
                    header = attr.pop("com.apple.decmpfs")
                    if "com.apple.ResourceFork" in attr:
                        sid, length = struct.unpack_from("<QQ", attr.pop("com.apple.ResourceFork"))
                        self.decmpfs[oid] = (header, sid)
                    else:
                        self.inline[oid] = header
                else:
                    length = node.size
            if attr:
                raise ValueError(f"Unknown xattrs for {name}")
            if length:
                offset, capacity = extents.pop(sid)
                if length > capacity:
                    raise ValueError("Short stream")
                self.data[sid] = ("spool", offset, length)
        if attrs or extents:
            raise ValueError("Unrecognized streams in snapshot")

    def collect(self):
        self.collect_existing()
        if self.src.lookup("/" + program):
            raise ValueError("Unexpected source layout")
        parent = self.src.lookup("/" + program.rsplit("/", 1)[0])[0]
        exe = mk.Node("CommCenter", stat.S_IFREG | 0o755)
        exe.size, exe.oid = stock.stat().st_size, self.new_oid()
        self.items.append((exe, parent))
        sid = self.new_oid()
        self.decmpfs[exe.oid] = (struct.pack("<IIQ", mk.DECMPFS_MAGIC, mk.DECMPFS_ZLIB_RSRC, exe.size), sid)
        self.data[sid] = ("file", str(self.resource), self.resource.stat().st_size)


def build():
    output.mkdir(exist_ok=True)
    target = output / "system.apfs"
    partial = output / "building.apfs"
    if target.exists() or partial.exists():
        raise FileExistsError("Keep the previous build")
    payload = stock.read_bytes()
    if hashlib.sha256(payload).hexdigest() != program_hash:
        raise ValueError("Unexpected CommCenter release")
    with tempfile.TemporaryDirectory(dir=root / "dist") as temp:
        source = Path(temp) / "source.apfs"
        digest = hashlib.sha256()
        with base.open("rb") as src, source.open("xb") as dst:
            while chunk := src.read(4 << 20):
                digest.update(chunk)
                dst.write(chunk)
        if digest.hexdigest() != original_hash:
            raise ValueError("Not the verified var50a snapshot")
        builder["image_files"](source, [])
        archive = apfs.Container(str(source))
        try:
            with source.open("rb") as spool:
                v = Snapshot(0, "system", mk.Node("", 0), True, 1794542400000000000, spool, ["hakios"])
                v.src = apfs.pick_volume(archive, None)
                v.resource = Path(temp) / "CommCenter.rsrc"
                kind, data = mk.compressed_fork(str(stock))
                if kind != "rsrc":
                    raise ValueError("Unexpected compression")
                v.resource.write_bytes(data)
                out = mk.Container([v], 256, target.name)
                out.layout()
                print("New image", v.counts, out.block_count * mk.BS, flush=True)
                out.write(str(partial))
        finally:
            archive.close()
        inventory = runpy.run_path(str(root / "tools/check-var49y.py"))["inventory"]
        old, new = inventory(source), inventory(partial)
        if new.pop(program) != (stat.S_IFREG | 0o755, 0, 0, len(payload)) or old != new:
            raise ValueError("Unexpected inventory changes")
        expected = builder["image_files"](source, [builder[k] for k in ("LIB","CACHE","TRAMP","SURF","SKEL","INFO")])
        expected[program] = payload
        if builder["image_files"](partial, expected) != expected:
            raise ValueError("Readback mismatch")
    with partial.open("rb") as stream:
        result = hashlib.file_digest(stream, "sha256").hexdigest()
    partial.rename(target)
    (output / "verified.sha256").write_text(result + "\n")
    print("Single addition verified", result)


if __name__ == "__main__":
    build()
