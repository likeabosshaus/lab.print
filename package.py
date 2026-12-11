#!/usr/bin/env python3
"""Make dist/LAB.PRINT_v<version>.zip for handing out (installers + plugin folder)."""
import json, os, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ver = json.load(open(os.path.join(HERE, 'com.lab.print', 'version.json'), encoding='utf-8'))['version']
root = f'LAB.PRINT_v{ver}'
os.makedirs(os.path.join(HERE, 'dist'), exist_ok=True)
out = os.path.join(HERE, 'dist', root + '.zip')
def add(z, path, arc):
    zi = zipfile.ZipInfo.from_file(path, arc)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = (0o755 if arc.endswith('.command') else 0o644) << 16
    z.writestr(zi, open(path, 'rb').read())
with zipfile.ZipFile(out, 'w') as z:
    for n in sorted(os.listdir(os.path.join(HERE, 'installer'))):
        add(z, os.path.join(HERE, 'installer', n), f'{root}/{n}')
    add(z, os.path.join(HERE, 'README.md'), f'{root}/README.md')
    for d, _, fs in os.walk(os.path.join(HERE, 'com.lab.print')):
        for n in sorted(fs):
            p = os.path.join(d, n)
            add(z, p, f'{root}/com.lab.print/' + os.path.relpath(p, os.path.join(HERE, 'com.lab.print')).replace(os.sep, '/'))
print(out)
