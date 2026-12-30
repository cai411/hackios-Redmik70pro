"""Build /etc/var.skel and the /hakios/var payload for the boot tree.

Our init (init.c) mounts a memory filesystem on /private/var and then replays
/etc/var.skel: lines  d<TAB>mode<TAB>uid<TAB>gid<TAB>path ,
f<TAB>mode<TAB>uid<TAB>gid<TAB>path<TAB>source-in-image , l<TAB>target<TAB>path .
Without that file every daemon that looks in /private/var finds nothing
(usermanagerd aborts with "Daemon failed to load persona manifest", SpringBoard
has no TMPDIR, ...).

The directory list comes from the 27.2 rootfs template we already extracted
(D:\\ios\\work\\rootfs\\private\\var), minus MobileAsset and staged_system_apps.
The small files (persona.kb, setup-assistant state, migration build numbers,
feature flags) follow hk/darwin/userland/root26-darwin.sh.
"""
import os, plistlib, shutil, datetime, sys

# TREE and ROOTFS_VAR can be overridden on the command line; defaults match the
# flash-image build tree used by the var30..var4X cycles.
TREE = sys.argv[1] if len(sys.argv) > 1 else r'E:\ios-archive\work\image-tree-prune-lcl-candidate'
ROOTFS_VAR = sys.argv[2] if len(sys.argv) > 2 else r'E:\ios-archive\work\rootfs\private\var'
SKIP_PARTS = ('MobileAsset', 'staged_system_apps')
BUILD = '24B119'
PRODUCT = '27.2'
# mobileactivationd's system-data container on this SEP-less device (houji-derived).
ARK = '3F2A9C1E-5B7D-4A62-9E10-8C4D6B2F77A1'

def owner_for(rel):
    if rel.startswith('mobile/') or rel == 'mobile':
        return 501, 501
    if any(p in rel for p in ('db/diagnostics', 'db/uuidtext', 'db/sysdiagnose')):
        return 272, 272
    return 0, 0

