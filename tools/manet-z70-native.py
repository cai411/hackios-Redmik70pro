from pathlib import Path
import runpy,hashlib
t=Path(__file__).resolve().parent
prior=runpy.run_path(str(t/'manet-z69-native.py'))
out=prior['out'].with_name('z70-native')
mm=prior['mm']

def inputs():
    s=prior['generate']()
    if (prior['out']/'src'/mm).read_bytes()!=s:raise ValueError('z69 input changed')
    return s+b'\n'+(t/'manet-z70-textures.inc').read_bytes()

if __name__=='__main__':
    if (out/'NativeAdrenoMetal').exists():raise FileExistsError(out)
    for p,data in [(out/'src'/mm,inputs()),
            (out/'symbols',(prior['out']/'symbols').read_bytes()+b'_manet_z70_bind\n_manet_z70_submit\n')]:
        p.parent.mkdir(exist_ok=True,parents=True)
        if p.exists() and p.read_bytes()!=data:raise ValueError(p)
        p.write_bytes(data)
        print(p.name,hashlib.sha256(data).hexdigest())
