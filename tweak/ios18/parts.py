"""What the package has for iOS 18 only: the library ../ios17/build_compat.py made for each version in SYSTEMS (system.h)."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'build/ios17'           # build_compat.py and reference.py keep every system's files there
SYSTEMS = ('18.6',)
NAMES = ('EncoreApps16.dylib',)        # as the shims look for it; iOS 18 has libswift_errno, _stdio and _signal itself


def programs(embeds, _side_by_side=None):
    if not embeds: return {}            # no rootful jailbreak of iOS 18 has been tried
    out = {}
    for system in SYSTEMS:
        for name in NAMES:
            source, signed = BUILD / 'ref' / system / 'compat' / name.replace('EncoreApps16', 'EncoreApps18'), BUILD / 'signed' / system / name
            signed.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, signed)
            subprocess.run(['codesign', '--remove-signature', signed], capture_output=True)
            subprocess.run(['ldid', '-S', signed], check=True)
            out['usr/lib/encore-lite/%s/%s' % (system, name)] = signed
    return out


def texts(embeds):
    return {'usr/share/encore-lite/%s/%s' % (system, p.name): p for system in SYSTEMS if embeds for p in sorted((BUILD / 'ref' / system / 'compat/data').iterdir())}
