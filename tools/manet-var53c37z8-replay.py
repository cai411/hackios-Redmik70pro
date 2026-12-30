"""Build and run the bounded NativeMetal ABI replay. No device access.

Use --fetch-std once to populate the isolated Windows GNU target sysroot.
Use --self-test for synthetic replies, or pass a captured XNU log for round one.
Add --both to require the whole queue lifecycle and replay both opens.
"""
import argparse
import concurrent.futures
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out/z8-replay"
RUST = ROOT / "out/z6-rust-parts/bin"
TARGET = "x86_64-pc-windows-gnu"
STD = "rust-std-1.101.0-" + TARGET
ARCHIVE = OUT / (STD + ".tar.xz")
URL = "https://static.rust-lang.org/dist/2026-12-24/" + ARCHIVE.name
SHA = "5ea6ae34ad54afa4a0c1a754777b1158672b4dba4e6f903f50c8e4d4616b306d"
SIZE = 28403580


def fetch():
    """Use bounded downloads and verify the full archive before extracting."""
    if ARCHIVE.exists():
        return
    step = 2 << 20

    def part(i):
        j = min(i + step, SIZE) - 1
        buf = subprocess.check_output(["curl.exe", "-fsSL", "--max-time", "45",
                                        "--retry", "3", "--retry-all-errors", "-r", f"{i}-{j}", URL])
        if len(buf) != j-i+1:
            raise ValueError(f"unexpected size for byte range {i}-{j}")
        return buf

    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        data = b"".join(pool.map(part, range(0, SIZE, step)))
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("rust-std digest mismatch")
    ARCHIVE.write_bytes(data)


def build():
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != SHA:
        raise ValueError("rust-std digest mismatch")
    sysroot = OUT / "sysroot"
    marker = sysroot / "verified"
    if not marker.exists() or marker.read_text() != SHA:
        with tarfile.open(ARCHIVE) as tf:
            prefix = f"{STD}/rust-std-{TARGET}/"
            for item in tf:
                if item.isfile() and item.name.startswith(prefix + "lib/"):
                    item.name = item.name.removeprefix(prefix)
                    tf.extract(item, sysroot, filter="data")
        marker.write_text(SHA)
    manifest = OUT / "Cargo.toml"
    name = "manet-z8-replay"
    manifest.write_text(f"""[package]
name = "{name}"
version = "0.1.0"
edition = "2024"
[[bin]]
name = "{name}"
path = "../../tools/manet-var53c37z8-replay.rs"
[dependencies]
backend-xnu-adreno = {{ path = "../../ref/NativeMetal-z6/rust/backend-xnu-adreno" }}
[workspace]
""", encoding="utf-8")
    env = dict(os.environ, TMP=str(OUT), TEMP=str(OUT), TMPDIR=str(OUT), CARGO_HOME=str(OUT / "cargo-home"), CARGO_TARGET_DIR=str(OUT / "target"),
               RUSTC=str(RUST / "rustc.exe"), CARGO_ENCODED_RUSTFLAGS="\x1f".join(
                   ["--sysroot", str(sysroot), "-C", "linker=clang.exe", "-C", "link-arg=-fuse-ld=lld"]))
    env["PATH"] = str(RUST) + os.pathsep + env["PATH"]
    subprocess.run([RUST / "cargo.exe", "build", "--offline", "--target", TARGET],
                   cwd=OUT, env=env, check=True)
    return OUT / "target" / TARGET / "debug" / (name + ".exe")



ORDER = ((1, 24), (15, 64), (11, 8), (8, 16), (12, 0))


