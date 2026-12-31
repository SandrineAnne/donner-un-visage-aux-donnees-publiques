#!/usr/bin/env python3
"""L'atelier : tout ce qui n'a pas besoin d'une IA. Chaque commande répond court ; le détail reste dans les fichiers.
  chercher "<mots>"            jeux de données sur data.gouv.fr
  prendre <id|adresse|fichier> [nom]   télécharge dans brut/ et décrit en quelques lignes
  (options : --colonnes=a,b  --ou="condition sql"  bout du nom d'un fichier dans une archive)
  voir "<sql>"                 regarde (15 lignes au plus) ; tables : les sources prises et « communes »
  socle [mots]                 indicateurs communaux déjà prêts
  essayer | fabriquer | controler | montrer | transmettre | actualiser   [recette.yaml]
  miroir <fichier>             ce qu'un fichier interne peut raconter, et les gestes qui l'aideraient (valeurs jamais montrées)
  bilan                        estimation des tokens dépensés par l'IA"""
import datetime, json, os, random, re, shutil, subprocess, sys, urllib.parse, urllib.request, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); API = 'https://www.data.gouv.fr/api/1/'
SORTI, MUET = [], []
def dit(*a):
    t = ' '.join(str(x) for x in a)
    if not MUET: SORTI.append(t); print(t, flush=True)
def coupe(t, n): t = re.sub(r'\s+', ' ', str(t)); return t if len(t) <= n else t[:n - 1] + '…'
def journal(cmd, extra=None):
    p = '.atelier.json'; j = json.load(open(p)) if os.path.exists(p) else {'lu': 0, 'commandes': [], 'images': 0}; n = sum(len(x) + 1 for x in SORTI); j['lu'] += n; j['commandes'].append([cmd, n]); j['images'] += extra or 0; json.dump(j, open(p, 'w'))
class Stop(Exception): pass
def va_chercher(u, dest=None):
    import time
    r = urllib.request.Request(u, headers={'User-Agent': 'donner-un-visage-aux-donnees-publiques/1'})
    for essai in range(4):  # un service public peut souffler un instant
        try:
            with urllib.request.urlopen(r, timeout=120) as f:
                if not dest: return f.read()
                with open(dest, 'wb') as o: shutil.copyfileobj(f, o)
                return
        except Exception as x:
            e = x
            if essai < 3 and getattr(x, 'code', 503) in (429, 500, 502, 503, 504): time.sleep(2 + 4 * essai); continue
            break
    if True:
        c = subprocess.run(['curl', '-sSfL', '--max-time', '900', u] + (['-o', dest] if dest else []), capture_output=True)
        if c.returncode: raise Stop(f'adresse inaccessible : {u} ({coupe(e, 80)})')
        return c.stdout
api = lambda c: json.loads(va_chercher(API + c if not c.startswith('http') else c))
TAB = {'csv', 'parquet', 'xlsx', 'xls', 'json', 'geojson', 'zip', 'gz', 'csv.gz', 'tsv', 'txt', 'ods'}

# ---- trouver et prendre
def chercher(mots, *_):
    d = api('datasets/?page_size=8&q=' + urllib.parse.quote(mots))['data']
    if len(d) < 5:
        m = max(re.findall(r'\w{4,}', mots) or [mots], key=len)
        if m != mots: d += [x for x in api('datasets/?page_size=8&q=' + urllib.parse.quote(m))['data'] if x['id'] not in {y['id'] for y in d}][:8 - len(d)]
    if not d: return dit('Rien sur data.gouv.fr avec ces mots. Essayer un seul mot, ou le nom du producteur.')
    for x in d:
        fo = sorted({(r.get('format') or '?').lower() for r in x.get('resources', [])[:40]} & TAB) if isinstance(x.get('resources'), list) else []
        dit(f"{x['id']}  {coupe(x['title'], 74)} | {coupe((x.get('organization') or {}).get('name', 'particulier'), 32)} | {(x.get('last_update') or '')[:7]} | {','.join(fo) or '-'}")
def ressources(x):
    r = [z for z in x['resources'] if (z.get('format') or '').lower() in TAB]; return sorted(r, key=lambda z: (z.get('type') != 'main', -(int((z.get('last_modified') or '0')[:10].replace('-', '')))))
def prendre(quoi, nom=None, *opt):
    voit = '--valeurs' in opt; TRI.clear(); TRI.update({k: o.split('=', 1)[1] for o in opt for k in ('ou', 'colonnes') if o.startswith(f'--{k}=')}); tout_ = list(opt); opt = tuple(o for o in opt if not o.startswith('--'))
    os.makedirs('brut', exist_ok=True); info = {'quoi': quoi, 'opt': tout_}; dans = opt[0] if opt else None
    if os.path.exists(quoi): f = quoi; ext = quoi.lower().split('.')[-1]; info['titre'] = os.path.basename(quoi); info['interne'] = True
    else:
        if re.fullmatch(r'[0-9a-f]{24}', quoi) or '/datasets/' in quoi:
            i = quoi if re.fullmatch(r'[0-9a-f]{24}', quoi) else [p for p in urllib.parse.urlparse(quoi).path.split('/') if p][-1]; x = api('datasets/' + i + '/'); l = ressources(x)
            if len(l) != 1 or not nom:
                dit(f"{coupe(x['title'], 90)} | licence {x.get('license')} | {len(l)} fichiers :")
                for z in l[:12]: dit(f"{z['id']}  {coupe(z['title'], 62)} | {(z.get('format') or '').lower()} | {round((z.get('filesize') or 0) / 1e6, 1)} Mo | {(z.get('last_modified') or '')[:10]}")
                if not l: [dit('- lien :', coupe(z['title'], 60), z['url'][:150]) for z in x['resources'][:6]]; return dit('Pas de fichier déposé ici, seulement des liens. Ouvrir la page, puis reprendre avec l’adresse directe du fichier.')
                return dit('Reprendre avec l’identifiant du fichier voulu, suivi d’un nom court.')
            z = l[0]; info.update(page='https://www.data.gouv.fr/datasets/' + x['id'], titre=x['title'], producteur=(x.get('organization') or {}).get('name'), licence=x.get('license'), fichier=z['id'], date=(z.get('last_modified') or '')[:10]); url = z['url']; ext = (z.get('format') or '').lower()
        elif re.fullmatch(r'[0-9a-f-]{36}', quoi):
            z = api('https://www.data.gouv.fr/api/2/datasets/resources/' + quoi + '/'); r = z['resource']; x = api('datasets/' + z['dataset_id'] + '/') if z.get('dataset_id') else {}; info.update(page='https://www.data.gouv.fr/datasets/' + str(z.get('dataset_id')), titre=x.get('title'), producteur=(x.get('organization') or {}).get('name'), licence=x.get('license'), date=(r.get('last_modified') or '')[:10]); url = r['url']; ext = (r.get('format') or '').lower()
        elif quoi.startswith('https://'): url = quoi; ext = urllib.parse.urlparse(quoi).path.lower().split('.')[-1]; info['page'] = quoi; info['titre'] = quoi
        else: raise Stop('donner un identifiant data.gouv.fr, une adresse https ou un fichier')
        if not nom: raise Stop('ajouter un nom court pour cette source, en deuxième')
        info['url'] = url; f = f'brut/{nom or "source"}.telecharge'; va_chercher(url, f)
    if not nom: raise Stop('donner un nom court à la source, en deuxième')
    if not re.fullmatch(r'[a-z][a-z0-9_]*', nom): raise Stop('nom de source : minuscules, chiffres et _ seulement')
    d = lire(f, ext, dans); 
    if d is None: return
    d.to_parquet(f'brut/{nom}.parquet', index=False); info.update(lignes=len(d), colonnes=list(d.columns)); p = 'brut/prises.json'; j = json.load(open(p)) if os.path.exists(p) else {}; j[nom] = info; json.dump(j, open(p, 'w'), ensure_ascii=False, indent=1)
    if f.endswith('.telecharge'): os.remove(f)
    profil(nom, d, info, voit or not info.get('interne'))
