---
name: donner-un-visage-aux-donnees-publiques
description: Transforme n'importe quelles données ouvertes (communes, entreprises, prix, santé, culture, écoles, prénoms, nature…) en une page vivante, belle et vérifiée, à partir d'une simple envie ou d'un besoin professionnel. Utiliser dès que quelqu'un parle d'open data, de data.gouv, d'Insee, de Sirene, de carte interactive, de données publiques à raconter, à comparer ou à montrer, veut « faire parler des chiffres », refaire un outil comme « Au beau fixe », ou montrer la valeur des données de son organisation, même sans savoir quelles données existent.
---

# Donner un visage aux données publiques

Les données publiques appartiennent à tout le monde, et presque personne ne s'en sert. Cette méthode part d'une personne et de son besoin, trouve les données qui lui répondent, et leur donne un visage : un objet, un mouvement, une histoire vraie.

**Partage du travail.** L'IA fait trois choses que nul programme ne fait : comprendre l'intention, trouver l'idée, écrire les mots. Tout le reste (chercher, télécharger, calculer, choisir, dessiner, contrôler, publier) est confié à `scripts/atelier.py`, qui ne coûte presque rien. Écrire du code de page ou de calcul à la main serait plus long, plus cher et moins sûr.

## Avant tout : pour qui ?

Commencer par cette seule question, sans parler de données :

> Cette page, c'est pour soi, par curiosité, ou pour un usage professionnel ?

- **Pour soi** : partir de sa vie. Un lieu, une année, un prénom, un métier, une habitude, une question d'enfant. C'est ce qui rend les données familières.
- **Usage professionnel** : partir d'une situation. Qui ouvre la page, à quel moment, et que fait cette personne juste après ?

Puis deux questions au plus, avec une proposition à chaque fois : **que doit-on ressentir ou comprendre en dix secondes ?** et **qu'est-ce qui ne doit surtout pas arriver ?** Au travail, demander aussi s'il existe une charte (couleurs, logo). « Je ne sais pas » est une bonne réponse : proposer. Si l'intention reste floue, lire `references/intention.md` ; il aide à la faire naître, par profil et par besoin.

Si le premier message répond déjà à tout cela, ne rien redemander.

## Les dix étapes

| | Ce qui avance | Ce que fait l'IA | Commande |
|---|---|---|---|
| 1 | **L'intention** | pour qui, quoi ressentir, jamais quoi | |
| 2 | **Le gisement** | chercher ce qui existe vraiment | `chercher`, `socle`, `prendre`, `voir` |
| 3 | **L'idée** | proposer trois directions vraiment différentes, trois lignes chacune | |
| 4 | **Le premier jet** | écrire `recette.yaml`, montrer une vraie page | `essayer`, `fabriquer`, `montrer` |
| 5 | **Le visage** | regarder en designer : objet, couleurs, mots, une chose à retirer | mêmes commandes |
| 6 | **Partir de soi** | un accueil d'une ou deux questions (`depart`) | |
| 7 | **L'ampleur** | plus de lieux, d'années ou de sources | `prendre` |
| 8 | **Le sens** | visite racontée, évolution dans le temps, limites dites | |
| 9 | **La confiance** | chiffres, finition, accessibilité, sous-entendus, puis publier | `controler`, `transmettre` |
| 10 | **Et nos données ?** | partager, puis regarder celles de l'organisation | `miroir` |

