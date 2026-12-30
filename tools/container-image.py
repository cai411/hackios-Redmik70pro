"""Build manet container diagnostics with in-memory file overrides. Never edit the input tree."""
import argparse
import hashlib
import os
from pathlib import Path
import plistlib
import runpy
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
# Canonical storage is the archive drive.  The legacy D:\ios path is a
# compatibility junction to this same directory, so no large artifact is
# stored on D:.
WORK = Path("E:/ios-archive/work")
TREE = WORK / "image-tree-lcl-candidate-var47"
MANIFEST = WORK / "system.var47.manifest"
CACHE = "System/Library/xpc/launchd.plist"
LIB = "hakios/lib/libhakios26.dylib"
SKEL = "private/etc/var.skel"
TRAMP = "usr/lib/libobjc-trampolines.dylib"
CHECK = "hakios/dlopen_test"
SURF = "hakios/surf_test"
INFO = "System/Library/CoreServices/SpringBoard.app/Info.plist"
sys.path.insert(0, str(ROOT / "hk/tools/apfs"))
import apfs
import mkapfs


def image_files(image, paths):
    # os.pread is not available on the Windows host. Each reader owns its fd.
    def read(self, offset, length):
        import msvcrt
        msvcrt.setmode(self.fd, os.O_BINARY)
        os.lseek(self.fd, offset, os.SEEK_SET)
        return os.read(self.fd, length)
    if os.name == "nt":
        apfs.RawImage.read = read
    container = apfs.Container(str(image))
    try:
        volume = apfs.pick_volume(container, None)
        return {p: volume.inode(volume.lookup("/" + p)[0]).contents() for p in paths}
    finally:
        container.close()


