"""Audit the recorded suffix of the ordered software draw stream."""
def geometry(lines):
    records=[]
    for line in lines:
        row={}
        for item in line.split():
            k,v=item.split('=',1)
            if k=='xyuv256':
                row['vertices']=[[int(x)/256 for x in vertex.split(',')] for vertex in v.split(';')]
            elif k=='clip':
                row[k]=[int(x) for x in v.split(',')]
            else:row[k]=int(v)
        required={'draw','scope','task','n','slot','kind','id','fmt','w','h','clip','vertices'}
        if set(row)!=required or row['slot'] not in (0,1,2) or row['n']<3 or len(row['clip'])!=4:
            raise ValueError('invalid geometry')
        vertices=row['vertices']
        if len(vertices)!=3 or any(len(v)!=4 for v in vertices):raise ValueError('bad vertex tuple')
        if records:
            p=records[-1]
            if (row['draw'],row['slot'])<=(p['draw'],p['slot']) or row['scope']<p['scope']:
                raise ValueError('non-monotone draw order')
            if row['draw']>p['draw']+1:
                raise ValueError('missing draw')
            if row['draw']==p['draw'] and (row['scope'],row['task'])!=(p['scope'],p['task']):
                raise ValueError('mixed draw contexts')
        # Screen-space diagnostic only. Do not extrapolate a fourth point,
        # infer perspective from three points or label these as CALayers.
        a,b,c=vertices
        row['twice_area']=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        records.append(row)
    return dict(records=records,draws=len({r['draw'] for r in records}),
                intervals=len({r['scope'] for r in records}),
                matched_images=len({r['id'] for r in records if r['id']}),
                has_frame_boundary=False)
