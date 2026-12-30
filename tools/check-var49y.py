"""Compare the post-archive system image inventory with the booted var49x image."""
from pathlib import Path
import plistlib
import runpy
import struct

config = runpy.run_path(str(Path(__file__).with_name("container-image.py")))
apfs = config["apfs"]
files = config["image_files"]
tmp = config["ROOT"] / "tmp"


def inventory(image):
    files(image, [])  # install the Windows positional reader
    c = apfs.Container(str(image))
    try:
        vol = apfs.pick_volume(c, None)
        parents, metadata = {}, {}
        for k, data in vol.tree.iter_from(lambda _: False):
            key = struct.unpack_from("<Q", k)[0]
            oid, kind = key & apfs.OBJ_ID_MASK, key >> apfs.OBJ_TYPE_SHIFT
            if kind == apfs.TYPE_INODE:
                ino = apfs.Inode(vol, oid, data)
                size = ino.uncompressed_size or (ino._dstream or (0,))[0]
                metadata[oid] = (ino.mode, ino.owner, ino.group, size)
            elif kind == apfs.TYPE_DIR_REC:
                child = struct.unpack_from("<Q", data)[0]
                name = k[12:].split(b"\0", 1)[0].decode("utf8")
                parents[child] = (oid, name)

        def name(i):
            if i <= 2:
                return ""
            p, leaf = parents[i]
            return (name(p) + "/" + leaf).lstrip("/")

        for alias in ("dyldc", "etc", "var", "tmp"):
            oid = vol.lookup("/" + alias)[0]
            metadata[oid] += (vol.xattrs(oid)["com.apple.fs.symlink"][1],)
        return {name(i): metadata[i] for i in parents}
    finally:
        c.close()


def check():
    x, y = (tmp / v / "system.apfs" for v in ("var49x", "var49y"))
    old, new = inventory(x), inventory(y)
    cache, surf = config["CACHE"], config["SURF"]
    changes = sorted(p for p in old.keys() | new.keys() if old.get(p) != new.get(p))
    if changes != sorted([cache, surf]) or surf in old or new[cache][:3] != old[cache][:3]:
        raise ValueError(f"{len(changes)} unexpected inventory differences: {changes[:10]}")
    print("Inventory entries including APFS internal directories:", len(old), "->", len(new))
    for alias in ("dyldc", "etc", "var", "tmp"):
        print(alias, "->", new[alias][-1].rstrip(b"\0").decode())
    a, b = (plistlib.loads(files(image, [cache])[cache]) for image in (x, y))
    job = b["LaunchDaemons"].pop("/System/Library/LaunchDaemons/org.hakios.iso-test.plist")
    if a != b or job["ProgramArguments"] != ["/hakios/" + surf] or job["UserName"] != "mobile":
        raise ValueError("Not the expected single additional mobile job")
    print("Changed paths:", changes, "single additional job OK")


if __name__ == "__main__":
    check()
