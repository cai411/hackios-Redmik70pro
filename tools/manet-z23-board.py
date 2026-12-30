"""Build z23 with the z22 private aperture, reader checks and queue priority."""
from pathlib import Path
import runpy

tools=Path(__file__).resolve().parent
source=(tools/'manet-z22-board.py').read_text()
def replace(old,new):
    global source
    if source.count(old)!=1:
        raise ValueError('Unexpected z22 generator '+old)
    source=source.replace(old,new)
replace('var53c37z22-clean','var53c37z23-clean')
replace("abi=(tools/'manet-z22-abi.h').read_text()",
        "abi=(tools/'manet-z22-abi.h').read_text()+'\\n'+(tools/'manet-z23-abi.h').read_text()")
replace('extern int manet_ca22_submit(struct ca22_req *);',
        'extern int manet_ca22_submit(struct ca22_req *);\\nextern int manet_ca23_submit(struct ca23_req *);')
legacy="    if(cmd==_IOWR('H',50,struct ca22_req)){"
replace(legacy,"""    if(cmd==_IOWR('H',51,struct ca23_req)){
        if(!manet_z16_reader() || __atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1)
            return EPERM;
        struct ca23_req *q=(struct ca23_req *)data;
        if(!ca23_valid(q))return EINVAL;
        return manet_ca23_submit(q)?0:EBUSY;
    }
"""+legacy)
replace('manet-z22-worker.inc','manet-z23-worker.inc')
if not __debug__:raise RuntimeError('Assertions required')
exec(compile(source,'manet-z23-generated.py','exec'),dict(__file__=__file__))
wake=tools/'manet-z23-wake.py'
if wake.is_file():
    runpy.run_path(str(wake),run_name='__main__')
