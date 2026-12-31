# L'œil du designer, et la porte ouverte à tous

À lire à l'étape 5, puis avant de livrer. Le programme garantit le socle : contrastes, tailles, téléphone, clavier, version texte, réglages de confort, étiquettes qui ne passent pas sous les boutons. Il ne sait pas si la page a du caractère, ni si elle parle à la bonne personne. C'est le travail de l'IA.

## Avant de colorier : décider

Écrire quatre lignes, puis les relire en se demandant « aurais-je proposé la même chose pour un autre sujet ? ». Si oui, recommencer.

- **La matière du sujet** : ses objets, ses lieux, ses gestes, sa lumière. L'objet et les couleurs en sortent. Des ateliers se visitent le jour, mais se remarquent la nuit, à leurs fenêtres allumées : d'où des lanternes.
- **Le ton** : une personne qui parle, pas une administration ni une publicité.
- **La chose dont on se souviendra** : une seule. Tout le reste se fait discret.
- **Ce que l'on refuse** : les allures passe-partout (fond crème et titre à empattements, noir et vert fluo, dégradés violets, cartes identiques alignées, pictogrammes à la chaîne).

Au travail, une charte existe souvent : demander ses couleurs et son logo, les mettre dans `ambiance` et `logo`. Ne jamais en inventer.

## Regarder la planche : sept questions

1. **En une seconde**, sait-on de quoi il s'agit et où toucher ? Un seul appel principal, écrit avec un verbe.
2. **Le vide et le plein** : quelque chose est-il minuscule dans un grand espace, ou serré alors qu'il y a de la place ?
3. **L'objet**, réduit à dix pixels, se reconnaît-il encore ? Sinon, en choisir un à la silhouette plus simple.
4. **Les mots** : lire à voix haute tout ce qui est écrit en gras. Remplacer chaque mot par défaut par un mot du sujet (« Les familles » devient « Quelle eau ? »).
5. **La fiche** : apprend-elle quelque chose dès la première ligne, ou répète-t-elle le titre ?
6. **Le téléphone** : la même envie, ou une version au rabais ?
7. **Une chose à retirer** : laquelle ? La retirer.

Une image de la planche suffit. En cas de doute sur un détail, ouvrir la vue concernée dans `sortie/vues/`, pas les dix.

| Ce que l'on voit | Quoi changer dans la recette |
|---|---|
| Page fade | `ambiance` (une couleur franche pour `mer`), `police: affiche` ou `livre` |
| Tout se ressemble | donner `taille` ou `niveau`, ou un objet par famille |
| Trop de couleurs | moins de familles, ou des couleurs proches dans `familles` |
| Fourmilière | commencer par `familles` ou `temps`, ou un `territoire` plus petit |
| Trop vide | un fond plus détaillé (`fond: commune`), une vue `familles` en premier |
| On ne sait pas quoi faire | `depart` avec une question courte |
| On n'apprend rien | revoir l'ordre des indicateurs, écrire un `fait` plus concret |

## N'oublier personne

Une personne sur six dans le monde vit avec un handicap important, selon l’OMS. Beaucoup d'autres lisent peu, vite, en plein soleil ou sur un vieux téléphone. Ce qui aide les premières aide les autres.

**Déjà fait dans chaque page** : version texte complète (aussi quand le navigateur ne sait pas dessiner), tout au clavier, lecteur d'écran, arrêt des mouvements, texte agrandi, contraste renforcé, écoute quand une voix française est installée, tableau des nombres sous les graphiques, motifs qui doublent les couleurs.

**À faire par l'IA, parce que c'est une affaire de sens**
- **Écrire pour être compris du premier coup** : phrases de moins de vingt mots, un mot courant plutôt qu'un terme de métier, aucun sigle seul. Lire à une personne de dix ans dans sa tête.
- **Ne jamais compter sur la couleur, la position ou la forme** pour dire quelque chose : « les bouées rouges » devient « les plages en mer ».
- **Représenter tout le monde** : outre-mer, petits lieux, métiers, prénoms de toutes origines dans les exemples. Demander : qui, en ouvrant cette page, pourrait se sentir oublié ?
- **Donner un `alt` au logo**, et un titre clair à chaque vue.
- Garder les motifs quand `controler` signale des familles qui se confondent.

**Ce qu'il faut dire** : la page affiche « Accessibilité : non conforme », car seul un audit peut dire mieux. Un contrôle automatique ne trouve qu'une partie des obstacles. Pour une page qui comptera, proposer un essai de cinq minutes : débrancher la souris et chercher son propre cas ; puis la faire essayer par une personne concernée. Un service public a des obligations légales : le rappeler, et orienter vers un audit RGAA.