TRI = {}
def gros(src, f):
    """Gros fichier : on ne garde que les lignes et les colonnes utiles, sans jamais tout charger."""
    import duckdb
    if not TRI:
        if os.path.getsize(f) < 300e6: return None
        d = duckdb.sql(f'select * from {src} limit 1000').df(); dit(f"fichier de {os.path.getsize(f) / 1e6:.0f} Mo : trop gros pour être pris entier. Reprendre avec --colonnes=a,b,c et --ou=\"condition sql\". Colonnes :"); [dit(' ', coupe(', '.join(f'{c} ({coupe(d[c].dropna().astype(str).iloc[0], 14)})' if d[c].notna().any() else c for c in list(d.columns)[i:i + 8]), 300)) for i in range(0, min(len(d.columns), 72), 8)]; raise Stop('choisir les colonnes et les lignes')
    c = ', '.join('"' + x.strip() + '"' for x in TRI['colonnes'].split(',')) if TRI.get('colonnes') else '*'
    try: return duckdb.sql(f"select {c} from {src}" + (f" where {TRI['ou']}" if TRI.get('ou') else '')).df()
    except Exception as e: raise Stop('tri impossible : ' + coupe(e, 260))
def lire(f, ext, dans=None, brut=False):
    import pandas as pd, io, zipfile, gzip
    tete = open(f, 'rb').read(4)
    if tete[:2] == b'PK' and ext not in ('xlsx', 'xlsm', 'ods'):
        z = zipfile.ZipFile(f); l = [n for n in z.namelist() if n.lower().split('.')[-1] in ('csv', 'txt', 'json', 'geojson', 'parquet', 'xlsx', 'tsv') and not n.startswith('__')]; l = [n for n in l if dans in n] if dans else l
        if '[Content_Types].xml' in z.namelist(): ext = 'xlsx'
        elif len(l) != 1:
            dit(f'{len(l)} fichiers dans l’archive ; reprendre en ajoutant un bout du nom en troisième :'); [dit('-', coupe(n, 90), round(z.getinfo(n).file_size / 1e6, 1), 'Mo') for n in l[:15]]; return None
        else: ext = l[0].lower().split('.')[-1]; g = f + '.x'; open(g, 'wb').write(z.read(l[0])); f = g
    elif tete[:2] == b'\x1f\x8b': g = f + '.x'; shutil.copyfileobj(gzip.open(f), open(g, 'wb')); f = g; ext = 'csv' if ext in ('gz', 'csv.gz') else ext
    if tete == b'PAR1' or ext == 'parquet': d = gros(f"read_parquet('{f}')", f); d = pd.read_parquet(f) if d is None else d
    elif ext in ('xlsx', 'xls', 'xlsm', 'ods'):
        b = pd.read_excel(f, sheet_name=dans or 0, header=None, dtype=str); n = b.notna().sum(axis=1); h = int((n >= .6 * n.max()).idxmax()); d = b.iloc[h + 1:].copy(); d.columns = [str(c) if str(c) != 'nan' else f'col{i}' for i, c in enumerate(b.iloc[h])]
    elif ext in ('json', 'geojson'):
        j = json.load(open(f, encoding='utf-8'))
        if isinstance(j, dict) and 'features' in j:
            def pt(g):
                c = (g or {}).get('coordinates')
                while c and isinstance(c[0], list) and isinstance(c[0][0], list): c = c[0]
                if c and isinstance(c[0], list): c = [sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)]
                return c or [None, None]
            d = pd.DataFrame([{**(q.get('properties') or {}), 'lon': pt(q.get('geometry'))[0], 'lat': pt(q.get('geometry'))[1]} for q in j['features']])
        else: d = pd.json_normalize(j if isinstance(j, list) else next((v for v in j.values() if isinstance(v, list)), [j]))
    else:
        try:
            with open(f, encoding='utf-8') as h:
                while h.read(1 << 24): pass
        except UnicodeDecodeError:
            with open(f, encoding='cp1252', errors='replace') as h, open(f + '.u', 'w', encoding='utf-8') as o: shutil.copyfileobj(h, o)
            f += '.u'
        import duckdb
        src = f"read_csv('{f}', all_varchar=true, sample_size=50000, ignore_errors=true)"; d = gros(src, f)
        try: d = duckdb.sql('select * from ' + src).df() if d is None else d
        except Exception as e: raise Stop('fichier illisible en tableau : ' + coupe(e, 160))
    for x in ('.x', '.u', '.x.u'):
        if os.path.exists(f'{f.split(".telecharge")[0]}.telecharge{x}'): os.remove(f'{f.split(".telecharge")[0]}.telecharge{x}')
    if brut: return d
    vus = {}; c2 = []
    for c in d.columns:
        k = re.sub(r'_+', '_', re.sub(r'[^a-z0-9]+', '_', __import__('unicodedata').normalize('NFD', str(c).lower().replace('œ', 'oe')).encode('ascii', 'ignore').decode())).strip('_')[:40] or 'col'; k = 'c_' + k if k[0].isdigit() else k; vus[k] = vus.get(k, 0) + 1; c2.append(k if vus[k] == 1 else f'{k}_{vus[k]}')
    d.columns = c2
    for c in list(d.columns):  # « 48.90, 2.37 » dans une seule colonne : latitude et longitude séparées
        p = d[c].dropna(); 
        if 'lat' in d.columns or not len(p) or str(p.dtype) not in ('object', 'str', 'string'): continue
        m = p.astype(str).str.extract(r'^\s*(-?\d{1,3}\.\d+)\s*[,;]\s*(-?\d{1,3}\.\d+)\s*$')
        if m[0].notna().mean() > .9: d['lat'], d['lon'] = pd.to_numeric(m[0]).reindex(d.index), pd.to_numeric(m[1]).reindex(d.index); d = d.drop(columns=c)
    for c in d.columns:
        s = d[c]
        if s.dtype != object and str(s.dtype) not in ('str', 'string'): continue
        s = s.map(lambda v: None if v is None or v != v else str(v).strip() or None) if s.map(lambda v: not isinstance(v, (list, dict))).all() else s.astype(str); d[c] = s; p = s.dropna()
        if not len(p) or re.search(r'code|insee|siren|siret|cog|_cp$|^cp$|postal|^dep|^reg|^uai|finess|tel|^id', c): continue
        dj = p.str.extract(r'^(\d{1,2})/(\d{1,2})/(\d{4})'); di = p.str.extract(r'^(\d{4})-(\d{2})-(\d{2})(?:$|[T ])'); m = dj[0].notna().mean() + di[0].notna().mean()
        if m > .6:  # dates françaises, internationales ou numéros de série d'Excel : une seule vraie date
            dt = pd.to_datetime(dj[2] + '-' + dj[1].str.zfill(2) + '-' + dj[0].str.zfill(2), errors='coerce', format='%Y-%m-%d').fillna(pd.to_datetime(di[0] + '-' + di[1] + '-' + di[2], errors='coerce', format='%Y-%m-%d')); r = pd.to_numeric(p, errors='coerce'); dt = dt.fillna(pd.to_datetime('1899-12-30') + pd.to_timedelta(r.where((r > 7000) & (r < 60000)), unit='D'))
            if dt.notna().mean() > .97: d[c] = dt.reindex(d.index).dt.date; continue
        if p.str.match(r'^0\d').any(): continue
        n = pd.to_numeric(p.str.replace('\u202f', '').str.replace('\xa0', '').str.replace(' ', '').str.replace(',', '.', regex=False), errors='coerce')
        if n.notna().mean() > .995: d[c] = n.reindex(d.index)
    return d
