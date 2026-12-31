"""De la recette aux faits : lit les sources, calcule, cherche où chacun se distingue, choisit, emballe. Aucun texte ni nombre inventé."""
import datetime, fnmatch, gzip, json, math, os, re, struct, numpy as np, pandas as pd, duckdb, yaml
import dessin, fond
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GH = 'https://raw.githubusercontent.com/SandrineAnne/au-beau-fixe/main/donnees/'
class Erreur(Exception): pass
SC = {'*': 0, 'F': 1, 'S': 2, 'R': 3, 'D': 4, 'E': 5, 'T': 6, '-': 7}
MIN = {'F': 20, 'S': 80, 'R': 40, 'D': 20, 'E': 8, 'T': 12}
MOTS = {'commune': ('commune', 'communes', 'Quelle commune ?'), 'epci': ('intercommunalité', 'intercommunalités', 'Quelle intercommunalité ?'), 'departement': ('département', 'départements', 'Quel département ?'), 'region': ('région', 'régions', 'Quelle région ?')}
CLES = {'titre', 'accroche', 'pour', 'ressentir', 'jamais', 'unite', 'territoire', 'ambiance', 'police', 'objet', 'mouvement', 'ouverture', 'motifs', 'familles', 'sources', 'tables', 'indicateurs', 'socle', 'vues', 'visite', 'mots', 'methode', 'limites', 'phrase', 'niveaux', 'aide', 'pied', 'mots_interdits', 'filet', 'varier', 'fond', 'lueur', 'credit', 'depart', 'serie', 'adresse', 'tout_dire', 'rangs', 'logo'}
def typo(t):
    """Apostrophes et espaces insécables, comme un typographe."""
    if isinstance(t, dict): return {k: typo(v) for k, v in t.items()}
    if isinstance(t, list): return [typo(v) for v in t]
    if not isinstance(t, str) or t.startswith(('http', 'data:', '<')): return t
    return re.sub(r'(?<=\d) (?=\d{3})', '\u00a0', re.sub(r'« ', '«\u00a0', re.sub(r' (?=[?!:;»%€])', '\u00a0', re.sub(r"(?<=\w)'(?=\w)", '’', t))))
nombre = lambda v, d=None: str(v) if isinstance(v, str) else (f'{v:,.{(0 if float(v).is_integer() or abs(v) >= 100 else 1) if d is None else d}f}').replace(',', ' ').replace('.', ',')

def niveau_num(sc, r, n):
    """À quelle hauteur la distinction se remarque, selon l'échelle et le rang (tableaux entiers)."""
    f = r / n; P = lambda *l: np.select([c for c, _ in l], [v for _, v in l], 0)
    if sc == 'F': return P((r <= np.minimum(10, np.maximum(3, n * .01)), 5), (f <= .005, 4), (f <= .03, 3), (f <= .08, 2), ((n < 1500) & (f <= .25), 1))
    if sc == 'S': return P(((r <= 3) & (n >= 300), 5), (f <= .01, 4), (f <= .04, 3), (f <= .10, 2), (f <= .25, 1))
    if sc == 'R': return P((r <= 3, 4), (f <= .02, 3), (f <= .06, 2))
    if sc == 'D': return P((r <= 3, 3), (f <= .05, 2), (f <= .15, 1))
    if sc == 'E': return P((r == 1, 2), (r <= 2, 1))
    return P((r == 1, 2), (r <= 3, 1))
def niveau_rare(n, N): f = n / N; return 5 if n <= 60 and f <= .02 else 4 if f <= .0175 else 3 if f <= .07 else 2 if f <= .23 else 1