Trois arrêts avec la personne suffisent : après 3 (elle choisit l'idée), après 4 (elle voit une vraie page, même imparfaite), après 8. Regrouper les autres. Montrer tôt vaut mieux qu'expliquer : une intention se précise devant une page, pas devant un plan.

Une direction tient en trois lignes : l'angle (ce que la page dit), l'objet qui porte le sens (une bouée pour des baignades, une lanterne pour des ateliers) et le geste (ce que la main fait et qui surprend). Trois variantes de couleur ne sont pas trois directions.

## Faire

```
pip install duckdb pandas pyarrow pyyaml numpy openpyxl pillow playwright && playwright install chromium
python scripts/atelier.py            # la liste des commandes
```

Travailler dans un dossier neuf par sujet. Lire `references/recette.md` avant d'écrire la recette : c'est la seule fiche toujours utile. Pour les données, `references/sources.md` donne des points de départ vérifiés, dont l'économie et les entreprises.

La recette fait 30 à 55 lignes et contient tout : l'intention, les sources, les calculs en SQL, les phrases, l'allure. Pour changer quelque chose, modifier les lignes concernées, jamais tout réécrire.

Refaire « Au beau fixe » : `references/exemples/au-beau-fixe.yaml`. Autres recettes complètes et essayées au même endroit ; en lire une seule, la plus proche du sujet.

## Soigner, pour tout le monde

Une page juste mais quelconque ne sera pas regardée, et une page belle que certains ne peuvent pas lire n'est pas réussie. À l'étape 5, lire `references/finition.md` et passer la planche aux sept questions du designer. Corriger, regarder une seconde fois, s'arrêter là.

Le programme s'occupe du reste, sans qu'on le demande : version texte complète, clavier, lecteur d'écran, confort de lecture (mouvement, taille, contraste, écoute), téléphone, impression. `controler` regarde une dizaine d'écrans et refuse les textes trop petits, les débordements, les étiquettes cachées, les couleurs que certains confondent, les sigles et les phrases trop longues. L'IA garde ce qu'aucun contrôle ne voit : le caractère de la page, la clarté des mots, et la question « qui pourrait se sentir oublié ? ».

## Dépenser peu

- Ne jamais ouvrir `scripts/` ni `assets/` : ce sont des milliers de lignes qui n'apprennent rien sur le sujet.
- `montrer` fabrique une seule image avec tous les écrans. La regarder une fois par série de changements.
- Les commandes répondent court. Si une réponse suffit, ne pas la recopier ni relancer pour vérifier.
- `bilan` donne une estimation de ce qui a été dépensé.

## Les règles qui font la confiance

- **Aucun nombre tapé à la main.** Dans un texte, écrire `{=select count(*) from unites}` : le programme calcule. Un seul chiffre faux ruine tout le reste.
- **Rapprocher un total d'un chiffre officiel publié** avant de croire à sa lecture d'un fichier. Un code « 1 » ne veut dire « excellent » que si le compte tombe juste.
- **Dire d'où ça vient et de quand.** Vérifier aussi qu'une édition plus récente n'existe pas chez le producteur.
- **Pour décider, tout dire.** Une page qui aide à choisir met `tout_dire: true` : les valeurs ordinaires y figurent aussi, pas seulement les atouts.
- **Pas de compétition par défaut.** La page dit où quelque chose « se remarque », sans rang ni podium. `rangs: true` les affiche, seulement si la personne en a besoin pour décider. Pas de bas de classement, pas de donnée sur une personne privée.
- **Relire les sous-entendus** avant de publier, avec `references/pieges.md` : un nom, une couleur ou un symbole peut dire autre chose que prévu.

## Les données de l'organisation

Une page réussie donne envie de regarder ses propres fichiers. C'est le bon moment, et souvent le vrai bénéfice : les données internes sont aussi des trésors, à condition d'en prendre soin. Le proposer une fois, à l'étape 10.

`miroir <fichier>` dit ce qu'un fichier peut déjà raconter, puis trois gestes au plus qui le feraient parler. Rester encourageant : personne ne tient mieux ses données parce qu'on lui a fait honte.

Prudence : un fichier confié à une IA en ligne a déjà quitté l'organisation. Demander avant tout s'il contient des données personnelles, sensibles ou confidentielles. Si oui ou dans le doute, donner la commande à la personne pour qu'elle la lance elle-même sur son poste. Les commandes masquent d'office les valeurs d'un fichier local ; n'ajouter `--valeurs` qu'après un accord clair. Une page faite avec des données internes ne se publie pas.

## Finir

`transmettre` prépare un dossier complet : la page, la recette, les données, la mise à jour mensuelle sans IA, et une petite skill propre au sujet, pour que la suite se fasse avec quelqu'un d'autre ou une autre IA. Donner la page d'abord, en une phrase. Dire franchement ce qui n'a pas été vérifié.
