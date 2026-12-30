"""Verify locked bridge sources and replay patches in a separate Git index offline."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'out/z17'
D = ROOT / 'out/z18-inputs'
PARENT = '988d8affbe863b62a4101cef5164b8acfd1e555e'
PIN = '87a869f7fc4b73265d4812c40d8cccb6a83c7b17'


def git(repo, *args, data=None, env=None):
    path = (D / repo).resolve()
    return subprocess.check_output(
        ['git', '-c', 'safe.directory=' + path.as_posix(), '-C', str(path), *args],
        input=data, env=dict(env or os.environ, GIT_NO_LAZY_FETCH='1'))


def verify():
    archive = BASE / 'unixnu.tar.gz'
    with archive.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != '55633c52a04de97e7bb3eb2ab8f69a90ee8ce9d6122188c3b8afff4e6e6284d7':
            raise ValueError('unexpected UniXNU archive')
    with tarfile.open(archive) as t:
        prefix = 'UniXNU-' + PARENT + '/scripts/'
        config = json.load(t.extractfile(prefix + 'data/gpu-metal-vulkan-inputs.json'))['translator']
        build = t.extractfile(prefix + 'build-adreno-metal-bridge.py').read().decode()
    if config['commit'] != PIN:
        raise ValueError('translator version')
    patches = re.findall(r"'([\w.-]+\.patch)'", build.split('PATCHES =', 1)[1].split(']]', 1)[0])
    if len(set(patches)) != len(patches) or len(patches) != 15:
        raise ValueError('patch order')
    refs = {'metal2vulkan': PIN}
    for component in ('drivers/Adreno740', 'drivers/AdrenoMetal', 'kits/AdrenoPM4'):
        line = git('unixnu-tree', 'ls-tree', PARENT, component).decode().split()
        if line[:2] != ['160000', 'commit'] or line[3] != component:
            raise ValueError(component)
        refs[component.split('/')[1]] = line[2]
    trees = {k: git(k + '.git', 'rev-parse', '--verify', v + '^{tree}').decode().strip()
             for k, v in refs.items()}

    def source(repo, file):
        return git(repo + '.git', 'show', refs[repo] + ':' + file)

    if source('Adreno740', 'NativeAdrenoABI.h') != (BASE / 'inspect/NativeAdrenoABI.h').read_bytes():
        raise ValueError('ABI mismatch')
    for file, digest in config['files'].items():
        if hashlib.sha256(source('metal2vulkan', file)).hexdigest() != digest:
            raise ValueError(file)
    files = ['NativeAdrenoMetalPlugin.mm', 'NativeBridgeMetalFrontend.mm', 'NativeBridgeMetalFrontend.h',
             'bridge/NativeMetalBridge.rs', 'GpuScanoutClient.h', 'GpuScanoutPresenter.h',
             'shaders/scanout_convert.ll', 'shaders/ycbcr_convert.ll']
    bridge = {f: hashlib.sha256(source('AdrenoMetal', f)).hexdigest() for f in files}
    with tempfile.TemporaryDirectory(dir=D) as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'))
        git('metal2vulkan.git', 'read-tree', PIN, env=env)
        applied = {}
        for name in patches:
            patch = source('AdrenoMetal', 'bridge/patches/' + name)
            git('metal2vulkan.git', 'apply', '--cached', '--whitespace=nowarn', '-', data=patch, env=env)
            applied[name] = hashlib.sha256(patch).hexdigest()
        tree = git('metal2vulkan.git', 'write-tree', env=env).decode().strip()
        if tree != '8b79a1cb2da721f7fd7a99fab97fd1e67d1c8b0f':
            raise ValueError('unexpected patched tree')
    return dict(parent=PARENT, commits=refs, trees=trees, translator=config['files'],
                bridge=bridge, patches=applied, patched_tree=tree, abi_matches_z17=True)


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
