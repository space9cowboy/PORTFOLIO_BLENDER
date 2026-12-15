# Assets 3D

Ce dossier contient les assets 3D du portfolio : scripts, exports `.glb` et aperçus PNG.
Les assets sont produits uniquement par des scripts Python (bpy), jamais à la main.

## Contenu

- [CONVENTIONS.md](CONVENTIONS.md) : règles propres aux assets (palette, matériaux, noms, collections, extras, budgets, aperçu, export). À lire avant d'écrire un script.
- [JOURNAL.md](JOURNAL.md) : une entrée par étape Axx, la plus récente en haut.
- `scripts/` : un script par étape (`aXX_nom.py`).
  - `a00_socle.py` : scène d'essai du pipeline ;
  - `a01_piece.py` : structure de la pièce (dalle, parquet, murs avec l'ouverture de la fenêtre, liseré).
  - `a02_pilier_fenetre.py` : pilier en briques dans l'angle du fond, fenêtre à 3 × 3 carreaux et son appui ; l'aperçu montre aussi la pièce d'A01, importée depuis `export/a01.glb`.
- `scripts/lib/` : librairie commune.
  - `palette.py` : couleurs et conversion sRGB vers linéaire ;
  - `materiaux.py` : un matériau partagé par clé de palette ;
  - `outils.py` : fichier `.blend`, collections, boîtes, extras, UV de bake, budget de triangles ; `biseauter` taille le biseau dans la géométrie (`bmesh.ops.bevel`, règle 19) puis recalcule `UVMap` avec `uv_a_plat`, et `aretes_vives` choisit les arêtes saillantes ;
  - `apercu.py` : rendu de l'aperçu PNG, sur un sol réfléchissant jamais exporté ; cadre une collection ou une liste de collections ;
  - `export.py` : export `.glb` ;
  - `lire_glb.py` : contrôle d'un `.glb` sans Blender.
- `export/` et `apercus/` : résultats versionnés.
- `blend/` : fichiers Blender, non versionnés, recréés par les scripts.

## Lancer un script

Toutes les commandes se lancent depuis la racine du dépôt. `BLENDER_BIN` donne le chemin de Blender 5.3.1.

**Premier lancement** (le `.blend` n'existe pas encore, par exemple après un clone) : sans nom de fichier, car Blender s'arrête avant le script si le fichier demandé est absent. Le script crée le `.blend`.

```bash
"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 --python assets-3d/scripts/a00_socle.py
```

**Lancements suivants** :

```bash
"$BLENDER_BIN" -b assets-3d/blend/a00_socle.blend --factory-startup --python-exit-code 1 --python assets-3d/scripts/a00_socle.py
```

Pour une autre étape, remplacer `a00_socle` par le nom de son script, par exemple `a01_piece`, dans les deux chemins.

## Contrôler un export

`lire_glb.py <fichier.glb> [noeud] [x y z]` affiche les nœuds, leurs extras et la boîte d'un nœud. Avec `x y z` (en mètres, Y vertical), il vérifie ses dimensions à 0,001 près. Sans nœud, il contrôle `test_dalle`, qui n'existe que dans `a00.glb`.

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a00.glb
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a01.glb mur_droit 3.7 2.58 0.1
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a02.glb mur_pilier 0.408 2.6 0.408
```

Pour la commande suivante, lancer `nvm use` avant :

```bash
npx @gltf-transform/cli inspect assets-3d/export/a00.glb
```
