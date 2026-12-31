"""Fonds de carte : les contours des communes de France, regroupés et cadrés selon le sujet. Rien à télécharger."""
import json, lzma, math, os, struct, numpy as np
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/assets/fonds/'
R = json.load(open(ICI + 'reperes.json', encoding='utf-8'))
def _contours():
    b = lzma.decompress(open(ICI + 'communes.xz', 'rb').read()); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n]); o = 4 + n
    return h, {k: np.frombuffer(b, dtype=t, count=l, offset=o + p) for k, (t, l, p) in h['blocs'].items()}
def lonlat(lon, lat):
    """Longitude et latitude vers la position sur le plan, en km (Lambert-93 ; outre-mer rapproché, à environ 1 km près)."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float); a, e = 6378137., .0818191910428158; r = np.radians
    p1, p2, p0 = r(44.), r(49.), r(46.5); m = lambda p: np.cos(p) / np.sqrt(1 - e**2 * np.sin(p)**2); t = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - e * np.sin(p)) / (1 + e * np.sin(p)))**(e / 2)
    n = (np.log(m(p1)) - np.log(m(p2))) / (np.log(t(p1)) - np.log(t(p2))); f = m(p1) / (n * t(p1)**n)
    with np.errstate(all='ignore'): q = a * f * t(r(lat))**n; q0 = a * f * t(p0)**n; th = n * r(lon - 3); x, y = (700000 + q * np.sin(th)) / 1000, (6600000 + q0 - q * np.cos(th)) / 1000
    for o in R['om'].values():
        b = o['b']; k = (lon > b[0]) & (lon < b[2]) & (lat > b[1]) & (lat < b[3]); x = np.where(k, o['x'][0] * lon + o['x'][1] * lat + o['x'][2], x); y = np.where(k, o['y'][0] * lon + o['y'][1] * lat + o['y'][2], y)
    ok = (x > -20) & (x < 1300) & (y > 6000) & (y < 7180); return np.where(ok, x, np.nan), np.where(ok, y, np.nan)
def fond(com, groupe, fort, ids):
    """com : communes gardées ; groupe : à quel contour appartient chacune ; fort : regroupement dont la limite est tracée plus fort ; ids : position de chaque contour dans la liste des objets (-1 sinon)."""
    h, A = _contours(); rang = {c: i for i, c in enumerate(h['codes'])}; an = A['an'].astype(int); dA = np.r_[0, np.cumsum(an)]
    dp = np.r_[0, np.cumsum(A['com_n'])]; dr = np.r_[0, np.cumsum(A['poly_n'])]; dk = np.r_[0, np.cumsum(A['ring_n'])]; sx, sy, tx, ty = h['tr']
    pts = np.empty((len(A['ax']), 2), int)
    for i in range(len(an)): s = slice(dA[i], dA[i + 1]); pts[s, 0] = np.cumsum(A['ax'][s]); pts[s, 1] = np.cumsum(A['ay'][s])
    cote = {}; G = {}
    for c, g, f in zip(com, groupe, fort):
        i = rang.get(c)
        if i is None: continue
        L = G.setdefault(g, [])
        for p in range(dp[i], dp[i + 1]):
            P = []
            for r in range(dr[p], dr[p + 1]):
                a = [int(v) for v in A['ring_a'][dk[r]:dk[r + 1]]]; P.append(a)
                for v in a: cote.setdefault(v if v >= 0 else ~v, []).append((g, f))
            L.append(P)
    garde = {a for a, l in cote.items() if len(l) == 1 or l[0][0] != l[1][0]}; aire = lambda q: sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1])) / 2
    chemin = lambda a: [tuple(p) for p in (pts[dA[a]:dA[a + 1]] if a >= 0 else pts[dA[~a]:dA[~a + 1]][::-1])]
    seul = len(G) == sum(1 for c in com if c in rang)
    if not seul:
        for g, L in G.items():
            arcs = [a for P in L for r in P for a in r if (a if a >= 0 else ~a) in garde]; dep = {}
            for a in arcs: q = chemin(a); dep.setdefault(q[0], []).append((a, q[-1]))
            anneaux = []
            while dep:
                p0 = next(iter(dep)); p = p0; an_ = []
                while p in dep:
                    a, f = dep[p].pop(); an_.append(a)
                    if not dep[p]: del dep[p]
                    p = f
                    if p == p0: break
                anneaux.append(an_)
            q = [(an_, sum((chemin(a)[:-1] for a in an_), [])) for an_ in anneaux]; q = [(a, p, aire(p)) for a, p in q if len(p) > 2]
            if not q: G[g] = []; continue
            signe = math.copysign(1, max(q, key=lambda z: abs(z[2]))[2]); ext = [z for z in q if z[2] * signe > 0]; tr = [z for z in q if z[2] * signe < 0]; P = [[z[0]] for z in ext]
            for t in tr:
                x, y = t[1][0]; mieux = None
                for k, z in enumerate(ext):
                    d = False; p = z[1]
                    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
                        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: d = not d
                    if d and (mieux is None or abs(z[2]) < abs(ext[mieux][2])): mieux = k
                if mieux is not None: P[mieux].append(t[0])
            G[g] = P
    util = sorted({(a if a >= 0 else ~a) for L in G.values() for P in L for r in P for a in r}); num = {a: i for i, a in enumerate(util)}
    ax, ay, n = [], [], []
    for a in util: s = slice(dA[a], dA[a + 1]); ax.append(A['ax'][s]); ay.append(A['ay'][s]); n.append(an[a])
    tous = np.concatenate([pts[dA[a]:dA[a + 1]] for a in util]); x = (tous[:, 0] * sx + tx) / 1000; y = (tous[:, 1] * sy + ty) / 1000
    entier = len(com) > 30000; k = 1. if entier else min(1180 / max(1, x.max() - x.min()), 1000 / max(1, y.max() - y.min())); cx, cy = (600, 6578) if entier else ((x.max() + x.min()) / 2, (y.max() + y.min()) / 2)
    noms = [g for g in G if G[g]]; z = lambda a: num[a] if a >= 0 else ~num[~a]; surface = 0.
    for g in noms:
        for P in G[g]: surface += abs(aire(sum((chemin(a)[:-1] for a in P[0]), []))) * abs(sx * sy) / 1e6 * k * k
    blocs = dict(an=(n, 'uint16'), ax=(np.concatenate(ax), 'int16'), ay=(np.concatenate(ay), 'int16'), al=([1 if len(cote[a]) == 1 or cote[a][0][1] != cote[a][1][1] else 0 for a in util], 'uint8'), gid=([ids.get(g, -1) for g in noms], 'int32'), geo_n=([len(G[g]) for g in noms], 'uint16'), poly_n=([len(P) for g in noms for P in G[g]], 'uint16'), ring_n=([len(r) for g in noms for P in G[g] for r in P], 'uint16'), ring_a=([z(a) for g in noms for P in G[g] for r in P for a in r], 'int32'))
    place = lambda X, Y: ((np.asarray(X, float) - cx) * k + 600, (np.asarray(Y, float) - cy) * k + 6578)
    return blocs, [sx / 1000 * k, sy / 1000 * k, (tx / 1000 - cx) * k + 600, (ty / 1000 - cy) * k + 6578], 1 / k, surface, place