def packet_for(rows, number):
    framed = bool(rows and rows[0].startswith("round="))
    if framed:
        if rows[0] != f"round={number} open=0 probe=0" or rows[6:7] != [f"round={number} close=0"]:
            raise ValueError(f"round {number} missing, failed, or incomplete")
        rows = rows[1:]
    if len(rows) < len(ORDER):
        raise ValueError("missing z8 replies")
    packet = bytearray()
    for row, (method, n) in zip(rows, ORDER):
        data = f"[0-9a-fA-F]{{{2*n}}}" if n else "-"
        m = re.fullmatch(f"method={method} bytes={n} data=({data})", row)
        if not m:
            raise ValueError(f"expected z8 method {method} with {n} bytes, got {row!r}")
        if n:
            packet.extend(bytes.fromhex(m[1]))
    return packet


def first_round(text):
    """Read only the first client exchange. Never splice in a later copy."""
    rows = [line.partition("manet-z8:")[2].strip() for line in text.splitlines()
            if "manet-z8:" in line]
    return packet_for(rows, 1)


def both_rounds(text):
    from manet_var53c37z8_log import queue_evidence
    evidence = queue_evidence(text)
    if not evidence["verified"]:
        raise ValueError(evidence.get("error", "incomplete queue lifecycle"))
    rows = evidence["user"]
    return [packet_for(rows[:7], 1), packet_for(rows[7:14], 2)]


def self_test(exe):
    replies = [
        struct.pack("<4IQ", 2, 39, 36, 0, 0),
        struct.pack("<2I4Q6I", 0x43051401, 0x300000, 0x1000000, 0x1FFFFFFFFF000,
                    0x100000000, 0x200000, 0, 0, 0, 4, 0, 0),
        struct.pack("<Q", 7),
        struct.pack("<QQ", 0, 3),
        b"",
    ]
    rows = [f"method={m} bytes={n} data={b.hex() or '-'}" for (m, n), b in zip(ORDER, replies)]
    transcript = "\n".join("manet-z8: " + r for r in
                            ["round=1 open=0 probe=0", *rows, "round=1 close=0"])
    wire = first_round(transcript + "\nmanet-z8: round=2 open=0 probe=0")
    print("Synthetic z8 replies", flush=True)
    subprocess.run([exe], input=wire, check=True)
    for old, new in [("bytes=24", "bytes=20"), ("method=8", "method=11"),
                     ("data=-", "data=00"), ("close=0", "close=1")]:
        try:
            first_round(transcript.replace(old, new) + "\n" + transcript)
        except ValueError:
            continue
        raise RuntimeError("invalid transcript accepted")
    # Validate against actual Rust errors from XnuAdrenoBackend::new, not an
    # emulated constructor. Query occupies the first 24 bytes of the replay.
    for offset, fmt, value, error in [
            (0, "<I", 1, "AbiMismatch"), (24, "<I", 0, "UnsupportedChip"),
            (56, "<Q", 0, "VaSpaceExhausted")]:
        bad = wire.copy()
        struct.pack_into(fmt, bad, offset, value)
        result = subprocess.run([exe], input=bad, capture_output=True)
        if not result.returncode or error.encode() not in result.stderr:
            raise RuntimeError(f"missing expected backend rejection {error}")
    print("Rejected four malformed transcripts, wrong ABI, unsupported chip and zero IOVA size")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch-std", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--both", action="store_true", help="require complete evidence and replay both client rounds")
    parser.add_argument("log", type=Path, nargs="?")
    args = parser.parse_args()
    if args.log is None and not args.self_test:
        parser.error("provide an XNU log or --self-test")
    if args.both and not args.log:
        parser.error("--both requires a captured log")
    OUT.mkdir(parents=True, exist_ok=True)
    if args.fetch_std:
        fetch()
    exe = build()
    if args.self_test:
        self_test(exe)
    if args.log:
        text = args.log.read_text(encoding="utf8", errors="replace")
        packets = both_rounds(text) if args.both else [first_round(text)]
        for i, packet in enumerate(packets, 1):
            print(f"Host replay of {args.log.name} round {i}", flush=True)
            subprocess.run([exe], input=packet, check=True)


if __name__ == "__main__":
    main()

