"""Read only a new or incomplete capture, retaining immutable historical entries."""
import json,sys
from manet_z80_review import review,DIST


def collect(v):
    if not v.startswith('z') or not v[1:].isdigit() or int(v[1:])<106:
        raise ValueError('expected numbered test from z106 onward')
    dest=DIST/f'{v}-comparison.json'
    existing=dest.exists()
    seed=dest if existing else DIST/f'z{int(v[1:])-1}-comparison.json'
    data=json.loads(seed.read_text(encoding='utf8'))
    old=data.get(v)
    if existing and (not old or old.get('errors')!=['missing verified gesture timing']
        or old.get('confirmed_only',{}).get('verified') is not False
        or 'coverage102' in old.get('confirmed_only',{})):
        raise ValueError('refusing to replace completed review')
    if not existing and v in data:raise ValueError('duplicate input')
    entry=review(v)
    if existing:
        if entry['sha256']!=old['sha256'] or entry['errors']!=old['errors']:
            raise ValueError('changed capture or verdict')
        if 'coverage102' not in entry['confirmed_only']:
            raise ValueError('missing retained coverage')
    data[v]=entry
    tmp=dest.with_suffix('.updating')
    with tmp.open('x',encoding='utf8') as f:json.dump(data,f,indent=2)
    if existing:tmp.replace(dest)
    else:tmp.rename(dest)


if __name__=='__main__':
    collect(sys.argv[1])
