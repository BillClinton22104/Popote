# Popote

Application web de planification de repas selon les **prix réels** des épiceries.

- `index.html` : l'application (source). La version publiée, avec les prix intégrés, est `docs/index.html`.
- `collecteur-navigateur.js` : le collecteur de prix. Il contient la liste des 90 ingrédients de référence et les règles qui les relient aux bons produits.
- `robot/collecter.mjs` : le robot. Il ouvre chaque site d'épicerie dans un navigateur, choisit la succursale et relève les prix.
- `nettoyer.py` : il vérifie les prix relevés (filtres, prix unitaires) et produit `data/releve.json`.
- `build.py` : il intègre le relevé dans l'app (`docs/index.html`).
- `.github/workflows/prix.yml` : il lance le robot automatiquement **chaque jeudi matin**.

## Mise en ligne (à faire une seule fois)

1. **Créer un compte GitHub** sur github.com (gratuit).
2. **Créer un dépôt** : bouton « New repository », nom `popote`, visibilité **Public** (obligatoire pour l'hébergement gratuit GitHub Pages).
3. **Déposer les fichiers** : « Add file » → « Upload files », glisser tout le contenu du dossier `popote` (y compris le dossier `.github`), puis « Commit changes ».
4. **Activer le site** : Settings → Pages → Source « Deploy from a branch », branche `main`, dossier `/docs` → Save. Le lien de l'app apparaît après une minute : `https://<ton-nom>.github.io/popote/`.
5. **Lancer un premier relevé** : onglet Actions → « Relevé des prix » → « Run workflow ». Ensuite, il roule tout seul chaque jeudi.

## Ce qui peut arriver

- Le robot **ne contourne aucune protection anti-robot**. Si un site le bloque, il s'arrête pour ce site et garde les prix du relevé précédent pour les ingrédients manquants. Le fichier `data/meta.json` indique ce qui a été relevé.
- Si un site bloque de façon répétée, il faudra passer, pour cette bannière, par un fournisseur de données de prix.
- Les prix sont ceux affichés en ligne pour les succursales choisies. Ils peuvent différer légèrement en magasin.
- Avant un lancement public, faire vérifier les conditions d'utilisation des sites des épiceries.