def profil(nom, d, info, voit=True):
    import pandas as pd
    dit(f"{nom} : {len(d)} lignes, {len(d.columns)} colonnes" + (f" | {coupe(info.get('producteur') or '', 40)}, {coupe(info.get('titre') or '', 60)}, {info.get('date', '')} | {info.get('page', '')}" if info.get('page') else ''))
    vide = [c for c in d if d[c].notna().mean() < .01]; fixe = [c for c in d if c not in vide and d[c].nunique(dropna=False) == 1]
    if vide: dit('  colonnes vides :', coupe(', '.join(vide), 300))
    if not voit:
        dit('  fichier interne : valeurs masquées (ajouter --valeurs si la personne confirme qu’il ne contient rien de personnel, sensible ou confidentiel)')
        for c in [c for c in d.columns if c not in vide][:40]: z = d[c].dropna(); dit(f"  {c} : {'nombre' if pd.api.types.is_numeric_dtype(z) else 'date' if hasattr(z.iloc[0], 'isoformat') else 'texte'}, {round(100 * len(z) / max(1, len(d)))} % rempli, {z.nunique()} valeurs différentes")
        return
    if fixe: dit('  toujours pareil :', coupe(', '.join(f'{c}={coupe(d[c].iloc[0], 20)}' for c in fixe), 300))
    cols = [c for c in d.columns if c not in vide and c not in fixe]
    for c in cols[:34]:
        s = d[c].dropna(); num = pd.api.types.is_numeric_dtype(s); r = round(100 * len(s) / max(1, len(d)))
        dat = len(s) and hasattr(s.iloc[0], 'isoformat'); ex = '(masqué)' if re.search('mail|telephone|^tel', c) else f'{s.min():g} à {s.max():g}, médiane {s.median():g}' if num and len(s) else f'date, {min(s)} à {max(s)}' if dat else (lambda u: ' ; '.join(coupe(v, 22) for v in u.index[:4]) + (f' (+{len(u) - 4})' if len(u) > 4 else ''))(s.astype(str).value_counts()); dit(f"  {c}{'' if num or dat else ' txt'}{'' if r > 98 else f' {r}%'} : {ex}")
    if len(cols) > 34: dit('  autres :', coupe(', '.join(cols[34:]), 600))
    pp = [c for c in d.columns if re.search(r'prenom|mail|telephone|^tel|naiss|nom_famille|adresse_perso', c)]
    if pp: dit('  attention, données possiblement personnelles : ' + ', '.join(pp) + '. Ne pas les afficher.')
def voir(q, *_):
    import duckdb, pandas as pd
    db = duckdb.connect(); db.execute(f"create view communes as select * from '{ICI}/assets/fonds/communes.parquet'")
    for f in sorted(os.listdir('brut') if os.path.isdir('brut') else []):
        if f.endswith('.parquet'): db.execute(f"create view \"{f[:-8]}\" as select * from 'brut/{f}'")
    try: d = db.execute(q).df()
    except Exception as e: raise Stop(str(e).splitlines()[0][:300])
    dit(' | '.join(d.columns)); [dit(' | '.join(coupe(f'{v:g}' if isinstance(v, float) else v, 46) for v in r)) for r in d.head(15).itertuples(index=False)]
    if len(d) > 15: dit(f'… {len(d)} lignes')
def socle(*mots):
    d = json.load(open(ICI + '/assets/socle.json', encoding='utf-8')); m = [x.lower() for x in mots]
    l = [(k, v) for k, v in d['k'].items() if not m or any(x in (k + ' ' + ' '.join(map(str, v[3:6])) + ' ' + d['sources'][v[7]][0] + ' ' + v[0]).lower() for x in m)]
    if not m:
        dit(f"{len(l)} indicateurs par commune, prêts et vérifiés. Préciser un mot pour le détail.")
        for t, n, q in d['themes']: dit(f"{t} ({n}) : " + ', '.join(k for k, v in l if v[0] == t))
    else: [dit(f"{k} [{v[0]}] {coupe(v[5], 90)} | {coupe(d['sources'][v[7]][0], 60)}") for k, v in l[:25]]

# ---- la recette
def recette(p=None):
    import calcul
    p = p or 'recette.yaml'
    if not os.path.exists(p): raise Stop(f'recette introuvable : {p}')
    os.chdir(os.path.dirname(os.path.abspath(p)))
    try: return calcul.Recette(os.path.basename(p))
    except calcul.Erreur as e: raise Stop(str(e))
