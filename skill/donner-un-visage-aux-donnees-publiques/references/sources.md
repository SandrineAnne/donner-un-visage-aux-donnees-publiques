# Points de départ vérifiés

Identifiants data.gouv.fr contrôlés le 31 décembre 2026 : `prendre <identifiant>` liste les fichiers, puis `prendre <fichier> <nom>`. Pour le reste, `chercher`. Un jeu marqué ★ dépasse 300 Mo : ajouter `--colonnes=…` et `--ou="…"`.

**Déjà prêt, sans rien télécharger de lourd** : `socle` (134 indicateurs par commune, France entière, 56 sources : associations, sport, votes, santé, écoles, culture, énergie, eau, nature, population, emploi, mémoire, trésors). Vient du dépôt public au-beau-fixe.

**Entreprises et économie**
- `5b7ffc618b4c4169d30727e0` ★ Sirene : tous les établissements, privés et publics (activité, commune, date, effectif)
- `667ebdd4547ab9bd6e4682d3` ★ Annuaire des entreprises : labels et certifications
- `608c055b35eb4e6ee20eb325` ★ marchés publics attribués : acheteur, titulaire, objet, montant
- `63cb2e29b22886911440440d` ratios financiers des entreprises qui publient leurs comptes
- `559395f1c751df0f51a453b9` Bodacc : créations, ventes, procédures (à manier avec tact)
- `66fde00a0d497789e7436d9f` entreprises du patrimoine vivant : savoir-faire, visites
- `62bd63b70ff1edf452b83a6b` entreprises reconnues pour la rénovation énergétique
- `5cc1b94a634f4165e96436c1` ★ ventes immobilières géolocalisées, `6751be987c09f4be821c6934` loyers d'annonce
- `6407d088d4e23dc662022e2c` prix des carburants, station par station

**Vivre** : `57fce28ac751df0e4079df72` baignades · `5cf8d9ed8b4c4110294c841d` ★ eau du robinet · `53699ebba3a729239d205f4f` équipements sportifs · `53698f4ca3a729239d2036df` accidents de la route · `58e53811c751df03df38f42d` ★ associations · `6481e741d4cf002ec0efec9d` ★ élections · `6b18ff0f2eb35fe00e8c7680` ★ Insee, dossier complet
**Apprendre, se cultiver** : `5889d03fa3a72974cbf0d5b1` écoles et établissements · `5f90f5c978b32276bad5f959` formations Parcoursup · `61777ddaa9101d073e5506cd` lieux culturels · `62cf95993d99f22480f49334` festivals · `5af120e5b595087cfabcde81` monuments historiques
**Bouger, produire, manger** : `5448d3e0c751df01f85d0572` ★ bornes de recharge · `5e8ee97c16601da4ee24ffb7` ★ covoiturage · `61a6250d8660681353681fa8` ★ agriculture biologique · `53698ecca3a729239d203579` AOC et AOP · `66a215a463a9da4fb801b8cf` projets du Fonds vert
**Ailleurs que sur data.gouv.fr** : Insee (prénoms, population : `https://www.insee.fr/fr/statistiques/fichier/…`), Wikidata, sites open data des villes et régions. `prendre` accepte toute adresse https directe.

## Avant de croire un fichier

- L'édition déposée sur data.gouv.fr est parfois ancienne : ouvrir la page du producteur.
- Lire ce que mesure la donnée. Des naissances ne sont pas des habitants vivants ; une annonce de loyer n'est pas un bail.
- Un code se vérifie : compter, puis comparer à un total publié.
- Une case vide veut souvent dire « non renseigné », rarement zéro.
- Une donnée d'entreprise individuelle peut désigner une personne : ne montrer que ce qu'elle publie elle-même pour son activité.
- La licence figure dans la réponse de `prendre`. Citer le producteur, toujours.