def restore_layout(root):
    """Reverse archive directory flattening in the packer's tree only."""
    def merge(dst, src):
        for name, child in src.children.items():
            if name not in dst.children:
                dst.children[name] = child
            elif stat.S_ISDIR(child.mode) and stat.S_ISDIR(dst.children[name].mode):
                merge(dst.children[name], child)
            else:
                raise ValueError(f"Ambiguous archived file: {child.source}")

    rows = [s.split("\t") for s in MANIFEST.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if len(row) < 5 or row[3] not in ("dyldc", "etc", "var", "tmp"):
            continue
        alias = root.children.get(row[3])
        if alias and stat.S_ISDIR(alias.mode):
            dest = root
            for part in row[4].split("/"):
                dest = dest.children[part]
            merge(dest, alias)
            del root.children[row[3]]  # apply_manifest recreates the link

    # apply_manifest skips missing regular files. Reject incomplete inputs
    # here, after reading the tree with the packer's long-path support.
    for row in rows:
        if len(row) < 4 or not row[0].startswith("10"):
            continue
        dest = root
        *parts, leaf = row[3].split("/")
        for part in parts:
            dest = dest.children[part]
        if leaf not in dest.children:
            raise ValueError(f"Archive is missing {row[3]}")


def prepare(out):
    files = image_files(WORK / "system27-var49t.apfs", [LIB, CACHE, SKEL])
    skel = TREE / SKEL
    if not skel.is_file():
        skel = TREE / "etc/var.skel"
    if files[CACHE] != (TREE / CACHE).read_bytes() or files[SKEL] != skel.read_bytes():
        raise ValueError("Candidate config has changed since var49t")
    config = plistlib.loads(files[CACHE])
    for job in ("appprotectiond", "containermanagerd", "containermanagerd.system"):
        entry = config["LaunchDaemons"][f"/System/Library/LaunchDaemons/com.apple.{job}.plist"]
        entry["StandardErrorPath"] = "/dev/console"
        entry["StandardOutPath"] = "/dev/console"
        entry.setdefault("EnvironmentVariables", {}).update(
            OS_ACTIVITY_DT_MODE="YES", ACTIVITY_LOG_STDERR="1", CFLOG_FORCE_STDERR="1")
    if out.name in ("var49v", "var49w", "var49x", "var49y"):
        # Use the project's own dlopen smoke test as an ordinary, non-root
        # job. The program exits after asking dyld to load the library.
        files[TRAMP] = runpy.run_path(str(ROOT / "tools/mk_tramp_dylib.py"))["build"]()
        if files[TRAMP][:0xc000] != (TREE / TRAMP).read_bytes()[:0xc000]:
            raise ValueError("Unexpected executable code change")
        program = out / "dlopen_test"
        if not program.exists():
            reference = ROOT / "tmp/var49v/dlopen_test"
            if out.name in ("var49w", "var49x", "var49y") and reference.is_file():
                # Hold the smoke-test binary fixed so the TCC diagnosis changes
                # only the purpose string in SpringBoard's Info.plist.
                program.write_bytes(reference.read_bytes())
            else:
                sdk = WORK / "sdk/iPhoneOS27.2.sdk"
                subprocess.run(["clang", "-target", "arm64-apple-ios16.0", "-isysroot", sdk,
                                "-O1", "-fuse-ld=lld", "-nostdlib", "-Wl,-adhoc_codesign",
                                "-o", program, ROOT / "hk/userland/userland/src/dlopen_test.c",
                                sdk / "usr/lib/libSystem.B.tbd"], check=True)
        files[CHECK] = program.read_bytes()
        label = "org.hakios.objc-load-test"
        config["LaunchDaemons"][f"/System/Library/LaunchDaemons/{label}.plist"] = {
            "Label": label, "UserName": "mobile", "RunAtLoad": True,
            "ProgramArguments": ["/hakios/" + CHECK, "/" + TRAMP],
            "StandardOutPath": "/dev/console", "StandardErrorPath": "/dev/console",
        }
    if out.name == "var49y":
        # Standalone, uninjected IOSurface lifetime/integrity probe. It runs as
        # an ordinary mobile job; neither its code nor any system binary is
        # patched. Output on the kernel console records created/released IDs.
        files[SURF] = (ROOT / "tmp/surf_test_iso").read_bytes()
        label = "org.hakios.iso-test"
        config["LaunchDaemons"][f"/System/Library/LaunchDaemons/{label}.plist"] = {
            "Label": label, "UserName": "mobile", "RunAtLoad": True,
            # The system volume is mounted at /hakios, just as for CHECK.
            "ProgramArguments": ["/hakios/" + SURF],
            "StandardOutPath": "/dev/console", "StandardErrorPath": "/dev/console",
        }
    files[CACHE] = plistlib.dumps(config, fmt=plistlib.FMT_BINARY, sort_keys=False)
    if plistlib.loads(files[CACHE]) != config:
        raise ValueError("launchd cache round trip failed")
    if out.name in ("var49w", "var49x", "var49y"):
        # TCC aborts SpringBoard when its first CoreMotion query finds no
        # purpose string. Keep every stock key and add only the declaration
        # required for SpringBoard's own device-orientation use.
        info = plistlib.loads((TREE / INFO).read_bytes())
        if "NSMotionUsageDescription" in info:
            raise ValueError("Unexpected pre-existing NSMotionUsageDescription")
        info["NSMotionUsageDescription"] = (
            "SpringBoard uses motion data to adjust screen orientation and interface behavior.")
        data = plistlib.dumps(info, fmt=plistlib.FMT_BINARY, sort_keys=False)
        if plistlib.loads(data) != info:
            raise ValueError("SpringBoard Info.plist round trip failed")
        files[INFO] = data
    if out.name in ("var49x", "var49y"):
        files[LIB] = (ROOT / "tmp/libhakios26.var49x-displaylink-bypass.dylib").read_bytes()
    for name, data in files.items():
        path = out / Path(name).name
        if not path.exists():
            path.write_bytes(data)
        if path.read_bytes() != data:
            raise ValueError(f"Unexpected existing input {path}")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=["var49u", "var49v", "var49w", "var49x", "var49y"])
    args = parser.parse_args()
    out = ROOT / "tmp" / args.variant
    out.mkdir(exist_ok=True)
    image = out / "system.apfs"
    files = prepare(out)
    if not image.exists():
        original = mkapfs.apply_manifest

        def manifest(root, path):
            restore_layout(root)
            original(root, path)
            if CHECK in files:
                folder = root.children["hakios"]
                if "dlopen_test" in folder.children:
                    raise ValueError("Diagnostic program already in tree")
                folder.children["dlopen_test"] = mkapfs.Node(
                    "dlopen_test", stat.S_IFREG | 0o755, source=str(out / "dlopen_test"))
            if SURF in files:
                folder = root.children["hakios"]
                if "surf_test" in folder.children:
                    raise ValueError("IOSurface diagnostic already in tree")
                folder.children["surf_test"] = mkapfs.Node(
                    "surf_test", stat.S_IFREG | 0o755, source=str(out / Path(SURF).name))
            for name in files:
                node = root
                for part in name.split("/"):
                    node = node.children[part]
                if not node.source:
                    raise ValueError(name)
                node.source = str(out / Path(name).name)

        mkapfs.apply_manifest = manifest
        sys.argv = ["mkapfs.py", "-z", "--plain", "hakios", "--time", "1794542400",
                    "-o", str(image), f"system={TREE},manifest={MANIFEST}"]
        mkapfs.main()
    if image_files(image, files) != files:
        raise ValueError("APFS readback mismatch")
    with image.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    print(image, image.stat().st_size, digest, "readback OK")


if __name__ == "__main__":
    main()