def avis_texte(R):
    """Ce qu'un lecteur attentif verrait : chiffres tapés à la main, mots blessants, accolades oubliées, encodage abîmé."""
    a = []; r = R.r; libre = [('accroche', r['accroche'])] + [(f'visite {j + 1}', ' '.join(str(e.get(k) or '') for k in ('titre', 'texte')) if isinstance(e, dict) else e) for j, e in enumerate(r.get('visite') or [])]
    for ou, t in libre:
        n = [x for x in re.findall(r'\d[\d  ,.]*', re.sub(r'\{=.+?\}', '', str(t), flags=re.S)) if not re.fullmatch(r'(1[5-9]|20)\d\d\W*', x.strip())]
        if n: a.append(f'{ou} : nombre tapé à la main ({", ".join(x.strip() for x in n[:3])}) ; le calculer avec {{=select …}}')
    tout = [R.titre_, R.accroche, *R.methode, *R.limites, *[e['texte'] for e in R.visite], *[i['titre'] for i in R.ind.values()], *R.f.t.unique()[:200000]]; interdits = [w.lower() for w in (r.get('mots_interdits') or ['pire', 'à la traîne', 'lanterne rouge', 'mauvais élève', 'dernière place'])]
    for w in interdits:
        x = [t for t in tout if re.search(r'(?<!\w)' + re.escape(w) + r'(?!\w)', str(t).lower())]
        if x: a.append(f'mot à éviter « {w} » : {coupe(x[0], 70)}')
    x = [t for t in tout if re.search(r'Ã.|�|\bnan\b|\bNone\b|\{[a-z]', str(t))]
    if x: a.append(f'{len(x)} textes abîmés, ex. {coupe(x[0], 70)}')
    cap = [t for t in R.f.t.unique() if len(t) > 12 and t.isupper()]
    if cap: a.append(f'{len(cap)} textes tout en capitales, ex. {coupe(cap[0], 60)}')
    a += finition_texte(R)
    for k, i in R.ind.items():
        if k in R.stats and not re.search(r'\{(v|un|une|t|an)\}', i['fait']) and not i.get('rare'): a.append(f'{k} : le fait ne montre aucune valeur')
    return a
def finition_texte(R):
    """Ce qu'un designer et un lecteur pressé diraient des mots : trop long, trop technique, laissé par défaut."""
    a = []; r = R.r; nu = lambda t: re.sub(r'\{=.+?\}', '1 234', str(t), flags=re.S); long_ = lambda ou, t, n: a.append(f'{ou} : {len(nu(t))} signes, viser {n} au plus') if len(nu(t)) > n else None
    long_('titre', r['titre'], 28); long_('accroche', r['accroche'], 115)
    for k, v in R.F.items(): v = v if isinstance(v, dict) else {'nom': v}; long_(f'famille {k}', v.get('nom', k), 28); long_(f'famille {k}, dit', v.get('dit', ''), 52)
    vis = [e if isinstance(e, dict) else {'texte': e} for e in r.get('visite') or []]
    for j, e in enumerate(vis): long_(f'visite {j + 1}', e.get('texte', ''), 160)
    for k in R.stats:
        if not R.ind[k].get('socle'): long_(f'{k}, titre', R.ind[k]['titre'], 36)
    for ou, t in [('accroche', r['accroche'])] + [(f'visite {j + 1}', e.get('texte', '')) for j, e in enumerate(vis)] + [('limites', x) for x in r.get('limites') or []]:
        for ph in re.split(r'(?<=[.!?])\s+', nu(t)):
            if len(ph.split()) > 24: a.append(f'{ou} : phrase de {len(ph.split())} mots, la couper pour être comprise de tous')
        sig = {x for x in re.findall(r'\b[A-ZÉ]{3,}\b', nu(t))} - {'SQL'}
        if sig: a.append(f'{ou} : sigle à écrire en toutes lettres ({", ".join(sorted(sig))})')
    m = r.get('mots') or {}; d = [k for k in ('familles', 'chercher') if k not in m and not (k == 'chercher' and R.type != 'libre')] + ([] if R.egal or 'taille' in m else ['taille'])
    if d: a.append('mots laissés par défaut, à écrire pour ce sujet : ' + ', '.join(d))
    return a
def finition_image(R):
    """Couleurs : un objet et un motif doivent suffire à qui ne distingue pas les teintes."""
    import dessin
    c = R.r.get('motifs') is False; noms = [json.dumps(v.get('objet') if isinstance(v, dict) else None) for v in R.F.values()]; mot = [v.get('motif') if isinstance(v, dict) else None for v in R.F.values()]; o = []
    for i, j, v in dessin.confondues(R.pal):
        if noms[i] == noms[j] and (c and mot[i] == mot[j] or not c and mot[i] and mot[i] == mot[j]): o.append(f'{list(R.F)[j]} et {list(R.F)[i]} ({v})')
    return [f'familles qui se confondent : {", ".join(o[:3])}. Remettre les motifs, ou un objet différent'] if o else []
def essayer(p=None, *_):
    R = recette(p); s = R.stats; dit(f"{len(R.d)} {R.mots1[1]}, {len(R.f)} faits, {len(R.f) / len(R.d):.1f} par objet"); u = R.f[R.f.une].k.value_counts(); rnd = random.Random(4); ordre = sorted(s, key=lambda k: -u.get(k, 0))
    for k in ordre[:24]:
        x = R.f[R.f.k == k]; e = x[x.lv == x.lv.max()].iloc[rnd.randrange(len(x[x.lv == x.lv.max()]))] if len(x) else None; v = s[k]['v']
        dit(f"{k} : {s[k]['n']} valeurs ({v[0]:g} / {v[1]:g} / {v[2]:g}), {len(x)} faits, à la une {u.get(k, 0)}" + (f" | {R.d.nom[e.id]} : {coupe(R.fait(k, e.v, e.t), 90)}" if e is not None else ''))
    if len(ordre) > 24: dit(f'… et {len(ordre) - 24} autres indicateurs')
    dit('familles : ' + ', '.join(f'{c} {int((R.d.fam == j).sum())}' for j, c in enumerate(R.F)) + ('' if R.egal else ' | niveaux 1 à 5 : ' + ', '.join(str(int((R.d.niv == n).sum())) for n in range(1, 6))))
    dit('accroche : ' + R.accroche); [dit(f"visite {j + 1} : {e['texte']}" + (f"  [{', '.join(sorted(R.d.nom[c] for c in [sorted(R.d.index)[z] for z in e['montre'][:7]]))}]" if e.get('montre') else '')) for j, e in enumerate(R.visite)]
    for k in s:
        q = R.val[k].v.abs(); h = q.quantile(.99)
        if h > 0 and q.max() > 200 * h: c = q.idxmax(); R.avis.append(f"{k} : valeur à vérifier, {R.d.nom.get(c, c)} = {q.max():g} (99 % sont sous {h:g})")
    [dit('! ' + x) for x in (R.avis + avis_texte(R))[:14]]
