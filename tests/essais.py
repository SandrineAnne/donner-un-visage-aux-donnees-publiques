#!/usr/bin/env python3
"""Essaie le paquet, puis le site, dans un vrai navigateur. Un seul échec : rien n'est mis en ligne."""
import functools, http.server, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, zipfile
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; S = R / 'site'; NOM = 'donner-un-visage-aux-donnees-publiques'; echecs = []
def verifie(quoi, ok, detail=''):
    print('oui ' if ok else 'NON ', quoi, detail if not ok else ''); ok or echecs.append(quoi)

# 1. Le paquet : on l'ouvre ailleurs, et on refait un exemple entier avec
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t); zipfile.ZipFile(R / f'{NOM}.skill').extractall(t); (t / 'sujet').mkdir(); shutil.copytree(R / 'exemples/baignades/brut', t / 'sujet/brut'); shutil.copy(R / 'exemples/baignades/recette.yaml', t / 'sujet')
    lance = lambda c: subprocess.run([sys.executable, str(t / NOM / 'scripts/atelier.py'), c], cwd=t / 'sujet', capture_output=True, text=True)
    f = lance('fabriquer'); verifie('le paquet refait un exemple', (t / 'sujet/sortie/index.html').exists(), f.stdout[-400:] + f.stderr[-400:]); c = lance('controler'); verifie('et son contrôle réussit', 'CONTRÔLE RÉUSSI' in c.stdout, c.stdout[-900:] + c.stderr[-400:])
if os.environ.get('CI'): # le paquet déposé contient bien la dernière version de la skill
    import io; z = zipfile.ZipFile(io.BytesIO(subprocess.run(['git', 'show', f'HEAD:{NOM}.skill'], cwd=R, capture_output=True, check=True).stdout)); vus = {n: z.read(n) for n in z.namelist()}; dossier = {q.relative_to(R / 'skill').as_posix(): q.read_bytes() for q in (R / 'skill' / NOM).rglob('*') if q.is_file() and '__pycache__' not in q.parts}; verifie('le paquet déposé est à jour', vus == dossier, sorted(set(vus) ^ set(dossier))[:5])
nom = re.search(r'^name: (.+)$', (R / 'skill' / NOM / 'SKILL.md').read_text(encoding='utf-8'), re.M).group(1); verifie('le nom de la skill est celui du dossier', nom == NOM)

# 2. Le site
class Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muet, directory=str(S))); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f'http://127.0.0.1:{srv.server_port}/'
AXE = (R / 'skill' / NOM / 'assets/controle/axe.min.js').read_text(encoding='utf-8'); REGLES = "async()=>(await axe.run(document,{resultTypes:['violations'],runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']})).violations.map(v=>v.id+' : '+v.nodes[0].html.slice(0,90))"
def ouvre(b, adresse, **k):
    pg = b.new_page(**k); pg.erreurs, pg.dehors = [], []; pg.on('pageerror', lambda e: pg.erreurs.append(str(e)[:200])); pg.on('console', lambda m: m.type == 'error' and pg.erreurs.append(m.text[:200])); pg.on('request', lambda r: r.url.startswith(('http://127.0.0.1', 'data:', 'blob:')) or pg.dehors.append(r.url)); pg.goto(adresse); return pg
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    for l in (1440, 1024, 390, 340):
        pg = ouvre(b, URL, viewport={'width': l, 'height': 850}); pg.wait_for_timeout(2800); pg.evaluate(AXE)
        for k in pg.evaluate("[...document.querySelectorAll('#sujets button')].map(b=>b.dataset.k)"):
            pg.click(f'[data-k={k}]'); pg.wait_for_timeout(2300); v = pg.evaluate(REGLES); verifie(f'{l} px, {k} : accessibilité', not v, v); verifie(f'{l} px, {k} : l’image est là', pg.evaluate("document.getElementById('im').naturalWidth>0"))
        verifie(f'{l} px : rien ne dépasse', pg.evaluate('document.documentElement.scrollWidth<=innerWidth')); verifie(f'{l} px : aucune erreur', not pg.erreurs, pg.erreurs); verifie(f'{l} px : rien ne sort', not pg.dehors, pg.dehors); pg.close()
    pg = ouvre(b, URL, viewport={'width': 1280, 'height': 800}, reduced_motion='reduce'); pg.focus('#tirer'); pg.keyboard.press('End'); verifie('le rideau se tire au clavier', pg.evaluate("document.getElementById('scene').style.getPropertyValue('--r')") == '100%')
    avant = pg.inner_text('#dire'); pg.click('#autre'); verifie('une autre idée change la phrase', pg.inner_text('#dire') != avant); pg.check('[name=qui][value=travail]', force=True); verifie('le travail propose ses idées', 'vélos' in pg.inner_text('#dire'))
    pg.click('#t0'); pg.keyboard.press('Control+A'); pg.keyboard.type('les fontaines du village'); pg.context.grant_permissions(['clipboard-read', 'clipboard-write']); pg.click('#copier'); pg.wait_for_timeout(300); copie = pg.evaluate('navigator.clipboard.readText()'); verifie('la phrase modifiée se copie', copie.startswith('Je voudrais une page sur les fontaines du village,') and copie.endswith('usage professionnel.'), copie)
    liens = pg.evaluate("[...new Set([...document.querySelectorAll('a[href]')].map(a=>a.href))]"); pg.close()
    locaux = [u for u in liens if u.startswith(URL) and '#' not in u] + [URL + 'exemples/' + d.name + '/' for d in (S / 'exemples').iterdir()]; r = b.new_page(); morts = [u for u in locaux if r.request.get(u).status != 200]; verifie('tous les liens internes mènent quelque part', not morts, morts); r.close()
    for d in sorted((S / 'exemples').iterdir()):
        pg = ouvre(b, URL + f'exemples/{d.name}/', viewport={'width': 1280, 'height': 800}); pg.wait_for_function('window.PAGE&&PAGE.pret', timeout=120000); verifie(f'exemple {d.name} : s’ouvre sans erreur', not pg.erreurs and not pg.dehors, pg.erreurs + pg.dehors); pg.close()
    b.close()
srv.shutdown(); print('\nTout va bien.' if not echecs else f'\n{len(echecs)} échec(s) : ' + ', '.join(echecs)); sys.exit(bool(echecs))
