"""Stage the z10 client on top of the verified z8 tree only."""
from pathlib import Path
import sys
tools=Path(__file__).resolve().parent
def client():
    s=(tools/'manet-var53c37z8-info.inc').read_text()
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError(a)
        s=s.replace(a,b)
    edit('/* Logical clients only. The board worker retains sole ownership of hardware.\n * The reserved address interval [4 GiB,4 GiB+2 MiB) has no descriptors. */',
         'static uint64_t z10_ids,z10_tokens;\nstatic unsigned z10_active;')
    edit('    uint64_t queue;', '    uint64_t queue;\n'+(tools/'manet-var53c37z10-bo.inc').read_text()+'\nprivate:')
    edit('words[2]=36;', 'words[2]=36;\n            words[4]=limit;')
    edit('if(payload) return','for(auto &b:buffers)if(b.mem)return kIOReturnNotReady;\n            if(payload) return')
    edit('        queue=0;\n        return type==0x4147 && IOUserClient::initWithTask(task,sid,type,props);',
         '''        guard=nullptr;queue=0;tables=nullptr;
        memset(buffers,0,sizeof(buffers));
        if(type!=0x4147 || !IOUserClient::initWithTask(task,sid,type,props))return false;
        guard=IOLockAlloc();
        return guard!=nullptr;''')
    edit('        uint64_t old=__atomic_exchange_n(&queue,~0ULL,__ATOMIC_ACQ_REL);',
         '''        if(!guard)return kIOReturnNotReady;
        IOLockLock(guard);
        uint64_t old=__atomic_exchange_n(&queue,~0ULL,__ATOMIC_ACQ_REL);
        cleanup();
        IOLockUnlock(guard);''')
    edit('        if (selector ||', '''        if(!guard)return kIOReturnNotReady;
        IOLockLock(guard);
        IOReturn rc=lockedMethod(selector,a);
        IOLockUnlock(guard);
        return rc;
    }
private:
    IOReturn lockedMethod(uint32_t selector, IOExternalMethodArguments *a) {
        if (selector ||''')
    edit('case 1:out=24;break;', '''case 1:out=24;break;
            case 2:in=24;out=8;break;
            case 3:in=40;out=8;break;
            case 4:in=16;break;
            case 13:in=16;out=16;break;
            case 14:in=24;break;''')
    edit('        uint64_t payload=0;', '''        if((hdr[1]>=2 && hdr[1]<=4) || hdr[1]==13 || hdr[1]==14){
            uint64_t data[4]={};
            memcpy(data,(const uint8_t *)a->structureInput+8,in-8);
            IOReturn rc=memoryOp(hdr[1],data,a->structureOutput);
            if(rc)IOLog("manet-z10k: rejected=%u rc=%x\\\\n",hdr[1],rc);
            return rc;
        }
        uint64_t payload=0;''')
    return s
if __name__=='__main__':
    fb=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
    if fb.read_bytes()!=(Path.home()/'manet-build/var53c37z8-clean/hk/drivers/iokit'/fb.name).read_bytes():
        raise ValueError('expected exact z8 framebuffer')
    old=(tools/'manet-var53c37z8-info.inc').read_text().rstrip().replace('MANET_DT_CHIP','0x43051401u')
    src=fb.read_text()
    if src.count(old)!=1:raise ValueError('expected z8 client')
    fb.write_text(src.replace(old,client().rstrip().replace('MANET_DT_CHIP','0x43051401u')))
