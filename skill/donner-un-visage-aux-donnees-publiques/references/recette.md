# La recette, en une page

Un fichier `recette.yaml`. Mettre entre guillemets tout texte qui contient `: ` ou commence par `{`. Dans le SQL (DuckDB), tables disponibles : chaque source prise, `communes` (code, nom, dep, dep_nom, reg, reg_nom, epci, epci_nom, pop, km2, densite, lat, lon), puis `unites` et `resultats` (id, nom, k, v, t, rang, n, sc, niveau, une) pour les textes.

```yaml
titre: Premier plongeon                # court ; dit une envie, pas un thème
accroche: "{=select count(*) from unites} endroits où se baigner en France."
pour: Une famille qui cherche où aller cet été
ressentir: L'envie de plonger, en confiance
jamais: [Aucune plage classée derrière une autre.]          # affiché dans la page

unite:                                 # ce que chaque objet représente
  objet: site de baignade
  objets: sites de baignade
  sql: select id, nom, lat, lon, famille from ma_source
# ou simplement  unite: commune | epci | departement | region
territoire: france                     # metropole | dep:37 | reg:24,53 | epci:<siren>
familles:                              # 1 à 9 ; couleur, objet, motif facultatifs
  mer: {nom: En mer, dit: Plages et criques}
sources:                               # clé = nom donné à « prendre »
  ma_source: {nom: "Producteur, nom du jeu", page: "https://…", date: "2025"}
tables:                                # facultatif, calculs intermédiaires
  q: "select …"
indicateurs:                           # dans l'ordre d'affichage
  qualite: {titre: La qualité de l'eau, fait: "eau de {t} qualité", source: ma_source, sql: "select id, v, t from …"}
socle: {demain: ["d_*"], vie: [f_equip]}   # indicateurs communaux déjà prêts, rangés par famille
```

**Colonnes de `unite.sql`** : `id`, `nom` obligatoires. Position : `lat`+`lon`, ou `commune` (code Insee, qui donne aussi le sous-titre « Commune, Département »). Facultatif : `famille`, `lieu` (autre sous-titre), `taille` (nombre → 5 grandeurs) ou `niveau` (1 à 5), `an` (vue temps), `ech` (vue échelle), `groupe` (voisins).

**Un indicateur** rend `id` et `v` (nombre), et/ou `t` (texte court). Pour un taux : `k` et `n`, avec `par: 100` (ou 1000) ; la prudence statistique est automatique. Dans `fait` : `{v}` valeur, `{t}` texte, `{an}` année, `{un}`/`{une}` pour écrire « un » en lettres, `{s}` `{x}` pluriel. Options : `regle`, `dec` (décimales), `poids` (1 par défaut), `famille`, `scene`.

**Où chacun se distingue** (le principe d'Au beau fixe) : ajouter `portees` à l'indicateur. F tout le territoire, R région, D département ; pour les communes aussi S (même taille), E (intercommunalité), T (même taille dans le département). `sens: bas` si moins c'est mieux. `rare: true` pour un fait que peu partagent. La page met en avant le plus fort, en variant entre voisins. Sans `portees`, la page montre simplement les faits. `tout_dire: true` montre aussi les valeurs ordinaires (indispensable si la page aide à décider).

**L'allure**
- `ambiance` : soleil, large, foret, brique, givre (claires), nuit, craie (sombres). Ou `{base: large, mer: "#…", terre: "#…", encre: "#…", accent: "#…"}` ; les contrastes se règlent seuls.
- `police` : ronde, affiche, livre, claire.
- `objet` : montgolfiere, lanterne, arbre, pousse, phare, eolienne, voilier, poisson, oiseau, livre, maison, ampoule, goutte, bouee, parasol, etoile, fanion, note, bougie, bulle, pomme, crayon, cloche, punaise, rond. Ou un dessin à soi, dans un carré de 100, pied en bas : `{corps: "M50 5…Z", avant: "<rect …/>", apres: "…", mvt: pousse}` (`{c}` couleur, `{e}` encre, `{j}` accent). Un objet par famille est possible.
- `mouvement` : flotte, pousse, nage, danse, brille, pose. Garder les motifs : ils remplacent la couleur pour qui la distingue mal (`motifs: false` seulement si chaque famille a son objet).
- `ouverture` : est, ouest, nord, sud, centre, temps. Choisir celle qui a un sens (la marée vient de l'ouest).
- `scene` (petit dessin animé d'un indicateur) : ronde, ballon, urne, coeur, livre, ecran, chapiteau, rideau, soleil, eolienne, velo, route, arbres, eau, potager, maisons, berceau, usine, outil, sommet, immeuble, vitrine, amis, chemin, gateau, nuit, planete, cascade, fontaine, grotte, volcan, plage, table, cloche, rouages, dolmen, lettres, chevalet, clap.

**Les façons de voir** : `vues: [carte, familles, {temps: {titre: …}}, {echelle: {par: <indicateur>, titre: …, unite: €, log: false}}]`. Les mêmes objets se rangent autrement. Sans position, pas de carte : commencer par `temps` ou `familles`.

**Au travail** : `logo: {fichier: logo.svg, alt: Nom de l'organisation}`, et les couleurs de la charte dans `ambiance`. `rangs: true` affiche les places (« dans les dix de tête ») ; sinon la page dit seulement où cela se remarque.

**Partir de soi** : `depart: {titre: Partir de sa commune, question: "Quelle commune ?", sous: …, objet: Une commune, exemple: Amboise, annee: Une année, bouton: Voir}`. La page s'éclaire à partir de la réponse, qui ne quitte pas l'appareil. `annee` seulement avec une `serie`.

**Année par année** : `serie: {titre, sql: "select id, an, v …", phrase: "{v0} en {a0}, {v1} en {a1}. Le sommet : {max} en {amax}.", source, lisse: 10}`. `{ecart}` existe aussi ; `plus:` et `moins:` remplacent la phrase selon le sens. Commence à l'année choisie.

**La visite** : 3 à 6 écrans. `visite: [{titre: …, texte: "{=select …} ateliers…", vue: carte, familles: [mer], montre: "select id … limit 6"}]`. Une idée par écran, une phrase, un chiffre au plus.

**Les mots** : `mots: {familles: Quelle eau, taille: …, chercher: …, meme: …, aussi: …, porter: …}`, `niveaux: [5 mots]`, `phrase: "{nom}{lieu} : {fait}.{rang}"` (la phrase à copier), `limites: […]`, `methode: […]`, `mots_interdits: […]`, `adresse: "https://…"` (active l'aperçu cliquable sur les réseaux).
