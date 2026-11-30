# Fiches recettes

Chaque fichier `.txt` contient des recettes. `python3 recettes.py` les vérifie et produit `data/recettes.json` (appelé automatiquement par `build.py`).

```
=== identifiant_unique
nom: Nom affiché
origine: Pays
repas: dejeuner, diner, souper
niveau: facile | moyen | complexe
temps: préparation + cuisson + attente      (minutes)
portions: 4
equip: four, robot                          (facultatif)
tags: restes, congel, avance                (facultatif)
desc: Une phrase.
- ingredient quantité | {1} tasse~ (140 g) de farine tout usage
- ?ingredient quantité | texte, pour garnir (le « ? » = facultatif)
1. Étape. [ingredient] insère la quantité, [ingredient:½] la moitié.
note: Conseil.
```

- `ingredient` : un identifiant de `data/ing.json`; la quantité est dans l'unité de prix (g, ml ou unité).
- `{n}` : nombre ajusté aux portions; `~` ajoute « s » à partir de 2, `~x` ajoute « x ».
- Une mesure entre parenthèses après une quantité, ex. `(140 g)`, est recalculée; après boîte, sac, paquet, etc., elle reste fixe.
- `avance` : se prépare d'avance (compte comme rapide pour le déjeuner et le dîner).
- Chaque ingrédient doit être utilisé au moins une fois dans les étapes.
