# Journal des assets 3D

Une entrée par étape Axx, la plus récente en haut : date, étape, résumé, triangles par collection et budget, poids du `.glb`, écarts.

## A02 · Pilier et fenêtre (2026-12-15)

- **Résumé** : pilier en briques dans l'angle du fond (noyau couleur joint, 170 briques en saillie de 0,008 m sur 34 assises, chapeau), fenêtre à 3 × 3 carreaux dans l'ouverture d'A01 (cadre et croisillons d'un seul tenant, vitre émissive qui ne projette pas d'ombre) et appui. L'aperçu montre aussi la pièce d'A01, importée dans `APERCU_A01`. Règle 6 barrée, règle 19 (biseau en bmesh) ajoutée, règle 9 complétée ; fonction `biseauter` dans `lib/outils.py`.
- **Triangles** : `A02_PILIER_FENETRE` 2 768 / 8 000, dont 2 052 pour `mur_pilier`, 648 pour `mur_fenetre_cadre`, 66 pour `mur_fenetre_appui` et 2 pour `mur_fenetre_vitre`.
- **Poids** : `export/a02.glb` 204 992 octets (4 nœuds, 4 maillages, 4 matériaux, aucune texture).
- **Réglage mesuré** : émission de la vitre 0,4 (`#FFF8CB` rendu, contre `#FFF0D2` dans la palette).
- **Écarts** : faces plaquées contre les murs, le sol ou le noyau retirées ; `apercu()` accepte une liste de collections ; le soleil des aperçus (règle 9) vient de l'avant de la pièce, donc la tache des carreaux n'apparaît pas dans `a02.png` (prouvée par un essai hors du dépôt). Détails dans [le rapport](../docs/rapports/A02.md).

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
