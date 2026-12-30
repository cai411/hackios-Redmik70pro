"""Reuse z2 staging and switch only the fenced, offscreen replay."""
from pathlib import Path
import runpy
import sys

board = Path(sys.argv[1])
shadow = 'manet-var53c37z3-shadow.h'
if not (board / shadow).is_file():
    raise FileNotFoundError(board / shadow)
runpy.run_path(str(Path(__file__).with_name('manet-var53c37z2-board.py')))
gpu = board / 'manet-var53c23-batches.h'
source = gpu.read_text()
old = '#include "manet-var53c37z2-shadow.h"'
if source.count(old) != 1 or shadow in source:
    raise ValueError(gpu)
gpu.write_text(source.replace(old, f'#include "{shadow}"'))
