#!/usr/bin/env python3
"""Assemble le paquet de la skill et le site. Python seul suffit, sans bibliothèque à installer.

  donner-un-visage-aux-donnees-publiques.skill   la skill, prête à ajouter (une archive zip)
  site/                                           la page de présentation et les exemples
"""
import base64, hashlib, json, pathlib, shutil, zipfile
R = pathlib.Path(__file__).parent; S = R / 'site'; NOM = 'donner-un-visage-aux-donnees-publiques'; lire = lambda p: (R / p).read_text(encoding='utf-8')

# le paquet : mêmes fichiers, même date, donc toujours la même empreinte
with zipfile.ZipFile(R / f'{NOM}.skill', 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted((R / 'skill' / NOM).rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            i = zipfile.ZipInfo(p.relative_to(R / 'skill').as_posix(), (2026, 12, 31, 12, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, p.read_bytes(), compresslevel=9)

sujets, lignes = json.loads(lire('page/sujets.json')), json.loads(lire('page/fichiers.json'))
for k, s in sujets.items(): s['lignes'] = '\n'.join(lignes[k]); s['objet'] = lire(f'page/objet-{k}.svg').replace('width="70" height="70" ', '')
script = lire('page/page.js').replace('{{SUJETS}}', json.dumps(sujets, ensure_ascii=False).replace('</', '<\\/')).strip()
corps = '\n' + script + '\n'; empreinte = 'sha256-' + base64.b64encode(hashlib.sha256(corps.encode()).digest()).decode()
sources = ', '.join(f'<a href="{s["source"][1]}">{s["source"][0]}</a>' for s in sujets.values())
page = lire('page/index.html').replace('{{EMPREINTE}}', empreinte).replace('{{VERSION}}', lire('VERSION').strip()).replace('{{SOURCES}}', sources).replace('{{SCRIPT}}', script); assert '{{' not in page, 'une case de la page est restée vide'
shutil.rmtree(S, ignore_errors=True); S.mkdir(); (S / 'index.html').write_text(page, encoding='utf-8'); (S / '.nojekyll').touch()
shutil.copytree(R / 'images', S / 'images'); (S / 'polices').mkdir(); shutil.copy(R / f'{NOM}.skill', S)
for f in ('bricolage', 'atkinson'): shutil.copy(R / 'skill' / NOM / 'assets/polices' / f'{f}.woff2', S / 'polices')
for d in sorted((R / 'exemples').iterdir()):
    if d.is_dir(): (S / 'exemples' / d.name).mkdir(parents=True); shutil.copy(d / 'index.html', S / 'exemples' / d.name)
print(f'{NOM} {lire("VERSION").strip()} : paquet de {(R / f"{NOM}.skill").stat().st_size / 1e6:.1f} Mo, site de {sum(p.stat().st_size for p in S.rglob("*") if p.is_file()) / 1e6:.1f} Mo')
