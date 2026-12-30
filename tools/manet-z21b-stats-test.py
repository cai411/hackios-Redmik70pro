"""Verify the staged data path's exact counter header under concurrent load."""
from pathlib import Path
import subprocess,tempfile
tools=Path(__file__).resolve().parent
header='manet-z21b-stats.h'
if (tools/header).read_bytes()!=(tools.parent/'out/z21b-parts'/header).read_bytes():
    raise ValueError('staged header')
with tempfile.TemporaryDirectory() as tmp:
    target=Path(tmp)/'test'
    subprocess.run(['gcc','-std=c11','-O2','-pthread','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    tools/'manet-z21b-stats-test.c','-o',target],check=True)
    subprocess.run([target],check=True,timeout=30)
