"""Le miroir : ce qu'un fichier de l'organisation peut déjà raconter, et les gestes qui le rendraient plus parlant.
Tout est lu là où le programme tourne. L'IA ne reçoit que des noms de colonnes et des proportions, jamais une valeur."""
import html, os, re, pandas as pd
import calcul
ICI = calcul.ICI; plie = calcul.Recette.plie
def luhn(s): t = [int(c) * (1 + (i % 2)) for i, c in enumerate(reversed(s))]; return sum(x - 9 if x > 9 else x for x in t) % 10 == 0
def forme(v):
    for f, m in (('31/12/2026', r'\d{1,2}/\d{1,2}/\d{4}$'), ('31/12/26', r'\d{1,2}/\d{1,2}/\d{2}$'), ('2026-12-31', r'\d{4}-\d{2}-\d{2}'), ('31-12-2026', r'\d{1,2}-\d{1,2}-\d{4}$'), ('31.12.2026', r'\d{1,2}\.\d{1,2}\.\d{4}$'), ('31 décembre 2026', r'\d{1,2}(er)? [a-zéû]+ \d{4}$'), ('numéro de série du tableur', r'[34]\d{4}(\.0)?$')):
        if re.match(m, v.strip().lower()): return f
def regarde(d):
    """d : le tableau brut, tout en texte."""
    C = pd.read_parquet(ICI + '/assets/fonds/communes.parquet', columns=['code', 'nom']); codes = set(C.code); noms = {plie(n) for n in C.nom}; n = len(d); atouts, gestes, garder, cols = [], [], [], []; lieu = False
    d = d.map(lambda v: None if v is None or v != v or not str(v).strip() else str(v).strip()); dup = int(d.duplicated().sum())
    for c in d:
        s = d[c].dropna(); r = len(s) / max(1, n); u = s.unique(); nom = plie(c); info = [f'{round(100 * r)} % rempli', f'{len(u)} valeurs différentes']
        if not len(s): gestes.append((n * .2, f'Supprimer ou remplir « {c} »', 'La colonne existe, mais elle est vide.')); cols.append((c, r, 'vide')); continue
        part = lambda f: sum(map(bool, map(f, u[:4000]))) / min(len(u), 4000); role = ''
        if re.search(r'\b(prenom|nom de famille|mail|courriel|telephone|tel|portable|naissance|adresse|iban|securite sociale|nir)\b', nom) or part(lambda v: re.fullmatch(r'[^@\s]+@[^@\s]+\.\w+', v)) > .5: garder.append(c); role = 'personnel'
        elif part(lambda v: v.zfill(5).upper() in codes and len(v) in (4, 5)) > .8 and not re.search('postal', nom):
            lieu = True; court = int(s.str.len().eq(4).sum()); role = 'code commune'; atouts.append((3, 'Se poser sur une carte', f'« {c} » donne la commune de {round(100 * r)} % des lignes.'))
            if court: gestes.append((court, f'Rendre son zéro à « {c} »', f'{court} codes commencent par un zéro que le tableur a effacé : passer la colonne en texte.'))
        elif part(lambda v: plie(v) in noms) > .6 and len(u) > 2:
            k = int(s.map(lambda v: plie(v) not in noms).sum()); lieu = lieu or 'nom'; role = 'nom de commune'; atouts.append((2.5, 'Se poser sur une carte', f'« {c} » nomme des communes, reconnues dans {round(100 * (1 - k / len(s)))} % des cas.'))
            if k: gestes.append((k, f'Vérifier {k} noms dans « {c} »', 'Ils ne correspondent à aucune commune actuelle : faute de frappe, ancienne commune ou lieu-dit.'))
        elif part(lambda v: re.fullmatch(r'\d{14}', re.sub(r'\s', '', v)) and luhn(re.sub(r'\s', '', v))) > .7: role = 'Siret'; atouts.append((2.8, 'Reconnaître les entreprises et associations', f'« {c} » est un numéro Siret : activité, taille et adresse se retrouvent dans les données publiques.'))
        elif part(lambda v: forme(v) and not re.fullmatch(r'[34]\d{4}', v)) > .6 or (re.search(r'\bdate\b|\ble\b', nom) and part(forme) > .6):
            fs = s.map(forme).value_counts(); role = 'date'; atouts.append((2.2, 'Se raconter dans le temps', f'« {c} » date {round(100 * r)} % des lignes.'))
            if len(fs) > 1: gestes.append((int(fs.iloc[1:].sum()) + n * .05, f'Écrire « {c} » d’une seule façon', f'{len(fs)} écritures cohabitent, par exemple {fs.index[0]} et {fs.index[1]}.'))
        else:
            q = pd.to_numeric(s.map(lambda v: re.sub(r'[\s€%]', '', v).replace(',', '.')), errors='coerce'); p = q.notna().mean()
            if p > .7:
                role = 'nombre'; atouts.append((1.2, 'Se comparer et s’additionner', f'« {c} » est un nombre.'))
                if p < 1: gestes.append((int(q.isna().sum()), f'Laisser les mots hors de « {c} »', f'{int(q.isna().sum())} cases contiennent des mots au lieu d’un nombre.'))
            elif len(u) <= max(30, n * .05) and len(u) > 1:
                role = 'catégorie'; g = {}; [g.setdefault(plie(v), set()).add(v) for v in u]; v2 = sum(len(z) > 1 for z in g.values()); atouts.append((1.6, 'Se regrouper par familles', f'« {c} » classe les lignes en {len(g)} groupes.'))
                if v2: gestes.append((int(s.map(lambda v: len(g[plie(v)]) > 1).sum()), f'Choisir une seule écriture dans « {c} »', ('Une valeur s’écrit' if v2 == 1 else f'{v2} valeurs s’écrivent') + ' de plusieurs façons (majuscules, accents, espaces).'))
        if r < .8 and role != 'personnel': gestes.append((n * (1 - r) * .6, f'Compléter « {c} »', f'{round(100 * (1 - r))} % des cases sont vides.'))
        cols.append((c, r, role or 'texte libre'))
    n9 = C.nom.value_counts().index[0]; k9 = int((C.nom == n9).sum())
    if lieu != True: gestes.append((n * (.5 if lieu else .9), 'Ajouter le code commune', 'Cinq caractères suffisent pour croiser ce fichier avec toutes les données publiques par commune.' + (f' Le nom seul hésite : {k9} communes s’appellent « {n9} ».' if lieu else '')))
    if dup: gestes.append((dup, f'Regarder {dup} lignes en double', 'Elles sont identiques de bout en bout.'))
    seen = set(); A = [a for a in sorted(atouts, reverse=True) if not (a[1] in seen or seen.add(a[1]))]; G = sorted(gestes, reverse=True); return n, A[:5], G[:3], len(G), garder, cols