def main():
    lines = []
    # --- directories from the template tree -------------------------------------
    kept_dirs = 0
    for root, dnames, fnames in os.walk(ROOTFS_VAR):
        rel = os.path.relpath(root, ROOTFS_VAR).replace('\\', '/')
        if rel == '.':
            rel = ''
        if rel and any(part in rel.split('/') for part in SKIP_PARTS):
            dnames[:] = []
            continue
        if rel:
            uid, gid = owner_for(rel)
            mode = 0o755
            if rel == 'tmp':
                mode = 0o1777
            if rel in ('keybags', 'mobile/tmp'):
                mode = 0o700
            lines.append('d\t%o\t%d\t%d\t/private/var/%s' % (mode, uid, gid, rel))
            kept_dirs += 1
    # --- files: copy into /hakios/var and list them -----------------------------
    files_src = []
    for root, dnames, fnames in os.walk(ROOTFS_VAR):
        rel = os.path.relpath(root, ROOTFS_VAR).replace('\\', '/')
        if rel == '.':
            rel = ''
        if any(part in rel.split('/') for part in SKIP_PARTS):
            dnames[:] = []
            continue
        for fn in fnames:
            files_src.append((rel + '/' + fn if rel else fn))

    # --- extra directories ------------------------------------------------------
    extra_dirs = [
        ('/private/var/keybags', 0o700, 0, 0),
        ('/private/var/preferences/FeatureFlags', 0o755, 0, 0),
        ('/private/var/preferences/FeatureFlags/Domain', 0o755, 0, 0),
        ('/private/var/mobile/tmp', 0o700, 501, 501),
        ('/private/var/mobile/Library/Preferences/ByHost', 0o755, 501, 501),
        ('/private/var/root/Library/Preferences/ByHost', 0o755, 0, 0),
        ('/private/var/db/hakios-metal-cache', 0o1777, 0, 0),
        # init.c mount_writable() writes logd's "brand new volume" markers with
        # open(O_CREAT) at /private/var/db/diagnostics/.migrated,
        # /private/var/db/diagnostics/timesync/.migrated and
        # /private/var/db/uuidtext/.migrated. The template tree only carries
        # /private/var/db/diagnostics (no timesync/, no uuidtext/), and the mkdir
        # it does is not recursive: the first missing parent made open() fail,
        # `ok` stayed 0 and the whole "create the directories of the data volume"
        # check failed even though the directories and files were all made
        # (var47g log: "130 directories, 21 files" + the FAIL). List both parent
        # dirs here, owned like db/diagnostics itself (272 = _timed).
        ('/private/var/db/diagnostics/timesync', 0o755, 272, 272),
        ('/private/var/db/uuidtext', 0o755, 272, 272),
        # houji-derived activation pre-seed (P0-1): the parent dirs mobileactivationd's
        # data_ark lives in. init walks var.skel in order and copy_file does not create
        # parents, so every d line must precede the f line that needs it.
        # init's mkdir is NOT recursive: the template tree (rootfs\private\var) has no
        # containers/ at all, so the whole chain must be listed here, in order.
        ('/private/var/root/Library/Lockdown', 0o755, 0, 0),
        ('/private/var/containers', 0o755, 0, 0),
        ('/private/var/containers/Data', 0o755, 0, 0),
        ('/private/var/containers/Data/System', 0o755, 0, 0),
        ('/private/var/containers/Data/System/' + ARK, 0o755, 501, 501),
        ('/private/var/containers/Data/System/' + ARK + '/Library', 0o755, 501, 501),
        ('/private/var/containers/Data/System/' + ARK + '/Library/internal', 0o755, 501, 501),
    ]
    for path, mode, uid, gid in extra_dirs:
        lines.append('d\t%o\t%d\t%d\t%s' % (mode, uid, gid, path))

    # --- payload files ----------------------------------------------------------
    payload = os.path.join(TREE, 'hakios', 'var')
    if os.path.isdir(payload):
        shutil.rmtree(payload)
    os.makedirs(payload, exist_ok=True)

    def add_file(src_bytes, rel, mode=0o600, uid=501, gid=501):
        dest = os.path.join(payload, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(src_bytes)
        # runtime: this image is mounted at /hakios, so the image's own hakios/var
        # appears at /hakios/hakios/var (see docs/PROGRESS.md "数据卷骨架与注入库").
        lines.append('f\t%o\t%d\t%d\t/private/var/%s\t/hakios/hakios/var/%s' % (mode, uid, gid, rel, rel))

    def add_plist(obj, rel, mode=0o600, uid=501, gid=501):
        add_file(plistlib.dumps(obj, fmt=plistlib.FMT_BINARY), rel, mode, uid, gid)

    # template's own files
    for rel in files_src:
        p = os.path.join(ROOTFS_VAR, rel.replace('/', os.sep))
        if os.path.isfile(p):
            uid, gid = owner_for(rel)
            add_file(open(p, 'rb').read(), rel, 0o644, uid, gid)

    # persona manifest (the one usermanagerd aborts over)
    add_plist({'UsePersonaManifestVersion': 1, 'UsePersonaGenerationID': 1,
               'UserPersonaDictionary': {}}, 'keybags/persona.kb')
    lines[-1] = lines[-1].replace('\t501\t501\t', '\t0\t0\t')

    # setup assistant marked done
    add_plist(dict(SetupDone=True, SetupFinishedAllSteps=True, SetupVersion=99,
                   ForceNoBuddy=True, SetupState='SetupUsingAssistant',
                   SetupLastExit=datetime.datetime(2026, 10, 1)),
              'mobile/Library/Preferences/com.apple.purplebuddy.plist')
    # migration: the build must be this one's, otherwise DataMigrator runs
    add_plist({'LastSystemVersion': BUILD,
               'DMLastMigrationResults': {'success': True, 'buildVersion': BUILD}},
              'mobile/Library/Preferences/com.apple.migration.plist')
    # appstored: nothing left to migrate
    add_plist({'LastOSBuildVersion': BUILD},
              'mobile/Library/Preferences/com.apple.appstored.plist')
    # Messages migration key (host + ByHost)
    add_plist({'kIMDPersistenceLastBuild': BUILD},
              'mobile/Library/Preferences/com.apple.imdsmsrecordstore.plist')
    add_plist({'kIMDPersistenceLastBuild': BUILD},
              'mobile/Library/Preferences/ByHost/com.apple.imdsmsrecordstore..plist')
    # Darwin 27 timers have no store with core_data off
    add_plist({'core_data': {'Enabled': True}},
              'preferences/FeatureFlags/Domain/MobileTimerFlags.plist', mode=0o644, uid=0, gid=0)

    # --- houji-derived activation pre-seed (P0-1) -----------------------------------
    # On this SEP-less device mobileactivationd's synchronous lockdown XPC never returns
    # for an unactivated device, so SpringBoard blocks and paperboard.services lookups
    # fail with error 3 (docs/PROGRESS.md). houji sidesteps the whole thing by pre-seeding
    # an already-Activated data_ark in the Data volume
    # (ref/unixnu-houji/scripts/make-data-seed-225g.py:300-363). Do the same here, next to
    # the other var plists. BUILD/PRODUCT are this image's iOS (24B119 / 27.2).
    # root-owned lockdown record (lockdownd's side)
    add_plist({'-UseRaptorCerts': True, '-HasSiDP': True, '-ProtocolVersion': '2',
               '-DarkProductVersion': PRODUCT, '-PairRecordProtectionClass': 4,
               '-DeviceName': 'iPhone'},
              'root/Library/Lockdown/data_ark.plist', mode=0o644, uid=0, gid=0)
    # the record mobileactivationd actually reads, inside its own system-data container
    add_plist({'MCMMetadataIdentifier': 'com.apple.mobileactivationd', 'MCMMetadataUUID': ARK,
               'MCMMetadataContentClass': 1, 'MCMMetadataSchemaVersion': 1},
              'containers/Data/System/%s/.com.apple.mobile_container_manager.metadata.plist' % ARK,
              mode=0o644, uid=0, gid=0)
    add_plist({'-ActivationState': 'Activated', '-BrickState': False,
               '-BuildVersion': BUILD, '-ProductVersion': PRODUCT,
               '-DataMigrationCompleted': True, '-PreSydroDataMigrationCompleted': True},
              'containers/Data/System/%s/Library/internal/data_ark.plist' % ARK,
              mode=0o600, uid=501, gid=501)

    # etc is a symlink to private/etc in the rootfs; the manifest records the real
    # path private/etc/var.skel, so write there directly (writing through the
    # symlink fails on this host).
    out = os.path.join(TREE, 'private', 'etc', 'var.skel')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('var.skel: %d lines (%d template dirs, %d files)' % (len(lines), kept_dirs, len(files_src)))

if __name__ == '__main__':
    main()