def fabriquer(p=None, *_):
    R = recette(p); 
    import calcul, dessin
    try: h = R.page()
    except (calcul.Erreur, ValueError) as e: raise Stop(str(e))
    os.makedirs('sortie', exist_ok=True); open('sortie/index.html', 'w', encoding='utf-8').write(h); dit(f"sortie/index.html : {len(h) / 1e6:.2f} Mo, un seul fichier, s'ouvre sans installation | {len(R.d)} {R.mots1[1]}")
    if dessin.arc_en_ciel(R.pal): dit('! palette : trop de teintes vives à la suite, elle évoque un arc-en-ciel. Resserrer autour de deux ou trois teintes.')
    m = min((dessin.contraste(c, R.coul['terre' if R.carte else 'mer']), c) for c in R.pal)
    if m[0] < 1.5: dit(f'! couleur {m[1]} peu visible sur le fond')
    return R
def navigateur():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return None
    p = sync_playwright().start()
    for o in ({}, {'channel': 'chrome'}, {'executable_path': shutil.which('chromium') or shutil.which('google-chrome') or '/x'}):
        try: return p, p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'], **o)
        except Exception: continue
    p.stop(); return None
def ouvre(b, l, h, calme=False, hash_='', aide=True):
    c = b.new_context(viewport={'width': l, 'height': h}, reduced_motion='reduce' if calme else 'no-preference', locale='fr-FR'); p = c.new_page(); p.err = []; p.on('pageerror', lambda e: p.err.append(str(e))); p.on('console', lambda m: p.err.append(m.text) if m.type == 'error' else None)
    if aide: p.add_init_script("(g=>{Storage.prototype.getItem=function(k){return String(k).startsWith('aide-')?'1':g.call(this,k)}})(Storage.prototype.getItem)")
    p.goto('file://' + os.path.abspath('sortie/index.html') + hash_); p.wait_for_function('window.PAGE&&PAGE.pret||/pas pu s/.test(document.body.innerText)', timeout=120000)
    if not p.evaluate('!!window.PAGE'): raise Stop('la page ne s’ouvre pas : ' + coupe(p.evaluate("document.querySelector('#attente-txt')?.textContent") or p.err[:1], 300))
    p.evaluate("document.querySelector('#attente')?.remove()"); return p
