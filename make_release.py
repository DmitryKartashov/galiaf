# -*- coding: utf-8 -*-
"""Собирает релизный архив из папки src/ и печатает SHA-256.
Запуск: python make_release.py [версия], например: python make_release.py v10"""
import sys, hashlib, zipfile, pathlib

ver = sys.argv[1] if len(sys.argv) > 1 else 'v10'
root = pathlib.Path(__file__).parent
src = root / 'src'
out = root / 'release'
out.mkdir(exist_ok=True)
zpath = out / ('galiaf-' + ver + '.zip')
if zpath.exists(): zpath.unlink()
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(src.rglob('*')):
        arc = str(p.relative_to(src)).replace('\\', '/')
        if p.is_dir():
            z.writestr(arc + '/', b'')
        else:
            z.write(p, arc)
h = hashlib.sha256(zpath.read_bytes()).hexdigest()
(out / 'SHA256SUMS.txt').write_text(h + '  ' + zpath.name + chr(10), encoding='utf-8')
print('Собран:', zpath)
print('SHA-256:', h)
