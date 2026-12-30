"""Stage a separate kernel tree with one bounded solid-layer pass after copy 7."""
from pathlib import Path
import hashlib

base=Path.home()/'manet-build'
tools=Path(__file__).resolve().parent
old=base/'var53c37z20a2-clean/hk/drivers'
work=base/'var53c37z20a4-clean'
if Path.cwd()!=work: raise ValueError('independent z20a4 tree required')

def one(text,key,value):
    if text.count(key)!=1: raise ValueError(key)
    return text.replace(key,value)

def update(name,digest,changes):
    data=(old/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest: raise ValueError(name)
    text=data.decode()
    for key,value in changes:text=one(text,key,value)
    path=work/'hk/drivers'/name
    if path.read_bytes() not in [data,text.encode()]:raise ValueError('keep '+name)
    path.write_bytes(text.encode())
    print(name,hashlib.sha256(path.read_bytes()).hexdigest())

def inc(suffix):
    return (tools/('manet-z20a4-'+suffix)).read_text()+'\n'

layout=inc('solid.h').replace('#pragma once','').replace('#include <stdint.h>','')
layout+='\n'
ring='static bool c11_run('
transfer=(tools/'manet-z18-transfer.inc').read_text()
update('board/manet-var53c1-ring.h','1070de46d784636d3d5b7156f6ed206d8a1eb528951dea8a2678c8fb3548f0ba',[
    (ring,layout+'static struct z20_scene z20_scene_active;\n'+inc('rects.inc')+ring),
    (transfer,inc('pass.inc')+transfer)])

# Keep the same memory translation checks, hardware teardown and lifetime
# protocol as z18. Only the destination window is present. No guard or
# metadata page may be accessed through the surface pixel pointer.
source=(tools/'manet-z18-worker.inc').read_text()
begin=source.index('static unsigned z18_state')
sync=source.index('static bool z18_content')
execute=source.index('static unsigned z18_execute')
worker=source.index('static void z18_worker')
derived=source[begin:sync]+source[execute:]
for key,value in [
    ('static vm_offset_t z18_tab,z18_ptr[2];','static vm_offset_t z18_tab,z18_pixels;'),
    ('unsigned manet_z18_copy(uintptr_t,uintptr_t,uintptr_t);',
     'unsigned manet_z18_paint(uintptr_t,uintptr_t,const struct z20_scene *);'),
    ('unsigned manet_z18_copy(uintptr_t table,uintptr_t src,uintptr_t dst)',
     'unsigned manet_z18_paint(uintptr_t table,uintptr_t dst,const struct z20_scene *scene)'),
    ('if(!table || !src || !dst || ((src|dst|table)&16383) || src==dst)return 0;',
     'if(!z20_valid(scene) || !table || !dst || ((dst|table)&16383) || table==dst)return 0;'),
    ('z18_tab=table;z18_ptr[0]=src;z18_ptr[1]=dst;',
     'z18_tab=table;z18_pixels=dst;z20_scene_active=*scene;'),
    ('for(unsigned b=0;b<2;b++)for(unsigned i=0;i<Z18_STORAGE;i+=64)',
     'for(unsigned i=0;i<Z18_PAYLOAD;i+=64)'),
    ('(z18_ptr[b]+i)','(z18_pixels+i)'),
    ('c19.done!=6 || c16_warm!=5','c19.done!=7 || c16_warm!=6'),
    ('root[4] || !z18_content(false)','root[4] || !z20_valid(&z20_scene_active)'),
    ('The table and two IOBufferMemoryDescriptors','The table and IOSurface pixels'),
    ('for(unsigned b=0;b<2;b++){','{'),
    ('page=b*(Z18_MAX/4096)','page=(Z18_MAX/4096)'),
    ('ptr=z18_ptr[b]+Z18_GUARD+4096*j','ptr=z18_pixels+4096*j'),
    ('(b?0xe43ULL:0xec3ULL)','0xe43ULL'),
    ('c19_submit(7,0xff317091u)','c19_submit(8,0xff317091u)'),
    ('c19.done!=7','c19.done!=8'), # applied only to post-submit check below
    ('bool match=z18_content(true);',''),
    ('return match && fence==7 && !irq?fence:0;', 'return fence==8 && !irq?fence:0;'),
    ('if(!z11_result || z11_result!=6)return;','if(z18_result!=7)return;'),
    ('z18_tab=z18_ptr[0]=z18_ptr[1]=0;', 'z18_tab=z18_pixels=0;'),
]:
    if key=='c19.done!=7':
        key+=' || c19.busy'
        value+=' || c19.busy'
    derived=one(derived,key,value)
derived=derived.replace('z18_', 'z20_').replace('manet-z18:', 'manet-z20p:')
derived=one(derived,'if(z20_result!=7)return;', 'if(z18_result!=7)return;')
z18=one(source,'    __atomic_store_n(&z18_state,4,__ATOMIC_RELEASE);',
        '    __atomic_store_n(&z18_state,4,__ATOMIC_RELEASE);\n    z20_worker();')
update('board/manet-var53c20-worker.h','8b5eb90400545d930a35226cfa086c9dc9c44374f9d6d5e3e7a37f549bcb86ba',[
    (source,z18[:worker]+derived+'\n'+z18[worker:])])

update('iokit/MiniIOMobileFramebuffer.cpp','50c59fd617f035f3ea8d16edea609694e2ef3d9614ba6bf04a538feef704b3e4',[
    ('static unsigned z10_active,z18_total;',layout+'''static unsigned z10_active,z18_total;
extern "C" unsigned manet_z20_paint(uintptr_t,uintptr_t,const struct z20_scene *);'''),
    ('    IOReturn import20(',inc('paint.inc')+'    IOReturn import20('),
    ('if(hdr[1]==16)return import20(a);','if(hdr[1]==Z20_PAINT)return paint20(a);\n        if(hdr[1]==16)return import20(a);')])
update('iokit/MiniIOSurface.cpp','b88dc1a6ac9b4ef6b0256feffd9db80cf4651340e152558757541e3870962d9a',[
    ('return !i.planeCount && !i.offset && i.width==828',
     '''return !i.protectionOptions && !i.subsampling && i.sliceCount<=1 &&
           i.elementWidth==1 && i.elementHeight==1 &&
           !i.planeCount && !i.offset && i.width==828''')])
