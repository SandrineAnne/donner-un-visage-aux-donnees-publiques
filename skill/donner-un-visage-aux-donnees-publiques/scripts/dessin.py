"""Couleurs et objets : tout se déduit de quelques choix de la recette, contrastes compris."""
import base64, colorsys, json, math, os
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJETS = json.load(open(ICI + '/assets/objets.json', encoding='utf-8'))
MOUVEMENTS = {  # rotation, dérive, balancement, pouls, vitesse, posé sur son pied
    'flotte': (.055, .12, .06, 0, .7, False), 'pousse': (.055, 0, 0, 0, 1.1, True), 'nage': (.05, .22, .04, 0, .9, False),
    'danse': (.12, 0, .12, 0, 1.3, False), 'brille': (0, 0, 0, .09, 1, False), 'pose': (0, 0, 0, 0, 1, True)}
AMBIANCES = {
    'soleil': dict(mer='#FFD12B', terre='#FFFFFF', encre='#17203F', papier='#FFFFFF', accent='#FFD12B', ciel='#73C7FF', astre='#FFCC29', avant='#C9CDD6', front='#FF9E52', familles=['#E2382D', '#2547B8', '#F0705C', '#3D97E6', '#16708F', '#D4552B', '#A3202C', '#1B2A5E', '#F2A900']),
    'nuit': dict(mer='#0E1533', terre='#1E2A57', encre='#F4F1E6', papier='#141B3C', accent='#FFC247', ciel='#050817', astre='#F6EFD2', avant='#05070F', front='#3E4C9A', sombre=True, familles=['#FFB43C', '#FF6B4A', '#FFF0BD', '#8FC9FF', '#F0905A', '#FFFFFF', '#D9A05B', '#6FA8DC', '#E8483F']),
    'large': dict(mer='#1FA7B8', terre='#FFF3D6', encre='#0B3140', papier='#FFFFFF', accent='#FFC83D', ciel='#8BE0F2', astre='#FFF1B0', avant='#0C4A5B', front='#C9F6F2', familles=['#E8452C', '#0B5D7A', '#F28C1E', '#12805C', '#B3264A', '#7A5A00', '#2B4C9B', '#D9663B', '#0B3140']),
    'foret': dict(mer='#CFE3C0', terre='#F7F9EE', encre='#1C3324', papier='#FFFFFF', accent='#F4C64E', ciel='#A9DDF0', astre='#FFE27A', avant='#8FA08A', front='#F2E59A', familles=['#2F7D3B', '#8A5A12', '#B5432E', '#1F6F78', '#6E8B1D', '#7B3B63', '#C77700', '#14532D', '#46627F']),
    'brique': dict(mer='#F3B79B', terre='#FFF8F2', encre='#3A1420', papier='#FFFFFF', accent='#F2C14B', ciel='#F9DCC4', astre='#E4572E', avant='#8C5A55', front='#FFE3B3', familles=['#B3261E', '#1F5C73', '#D9781F', '#4B2E63', '#2E6E4E', '#8A3B12', '#C2456B', '#3A1420', '#7A6A00']),
    'craie': dict(mer='#2F4B43', terre='#3E6157', encre='#FBF7E9', papier='#223A33', accent='#F6D55C', ciel='#1B2F29', astre='#F6D55C', avant='#17251F', front='#7FB59F', sombre=True, familles=['#F6D55C', '#F2F0E4', '#F28F79', '#9ED8E6', '#F2B5D4', '#B9E28C', '#FFB55A', '#CFC4FF', '#8FE0C0']),
    'givre': dict(mer='#CFE6F7', terre='#FFFFFF', encre='#13294B', papier='#FFFFFF', accent='#FFD76A', ciel='#7FB7E8', astre='#FFF6D6', avant='#8C9DB5', front='#FFD9B8', familles=['#1F4E9E', '#C8372D', '#1B7F8C', '#E07B1A', '#5B3E96', '#2E7D4F', '#A81E5B', '#13294B', '#8A6A00']),
}
POLICES = {'ronde': (('Gabarito', 'gabarito', '400 900'),), 'affiche': (('Bricolage Grotesque', 'bricolage', '200 800'),), 'livre': (('Young Serif', 'young-serif', '400'), ('Atkinson Hyperlegible Next', 'atkinson', '200 800')), 'claire': (('Atkinson Hyperlegible Next', 'atkinson', '200 800'),)}
rvb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
hexa = lambda c: '#' + ''.join('%02X' % round(max(0, min(1, v)) * 255) for v in c)
mel = lambda a, b, k: hexa(tuple(x + (y - x) * k for x, y in zip(rvb(a), rvb(b))))
def lum(h): return sum(w * (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for w, c in zip((.2126, .7152, .0722), rvb(h)))
def contraste(a, b): x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)
def lisible(c, fond, mini=4.6):
    """La même couleur, foncée ou éclaircie juste ce qu'il faut pour se lire sur ce fond."""
    vers = '#000000' if lum(fond) > .3 else '#FFFFFF'
    for k in range(0, 101, 4):
        d = mel(c, vers, k / 100)
        if contraste(d, fond) >= mini: return d
    return vers
