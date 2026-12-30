"""Attribute device discovery independently of the presenter and of measured frames."""
import re


def discovery(text):
    def rows(pattern):
        return re.findall('^manet-c30: '+pattern+r'\r?$',text,re.M)
    published=rows(r'discovery66 es=([01]) name=([01]) class=([01]) bundle=([01])')
    early=rows(r'early66 device=([01]) class=(\S+)')
    system=rows(r'default66 registry=(\d+) same=([01])')
    queue=rows(r'queue66 system=([01]) same=([01]) matched=([01])')
    names=re.findall(r'^manet-z6: device=([01]) class=(\S+) name=([^\r\n]+)',text,re.M)
    actual=re.findall(r'^manet-z9: device=NMV2MetalDevice registry=(\d+) port_id=(\d+) '
                      r'name=Qualcomm Adreno 750 \(NativeMetal V2\)\r?$',text,re.M)
    ids={reg for reg,same in system if reg!='0' and same=='1'}
    synced=(len(ids)==1 and all(reg in ids and same=='1' for reg,same in system))
    present=('1','NMV2MetalDevice','Qualcomm Adreno 750 (NativeMetal V2)') in names
    matched=bool(synced and present and len(actual)==1 and actual[0][0] in ids
                 and actual[0][0]==actual[0][1] and queue==[('1','1','1')])
    return dict(loader=published,early=early,system_calls=names,registry=system,
                active_device=actual,queue=queue,verified_default_queue=matched,
                manual_queue=('0','1','1') in queue,
                plugin=rows(r'native66 stage=([a-z-]+) registry=(\d+)'))
