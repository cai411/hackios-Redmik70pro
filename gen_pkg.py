#!/usr/bin/env python3
"""Generate uefi-manet/Platforms/Xiaomi/manetPkg from shennong-src, using the
*real* UI module names extracted from the manet stock UEFI image."""
import os, re, shutil, sys

ROOT   = os.path.dirname(os.path.abspath(__file__))
SRC    = os.path.join(ROOT, 'shennong-src')
OUT    = os.path.join(ROOT, 'uefi-manet')
PKG    = os.path.join(OUT, 'Platforms', 'Xiaomi', 'manetPkg')
DRVDIR = os.path.join(OUT, 'Binaries', 'manet', 'QcomPkg', 'Drivers')

# alias: shennong INF basename -> manet UI name
ALIAS = {
    'SPMIDxe': 'SPMI', 'SPIDxe': 'SPI', 'PmicDxeLa': 'PmicDxe',
    'TLMMDxe': 'DALTLMM', 'DALSYSDxe': 'DALSys',
    'HWIODxe': 'HWIODxeDriver', 'PlatformInfoDxe': 'PlatformInfoDxeDriver',
    'RNGDxe': 'RngDxe', 'RngDxe': 'RngDxe',
}

def strip_suffix(s):
    for suf in ('Driver', 'Dxe', 'DEX'):
        if s.endswith(suf) and len(s) > len(suf):
            s = s[:-len(suf)]
    return s.lower()

ui_dirs = sorted(d for d in os.listdir(DRVDIR)
                 if os.path.isdir(os.path.join(DRVDIR, d)))
ui_set = set(ui_dirs)

def resolve(base, dirname):
    """return manet UI name for a shennong INF (basename, directory)"""
    if base in ALIAS and ALIAS[base] in ui_set:
        return ALIAS[base]
    if base in ui_set:
        return base
    if dirname in ui_set:
        return dirname
    sb = strip_suffix(base)
    for u in ui_dirs:
        if strip_suffix(u) == sb:
            return u
    # prefix / suffix fuzzy
    cands = [u for u in ui_dirs if strip_suffix(u).startswith(sb) or sb.startswith(strip_suffix(u))]
    if len(cands) == 1:
        return cands[0]
    return None

missing, remap = [], {}

def conv_inc(text, kind):
    out = []
    for line in text.splitlines():
        m = re.match(r'^(\s*)(#?)\s*INF\s+Binaries/shennong/(QcomPkg|MdeModulePkg)/'
                     r'(?:Drivers|Universal(?:/Disk)?)/([^/\s]+)/([^/\s]+)\.inf\s*$', line)
        if not m:
            out.append(line)
            continue
        indent, comment, pkg, dirname, base = m.groups()
        ui = resolve(base, dirname)
        if ui is None:
            missing.append(f'{dirname}/{base}')
            out.append(f'{indent}# MISSING in manet image: {base}')
            continue
        remap[f'{base}'] = ui
        out.append(f'{indent}{comment}INF Binaries/manet/QcomPkg/Drivers/{ui}/{ui}.inf')
    return '\n'.join(out) + '\n'

def copy_rewrite(src, dst, extra=()):
    txt = open(src, encoding='utf-8').read()
    for a, b in (('shennongPkg', 'manetPkg'), ('shennong', 'manet')) + tuple(extra):
        txt = txt.replace(a, b)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'w', encoding='utf-8', newline='\n').write(txt)
    return txt

# --- Include/*.inc ---------------------------------------------------------
for inc in ('DXE.inc', 'APRIORI.inc'):
    p = os.path.join(SRC, 'shennongPkg', 'Include', inc)
    txt = conv_inc(open(p, encoding='utf-8').read(), inc)
    os.makedirs(os.path.join(PKG, 'Include'), exist_ok=True)
    open(os.path.join(PKG, 'Include', inc), 'w', encoding='utf-8', newline='\n').write(txt)

# RAW.inc: keep structure, remap device dir (RawFiles to be filled by rawdump.py)
p = os.path.join(SRC, 'shennongPkg', 'Include', 'RAW.inc')
txt = open(p, encoding='utf-8').read().replace('Binaries/shennong/', 'Binaries/manet/')
open(os.path.join(PKG, 'Include', 'RAW.inc'), 'w', encoding='utf-8', newline='\n').write(txt)

# --- dsc / fdf / dec / DeviceBuild.py -------------------------------------
for f in ('dsc', 'fdf', 'dec'):
    s = os.path.join(SRC, 'shennongPkg', f'shennong.{f}')
    if not os.path.exists(s):
        print(f'-- source missing: {s}')
        continue
    copy_rewrite(s, os.path.join(PKG, f'manet.{f}'))
s = os.path.join(SRC, 'shennongPkg', 'DeviceBuild.py')
if os.path.exists(s):
    copy_rewrite(s, os.path.join(PKG, 'DeviceBuild.py'))

# --- Library/ -------------------------------------------------------------
libsrc = os.path.join(SRC, 'shennongPkg', 'Library')
if os.path.isdir(libsrc):
    for name in os.listdir(libsrc):
        s = os.path.join(libsrc, name)
        if os.path.isdir(s):
            for f in os.listdir(s):
                copy_rewrite(os.path.join(s, f), os.path.join(PKG, 'Library', name, f))
        else:
            copy_rewrite(s, os.path.join(PKG, 'Library', name))

# --- Resources/Configs/manet.toml ----------------------------------------
s = os.path.join(SRC, 'Resources', 'Configs', 'shennong.toml')
if os.path.exists(s):
    copy_rewrite(s, os.path.join(OUT, 'Resources', 'Configs', 'manet.toml'))

# --- report ---------------------------------------------------------------
print(f'modules resolved: {len(remap)}   UI dirs available: {len(ui_dirs)}')
print('missing from manet image:', ', '.join(sorted(set(missing))) or 'none')
for f in ('manet.dsc', 'manet.fdf', 'manet.dec', 'DeviceBuild.py',
          'Include/DXE.inc', 'Include/APRIORI.inc', 'Include/RAW.inc',
          'Resources/Configs/manet.toml'):
    path = os.path.join(OUT, f) if f.startswith('Resources') else os.path.join(PKG, f)
    print(f'{"OK " if os.path.exists(path) else "-- "} {path}')