def couleurs(choix):
    c = dict(base='soleil') | (dict(base=choix) if isinstance(choix, str) else dict(choix or {}))
    if c['base'] not in AMBIANCES: raise ValueError(f"ambiance inconnue : {c['base']} (possibles : {', '.join(AMBIANCES)})")
    a = {**AMBIANCES[c['base']], **{k: v for k, v in c.items() if k != 'base'}}; s = a.get('sombre', False); B, N = '#FFFFFF', '#000000'
    gris = lambda h: hexa((sum(rvb(h)) / 3,) * 3)
    d = dict(vague=mel(a['mer'], B, .10 if s else .24), brume=mel(a['mer'], a['front'] if s else B, .25 if s else .62), terre2=mel(a['terre'], a['mer'], .16), terreAvant=mel(a['avant'], a['terre'], .55 if not s else .12), terreOmbre=mel(a['mer'], N, .34), avantOmbre=mel(a['avant'], N, .22), choisi=mel(a['accent'], a['terre'], .25), ombre=mel(a['encre'] if not s else N, N, .3),
             doux=lisible(mel(a['encre'], a['papier'], .30), a['papier'], 5), filet=mel(a['papier'], a['encre'], .15), teinte=mel(a['papier'], a['encre'] if s else a['accent'], .13 if s else .24), surAccent=lisible(a['encre'] if not s else a['papier'], a['accent']), lien=lisible('#1E5BD8', a['papier']), halo=B, contour=a['terre'] if not s else a['mer'], surfond=a['encre'], trait=a['encre'], surAvant=lisible(a['encre'] if not s else '#FFFFFF', a['avant'], 5))
    return {**d, **{k: v for k, v in a.items() if k not in ('familles', 'sombre')}}, a['familles'], s
def polices(nom):
    if nom not in POLICES: raise ValueError(f"police inconnue : {nom} (possibles : {', '.join(POLICES)})")
    p = POLICES[nom]; css = ''.join("@font-face{font-family:'%s';src:url(data:font/woff2;base64,%s) format('woff2');font-weight:%s;font-display:block}" % (f, base64.b64encode(open(f'{ICI}/assets/polices/{n}.woff2', 'rb').read()).decode(), g) for f, n, g in p)
    return css, f"'{p[0][0]}',sans-serif", f"'{p[-1][0]}',sans-serif"
# ---- neuf motifs, pour distinguer les familles sans la couleur
def _rayons(n):
    o = ''
    for i in range(n): a, b = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n; o += f'M50 45L{50 + 90 * math.sin(a):.0f} {45 - 90 * math.cos(a):.0f}L{50 + 90 * math.sin(b):.0f} {45 - 90 * math.cos(b):.0f}Z'
    return o
