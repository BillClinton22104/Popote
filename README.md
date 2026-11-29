# Popote

Application web de planification de repas selon les **prix réels** des épiceries.

- `index.html` : l'application (source). La version publiée, avec les prix intégrés, est `docs/index.html`.
- `collecteur-navigateur.js` : le collecteur de prix. Il contient la liste des 90 ingrédients de référence et les règles qui les relient aux bons produits.
- `robot/collecter.mjs` : le robot. Il ouvre chaque site d'épicerie dans un navigateur, choisit la succursale et relève les prix.
- `nettoyer.py` : il vérifie les prix relevés (filtres, prix unitaires) et produit `data/releve.json`.
- `build.py` : il intègre le relevé dans l'app (`docs/index.html`).
- `.github/workflows/prix.yml` : essai du robot sur un serveur GitHub, à la main seulement (Maxi et Walmart bloquent les serveurs).
- Le relevé hebdomadaire est fait chaque jeudi par une tâche programmée Claude, dans le navigateur de l'ordinateur ; elle publie ensuite les prix ici.

## Mise en ligne (à faire une seule fois)

1. **Créer un compte GitHub** sur github.com (gratuit).
2. **Créer un dépôt** : bouton « New repository », nom `popote`, visibilité **Public** (obligatoire pour l'hébergement gratuit GitHub Pages).
3. **Déposer les fichiers** : « Add file » → « Upload files », glisser tout le contenu du dossier `popote` (y compris le dossier `.github`), puis « Commit changes ».
4. **Activer le site** : Settings → Pages → Source « Deploy from a branch », branche `main`, dossier `/docs` → Save. Le lien de l'app apparaît après une minute : `https://<ton-nom>.github.io/popote/`.
5. Les prix sont mis à jour chaque jeudi par la tâche programmée Claude, qui publie un commit « Relevé des prix du … ».

## Robot sur ton ordinateur (Windows)

Les sites de Maxi et de Walmart bloquent les serveurs. Le robot peut donc rouler sur ton ordinateur, avec ta connexion Internet.

1. Installer **Node.js** (version LTS) depuis nodejs.org. À faire une seule fois.
2. Dans le dossier `popote\robot`, double-cliquer sur **`lancer-robot.cmd`**.
3. Le robot ouvre Microsoft Edge et relève les trois épiceries en même temps, en 25 à 30 minutes. Le bilan s'affiche à la fin et est enregistré dans `data\meta.json`.

## Ce qui peut arriver

- Le robot **ne contourne aucune protection anti-robot**. Si un site le bloque, il s'arrête pour ce site et garde les prix du relevé précédent pour les ingrédients manquants. Le fichier `data/meta.json` indique ce qui a été relevé.
- Si un site bloque de façon répétée, il faudra passer, pour cette bannière, par un fournisseur de données de prix.
- Les prix sont ceux affichés en ligne pour les succursales choisies. Ils peuvent différer légèrement en magasin.
- Avant un lancement public, faire vérifier les conditions d'utilisation des sites des épiceries.
