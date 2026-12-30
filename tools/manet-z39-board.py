from pathlib import Path
tools=Path(__file__).resolve().parent
assert Path.cwd()==Path.home()/'manet-build/var53c37z39-clean'
src=(tools/'manet-z31-board.py').read_text().replace('var53c37z31-clean','var53c37z39-clean').replace('manet-z31-surface.inc','manet-z39-surface.inc')
exec(compile(src,'z39-generated.py','exec'))
