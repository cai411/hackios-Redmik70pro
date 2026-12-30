import plistlib
p = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\xpc\launchd.plist"
d = plistlib.load(open(p, "rb"))
e = d["LaunchDaemons"]["/System/Library/LaunchDaemons/com.apple.watchdogd.plist"]
print("before:", e.get("_PanicOnCrash"))
e.pop("_PanicOnCrash", None)
# also stop the job from respawning forever if it dies
plistlib.dump(d, open(p, "wb"), fmt=plistlib.FMT_BINARY)
d2 = plistlib.load(open(p, "rb"))
print("after :", d2["LaunchDaemons"]["/System/Library/LaunchDaemons/com.apple.watchdogd.plist"].get("_PanicOnCrash"))
