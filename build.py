#!/usr/bin/env python3
"""Build the panel: inline fonts into src/index.src.html -> com.lab.print/index.html, write version.json + manifest.
Usage: python3 build.py            (fonts come from node_modules: npm i @fontsource/google-sans @fontsource/google-sans-code)
Edit VERSION / REPO / NOTES below before a release."""
import base64, json, os, sys
VERSION = '0.1.4'
REPO = 'likeabosshaus/lab.print'            # 'owner/repo' on GitHub (public) — enables the update button
NOTES = 'แถบ progress ตอน export + ปุ่มหยุด · ธีมมืด · animation แบบสปริง · ป้ายอัปเดตกะพริบ'
HERE = os.path.dirname(os.path.abspath(__file__))
NM = next((p for p in (os.path.join(HERE, 'node_modules'), os.path.join(HERE, '..', 'node_modules')) if os.path.isdir(p)), None)
R = {'thai': 'U+0E01-0E5B,U+200C-200D,U+25CC',
     'latin': 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2190-2199,U+2212,U+2215,U+FEFF,U+FFFD'}
def faces(pkg, fam, subsets, weights):
    out = ''
    for w in weights:
        for sub in subsets:
            b = base64.b64encode(open(f'{NM}/@fontsource/{pkg}/files/{pkg}-{sub}-{w}-normal.woff2', 'rb').read()).decode()
            out += f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:normal;font-display:swap;src:url(data:font/woff2;base64,{b}) format('woff2');unicode-range:{R[sub]}}}\n"
    return out
if not NM: sys.exit('node_modules not found: run  npm i @fontsource/google-sans @fontsource/google-sans-code')
css = faces('google-sans', 'Google Sans', ['thai', 'latin'], [400, 500]) + faces('google-sans-code', 'Google Sans Code', ['latin'], [400, 500])
ext = os.path.join(HERE, 'com.lab.print')
html = open(os.path.join(HERE, 'src', 'index.src.html'), encoding='utf-8').read()
html = html.replace('/*FONTS*/', css).replace('__VERSION__', VERSION).replace('__REPO__', REPO)
open(os.path.join(ext, 'index.html'), 'w', encoding='utf-8').write(html)
json.dump({'version': VERSION, 'notes': NOTES, 'files': ['index.html', 'host/host.jsx', 'CSXS/manifest.xml', 'version.json']},
          open(os.path.join(ext, 'version.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
hp = os.path.join(ext, 'host', 'host.jsx')
hj = open(hp, encoding='utf-8').read()
if hj.startswith('// LAB.PRINT '): hj = hj.split('\n', 1)[1]
open(hp, 'w', encoding='utf-8', newline='').write('// LAB.PRINT ' + VERSION + '\n' + hj)
man = open(os.path.join(HERE, 'src', 'manifest.src.xml'), encoding='utf-8').read().replace('__VERSION__', VERSION)
open(os.path.join(ext, 'CSXS', 'manifest.xml'), 'w', encoding='utf-8').write(man)
print('built', VERSION, 'repo:', REPO or '(not set)')
