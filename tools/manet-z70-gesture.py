"""Move just the fourth gesture from Home search to the top right edge."""
from pathlib import Path
from hashlib import sha256

root=Path(__file__).resolve().parents[1]
prior=root/'dist/xnu27-var53c37z69/goodix.c'
stage=Path.home()/'manet-build/var53c37z70-clean'

def generate():
    data=prior.read_bytes()
    if sha256(data).hexdigest()!='56693d2cbae55689480c33f7f88add26abecdae452a11604b1a1360be0ece99c':
        raise ValueError('unexpected z69 touch source')
    for key,value in [
        (b'x37=(seq37==0 || seq37==3)?32768:seq37==1?53000:12500;',
         b'x37=seq37==3?57671:seq37==0?32768:seq37==1?53000:12500;'),
        (b'y37=seq37==0?64700:seq37==3?14500:34500;',
         b'y37=seq37==0?64700:seq37==3?300:34500;\n'
         b'                    if(seq37==3)printf("manet-z70: upper-right x=%u y=%u ms=%u\\n",x37,y37,ms);'),
        (b'else if(seq37==3)y37=14500+1650*step37;',b'else if(seq37==3)y37=300+2200*step37;')]:
        if data.count(key)!=1:raise ValueError(key)
        data=data.replace(key,value)
    return data

if __name__=='__main__':
    if Path.cwd()!=stage:raise ValueError('isolated z70 tree required')
    path=stage/'hk/drivers/board/goodix.c'
    result=generate()
    if path.read_bytes() not in (result,prior.read_bytes()):raise ValueError('keep local edits')
    for rel,pin in [('iokit/MiniIOMobileFramebuffer.cpp','2547c6ac983b718af2ec56c364044a462a71d9fb0c83970ea0ca7f3d0fe2ee2c'),
                    ('board/manet-var53c23-batches.h','cd7b66e157e0d9cd1c0654df74de9fc6f6347ab95b2d21f9937031afa748dc18')]:
        if sha256((stage/'hk/drivers'/rel).read_bytes()).hexdigest()!=pin:raise ValueError(rel)
    path.write_bytes(result)
    print('z70 touch',sha256(result).hexdigest())
