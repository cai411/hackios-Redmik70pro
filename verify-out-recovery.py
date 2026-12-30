from pathlib import Path
import hashlib,os
root=Path(chr(92)*2+'?'+chr(92)+str(Path.cwd()/'out.moving-to-e-20261227'))
dest=Path('out')
assert dest.resolve()==Path('E:/ios-archive/manet-bringup-out')
assert not root.is_junction() and not root.is_symlink()
dest=dest.resolve()
files=dict((p,h) for h,p in (l.split('  ',1) for l in Path('E:/ios-archive/manet-bringup-out-20261227.sha256').read_text('utf8').splitlines()))
print(len(files))
for d,dirs,names in os.walk(root,onerror=lambda e:exit(str(e))):
 for sub in dirs:
  assert not (Path(d)/sub).is_junction() and not (Path(d)/sub).is_symlink()
 for n in names:
  p=Path(d)/n
  rel=str(p.relative_to(root))
  h=files.pop(rel,None)
  assert h and not p.is_symlink(),p
  with p.open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest().upper()
  if actual!=h or (dest/rel).stat().st_size!=p.stat().st_size: print('DIFF',rel,actual,h)
print('missing',len(files),'done')