def controler(p=None, *_):
    R = fabriquer(p); ko = []; import numpy as np
    # 1. les rangs, recalculés par une autre voie (fenêtres SQL)
    f = R.f; n = 0; com = R.type == 'commune'
    u = R.d.reset_index(); u['g_F'] = 'F'; u['g_R'] = u.get('reg'); u['g_D'] = u.get('dep')
    if com: C = R.C.set_index('code'); u['g_S'] = u.id.map(C.taille).astype(str); u['g_T'] = u.id.map(C.dep) + '|' + u.g_S; u['g_E'] = u.id.map(C.epci)
    R.db.register('gu', u[['id'] + [c for c in u if c.startswith('g_')]])
    for k in R.stats:
        if not R.ind[k].get('portees'): continue
        q = R.val[k].reset_index()[['id', 'v']]; R.db.register('qv', q); sens = 'asc' if R.ind[k].get('sens') == 'bas' else 'desc'
        for sc in f.sc[(f.k == k) & (f.r > 0)].unique():
            z = R.db.execute(f"select id, count(*) over (partition by g_{sc} order by v {sens} range between unbounded preceding and current row) r2, count(*) over (partition by g_{sc}) n2 from qv join gu using(id)").df().set_index('id'); x = f[(f.k == k) & (f.sc == sc)]; y = z.reindex(x.id); d = (y.r2.values != x.r.values) | (y.n2.values != x.n.values); n += len(x)
            if d.any() and len(R.val[k]) == len(q.id[q.id.isin(u.id)]): ko.append(f'{k}/{sc} : {int(d.sum())} rangs différents')
    if n: dit(f'rangs recalculés autrement : {n}, écarts : {len(ko)}')
    [ko.append(x) for x in avis_texte(R) + finition_image(R)]
    for k, s in R.S.items():
        if not k.startswith('_') and not (s.get('page', '').startswith('https://') and s.get('date')): ko.append(f'source « {k} » : ajouter page (https) et date')
    # 2. la page, ouverte pour de vrai
    N = navigateur()
    if not N: dit('page non essayée : navigateur de contrôle absent (pip install playwright, puis playwright install chromium)')
    else:
        pw, b = N
        try:
            g = ouvre(b, 1366, 768, True); fp = R.fp.reset_index(drop=True); s = fp.sample(min(500, len(fp)), random_state=3); vus = g.evaluate("l=>l.map(j=>PAGE.fait(0,j))", [int(i) for i in s.index]); norm = lambda t: re.sub(r'\s+', ' ', t.replace('\u202f', ' ').replace('\xa0', ' ').replace('’', "'")).strip(); att = [norm(R.fait(k, v, t)) for k, v, t in zip(s.k, s.v, s.t)]; dif = [(a, norm(z)) for a, z in zip(att, vus) if a != norm(z)]
            dit(f'textes lus dans la page : {len(vus)}, écarts : {len(dif)}'); [ko.append(f'texte : attendu « {coupe(a, 60)} », affiché « {coupe(z, 60)} »') for a, z in dif[:3]]
            if R.serie:
                ids = sorted(R.d.index); q = R.serie['q']; tir = random.Random(5).sample(range(len(ids)), min(80, len(ids))); lu = g.evaluate("l=>l.map(i=>(PAGE.serie(i)||{A:[]}).A)", tir); ec = 0; nb = 0
                for i, A in zip(tir, lu):
                    vrai = dict(zip(q.an[q.id == ids[i]].astype(int), q.v[q.id == ids[i]])); nb += len(A); ec += len(A) > 1 and (len(A) != len(vrai) or any(abs(vrai.get(a, 1e99) - v) > 1e-5 * max(1, abs(v)) for a, v in A))
                dit(f'séries relues dans la page : {nb} valeurs, écarts : {ec}'); ec and ko.append(f'{ec} séries différentes de la source')
            axe = open(ICI + '/assets/controle/axe.min.js', encoding='utf-8').read(); etats = 0; vus_ax = set(); JS = """()=>{const o=[],px=innerWidth,vis=e=>{const b=e.getBoundingClientRect(),c=getComputedStyle(e);return b.width>0&&b.height>0&&c.visibility!=='hidden'&&!e.closest('[inert]')};
for(const e of document.querySelectorAll('#pan *,#vues *,#demande *,#texte *,#vol *')){if(!vis(e)||e.closest('svg,.vh,canvas'))continue;const t=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()),c=getComputedStyle(e);if(t&&parseFloat(c.fontSize)<12.9)o.push('texte de '+c.fontSize+' : '+e.textContent.trim().slice(0,30));if(e.scrollWidth>e.clientWidth+3&&c.overflow==='visible'&&c.display!=='inline'&&e.clientWidth>0)o.push('texte qui déborde : '+e.textContent.trim().slice(0,30));}
for(const e of document.querySelectorAll('button,input,select,summary')){if(!vis(e)||e.type==='checkbox')continue;const b=e.getBoundingClientRect();if(b.height<(e.tagName==='SUMMARY'?24:40))o.push('cible de '+Math.round(b.height)+' px : '+(e.getAttribute('aria-label')||e.textContent).trim().slice(0,24));}
const w=document.querySelector('#vues');if(w&&vis(w)){const b=w.getBoundingClientRect(),z=document.querySelector('#outils').getBoundingClientRect();if([...w.querySelectorAll('button')].some(e=>e.getBoundingClientRect().height>62))o.push('nom de vue sur deux lignes : raccourcir');if(b.right>px||(z.top<b.bottom&&b.right>z.left+4))o.push('trop de vues, ou des noms trop longs : le bandeau passe sous les boutons');}const h=document.querySelector('#pan h1');if(h&&vis(h)){const n=Math.round(h.getBoundingClientRect().height/parseFloat(getComputedStyle(h).lineHeight)/(document.body.classList.contains('grandtexte')?1.22:1));if(n>3)o.push('titre sur '+n+' lignes');}return [...new Set(o)].slice(0,4)}"""
            def regarde(q, nom, l):
                nonlocal etats
                etats += 1; q.evaluate('window.axe||0') or q.evaluate(axe)
                for v in q.evaluate("async()=>(await axe.run(document,{resultTypes:['violations'],runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']})).violations.map(v=>[v.id,v.help,v.nodes[0].html.slice(0,70)])"):
                    if v[0] not in vus_ax: vus_ax.add(v[0]); ko.append(f'accessibilité, {nom} : {v[1]} ({coupe(v[2], 60)})')
                for x in q.evaluate(JS): 
                    if x not in vus_ax: vus_ax.add(x); ko.append(f'finition, {nom} en {l} px : {x}')
            for l, h in ((1366, 768), (1024, 700), (390, 844)):
                q = ouvre(b, l, h, True)
                if R.depart: regarde(q, 'accueil', l)
                q.evaluate('PAGE.ferme()'); regarde(q, 'page', l)
                if l == 1024: q.context.close(); continue
                pv = q.evaluate('PAGE.part_visible()')
                if pv < .25: ko.append(f'en {l} px, {round(100 * pv)} % des objets seulement se voient à l’ouverture : donner taille ou niveau, ou changer de première vue')
                for i in (0, len(R.d) // 2, len(R.d) - 1): q.evaluate('i=>PAGE.fiche(i)', i); q.wait_for_timeout(60); q.evaluate(JS) and regarde(q, 'fiche', l)
                regarde(q, 'fiche', l); q.evaluate("document.querySelector('[data-accueil]').click()")
                for v in R.V:
                    q.evaluate('v=>PAGE.change(v)', v['id']); q.evaluate('PAGE.auHasard()'); q.wait_for_timeout(450); c_ = q.evaluate('PAGE.collisions()')
                    if c_: ko.append(f"finition, vue {v['id']} en {l} px : {c_} étiquettes sous les boutons")
                for j in range(len(R.visite)): q.evaluate('j=>PAGE.visite(j)', j)
                if R.visite: q.wait_for_timeout(120); regarde(q, 'visite', l); q.evaluate("document.querySelector('[data-a=fin]').click()")
                q.evaluate("()=>{PAGE.garde('texte',true);PAGE.garde('contraste',true);PAGE.confort();dispatchEvent(new Event('resize'))}"); q.wait_for_timeout(350); regarde(q, 'grand texte et contraste', l); q.evaluate('PAGE.texte(true)'); regarde(q, 'version texte', l)
                if q.err: ko.append('erreur dans la page : ' + coupe(q.err[0], 160))
            c0 = b.new_context(viewport={'width': 1200, 'height': 800}); q = c0.new_page(); q.add_init_script("HTMLCanvasElement.prototype.getContext=(g=>function(t,...a){return t==='webgl2'?null:g.call(this,t,...a)})(HTMLCanvasElement.prototype.getContext)"); q.goto('file://' + os.path.abspath('sortie/index.html')); q.wait_for_timeout(1200)
            try: q.wait_for_selector('#tx-l li', timeout=60000)
            except Exception: ko.append('sans dessin possible, la version texte ne s’affiche pas')
            dit(f'accessibilité et finition : {etats} écrans regardés (ordinateur, tablette, téléphone, grand texte, contraste, version texte, sans dessin), {len(vus_ax)} défauts. Un contrôle automatique ne remplace pas un audit.')
        finally: b.close(); pw.stop()
    if R.interne: dit('! contient des données internes (' + ', '.join(R.interne) + ') : à garder dans l’organisation, ne pas publier')
    r = random.Random(11); dit('à vérifier de l’œil sur la source : ' + ' ; '.join(f'{R.d.nom[x.id]}, {coupe(R.fait(x.k, x.v, x.t), 70)}' for x in f.iloc[sorted(r.sample(range(len(f)), min(3, len(f))))].itertuples()))
    [dit('! ' + x) for x in ko[:14]]; dit('CONTRÔLE RÉUSSI' if not ko else f'{len(ko)} points à corriger'); return R, ko
def montrer(p=None, *_):
    """Une seule image pour tout voir : ouverture, page posée, autre vue, fiche, voyage, téléphone."""
    R = recette(p); N = navigateur()
    if not N: return dit('navigateur de contrôle absent : ouvrir sortie/index.html à la main et regarder')
    if not os.path.exists('sortie/index.html'): raise Stop('fabriquer d’abord')
    from PIL import Image, ImageDraw; import io
    pw, b = N; im = []; phare = int(R.d.sort_index().niv.values.argmax()) if not R.egal else 0
    if R.distinction: ds = R.d.sort_index(); ds = ds[ds.niv == ds.niv.max()]; phare = list(R.d.sort_index().index).index(ds.index[len(ds) // 2])
    try:
        g = ouvre(b, 1366, 768); prise = lambda nom, q=g: im.append((nom, Image.open(io.BytesIO(q.screenshot())).convert('RGB')))
        if R.depart: g.wait_for_timeout(900); prise('accueil'); g.evaluate('PAGE.ferme()')
        g.evaluate('PAGE.aube=.52'); g.wait_for_timeout(700); prise('ouverture'); g.evaluate('PAGE.aube=1'); g.wait_for_timeout(5200); prise('page posée')
        if R.serie: g.evaluate('a=>PAGE.annee(a)', R.serie['an0'] + R.serie['n'] // 2)
        if len(R.V) > 1: g.evaluate('v=>PAGE.change(v)', R.V[1]['id']); g.wait_for_timeout(4200); prise(R.V[1]['nom'])
        if len(R.V) > 2: g.evaluate('v=>PAGE.change(v)', R.V[-1]['id']); g.wait_for_timeout(4200); prise(R.V[-1]['nom'])
        g.evaluate('v=>PAGE.change(v)', R.V[0]['id']); g.wait_for_timeout(2500); g.evaluate('i=>PAGE.fiche(i)', phare); g.wait_for_timeout(600); g.evaluate('PAGE.saute()'); g.wait_for_timeout(1500); prise('fiche')
        if R.carte: g.evaluate('PAGE.tout&&document.querySelector("[data-accueil]").click()'); g.evaluate('i=>PAGE.part(i)', phare); g.wait_for_timeout(700); g.evaluate('PAGE.saute()'); g.wait_for_timeout(1800); prise('voyage')
        elif R.visite: g.evaluate('PAGE.visite(0)'); g.wait_for_timeout(3000); prise('visite')
        g.evaluate('document.querySelector(\'[data-a="fin"]\')?.click()'); g.evaluate('i=>PAGE.papier(i)', phare); g.wait_for_timeout(3400); prise('carte à imprimer')
        m = ouvre(b, 390, 844); m.evaluate('PAGE.ferme()'); m.evaluate('PAGE.aube=1'); m.wait_for_timeout(4200); prise('téléphone', m); m.evaluate('i=>PAGE.fiche(i)', phare); m.wait_for_timeout(500); m.evaluate('PAGE.saute()'); m.wait_for_timeout(1000); prise('téléphone, fiche', m); v = ouvre(b, 1200, 630); v.evaluate('PAGE.vignette(true)'); v.wait_for_timeout(3600); Image.open(io.BytesIO(v.screenshot())).convert('RGB').save('sortie/vignette.jpg', quality=88); im.append(('vignette de partage', Image.open('sortie/vignette.jpg'))); err = g.err + m.err + v.err
    finally: b.close(); pw.stop()
    gr, pe = [x for x in im if x[1].width > 500], [x for x in im if x[1].width < 500]; W, H = 620, 349; hp = H * 2 + 6; wp = round(hp * 390 / 844); nc = 2; nl = (len(gr) + 1) // 2; P = Image.new('RGB', (nc * (W + 6) + (wp + 6) * (2 if nl < 4 else 1), max(nl * (H + 6), hp if nl < 4 else hp * 2 + 6)), '#888'); d = ImageDraw.Draw(P)
    for j, (n, i) in enumerate(gr): P.paste(i.resize((W, round(W * i.height / i.width)), Image.LANCZOS), ((j % nc) * (W + 6), (j // nc) * (H + 6)))
    for j, (n, i) in enumerate(pe): P.paste(i.resize((wp, hp), Image.LANCZOS), (nc * (W + 6) + (j * (wp + 6) if nl < 4 else 0), 0 if nl < 4 else j * (hp + 6)))
    P.save('sortie/planche.jpg', quality=82); os.makedirs('sortie/vues', exist_ok=True); [i.save(f"sortie/vues/{re.sub(r'[^a-z]+', '-', n.lower().replace('é', 'e').replace('à', 'a'))}.png") for n, i in im]; dit(f"sortie/planche.jpg à regarder ({', '.join(n for n, _ in im)}) ; détail dans sortie/vues/"); [dit('! ' + coupe(e, 160)) for e in err[:3]]; return 1
def actualiser(p=None, *_):
    """Reprend chaque source à la même adresse puis refabrique et contrôle : la mise à jour ne demande aucune IA."""
    p = os.path.abspath(p or 'recette.yaml'); os.chdir(os.path.dirname(p)); j = json.load(open('brut/prises.json')) if os.path.exists('brut/prises.json') else {}
    for n, i in j.items():
        if os.path.exists(i['quoi']): continue
        MUET.append(1); av = i.get('date'), i.get('lignes'); er = None
        try: prendre(i.get('fichier') or i['quoi'], n, *i.get('opt', []))
        except Stop as e: er = e
        MUET.clear(); z = json.load(open('brut/prises.json'))[n]; dit(f'! {n} : {er} ; l’ancienne version est gardée' if er else f"{n} : {z['lignes']} lignes, {z.get('date', '')}{' (nouveau)' if (z.get('date'), z['lignes']) != av else ' (inchangé)'}")
    R, ko = controler(p)
    if ko: raise Stop('mise à jour non publiée : corriger d’abord les points ci-dessus')
def transmettre(p=None, *_):
    R, ko = controler(p); nom = re.sub(r'[^a-z0-9]+', '-', R.plie(R.titre_)).strip('-') or 'page'; D = f'sortie/{nom}'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/brut'); shutil.copy('sortie/index.html', D); shutil.copy(R.chemin, D + '/recette.yaml')
    for k in list(R.S): 
        for x in (f'brut/{k}.parquet',):
            if os.path.exists(x) and os.path.getsize(x) < 40e6: shutil.copy(x, D + '/brut')
    if os.path.exists('brut/prises.json'): shutil.copy('brut/prises.json', D + '/brut')
    A = D + '/atelier'; shutil.copytree(ICI + '/scripts', A + '/scripts', ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(ICI + '/assets', A + '/assets', ignore=shutil.ignore_patterns('modeles')); shutil.copy(ICI + '/LICENCE.txt', D + '/LICENCE.txt') if os.path.exists(ICI + '/LICENCE.txt') else None
    if os.path.exists('sortie/vues/page-posee.png'):
        from PIL import Image; Image.open('sortie/vues/page-posee.png').convert('RGB').save(D + '/apercu.jpg', quality=88)
    if os.path.exists('sortie/vignette.jpg'): shutil.copy('sortie/vignette.jpg', D)
    r = R.r; src = '\n'.join(f"- [{R.S[k]['nom']}]({R.S[k].get('page', '')}), {R.S[k].get('date', '')}" for k in R.S if any(R.ind[i]['source'] == k for i in R.stats) or not k.startswith('_')); jam = '\n'.join('- ' + x for x in r.get('jamais') or ['Aucun garde-fou particulier noté.'])
    open(D + '/README.md', 'w', encoding='utf-8').write(f"""# {R.titre_}

{R.accroche}

![Aperçu](apercu.jpg)

## Ouvrir

Double-cliquer sur `index.html`. Un seul fichier, rien à installer, rien ne sort du navigateur.

## Pour qui, pour quoi

{R.calc(r['pour'])}. Ce que la page cherche à faire ressentir : {R.calc(r['ressentir'])}.

## Ce que la page ne fait pas

{jam}

## Sources

{src}

## Changer un mot, une couleur, un indicateur

Tout est dans `recette.yaml`, lisible sans connaître le code. Puis :

```
pip install duckdb pandas pyarrow pyyaml numpy openpyxl
python atelier/scripts/atelier.py fabriquer recette.yaml
python atelier/scripts/atelier.py controler recette.yaml
```

## Mettre à jour les données, sans IA

`python atelier/scripts/atelier.py actualiser recette.yaml` reprend chaque source à la même adresse, refabrique la page et ne la remplace que si les contrôles passent. Sur GitHub, le fichier `.github/workflows/actualiser.yml` le fait le 5 de chaque mois et publie la page (Settings, Pages, Source : GitHub Actions). Quand un producteur ouvre un nouveau fichier chaque année, il faut encore lui donner la nouvelle adresse avec `prendre`.

## Accessibilité

Non conforme, faute d'audit RGAA. La page propose une version texte complète, l'usage au clavier et des réglages de confort (mouvement, taille, contraste, écoute). Un contrôle automatique est refait à chaque fabrication ; il ne trouve qu'une partie des obstacles.
""")
    os.makedirs(D + '/.github/workflows'); open(D + '/.github/workflows/actualiser.yml', 'w').write("""name: Actualiser et publier
on:
  schedule: [{cron: '17 5 5 * *'}]
  workflow_dispatch:
  push: {branches: [main]}
permissions: {contents: read, pages: write, id-token: write}
jobs:
  page:
    runs-on: ubuntu-latest
    environment: {name: github-pages, url: '${{ steps.p.outputs.page_url }}'}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: pip install duckdb pandas pyarrow pyyaml numpy openpyxl pillow playwright && playwright install --with-deps chromium
      - run: python atelier/scripts/atelier.py ${{ github.event_name == 'push' && 'fabriquer' || 'actualiser' }} recette.yaml
      - run: mkdir -p site && cp sortie/index.html site/ && (cp vignette.jpg site/ || true)
      - uses: actions/upload-pages-artifact@v3
        with: {path: site}
      - id: p
        uses: actions/deploy-pages@v4
""")
    if R.interne: shutil.rmtree(D + '/.github'); [os.remove(x) for x in [D + f'/brut/{k}.parquet' for k in R.interne] if os.path.exists(x)]; dit('! données internes : publication automatique et fichiers sources retirés du dossier')
    fam = ', '.join(str(v.get('nom', k) if isinstance(v, dict) else v) for k, v in R.F.items()); os.makedirs(D + f'/skill/{nom}'); open(D + f'/skill/{nom}/SKILL.md', 'w', encoding='utf-8').write(f"""---
name: {nom[:60]}
description: Fait évoluer la page « {coupe(R.titre_, 60)} » ({len(R.d)} {R.mots1[1]}) : changer un mot, une couleur, un indicateur, une source, la visite, ou mettre à jour les données. Utiliser dès que quelqu'un parle de cette page ou de sa recette.
---
# {R.titre_}

Tout tient dans `recette.yaml`. Ne pas toucher au code de `atelier/`, ni lire ses fichiers : cela coûte des tokens et n'apprend rien.

- Pour qui : {R.calc(r['pour'])}
- Doit faire ressentir : {R.calc(r['ressentir'])}
- Jamais : {' ; '.join(r.get('jamais') or ['rien de noté'])}
- Familles : {fam}
- Indicateurs : {coupe(', '.join(R.stats), 700)}

1. Modifier seulement les lignes concernées de `recette.yaml`.
2. `python atelier/scripts/atelier.py essayer recette.yaml`, puis `fabriquer`, `controler`, `montrer` (une seule image à regarder).
3. Montrer le résultat à la personne avant d'en faire plus. Un nombre dans un texte s'écrit {{=select …}}, jamais à la main.
""")
    shutil.make_archive(D, 'zip', 'sortie', nom); dit(f'{D}/ et {D}.zip ({os.path.getsize(D + ".zip") / 1e6:.1f} Mo) : page, recette, données, atelier, mise à jour automatique, mini-skill du sujet'); 
    if ko: dit('! transmis avec des points à corriger, voir plus haut')
def miroir(f, *o):
    import miroir as m
    if not os.path.exists(f): raise Stop('fichier introuvable : ' + f)
    d = lire(f, f.lower().split('.')[-1], o[0] if o else None, brut=True)
    if d is None: return
    n, A, G, reste, garder, cols = m.regarde(d); os.makedirs('sortie', exist_ok=True); open('sortie/miroir.html', 'w', encoding='utf-8').write(m.page(os.path.basename(f), n, A, G, reste, garder, cols)); dit(f'sortie/miroir.html : à ouvrir par la personne. {n} lignes, {len(cols)} colonnes, aucune valeur montrée ici.')
    for _, t, x in A: dit('peut déjà :', t, '|', x)
    for _, t, x in G: dit('geste :', t, '|', x)
    if garder: dit('à garder pour soi :', ', '.join(garder))
def bilan(*_):
    j = json.load(open('.atelier.json')) if os.path.exists('.atelier.json') else {'lu': 0, 'commandes': [], 'images': 0}; t = lambda n: round(n / 3.3); f = lambda p: len(open(p, encoding='utf-8').read()) if os.path.exists(p) else 0; m = sum(f(f'{ICI}/{x}') for x in ('SKILL.md', 'references/recette.md', 'references/finition.md', 'references/pieges.md')); r = f('recette.yaml')
    code = sum(f(f'{ICI}/{d}/{x}') for d, l in (('scripts', ('atelier.py', 'calcul.py', 'dessin.py', 'fond.py', 'miroir.py')), ('assets/page', ('moteur.js', 'page.html'))) for x in l)
    dit(f"ordre de grandeur, hors conversation : consignes {t(m)}, réponses des commandes {t(j['lu'])} ({len(j['commandes'])} commandes), images {1500 * j['images']}, recette {t(r)}. Total proche de {round((t(m + j['lu'] + r) + 1500 * j['images']) / 100) * 100} tokens.\nLe code déjà prêt, que l'IA n'a ni à écrire ni à lire, en représente environ {round(t(code) / 1000)} 000.")

if __name__ == '__main__':
    a = sys.argv[1:]; C = {f.__name__: f for f in (chercher, prendre, voir, socle, essayer, fabriquer, controler, montrer, actualiser, transmettre, miroir, bilan)}
    if not a or a[0] not in C: print(__doc__); sys.exit(0 if not a else 2)
    code = 0; ici = os.getcwd(); x = None
    if len(a) > 1 and a[1].endswith(('.yaml', '.yml')): ici = os.path.dirname(os.path.abspath(a[1]))
    try: x = C[a[0]](*a[1:])
    except Stop as e: dit('ARRÊT : ' + str(e)); code = 1
    except TypeError as e:
        if 'positional' not in str(e): raise
        dit('ARRÊT : il manque une valeur. ' + __doc__.split(a[0])[1].split('\n')[0]); code = 1
    os.chdir(ici); a[0] != 'bilan' and journal(a[0], 1 if a[0] == 'montrer' and x else 0); sys.exit(code)
