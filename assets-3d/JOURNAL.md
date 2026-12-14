# Journal des assets 3D

Une entrée par étape Axx, la plus récente en haut : date, étape, résumé, triangles par collection et budget, poids du `.glb`, écarts.

## A01 · La pièce (2026-12-14)

- **Résumé** : dalle, parquet de 80 lames en quinconce, deux murs, ouverture de la fenêtre (x de 1,5 à 2,9, z de 0,9 à 2,2) et liseré lumineux. L'aperçu gagne un sol réfléchissant, jamais exporté.
- **Triangles** : `A01_PIECE` 3 636 / 6 000, dont 3 520 pour `sol_parquet`.
- **Poids** : `export/a01.glb` 341 656 octets (5 nœuds, 5 maillages, 3 matériaux, aucune texture).
- **Décisions de Loïc** : traçage de rayons activé pour tous les aperçus ; biseau des lames de 0,003 m, la règle 6 visant les meubles ; force du liseré de 0,1 au lieu de 2,0, pour garder l'orangé de la palette.
- **Écarts** : biseau taillé en bmesh, car le modificateur Bevel empêche un `.glb` identique à l'octet ; PNG variable de 1 niveau sur 255 d'un lancement à l'autre. Détails dans [le rapport](../docs/rapports/A01.md).

## A00 · Socle du pipeline Blender (2026-12-14)

- **Résumé** : conventions des assets, librairie `scripts/lib/` et scène d'essai qui prouve la chaîne script → `.blend` → aperçu PNG → `.glb` avec ses extras. Le site n'utilise pas cette scène.
- **Triangles** : `A00_ESSAI` 2 104 / 3 000.
- **Poids** : `export/a00.glb` 190 404 octets (23 nœuds, 22 maillages, 17 matériaux, aucune texture).
- **Écarts** : premier lancement sans nom de `.blend` ; nuancier sur deux rangées ; partie CAMERAS rangée dans `A00_ESSAI_CAMERAS`. Détails dans [le rapport](../docs/rapports/A00.md).
