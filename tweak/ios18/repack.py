#!/usr/bin/env python3
"""Add iOS 18.6 to a released rootless or RootHide package, without the inputs a full build needs.

  repack.py <released iphoneos-arm64 or iphoneos-arm64e .deb>      after reference.py 18.6 and 26.2, and build_compat.py 18.6

Rebuilds what checks the iOS version (encore-patch, the hooks, the control app) from this tree, adds the library and lists of iOS 18.6
(parts.py), and keeps the rest of the release as it is. After tweak/ios17/repack.py of bincudev/Encore-Lite-ios17, which does this for 17.6.
"""
import hashlib
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402
from ios18 import parts  # noqa: E402

DARWIN = '24.6.*'           # iOS 18.6, as uname -r tells it
SYSTEMS = 'iOS 18.6 (experimental)'


def members(deb):
    """name -> contents of the ar archive a .deb is."""
    raw, at, out = Path(deb).read_bytes(), 8, {}
    assert raw[:8] == b'!<arch>\n', 'not a .deb'
    while at < len(raw):
        name, size = raw[at:at + 16].decode().strip().rstrip('/'), int(raw[at + 48:at + 58])
        out[name] = raw[at + 60:at + 60 + size]
        at += 60 + size + size % 2
    return out


def unpack(found, start):
    name = next(n for n in found if n.startswith(start))
    with tarfile.open(fileobj=io.BytesIO(found[name])) as tar:
        out = {}
        for m in tar.getmembers():
            if m.isdir(): continue
            assert m.isfile(), 'unexpected link in the package: ' + m.name
            out[re.sub(r'^\./', '', m.name)] = (tar.extractfile(m).read(), m.mode)
        return out


def built(arch):
    """path in the package -> the program compiled from this tree."""
    number, root = build.JAILBREAKS[arch][:2]
    subprocess.run(['bash', str(HERE.parent / 'app/build_app.sh')], check=True)
    minimum, kit = 0x0f0000, ('-framework', 'UIKit')      # as build.main()
    out = {'usr/bin/encore-patch': build.device(build.PATCHER, arch + '/encore-patch', '-std=c++17', '-DENCORE_JAILBREAK=%d' % number, '-lsqlite3',
                                                entitlements=build.HERE / 'patcher/entitlements.plist', minimum=minimum)}
    for folder, name, more in (('installer', 'EncoreInstaller', ('-lsqlite3',)), ('launch', 'EncoreLaunch', ()), ('cellular', 'EncoreCellular', ()),
                               ('store', 'EncoreStore', (*kit, '-framework', 'QuartzCore', '-DENCORE_VERSION="%s"' % build.version()))):
        out[build.TWEAKS + name + '.dylib'] = build.device([build.HERE / folder / (name + '.m')], '%s/%s.dylib' % (arch, name), '-dynamiclib',
                                                           '-install_name', '%s/%s%s.dylib' % (root, build.TWEAKS, name), *more, architectures=('arm64', 'arm64e'), minimum=minimum)
    app = build.ROOT / 'build/app/EncoreLite.app'
    for p in app.rglob('*'):
        if p.is_file() and not p.name.startswith('._'):
            out['Applications/EncoreLite.app/' + str(p.relative_to(app))] = p
    return out


def main():
    found = members(sys.argv[1])
    meta, files = unpack(found, 'control.tar'), unpack(found, 'data.tar')
    control = meta['control'][0].decode()
    arch = re.search(r'^Architecture: (.*)$', control, re.M)[1]
    assert build.JAILBREAKS[arch][2], 'give the rootless (iphoneos-arm64) or RootHide (iphoneos-arm64e) package'
    root = build.JAILBREAKS[arch][1].lstrip('/')
    prefix = root + '/' if root else ''
    version = re.search(r'^Version: (.*)$', (build.HERE / 'package/control').read_text(), re.M)[1]
    released = re.search(r'^Version: (.*)$', control, re.M)[1]
    assert released == version.split('+')[0], 'released %s, but this tree is %s' % (released, version)
    library = {**parts.programs(True), **parts.texts(True)}
    for name, path in {**built(arch), **library}.items():
        old = files.get(prefix + name)
        assert old or name in library or name.startswith('Applications/'), 'not in the released package: ' + name
        mode = old[1] if old else 0o755 if name.endswith('.dylib') else 0o644
        files[prefix + name] = (path.read_bytes(), mode)
    preinst, mode = meta['preinst']
    text, times = re.subn(rb'22\.\*\|23\.\[0-3\]\.\*', b'22.*|23.[0-3].*|' + DARWIN.encode(), preinst)
    assert times == 1, 'the version check in preinst has changed'
    meta['preinst'] = (text.replace(b' or iOS 17.0 to 17.3', b', iOS 17.0 to 17.3 or ' + SYSTEMS.encode()), mode)
    size = sum(len(d) for d, _ in files.values()) // 1024
    control = re.sub(r'(?m)^Version: .*$', 'Version: ' + version, control)
    control = re.sub(r'(?m)^Installed-Size: .*$', 'Installed-Size: %d' % size, control)
    meta['control'] = (control.encode(), 0o644)
    meta['md5sums'] = (''.join('%s  %s\n' % (hashlib.md5(d).hexdigest(), n) for n, (d, _) in sorted(files.items())).encode(), 0o644)
    out = build.OUT / ('dev.px86.encore-lite_%s_%s.deb' % (version, arch))
    out.parent.mkdir(parents=True, exist_ok=True)
    deb = b'!<arch>\n'
    for name, data in (('debian-binary', b'2.0\n'), ('control.tar.xz', build.archive(meta)), ('data.tar.xz', build.archive(files))):
        deb += ('%-16s%-12d%-6d%-6d%-8s%-10d`\n' % (name, build.TIME, 0, 0, '100644', len(data))).encode() + data + b'\n' * (len(data) % 2)
    out.write_bytes(deb)
    print(out)


if __name__ == '__main__':
    main()
