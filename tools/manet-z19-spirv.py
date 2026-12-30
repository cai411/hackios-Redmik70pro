"""Validate exactly the SPIR-V modules reported by both QuartzCore offline runs."""
from pathlib import Path
import hashlib, re, subprocess, sys

root = Path(__file__).resolve().parents[1]
work = root / "out/z19-qc"
validator = Path(sys.argv[1])
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def readlog(path):
    data = path.read_bytes()
    return data.decode("utf16" if data.startswith(b"\xff\xfe") else "utf-8-sig")

if digest(work / "QuartzCore.air64.metallib") != "255d0ba5d72bfedaf4e0e2b4cb80c95c30355cd409dfa9b0ebb7824decb988ad":
    raise ValueError("unexpected QuartzCore AIR64")
print(subprocess.check_output([validator, "--version"], text=True).splitlines()[0], digest(validator))
failures = 0
for prefix, log, kernels, pairs in (("stage", "qc", 29, 13), ("layout", "layout", 29, 17)):
    lines = readlog(root / f"dist/z19-{log}.log").splitlines()
    entries = {}
    for line in lines:
        match = re.fullmatch(r"OK (\d+) (Vertex|Kernel) (\S+)", line)
        if match:
            number, kind, name = match.groups()
            for index, model in enumerate([5] if kind == "Kernel" else [0, 4]):
                path = work / f"{prefix}-{number}-{index}.spv"
                if path in entries:
                    raise ValueError(path)
                entries[path] = (name, model)
    if set(entries) != set(work.glob(f"{prefix}-*.spv")) or len(entries) != kernels + 2*pairs:
        raise ValueError("missing or stale SPIR-V")
    if sum(m == 5 for _, m in entries.values()) != kernels:
        raise ValueError("unexpected kernel count")
    for path, (name, model) in entries.items():
        result = subprocess.run([validator, "--target-env", "vulkan1.3", path],
                                capture_output=True, text=True, timeout=15)
        if result.returncode:
            failures += 1
            print("FAIL", path.name, name, result.stderr)
            continue
        words = memoryview(path.read_bytes()).cast("I")
        offset, models = 5, []
        while offset < len(words):
            if words[offset] & 65535 == 15:  # OpEntryPoint
                models.append(words[offset + 1])
            size = words[offset] >> 16
            if not size or offset + size > len(words):
                raise ValueError(path)
            offset += size
        if models != [model]:
            raise ValueError((path, models, model))
        print("PASS", path.name, name, model, digest(path))
    print(prefix, "checked", len(entries), "kernels", kernels, "pairs", pairs)
print("validation failures", failures)
sys.exit(bool(failures))
