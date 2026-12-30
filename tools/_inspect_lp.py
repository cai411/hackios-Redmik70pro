import plistlib, sys
p = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\xpc\launchd.plist"
d = plistlib.load(open(p, "rb"))
print(type(d), list(d)[:10] if isinstance(d, dict) else len(d))
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(k, str) and "watchdogd" in k:
                print("KEY", path, k, "->", type(v))
                if isinstance(v, dict):
                    for k2, v2 in v.items():
                        print("   ", k2, "=", str(v2)[:200])
            walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, path + f"[{i}]")
walk(d)
