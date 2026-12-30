"""Register a new diagnostic using the verified z39 kernel and a fresh image."""
from pathlib import Path
import sys,re
t=Path(__file__).parent
def register(version):
    assert version in ('z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63','z64','z65','z66','z67','z68')
    prev='z'+str(int(version[1:])-1)
    older='z'+str(int(version[1:])-2)
    def change(s):
        return s.replace(prev,version)
    def expand(p):
        s=p.read_text(encoding='utf8')
        if version in s:raise ValueError('already registered '+str(p))
        return s
    outputs={}
    p=t/'container-run.py'
    s=expand(p)
    a=s.index("    if variant=='var53c37"+prev+"-auto':")
    b=s.index("    elif variant=='var53c37"+older+"-auto':",a)
    s=s[:a]+change(s[a:b])+'    el'+s[a+4:]
    key='"var53c37'+prev+'"'
    s=s.replace(key+', "var53c37'+older+'"',change(key)+', '+key+', "var53c37'+older+'"')
    for tag in [key,key[:-1]+'-auto"']:
        s=s.replace(tag+')',tag+','+change(tag)+')')
    assert s.count(version)==8
    outputs[p]=s
    p=t/'var49t-liveact.py'
    s=expand(p)
    for end in ('-auto-startup-ram2c-','-auto-'):
        tag='"var53c37'+prev+end+'"'
        assert s.count(tag)==1
        s=s.replace(tag,tag+','+change(tag))
    outputs[p]=s
    p=t/'manet_z20e_compare.py'
    s=expand(p)
    for tag,sep in [(prev,'|'),("'"+prev+"'",','),("'xnu-var53c37"+prev+"-'",', ')]:
        s=s.replace(tag+')',tag+sep+change(tag)+')')
    outputs[p]=s
    s=(t/f'manet_{prev}_review.py').read_text(encoding='utf8')
    # Extend version tuples without turning keyword comparisons into
    # positional arguments, e.g. ring=ver=='z61').
    s=re.sub(r"(?<!==)"+re.escape("'"+prev+"')"),"'"+prev+"','"+version+"')",s)
    s=s.replace(prev+'-comparison',version+'-comparison')
    if version=='z40':
        s=s.replace("('manet-z39: ','sources')","('manet-z40: ','installed'),('manet-z40: ','intervals'),('manet-z39: ','sources')")
        s=s.replace("    data['capture']=stats","""    data['capture']=stats
    data['draws']=[line.split('manet-z40: ')[1] for line in text.splitlines() if 'manet-z40: draw=' in line]""")
    outputs[t/f'manet_{version}_review.py']=s
    s=(t/'manet_z39_session.py').read_text(encoding='utf8').replace('z39',version).replace(version+"-auto.bin","z39-auto.bin")
    outputs[t/f'manet_{version}_session.py']=re.sub("DIGEST='[0-9a-f]{64}'","DIGEST='PENDING'",s)
    for path,text in outputs.items():
        if path.name.startswith('manet_'+version) and path.exists():raise FileExistsError(path)
        compile(text,str(path),'exec')
    for path,text in outputs.items():path.write_bytes(text.encode())
if __name__=='__main__':register(sys.argv[1])