MOTIFS = {'uni': '', 'rayures': ''.join(f'M{x} 0H{x + 11}V100H{x}Z' for x in range(8, 100, 24)), 'bandes': 'M0 18H100V32H0ZM0 50H100V64H0ZM0 82H100V96H0Z', 'points': ''.join(f'M{x} {y}m-6 0a6 6 0 1 0 12 0a6 6 0 1 0 -12 0Z' for j, y in enumerate(range(10, 100, 18)) for x in range(10 + (j % 2) * 11, 104, 22)),
    'chevrons': ''.join('M0 %dL25 %dL50 %dL75 %dL100 %dV%dL75 %dL50 %dL25 %dL0 %dZ' % (y, y - 14, y, y - 14, y, y + 12, y - 2, y + 12, y - 2, y + 12) for y in (28, 58, 88)), 'diagonales': ''.join(f'M{x} 100L{x + 60} 0H{x + 74}L{x + 14} 100Z' for x in range(-60, 100, 28)), 'damier': ''.join(f'M{x} {y}h16v16h-16Z' for j, y in enumerate(range(2, 100, 16)) for x in range(2 + (j % 2) * 16, 100, 32)), 'rayons': _rayons(7), 'croix': 'M0 40H100V54H0ZM43 0H57V100H43Z'}
def objet(choix, couleur, i, c, motif=None):
    """Le dessin d'une famille, dans un carré de 100 : le corps prend la couleur et le motif, le reste ne change pas."""
    o = OBJETS.get(choix) if isinstance(choix, str) else choix
    if o is None: raise ValueError(f"objet inconnu : {choix} (possibles : {', '.join(OBJETS)} ; ou un dessin : corps, avant, apres)")
    e = c['encre'] if lum(c['encre']) < .4 else '#2A2440'; t = lambda s: s.replace('{c2}', mel(couleur, '#FFFFFF', .45)).replace('{c}', couleur).replace('{e}', e).replace('{j}', c['accent'])
    m = MOTIFS[motif] if motif else ''; clair = mel(couleur, '#FFFFFF', .70) if lum(couleur) < .6 else mel(couleur, e, .28)
    return t(o.get('avant', '')) + f"<path d='{o['corps']}' fill='{couleur}' fill-rule='evenodd'/>" + (f"<clipPath id='m{i}'><path d='{o['corps']}' clip-rule='evenodd'/></clipPath><path d='{m}' fill='{clair}' clip-path='url(#m{i})'/>" if m else '') + t(o.get('apres', ''))
def arc_en_ciel(cs):
    """Six secteurs de teinte vive ou plus : la palette évoque l'arc-en-ciel."""
    s = set()
    for h in cs:
        a, l, sat = colorsys.rgb_to_hls(*rvb(h))
        if sat > .45 and .25 < l < .8: s.add(int(a * 12))
    return len(s) >= 6

# ---- voir comme quelqu'un qui ne distingue pas certaines couleurs (environ un homme sur douze)
_DALT = {'rouge et vert (deutan)': ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881)), 'rouge et vert (protan)': ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)), 'bleu et jaune (tritan)': ((1.255528, -.076749, -.178779), (-.078411, .930809, .147602), (.004733, .691367, .303900))}
def _lab(c):
    f = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116; r, g, b = c
    x, y, z = f((.4124 * r + .3576 * g + .1805 * b) / .95047), f(.2126 * r + .7152 * g + .0722 * b), f((.0193 * r + .1192 * g + .9505 * b) / 1.08883); return 116 * y - 16, 500 * (x - y), 200 * (y - z)
def confondues(cs):
    """Paires de couleurs qui se confondent, et pour quelle vision."""
    lin = lambda h: [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rvb(h)]; o = []
    for nom, M in {'toute vision': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), **_DALT}.items():
        L = [_lab([max(0, min(1, sum(m * v for m, v in zip(l, lin(h))))) for l in M]) for h in cs]
        o += [(i, j, nom) for i in range(len(cs)) for j in range(i) if math.dist(L[i], L[j]) < 14 and not any(x[:2] == (i, j) for x in o)]
    return o