class Recette:
    def __init__(s, chemin):
        s.chemin = os.path.abspath(chemin); s.base = os.path.dirname(s.chemin); s.avis = []
        try: s.r = yaml.safe_load(re.sub(r' \?(?=\s*[,}\]\n"])', '\u00a0\ue000', open(chemin, encoding='utf-8').read())); rend = lambda v: v.replace('\ue000', '?') if isinstance(v, str) else [rend(x) for x in v] if isinstance(v, list) else {rend(k): rend(x) for k, x in v.items()} if isinstance(v, dict) else v; s.r = rend(s.r)  # « Quel prénom ? » sans guillemets : accepté
        except yaml.YAMLError as e: raise Erreur('recette illisible : ' + str(e).replace('\n', ' ')[:300])
        inc = set(s.r) - CLES
        if inc: raise Erreur(f"mots inconnus dans la recette : {', '.join(sorted(inc))}. Mots possibles : {', '.join(sorted(CLES))}")
        for k in ('titre', 'accroche', 'pour', 'ressentir', 'unite', 'indicateurs'):
            if not s.r.get(k) and not (k == 'indicateurs' and s.r.get('socle')): raise Erreur(f'il manque « {k} » dans la recette')
        s.db = duckdb.connect(); s.db.execute("set enable_progress_bar=false"); s.db.create_function('cle', lambda t: s.plie(t), ['VARCHAR'], 'VARCHAR', null_handling='special')
        s.brut = os.path.join(s.base, 'brut'); s.sources(); s.communes(); s.calcule()
    @staticmethod
    def plie(t):
        import unicodedata
        return '' if t is None else re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', t.lower().replace('œ', 'oe')).encode('ascii', 'ignore').decode()).strip()
    def sql(s, q, ou=''):
        try: return s.db.execute(q).df()
        except Exception as e: raise Erreur(f"{ou} : {str(e).splitlines()[0][:260]}")
    def calc(s, t):
        """{=select …} dans un texte : le nombre est calculé, jamais tapé à la main."""
        def f(m):
            v = s.db.execute(m[1]).fetchall(); v = v[0][0] if v else None
            if v is None: raise Erreur('calcul vide dans un texte : ' + m[1][:120])
            return nombre(float(v)) if not isinstance(v, str) else v
        try: return re.sub(r'\{=(.+?)\}', f, str(t), flags=re.S)
        except duckdb.Error as e: raise Erreur('calcul dans un texte : ' + str(e).splitlines()[0][:200])
    # ---- sources et tables communes
    def sources(s):
        s.S = {}; j = os.path.join(s.brut, 'prises.json'); s.prises = json.load(open(j)) if os.path.exists(j) else {}; s.interne = [k for k in (s.r.get('sources') or {}) if s.prises.get(k, {}).get('interne')]
        for k, d in (s.r.get('sources') or {}).items():
            if not isinstance(d, dict) or not d.get('nom'): raise Erreur(f'source « {k} » : donner au moins nom (producteur et jeu), page et date')
            s.S[k] = d; f = os.path.join(s.brut, k + '.parquet')
            if os.path.exists(f): s.db.execute(f'create view "{k}" as select * from \'{f}\'')
            elif d.get('fichier') is not False: raise Erreur(f"source « {k} » absente : lancer d'abord « prendre <identifiant ou adresse> {k} »")
    def socle(s, f):
        """Tables prêtes d'« Au beau fixe » (134 indicateurs par commune), prises une fois sur GitHub et gardées."""
        d = os.environ.get('VISAGE_SOCLE') or os.path.expanduser('~/.cache/visage-donnees/'); os.makedirs(d, exist_ok=True); p = os.path.join(d, f)
        if not os.path.exists(p):
            import urllib.request
            try: urllib.request.urlretrieve(GH + f, p + '.x'); os.rename(p + '.x', p)
            except Exception as e: raise Erreur(f'socle inaccessible ({GH + f}) : {e}')
        return p
    def communes(s):
        t = str(s.r.get('territoire', 'france')); g = f"select * from '{ICI}/assets/fonds/communes.parquet'"
        if t == 'metropole': g += " where code not like '97%'"
        elif t != 'france':
            m = re.fullmatch(r'(dep|reg|epci):([\w, ]+)', t)
            if not m: raise Erreur('territoire : france, metropole, dep:45, reg:24 ou epci:<siren> (plusieurs codes possibles, séparés par des virgules)')
            g += f" where {m[1]} in ({', '.join(repr(c.strip()) for c in m[2].split(','))})"
        s.db.execute('create table communes as ' + g + ' order by code'); s.C = s.db.execute('select * from communes').df()
        if s.C.empty: raise Erreur('territoire vide : ' + t)
        s.defs = json.load(open(ICI + '/assets/socle.json', encoding='utf-8')); veut = [(f, p) for f, l in (s.r.get('socle') or {}).items() for p in l]; s.ind = {}
        for k, d in (s.r.get('indicateurs') or {}).items(): s.ind[k] = {'socle': k} if d == 'socle' else dict(d)
        for f, p in veut:
            l = fnmatch.filter(s.defs['k'], p)
            if not l: raise Erreur(f'socle : aucun indicateur ne répond à « {p} » (lancer « socle <mot> »)')
            for k in l: s.ind.setdefault(k, {'socle': k, 'famille': f})
        if any(d.get('socle') for d in s.ind.values()):
            s.db.execute(f"create view socle_num as select k, code, v, bas from '{s.socle('num.parquet')}' where code in (select code from communes)"); s.db.execute(f"create view socle_traits as select k, code, v, txt t from '{s.socle('traits.parquet')}' where code in (select code from communes)")
            nums = set(s.db.execute('select distinct k from socle_num').df().k); neg = set(s.db.execute('select k from socle_num group by k having median(v)<0').df().k)
            for k, d in s.ind.items():
                if not d.get('socle'): continue
                z = s.defs['k'][d['socle']]; src = s.defs['sources'][z[7]]; s.S.setdefault('_' + z[7], {'nom': src[0], 'page': src[1]})
                base = dict(famille=z[0], poids=z[1], portees=z[2], court=z[3], titre=z[4], fait=z[5], dec=z[6], source='_' + z[7], regle=z[8].replace('au moins', 'Au moins', 1) if z[8] else '', scene=d['socle'] if s.scenes_ok(d['socle']) else None)
                base['sql'] = f"select code id, v, bas from socle_num where k='{d['socle']}'" if d['socle'] in nums else f"select code id, v, t from socle_traits where k='{d['socle']}'"; base['rare'] = d['socle'] not in nums
                if d['socle'] in s.defs['textes']: base['sql'] = f"select n.code id, n.v, n.bas, x.t from socle_num n join '{s.socle('textes.parquet')}' x on x.code=n.code and x.k=n.k where n.k='{d['socle']}' and x.t<>''"
                if d['socle'] in neg: base['sens'] = 'bas'; base['sql'] = base['sql'].replace(' v, bas', ' abs(v) v, abs(bas) bas')  # rangés à l'envers dans le socle
                d.update({**base, **d})
        for d in s.ind.values():
            if d.get('fait'): d['fait'] = str(d['fait']).replace('{n}', '{v}')
        for k, q in (s.r.get('tables') or {}).items():
            try: s.db.execute(f'create table "{k}" as {q}')
            except duckdb.Error as e: raise Erreur(f'table « {k} » : {str(e).splitlines()[0][:260]}')
    _sc = None
    def scenes_ok(s, k):
        if Recette._sc is None: Recette._sc = open(ICI + '/assets/page/scenes.js', encoding='utf-8').read()
        return bool(re.search(r'\b' + k + r"(\(a\)|: ')", Recette._sc))
    # ---- les objets de la page
    def unites(s):
        u = s.r['unite']; u = {'de': u} if isinstance(u, str) else dict(u); de = u.get('de'); s.type = de or 'libre'
        if de and de not in MOTS: raise Erreur("unite : commune, epci, departement, region, ou {sql: ..., objet: ..., objets: ...}")
        s.mots1 = (u.get('objet') or (MOTS[de][0] if de else 'objet'), u.get('objets') or (MOTS[de][1] if de else 'objets'))
        if de:
            c = {'commune': 'code', 'epci': 'epci', 'departement': 'dep', 'region': 'reg'}[de]
            if de == 'commune': b = "select code id, nom, a_nom, dep, epci groupe, pop poids, x, y, taille classe from communes"
            else: b = f"select {c} id, first({c}_nom) nom, first(dep order by pop desc) dep, {'NULL' if de == 'region' else 'first(reg)'} groupe, sum(pop) poids, avg(x) x, avg(y) y from communes where {c}<>'' group by 1"
            d = s.sql(b, 'unite')
            if u.get('sql'):
                e = s.sql(u['sql'], 'unite.sql')
                if 'id' not in e: raise Erreur('unite.sql doit rendre une colonne id')
                d = d.drop(columns=[c for c in e if c in d and c != 'id']).merge(e.drop_duplicates('id'), on='id', how='inner')
        else:
            d = s.sql(u['sql'], 'unite.sql'); manque = {'id', 'nom'} - set(d)
            if manque: raise Erreur('unite.sql doit rendre ' + ' et '.join(sorted(manque)))
            d['id'] = d.id.astype(str)
            if d.id.duplicated().any(): raise Erreur(f'{int(d.id.duplicated().sum())} identifiants en double dans unite.sql')
            if 'commune' in d:
                m = d.commune.map(s.C.set_index('code').dep); xy = s.C.set_index('code')[['x', 'y', 'epci']].reindex(d.commune).reset_index(drop=True); d['dep'] = d.get('dep', m); d['dep'] = m.fillna(d.dep) if 'dep' in d else m
                if 'lon' not in d: # plusieurs objets au même endroit : posés en spirale autour du centre de la commune
                    j = d.groupby('commune').cumcount().values; a = j * 2.39996; r = .9 * np.sqrt(j); d['x'], d['y'] = xy.x.values + r * np.cos(a), xy.y.values + r * np.sin(a)
                if 'groupe' not in d: d['groupe'] = xy.epci.values
                if 'lieu' not in d: z = s.C.set_index('code').reindex(d.commune); d['lieu'] = (z.nom + ', ' + z.dep_nom).fillna('').values
            if 'lon' in d:
                d['x'], d['y'] = fond.lonlat(pd.to_numeric(d.lon, errors='coerce'), pd.to_numeric(d.lat, errors='coerce'))
                if 'dep' not in d or d.dep.isna().any():  # département de la commune dont le centre est le plus proche
                    ok = d.x.notna().values; P = s.C[['x', 'y']].values; dp = np.full(len(d), None, object); q = d.loc[ok, ['x', 'y']].values
                    for i in range(0, len(q), 500): dp[np.flatnonzero(ok)[i:i + 500]] = s.C.dep.values[((q[i:i + 500, None] - P[None]) ** 2).sum(2).argmin(1)]
                    d['dep'] = dp if 'dep' not in d else d.dep.fillna(pd.Series(dp, d.index))
        s.carte = 'x' in d and d.x.notna().any()
        if s.carte:
            sans = d[d.x.isna() | d.y.isna()]; d = d.drop(sans.index).reset_index(drop=True); s.hors = len(sans)
            if len(sans): s.avis.append(f'{len(sans)} {s.mots1[1]} hors de la carte (position absente, ou Saint-Martin, Saint-Barthélemy, Saint-Pierre, Pacifique), ex. {", ".join(map(str, sans.nom[:3]))} ; dit dans les limites')
        if de != 'commune' and 'dep' in d: d['dep'] = d.dep.astype(object).where(d.dep.isin(set(s.C.dep)), None)
        d['nom'] = d.nom.astype(str).str.replace(r'\s+', ' ', regex=True).str.strip(); maj = d.nom.str.isupper() & (d.nom.str.len() > 4)
        if maj.mean() > .3: maj = d.nom.str.isupper() & (d.nom.str.len() > 1); d.loc[maj, 'nom'] = [s.titre(x) for x in d.nom[maj]]; s.avis.append('noms tout en capitales : remis en minuscules, à relire')
        return d
    @staticmethod
    def titre(t):
        P = {'de', 'du', 'des', 'la', 'le', 'les', 'et', 'en', 'sur', 'sous', 'aux', 'au', 'd', 'l', 'à'}; return re.sub(r"[^\W\d_]+", lambda m: m[0].lower() if m[0].lower() in P and m.start() else m[0].capitalize(), t)
    # ---- le cœur : où chacun se distingue
    def calcule(s):
        d = s.unites(); s.db.register('u_', d); s.db.execute('create table unites as select * from u_'); d = d.set_index('id'); N = len(d); reg = s.C.drop_duplicates('dep').set_index('dep').reg
        d['reg'] = d['dep'].map(reg) if 'dep' in d else None; com = s.type == 'commune'; grp = {'F': pd.Series('F', d.index)}
        if 'dep' in d: grp['R'] = d.reg; grp['D'] = d.dep
        if com: grp['S'] = d.classe.astype(str); grp['T'] = d.dep + '|' + d.classe.astype(str); grp['E'] = d.groupe.where(d.groupe != '')
        mono = s.C.groupby('reg').dep.nunique(); mono = set(mono[mono == 1].index); une_reg = s.C.reg.nunique() == 1; un_dep = s.C.dep.nunique() == 1
        L, s.val, s.stats = [], {}, {}; ordre_f = list(s.r.get('familles') or {})
        for rang_k, (k, i) in enumerate(s.ind.items()):
            for c in ('titre', 'fait', 'sql', 'source'):
                if not i.get(c): raise Erreur(f'indicateur « {k} » : il manque « {c} »')
            if i['source'] not in s.S: raise Erreur(f"indicateur « {k} » : source « {i['source']} » inconnue")
            if ordre_f and i.get('famille') and i['famille'] not in ordre_f: raise Erreur(f"indicateur « {k} » : famille « {i['famille']} » absente de familles")
            q = s.sql(i['sql'], f'indicateur « {k} »'); q = q.rename(columns={q.columns[0]: 'id'}) if 'id' not in q else q; q['id'] = q.id.astype(str); q = q[q.id.isin(d.index)]
            if {'k', 'n'} <= set(q):
                kk, n = q.k.astype(float), q.n.astype(float); par = float(i.get('par', 100))
                bas_ = i.get('sens') == 'bas'; z = -1.96 if bas_ else 1.96  # la borne la plus prudente
                if (kk <= n).all(): p = kk / n; q['bas'] = par * (p + z*z/(2*n) - z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
                else: c_ = kk + (1 if bas_ else 0); q['bas'] = par / n * np.where(c_ > 0, c_ * (1 - 1/(9*c_.clip(lower=.5)) - z/(3*np.sqrt(c_.clip(lower=.5))))**3, 0)
                q['v'] = par * kk / n
            if 'v' not in q: q['v'] = 1.
            q['v'] = pd.to_numeric(q.v, errors='coerce').astype(float); q['t'] = q['t'].fillna('').astype(str).map(lambda x: re.sub(r'\s+', ' ', re.sub(r',(?=[^\W\d])', ', ', x)).strip()) if 't' in q else ''; q['bas'] = q.bas.astype(float) if 'bas' in q else q.v
            q = q[q.v.notna() & np.isfinite(q.v)]
            if '{t}' in i['fait']: q = q[q.t != '']
            cap = q.t.str.isupper() & (q.t.str.len() > 12) if len(q) else []
            if len(q) and cap.any(): q.loc[cap, 't'] = [s.titre(x) for x in q.t[cap]]
            if q.id.duplicated().any(): raise Erreur(f"indicateur « {k} » : {int(q.id.duplicated().sum())} lignes en double pour un même identifiant (ajouter un group by)")
            if q.empty: s.avis.append(f'indicateur « {k} » : aucune valeur pour ces {s.mots1[1]}'); continue
            q = q.set_index('id'); s.val[k] = q; sens = -1 if i.get('sens') == 'bas' else 1; s.stats[k] = dict(n=len(q), v=[float(z) for z in q.v.quantile([0, .5, 1])]); por = str(i.get('portees') or '')
            if i.get('rare'):
                lv = min(niveau_rare(len(q), N), int(i.get('plafond', 5))); L += [(c, k, '*', 0, len(q), lv, v, t) for c, v, t in zip(q.index, q.v, q.t)]
            elif por:
                w, b = q.v * sens, q.bas * sens; T = []
                for sc in por:
                    if sc not in grp or (sc == 'R' and une_reg) or (sc == 'D' and un_dep): continue
                    g = grp[sc].reindex(q.index); G = w.groupby(g); n = G.transform('size'); r = G.rank(ascending=False, method='max'); q7, q5 = g.map(G.quantile(.75)).astype(float), g.map(G.median()).astype(float); ok = (n >= MIN[sc]).values
                    if sc == 'R' and mono: ok = ok & ~d.reg.reindex(q.index).isin(mono).values
                    ni, ri = n.fillna(1).values, r.fillna(1).values; lv = niveau_num(sc, ri, ni); lv = np.where((lv >= 3) & (b < q7).values, 2, lv); lv = np.where(((lv == 1) | (lv == 2)) & (b < q5).values, 0, lv); lv = np.where(ok, lv, 0)
                    T.append(pd.DataFrame(dict(id=q.index, k=k, sc=sc, r=ri.astype(int), n=ni.astype(int), lv=lv, v=q.v.values, t=q.t.values, cle=lv * 10. - ri / ni * (1.5 if sc == 'E' else 1)))[lv > 0])
                if T: T = pd.concat(T).sort_values('cle', ascending=False, kind='stable').drop_duplicates('id'); L += list(T.drop(columns='cle').itertuples(index=False, name=None))
            else: L += [(c, k, '-', 0, 0, 1, v, t) for c, v, t in zip(q.index, q.v, q.t)]
        if not s.stats: raise Erreur('aucun indicateur ne donne de valeur')
        s.distinction = any(i.get('portees') or i.get('rare') for i in s.ind.values()); s.ordre_k = [k for k in s.ind if k in s.stats]; P = [k for k in s.ordre_k if s.ind[k].get('portees')]
        if s.distinction and s.r.get('filet', True) and P:  # personne sans rien : la meilleure place atteinte, si elle est dans les 45 % de tête
            vus, R = {x[0] for x in L}, {}; sf = 'S' if com else 'F'
            for k in P:
                q = s.val[k]; w = q.v * (-1 if s.ind[k].get('sens') == 'bas' else 1); G = w.groupby(grp[sf].reindex(q.index)); n, r = G.transform('size'), G.rank(ascending=False, method='max')
                for c in q.index:
                    if c in vus or n[c] < 20 or r[c] / n[c] > .45: continue
                    x = r[c] / n[c] - .02 * float(s.ind[k].get('poids', 1))
                    if c not in R or x < R[c][0]: R[c] = (x, k, int(r[c]), int(n[c]))
            L += [(c, k, sf, r, n, 1, s.val[k].v[c], s.val[k].t[c]) for c, (_, k, r, n) in R.items()]; vus |= set(R)
            for c in d.index.difference(vus):  # en dernier recours, un fait vrai, sans aucune place revendiquée
                k = next((k for k in sorted(P, key=lambda k: -float(s.ind[k].get('poids', 1))) if c in s.val[k].index), None)
                if k: L.append((c, k, '-', 0, 0, 1, s.val[k].v[c], s.val[k].t[c]))
        if s.r.get('tout_dire'):  # pour décider : montrer aussi les valeurs ordinaires, sans place ni compliment
            deja = {(x[0], x[1]) for x in L}; L += [(c, k, '-', 0, 0, 1, v, t) for k in s.stats if not s.ind[k].get('rare') for c, v, t in zip(s.val[k].index, s.val[k].v, s.val[k].t) if (c, k) not in deja]
        f = pd.DataFrame(L, columns=['id', 'k', 'sc', 'r', 'n', 'lv', 'v', 't']); ok = {k: j for j, k in enumerate(s.ordre_k)}; f['o'] = f.k.map(ok); w = f.k.map(lambda k: float(s.ind[k].get('poids', 1)))
        x = np.where(f.n == 0, 1, np.where(f.sc == '*', f.n / N, np.maximum(f.r, 1) / np.maximum(f.n, 1))); f['score'] = f.lv * 10 + w * 7 - np.log10(np.clip(x, 1e-5, 1)) * 2.2 if s.distinction else -f.o.astype(float)
        f.loc[f.sc == '-', 'score'] -= 100 if s.distinction else 0
        sans = d.index.difference(f.id)
        if len(sans): s.avis.append(f'{len(sans)} {s.mots1[1]} sans aucun fait, retirés de la page (ex. {", ".join(d.nom[sans[:3]])})'); d = d.drop(sans)
        s.serie = None
        if s.r.get('serie'):
            z = dict(s.r['serie']); [(_ for _ in ()).throw(Erreur(f'serie : il manque « {k} »')) for k in ('titre', 'sql', 'phrase', 'source') if not z.get(k)]
            if z['source'] not in s.S: raise Erreur(f"serie : source « {z['source']} » inconnue")
            q = s.sql(z['sql'], 'serie.sql'); q.columns = [c if c in ('id', 'an', 'v') else {0: 'id', 1: 'an', 2: 'v'}.get(j, c) for j, c in enumerate(q.columns)]; q['id'] = q.id.astype(str); q = q[q.id.isin(d.index) & q.v.notna()]
            if q.empty: raise Erreur('serie : aucune valeur')
            if q.duplicated(['id', 'an']).any(): raise Erreur('serie : plusieurs valeurs pour un même identifiant et une même année')
            z.update(q=q, an0=int(q.an.min()), n=int(q.an.max() - q.an.min()) + 1, min=float(q.v.min()), max=float(q.v.max())); s.serie = z
            if z['n'] * len(d) > 2.5e6: raise Erreur('serie trop lourde pour une seule page : réduire les années ou le nombre d’objets')
        s.une(f, d); s.niveaux(f, d); s.d, s.f = d, f.sort_values(['id', 'une', 'score'], ascending=[True, False, False]).reset_index(drop=True); s.vues(); s.f['famille'] = s.f.k.map(lambda k: s.ind[k].get('famille'))
        res = s.f.drop(columns='o').merge(s.d[['nom', 'fam', 'niv']].reset_index(), on='id').rename(columns={'lv': 'niveau_fait', 'niv': 'niveau', 'r': 'rang', 'fam': 'famille_objet'}); s.db.register('r_', res); s.db.execute('create table resultats as select * from r_'); s.textes()
    def une(s, f, d):
        """La plus haute distinction, en variant les sujets entre voisins et sur l'ensemble de la page."""
        f['une'] = False
        if not s.distinction or not s.r.get('varier', True): f.loc[f.groupby('id').score.idxmax(), 'une'] = True; return
        par = {c: (g.k.values, g.score.values, g.index.values) for c, g in f.sort_values('score', ascending=False).groupby('id', sort=False)}; ordre = sorted(par, key=lambda c: -par[c][1][0]); pen = dict.fromkeys(s.ordre_k, 0.); vois = d.groupe if 'groupe' in d else pd.Series('', d.index); cible = max(1, len(par) / max(4, .45 * len(pen)))
        for _ in range(6):
            deja, choix, nb = {}, {}, {}
            for c in ordre:
                e = vois[c]; m, b = -1e9, None
                for k, sc, j in zip(*par[c]):
                    x = sc - pen[k] - (5. * deja.get((e, k), 0) if e else 0)
                    if x > m: m, b = x, (k, j)
                choix[c] = b[1]; deja[(e, b[0])] = deja.get((e, b[0]), 0) + 1; nb[b[0]] = nb.get(b[0], 0) + 1
            for k in pen: pen[k] = min(9, pen[k] + 1.6 * math.log(nb[k] / cible)) if nb.get(k, 0) > cible else max(-1.5, pen[k] - .4)
        f.loc[list(choix.values()), 'une'] = True
    def niveaux(s, f, d):
        u = f[f.une].set_index('id'); s.F = dict(s.r.get('familles') or {'tout': {'nom': s.mots1[1].capitalize()}}); cles = list(s.F)
        if len(cles) > 9: raise Erreur('neuf familles au plus : au-delà, l’œil ne les distingue plus')
        col = d.famille if 'famille' in d else u.k.map(lambda k: s.ind[k].get('famille')).reindex(d.index); col = col.fillna(cles[0]) if len(cles) == 1 else col; inc = set(col.dropna().astype(str)) - set(cles)
        if inc or col.isna().any(): raise Erreur(f"familles sans correspondance : {', '.join(list(inc)[:6]) or 'valeurs vides'} (déclarées : {', '.join(cles)})")
        d['fam'] = col.astype(str).map(cles.index).astype(int); s.egal = False
        if 'niveau' in d: d['niv'] = d.niveau.clip(1, 5).astype(int)
        elif 'taille' in d: x = d['taille'].astype(float).rank(ascending=False, method='first') / len(d); d['niv'] = np.select([x <= max(.01, 1.01 / len(d)), x <= .06, x <= .22, x <= .52], [5, 4, 3, 2], 1)
        elif s.distinction: d['niv'] = u.lv.reindex(d.index).astype(int)
        else: d['niv'] = 3; s.egal = True
        if d.niv.nunique() == 1: s.egal = True
    def vues(s):
        noms = {'carte': 'Sur la carte', 'familles': 'Par famille', 'echelle': 'Du plus petit au plus grand', 'temps': 'Au fil du temps'}; V = s.r.get('vues') or (['carte'] if s.carte else ['familles']); s.V = []; d = s.d
        for v in V:
            k, o = (v, {}) if isinstance(v, str) else (list(v)[0], list(v.values())[0] or {})
            if k not in noms: raise Erreur(f"vue inconnue : {k} (possibles : {', '.join(noms)})")
            if k == 'carte' and not s.carte: raise Erreur('vue carte impossible : aucune position (lon, lat ou commune) dans unite.sql')
            if k == 'temps' and 'an' not in d: raise Erreur('vue temps : unite.sql doit rendre une colonne an')
            if k == 'echelle':
                if o.get('par'):
                    if o['par'] not in s.val: raise Erreur(f"vue echelle : « {o['par']} » n'est pas un indicateur")
                    d['ech'] = s.val[o['par']].v.reindex(d.index)
                elif 'ech' not in d: raise Erreur('vue echelle : donner par: <indicateur>, ou une colonne ech dans unite.sql')
            s.V.append({'id': k, 'nom': o.get('nom', noms[k]), **{z: o[z] for z in ('titre', 'unite', 'log', 'min', 'max', 'dec', 'pas') if z in o}})
        for c in ('an', 'ech'): d[c] = pd.to_numeric(d[c], errors='coerce').astype(float) if c in d else np.nan
    # ---- les mots
    def fait(s, k, v, t):
        """Jumeau du texte écrit par la page : le contrôle compare les deux."""
        i = s.ind[k]; a = abs(v); ent = abs(a - math.floor(a + .5)) < 1e-6; dec = i.get('dec'); dec = dec if dec is not None else (0 if ent or a >= 10 else 1 if a >= 1 else 2); nb = f'{v:,.{dec}f}'
        from decimal import Decimal, ROUND_HALF_UP
        nb = f"{Decimal(repr(float(np.float32(v)))).quantize(Decimal(1).scaleb(-dec), ROUND_HALF_UP):,}".replace(',', ' ').replace('.', ','); nb = nb[1:] if nb.startswith('-') and not float(nb[1:].replace(' ', '').replace(',', '.')) else nb
        x = i['fait'].replace('{t}', t).replace('{v}', nb).replace('{un}', 'un' if v == 1 else nb).replace('{une}', 'une' if v == 1 else nb).replace('{an}', str(int(math.floor(v + .5)))); return x.replace('{s}', 's' if a >= 2 else '').replace('{x}', 'x' if a >= 2 else '')
    def textes(s):
        r = s.r; o, os_ = s.mots1; s.db.execute("create table if not exists faits as select * from resultats"); m = r.get('mots') or {}; fem = m.get('genre', 'f' if o in ('commune', 'région', 'intercommunalité') else 'm') == 'f'; ici = {'france': 'du pays', 'metropole': 'de métropole'}.get(str(r.get('territoire', 'france')), 'du territoire')
        s.rangs = bool(r.get('rangs')); s.mots = {**dict(objet=o, objets=os_, chercher=MOTS.get(s.type, (0, 0, 'Chercher par nom'))[2], partout=ici, pres='de l’intercommunalité', meme='Le même atout, ailleurs' if s.distinction else 'Comme ici, ailleurs', aussi='Et aussi', voisins='Tout près' if s.carte else 'Dans le même groupe', porter='Se laisser porter', porter2='Un survol libre', hasard='Au hasard', hasard2='Quelques surprises', visite='La visite guidée', familles='Les familles', taille='Plus c’est grand, plus cela se remarque', aide='Prise en main'), **{k: v for k, v in m.items() if k != 'genre'}}
        s.titre_, s.accroche = s.calc(r['titre']), s.calc(r['accroche']); s.methode = [s.calc(x) for x in r.get('methode') or []]; s.limites = [s.calc(x) for x in r.get('limites') or []]
        if s.distinction: s.methode += [f'{len(s.stats)} indicateurs publics sont calculés. Pour chacun, la page cherche à quelle échelle {"la" if fem else "le"} {o} se remarque. Ce n’est pas un classement.', 'Une marge de prudence de 95 % est appliquée aux taux calculés sur de petits nombres, et à égalité le rang le moins flatteur est retenu.', 'Le fait mis en avant est le plus fort, en variant les sujets entre voisins.']
        s.methode.append('Les nombres affichés sont calculés par un programme à partir des sources, jamais tapés à la main ni écrits par une IA.')
        if not s.limites: s.limites = ['Les sources décrivent la date indiquée, pas la situation du jour.']
        if getattr(s, 'hors', 0): s.limites.append(f'{nombre(s.hors)} {os_} ne figurent pas : leur position manque ou tombe hors de la carte.')
        s.aide = [s.calc(x) for x in r.get('aide') or [f'Toucher un objet ou chercher : le fait, sa source et une phrase prête à copier.', *(['Se laisser porter : la carte se couche et le voyage commence.'] if s.carte else []), *(['Changer de vue en haut : les mêmes objets se rangent autrement.'] if len(s.V) > 1 else ['Toucher une famille pour ne voir qu’elle.'])]]
        dp = r.get('depart'); s.depart = None
        if dp:
            dp = {'question': dp} if isinstance(dp, str) else dict(dp); s.depart = {**dict(objet=s.mots1[0].capitalize()), **{k: s.calc(v) for k, v in dp.items()}}
            if dp.get('annee') and not s.serie: raise Erreur('depart : demander une année ne sert que si la page a une « serie » à raconter depuis cette année')
        s.visite = []
        for j, e in enumerate(r.get('visite') or []):
            e = dict(texte=e) if isinstance(e, str) else dict(e); mo = e.get('montre')
            if isinstance(mo, str): mo = s.sql(mo, f'visite, écran {j + 1}').iloc[:, 0].astype(str).tolist()
            idx = {c: z for z, c in enumerate(sorted(s.d.index))}; pn = {s.plie(n): c for c, n in zip(s.d.index, s.d.nom)}; l = []
            for x in mo or []:
                c = str(x) if str(x) in idx else pn.get(s.plie(str(x)))
                if c is None: raise Erreur(f'visite, écran {j + 1} : « {x} » introuvable')
                l.append(idx[c])
            fa = [list(s.F).index(z) if z in s.F else -1 for z in ([e['familles']] if isinstance(e.get('familles'), str) else e.get('familles') or [])]
            if -1 in fa: raise Erreur(f'visite, écran {j + 1} : famille inconnue')
            if e.get('vue') and e['vue'] not in {v['id'] for v in s.V}: raise Erreur(f"visite, écran {j + 1} : la vue « {e['vue']} » n'est pas dans vues")
            s.visite.append({k: v for k, v in dict(titre=s.calc(e['titre']) if e.get('titre') else None, texte=s.calc(e['texte']), vue=e.get('vue'), familles=fa, montre=l[:16]).items() if v})
    # ---- l'emballage
    def page(s):
        r = s.r; d = s.d.sort_index(); f = s.f; idx = {c: i for i, c in enumerate(d.index)}; f = f.assign(i=f.id.map(idx)).sort_values(['i', 'une', 'score'], ascending=[True, False, False]); f['rt'] = f.groupby(['i', 'famille'], dropna=False).cumcount(); f = f[(f.rt < (4 if s.distinction else 18)) | f.une]; f = f[f.groupby('i').cumcount() < 18]; s.fp = f
        coul, pal, sombre = dessin.couleurs(r.get('ambiance')); css, pt, px = dessin.polices(r.get('police', 'ronde')); cles = list(s.F); obj = r.get('objet', 'rond'); mv = r.get('mouvement') or (obj.get('mvt') if isinstance(obj, dict) else dessin.OBJETS.get(obj, {}).get('mvt')) or 'pose'
        if mv not in dessin.MOUVEMENTS: raise Erreur(f"mouvement inconnu : {mv} (possibles : {', '.join(dessin.MOUVEMENTS)})")
        fams, s.pal = [], []; mots = list(dessin.MOTIFS); prem = [z.get('objet', obj) if isinstance(z, dict) else obj for z in s.F.values()]; pareils = len({json.dumps(z, sort_keys=True) for z in prem}) < len(prem)
        for j, c in enumerate(cles):
            z = s.F[c] if isinstance(s.F[c], dict) else {'nom': s.F[c]}; cl = z.get('couleur') or pal[j % len(pal)]; s.pal.append(cl); mo = z.get('motif') or ('uni' if r.get('motifs') is False or not pareils else mots[j % 9]); fams.append(dict(nom=z.get('nom', c), dit=z.get('dit', ''), couleur=cl, texte=dessin.lisible(cl, coul['papier']), bloc=dessin.lisible(dessin.mel(coul['terre'], cl, .30) if sombre else cl, '#FFFFFF', 4.8), svg=dessin.objet(z.get('objet', obj), cl, j, coul, mo)))
        src = list(s.S); utiles = [k for k in src if (s.serie and s.serie['source'] == k) or any(s.ind[i]['source'] == k for i in s.stats) or not k.startswith('_')]; K = [dict(titre=s.ind[k]['titre'], fait=s.ind[k]['fait'].replace('{n}', '{v}'), dec=s.ind[k].get('dec'), src=utiles.index(s.ind[k]['source']), regle=s.ind[k].get('regle', ''), fam=cles.index(s.ind[k]['famille']) if s.ind[k].get('famille') in cles else None, scene=s.ind[k].get('scene'), pareil=bool(s.ind[k].get('portees') or s.ind[k].get('rare') or s.ind[k].get('pareil'))) for k in s.ordre_k]
        for k in s.ordre_k:
            if s.ind[k].get('scene') and not s.scenes_ok(s.ind[k]['scene']): raise Erreur(f"indicateur « {k} » : scène inconnue « {s.ind[k]['scene']} »")
        blocs, ent, pos = [], {}, 0; T = [''] + sorted(set(f.t) - {''}); ti = {t: i for i, t in enumerate(T)}
        def bloc(n, a, t):
            nonlocal pos
            a = np.asarray(a); b = a.astype(t).tobytes(); ent[n] = [t, len(a), pos]; b += b'\0' * (-len(b) % 4); blocs.append(b); pos += len(b)
        tr = None; km = 1; surf = 8e5; x, y = np.full(len(d), 600.), np.full(len(d), 6578.)
        if s.carte:
            g = r.get('fond') or {'commune': 'commune', 'epci': 'epci', 'departement': 'dep', 'region': 'reg'}.get(s.type) or ('commune' if len(s.C) < 1500 else 'dep'); g = {'commune': 'code', 'communes': 'code', 'departements': 'dep', 'regions': 'reg'}.get(g, g); fo = {'code': 'dep' if s.C.dep.nunique() > 1 else 'epci', 'epci': 'dep', 'dep': 'reg', 'reg': 'reg'}[g]; ids = idx if {'code': 'commune', 'epci': 'epci', 'dep': 'departement', 'reg': 'region'}[g] == s.type else {}; C = s.C[s.C[g] != '']; b, tr, km, surf, place = fond.fond(C.code, C[g], C[fo], ids); [bloc(n, *v) for n, v in b.items()]; x, y = place(d.x, d.y)
        deps = sorted(set(d.dep.dropna())) if 'dep' in d else []; grs = sorted(set(d.groupe.dropna().astype(str)) - {''}) if 'groupe' in d else []; R = fond.R
        bloc('x', x, 'float32'); bloc('y', y, 'float32'); bloc('fam', d.fam, 'uint8'); bloc('niv', d.niv, 'uint8'); bloc('poids', pd.to_numeric(d.poids if 'poids' in d else d['taille'] if 'taille' in d else pd.Series(0, d.index)).fillna(0).clip(lower=0), 'uint32'); bloc('dep', d.dep.map({c: i for i, c in enumerate(deps)}).fillna(255) if deps else np.full(len(d), 255), 'uint8'); bloc('loin', d.dep.astype(str).str.startswith('97') if deps else np.zeros(len(d)), 'uint8')
        bloc('grp', d.groupe.astype(str).map({c: i for i, c in enumerate(grs)}).fillna(65535) if 0 < len(grs) < 65535 else np.full(len(d), 65535), 'uint16'); bloc('taille', d.classe if 'classe' in d else np.zeros(len(d)), 'uint8'); bloc('ech', d.ech, 'float32'); bloc('an_', d.an, 'float32'); bloc('nf', f.groupby('i').size().reindex(range(len(d)), fill_value=0), 'uint8')
        kk = {k: i for i, k in enumerate(s.ordre_k)}; bloc('fk', f.k.map(kk), 'uint8'); bloc('fs', f.sc.map(SC), 'uint8'); bloc('fl', f.lv, 'uint8'); bloc('fr', f.r, 'uint16' if len(d) < 65000 else 'uint32'); bloc('fn', f.n, 'uint16' if len(d) < 65000 else 'uint32'); bloc('fv', f.v, 'float32'); bloc('ft', f.t.map(ti), 'uint32')
        se = None
        if s.serie:
            z = s.serie; A = np.full((len(d), z['n']), np.nan, 'float32'); q = z['q'] = z['q'][z['q'].id.isin(idx)]; A[q.id.map(idx).values, q.an.astype(int).values - z['an0']] = q.v.values; bloc('ser', A.ravel(), 'float32'); se = {k: z.get(k) for k in ('titre', 'phrase', 'plus', 'moins', 'dec', 'lisse', 'regle', 'zero', 'an0', 'n')} | {'ent': bool((z['q'].v == z['q'].v.round()).all())} | {'src': utiles.index(z['source'])}
        dn = s.C.drop_duplicates('dep').set_index('dep'); lieu = d.lieu.fillna('').astype(str) if 'lieu' in d else pd.Series([('' if s.type == 'region' else dn.reg_nom[c] if s.type == 'departement' else dn.dep_nom[c] if dn.dep_nom[c] == dn.reg_nom[c] else f'{dn.dep_nom[c]}, {dn.reg_nom[c]}') if c in dn.index else '' for c in d.dep], d.index) if deps else pd.Series('', d.index)
        logo = None
        if r.get('logo'):
            l = r['logo'] if isinstance(r['logo'], dict) else {'fichier': r['logo']}; f_ = os.path.join(s.base, l['fichier']); ex = f_.lower().rsplit('.', 1)[-1]
            if not os.path.exists(f_) or ex not in ('svg', 'png', 'jpg', 'jpeg', 'webp'): raise Erreur(f"logo introuvable ou format inconnu : {l['fichier']}")
            if not l.get('alt'): raise Erreur('logo : ajouter alt, le nom de l’organisation, pour les personnes qui ne le voient pas')
            import base64 as b6; logo = dict(src=f"data:image/{ {'svg': 'svg+xml', 'jpg': 'jpeg'}.get(ex, ex) };base64,".replace(' ', '') + b6.b64encode(open(f_, 'rb').read()).decode(), alt=l['alt'])
        niv = r.get('niveaux') or (['discret', 'autour', 'départe\u00adment', 'région', 'pays'] if s.distinction else ['petit', '', 'moyen', '', 'grand']); auj = datetime.date.today(); mois = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(); s.pied = s.calc(r.get('pied') or '') or f"Données assemblées le {auj.day}{'er' if auj.day == 1 else ''} {mois[auj.month - 1]} {auj.year}. Accessibilité : non conforme, faute d’audit RGAA. Une version texte et des réglages de confort sont proposés."
        PG = dict(titre=s.titre_, accroche=s.accroche, mots=s.mots, couleurs={**coul, 'police': px, 'policeTitre': pt}, lueur=bool(r.get('lueur', sombre)), mouvement=dict(zip(('rot', 'dx', 'dy', 'pouls', 'v', 'pied'), dessin.MOUVEMENTS[mv])), ouverture=r.get('ouverture', 'est' if s.carte else 'centre'), vues=s.V, visite=s.visite, egal=bool(s.egal), niveaux=niv, methode=s.methode, jamais=r.get('jamais') or [], limites=s.limites, aide=s.aide, pied=s.pied + (' Contient des données internes : ne pas publier.' if s.interne else '') + (' ' + r['credit'] if r.get('credit') else ''), phrase=r.get('phrase'), depart=s.depart, rangs=s.rangs, logo=logo, sombre=sombre)
        if PG['ouverture'] not in ('est', 'ouest', 'nord', 'sud', 'centre', 'temps'): raise Erreur('ouverture : est, ouest, nord, sud, centre ou temps')
        s.coul, s.fams = coul, fams; net = lambda a: '\n'.join(str(v).replace('\n', ' ') for v in a)
        M = dict(page=typo(PG), familles=[{**z, 'nom': typo(z['nom']), 'dit': typo(z['dit'])} for z in fams], k=typo(K), sources=[[s.S[k]['nom'], s.S[k].get('page', ''), str(s.S[k].get('date', '')), s.prises.get(k, {}).get('lignes', 0)] for k in utiles], textes=T, noms=net(d.nom), ids=net(d.index), lieux=net(lieu), a=net(d.a_nom) if 'a_nom' in d else net(d.nom), deps=[[c, R['dep_de'][c], R['reg_de'][dn.reg[c]]] for c in deps], tailles=[('' if t.startswith(('moins', 'plus')) else '') + t for t in R['tailles']], tr=tr, serie=se, km=km, surface=surf, blocs=ent)
        j = json.dumps(M, ensure_ascii=False, separators=(',', ':'), default=lambda o: o.item() if hasattr(o, 'item') else str(o)).encode(); j += b' ' * (-len(j) % 4); brut = struct.pack('<I', len(j)) + j + b''.join(blocs); import base64; P = lambda n: open(f'{ICI}/assets/page/{n}', encoding='utf-8').read(); e = lambda t: t.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;'); C = {re.sub(r'(?<!^)([A-Z])', lambda m: '-' + m[1].lower(), k): v for k, v in coul.items()}
        ad = str(r.get('adresse') or '').rstrip('/'); pa = f'<meta property="og:type" content="website"><meta property="og:title" content="{e(s.titre_)}"><meta property="og:description" content="{e(s.accroche)}"><meta property="og:locale" content="fr_FR">' + (f'<meta property="og:url" content="{e(ad)}/"><meta property="og:image" content="{e(ad)}/vignette.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">' if ad else '') + '\n'
        rem = {'PARTAGE': pa, 'TITRE': e(typo(s.titre_)), 'ACCROCHE': e(typo(s.accroche)), 'POLICE': css, 'COULEURS': ';'.join(f'--{k}:{v}' for k, v in C.items()) + f';--titre:{pt};--texte:{px};color-scheme:{"dark" if sombre else "light"}', 'ALT': e(f'{s.titre_} : {nombre(len(d))} {s.mots1[1]}. Tout le contenu est aussi accessible par la recherche et les listes du panneau.'), 'EARCUT': P('earcut.min.js') if s.carte else '', 'SCENES': '<script>' + P('scenes.js') + '</script>' if any(k['scene'] for k in K) else '', 'MOTEUR': P('moteur.js'), 'DONNEES': base64.b64encode(gzip.compress(brut, 9, mtime=0)).decode()}
        return re.sub(r'\{\{([A-Z]+)\}\}', lambda m: rem[m[1]], P('page.html'))