def page(nom, n, A, G, reste, garder, cols):
    e = html.escape; css = open(ICI + '/assets/page/miroir.css', encoding='utf-8').read()
    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Le miroir : {e(nom)}</title><style>{css}</style></head><body><main>
<h1>Ce fichier a des choses à dire</h1><p class="ch">{e(nom)}, {n:,} lignes, {len(cols)} colonnes. Seuls des noms de colonnes et des proportions en ont été tirés, aucune valeur.</p>
<h2>Ce qu’il peut déjà raconter</h2><ul class="a">{''.join(f'<li><b>{e(t)}</b><span>{e(x)}</span></li>' for _, t, x in A) or '<li><b>Il attend son premier repère</b><span>Un lieu, une date ou un groupe suffirait pour commencer.</span></li>'}</ul>
<h2>{'Les gestes qui le feraient parler' if len(G) > 1 else 'Le geste qui le ferait parler'}</h2><ol>{''.join(f'<li><b>{e(t)}</b><span>{e(x)}</span></li>' for _, t, x in G)}</ol>{f'<p class="ch">{reste - len(G)} autres petits gestes pourront attendre.</p>' if reste > len(G) else ''}
{f'<h2>À garder pour soi</h2><p>Ces colonnes désignent des personnes. Elles ne vont ni dans une page partagée, ni dans une IA : {e(", ".join(garder))}.</p>' if garder else ''}
<h2>Colonne par colonne</h2><table>{''.join(f'<tr><th scope="row">{e(c)}</th><td>{e(t)}</td><td class="j"><i style="width:{round(100 * r)}%"></i><em>{round(100 * r)} %</em></td></tr>' for c, r, t in cols)}</table>
<p class="ch">Une donnée bien tenue se réutilise pendant des années, par des gens que l’on ne connaît pas encore.</p></main></body></html>""".replace(f'{n:,}', f'{n:,}'.replace(',', '\u00a0'))
