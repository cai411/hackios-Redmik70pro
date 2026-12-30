import plistlib, sys

m = plistlib.load(open(sys.argv[1], 'rb'))
ident = m['BuildIdentities'][0]['Manifest']
print('product', m['ProductVersion'], m['ProductBuildVersion'])
for key in ('OS', 'Cryptex1,SystemOS', 'Cryptex1,AppOS', 'DeviceTree', 'RestoreRamDisk'):
    if key in ident:
        info = ident[key]['Info']
        print(f"{key:22s} {info.get('Path','')}  {int(info.get('Size',0))/2**30:.2f} GB")
