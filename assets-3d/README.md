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
  - `a03_bureau_chaise.py` : bureau blanc et son caisson à 5 tiroirs (les 2 du haut s'ouvrent, objets enfants du bureau, extra `pf_course`), chaise ergonomique dont l'assise pivote, points de caméra `cam_experience` et `cam_cv` et leurs cibles `cible_experience` et `cible_cv` ; l'aperçu montre aussi A01 et A02, importés depuis `export/a01.glb` et `export/a02.glb`.
  - `a04_poste_informatique.py` : écran incurvé cliquable `obj_ecran` (5 fenêtres en relief, pied, bandeau LED) et décor du bureau (tapis, clavier, souris, horloge, pot à crayons, livres), point de caméra `cam_skills` et sa cible `cible_skills` ; l'aperçu montre aussi A01, A02 et A03.
  - `a05_objets_bureau.py` : objets cliquables posés sur le bureau : lampe-lanterne `obj_lampe` (section `lamp`, sans point de caméra, règle 23), mug `obj_mug` (section `contact`) et carnet de croquis ouvert `obj_carnet` (section `drawing`), dont la page `obj_carnet_page` est un objet enfant qui tourne autour de la reliure (`pf_anim = "page"`, règle 22) ; points de caméra `cam_contact` et `cam_drawing` et leurs cibles ; l'aperçu montre aussi A01 à A04. Fonctions propres au script : `tube` (tube ouvert le long d'un chemin, pour les anses) et `relief` (dessin en relief, dessus nettoyé puis flancs le long du contour) ; `ruban` et `union` (union de traits par une triangulation de Delaunay contrainte, sans recouvrement), écrites pour A05, sont dans la librairie depuis A07.
  - `a06_tableau_blanc.py` : tableau blanc cliquable `obj_tableau_blanc` (section `about`) sur le mur gauche, au-dessus du bureau : cadre et rebord chromés, surface blanche, 3 feutres et une brosse sur le rebord ; son écriture `obj_tableau_blanc_ecriture`, objet enfant d'une seule primitive (`pf_anim = "ecriture"`, règle 24), dont les triangles sont rangés dans l'ordre du tracé (titre, soulignement, 3 lignes cochées, pyramide et ses séparations) ; point de caméra `cam_about` et sa cible ; l'aperçu montre aussi A01 à A05. Fonctions propres au script : `traits` (liste ordonnée des traits), `triangles_ruban` (ruban plat en onglet, chaque triangle ayant une arête commune avec le précédent) et `verifier_ecriture` (marges, recouvrements, jeux entre traits) ; `ordonner`, écrite pour A06, est dans la librairie depuis A07.
  - `a07_tableau_liege.py` : tableau de liège cliquable `obj_tableau_liege` (section `projects`) sur le mur droit, entre le pilier et la fenêtre : cadre en noyer biseauté, liège en `parquet` semé de 60 grains plats tirés avec une graine fixe ; deux fiches punaisées, objets enfants que le site décroche (`pf_anim = "fiche"`, règle 25), inclinées par la rotation de l'objet : `obj_tableau_liege_fiche_1` (barres et courbe à flèche) et `obj_tableau_liege_fiche_2` (fenêtre de navigateur et pièce en isométrique), chacune avec un titre et 3 lignes en vagues et une punaise ; point de caméra `cam_projects` et sa cible ; l'aperçu montre aussi A01 à A06. Fonctions propres au script : `grains`, `catmull_rom` (courbe lisse par des points), `vague`, `plat` (traits plats réunis par `union`, nettoyés, sans flancs), `punaise` et `verifier_fiche` (marges, jeu entre couleurs, rien sous la punaise).
  - `a08_bibliotheque.py` : bibliothèque colonne cliquable `mob_bibliotheque` (section `education`) contre le mur gauche, à gauche du bureau : meuble en noyer à 5 niches, livres fixes debout et couchés, 4 dictionnaires en série, deux vases, réveil à cloches sur 17 h 30 et bougie allumée, réunis en un seul maillage ; 4 livres-diplômes `mob_bibliotheque_livre_1` à `mob_bibliotheque_livre_4`, objets enfants fermés que le site fait sortir (`pf_anim = "livre"`, `pf_course`, règle 26), avec deux filets et un sceau sur le dos ; point de caméra `cam_education` et sa cible ; l'aperçu montre aussi A01 à A07. Fonctions propres au script : `structure` (montants, tablettes, fond et plinthe en cellules), `pied` (pied incliné posé à plat), `plat_x` (union plate dans un plan x, pour les aiguilles), `bande`, `disque_plat` et `verifier_livres` ; `livre` et `tour`, écrites pour A08, sont dans la librairie depuis A09.
  - `a09_etagere_flottante.py` : étagère flottante `deco_etagere` (décor, `pf_asset = "A09"` seulement) sur le mur gauche, entre l'écran et le tableau blanc, en un seul objet de 5 primitives : planche en noyer biseautée, trait de LED dessous, 5 livres debout et 3 couchés (faits avec `livre`), vase noir creux (fait avec `tour`), pothos à gauche (pot et terre faits avec `tour`, 4 tiges en tubes le long de courbes de Catmull-Rom, feuilles en cœur fermées et pliées, une touffe au-dessus du pot) ; l'aperçu montre aussi A01 à A08. Les feuilles qui toucheraient la planche, la LED, le pot, les livres, le mur ou une autre feuille sont tournées (variantes fixes), jamais tirées au hasard. Fonctions propres au script : `planche`, `trait_led`, `vase`, `pot`, `tube`, `feuille`, `pothos` et `verifier_placement` ; `couvrir`, écrite pour A09, est dans la librairie depuis A10, et `catmull_rom` depuis A11.
  - `a10_meuble_vinyles.py` : meuble bas à vinyles cliquable `mob_meuble_vinyles` (section `music`) contre le mur droit, sous la fenêtre (décalé de 0,75 m vers la gauche depuis A11 : `DECALAGE_X` déplace le meuble, son disque, ses points de caméra et ses zones de contrôle, sans toucher à la géométrie), en un seul maillage de 5 primitives : meuble en noyer à 4 niches (montants, tablette basse, dessus, fond, plinthe en retrait, en cellules), 59 pochettes de vinyles dans les niches 1, 2 et 4 (listes fixes d'épaisseurs, de couleurs et de retraits, parcourues en boucle), dont 3 sont des objets enfants à part, une par morceau (`pf_anim = "pochette"`, règle 42 : rainy-forest, cat-caffe et morning-rain), 4 livres debout et 3 couchés dans la niche 3 (faits avec `livre`), enceinte et ses deux haut-parleurs, platine (pieds, caisson, plateau de 48 côtés, axe, colonne, bras fixe, contrepoids, tête de lecture, bouton) et support en noyer, vide, à droite de la platine (`mob_meuble_vinyles_pose`, `pf_pose = "platine"`, dit où poser une pochette) ; disque `mob_meuble_vinyles_disque`, objet enfant fermé, que le site fait tourner (`pf_anim = "rotation"`, règle 27), avec une étiquette coupée par une bande vide qui rend la rotation visible ; point de caméra `cam_music` et sa cible ; l'aperçu montre aussi A01 à A09. Fonctions propres au script : `biseautee` (`couvrir` puis `ordonner`), `structure`, `pochettes`, `livres`, `enceinte`, `matrice_axe`, `rond`, `platine`, `support`, `pochettes_mobiles`, `meuble`, `etiquette`, `disque`, `ferme` et `verifier_placement`.
  - `a11_musique_sport.py` : coin musique et sport, à droite du meuble à vinyles, contre le mur du fond. `obj_guitares` (section `music`, `pf_vue = "guitares"`, règle 31) réunit en un seul maillage de 5 primitives un porte-guitare au sol en `ecran` (longerons, berceaux, butoirs, montants, tube d'appui, ergots) et trois instruments tournés vers la pièce, penchés de 10° vers le mur (bâtis dans un repère de travail, puis portés dans la pièce par `COIN`) : guitare acoustique en `noyer` à table `parquet`, guitare électrique en `parquet` à plaque `ecran`, basse 5 cordes en `ecran` ; les cordes de l'acoustique sont un objet enfant, `obj_guitares_cordes`, que le site fait vibrer (`pf_anim = "cordes"`, règle 28). `obj_raquette` (section `tennis`) est accrochée au mur du fond, au-dessus des guitares, et se balance au clic (`pf_anim = "balance"`, règle 38). `obj_ballon` (section `basket`) est posé devant le porte-guitare et rebondit (`pf_anim = "rebond"`, `pf_course`, règle 30). Points de caméra `cam_guitares`, `cam_tennis`, `cam_basket` et leurs cibles ; l'aperçu montre aussi A01 à A10. Fonctions propres au script : `contour_ferme`, `contour_ferme_demi`, `contour_symetrique`, `sens_direct`, `prisme`, `bloc`, `loft`, `tige`, `disque_plat`, `decaler`, `couper`, `matrice_pose`, `x0_instrument`, `corps`, `reperes`, `cordes_fixes`, `mecanique`, `acoustique`, `electrique`, `basse`, `porte_guitare`, `guitares`, `cordes_acoustique`, `raquette_maillage`, `raquette`, `ballon` et `verifier_placement`.
  - `a12_decor.py` : décor de la pièce, neuf objets sans interaction dans `A12_DECOR` (DECOR), avec `pf_asset = "A12"` seulement : `deco_tapis` (tapis au milieu de la pièce, devant la chaise, cadre plat en `accent`), `deco_plante_sol` (grande plante à larges feuilles ovales, dans l'angle avant gauche : pot, terre, 3 tiges en tubes le long de courbes de Catmull-Rom, 25 feuilles), `deco_plante_meuble` (sansevière à 9 lames) et `deco_lampe` (lampe champignon, dessous du chapeau en `led`) sur le meuble à vinyles, `deco_vase_beige` sur la bibliothèque, `deco_vase_orange` (vase, 7 tiges sèches et leurs épis) sur l'appui de fenêtre, `deco_robot` (petit robot générique) sur l'enceinte, `deco_plante_grasse` (rosette de 20 feuilles) sur le bureau et `deco_ampli` (petit ampli au sol, devant la basse, entre le tapis et le porte-guitare, ajouté par Loïc). Les feuilles sont de petits volumes fermés ; une feuille qui traverserait une autre feuille, une tige, le pot ou un objet de la pièce (lu dans `a01.glb` à `a11.glb`) essaie une liste fixe de variantes. Après l'export, le script affiche le compte de la règle 32 (appels de dessin après regroupement du décor fixe), relu dans `a01.glb` à `a12.glb`. L'aperçu montre aussi A01 à A11. Fonctions propres au script : `triangles_glb`, `arbre_contexte`, `vers_bmesh`, `morceau_bm`, `arbre`, `touche`, `decaler`, `feuille` (feuille ou lame à nervure courbe, pliée, épaisse de 1 mm), `Tige`, `tube`, `placer` (variantes fixes), `tapis`, `pot`, `plante_sol`, `rosette`, `plante_meuble`, `plante_grasse`, `lampe`, `vase_beige`, `vase_orange`, `miroir`, `robot`, `ampli`, `verifier_placement` et `compte_regle_32`.
  - `a13_easter_egg.py` : easter egg QA, cinq bugs cachés dans `A13_EASTER_EGG` (OBJETS), de la même forme (une coccinelle générique inventée, faite par `insecte(echelle)` : corps `accent`, tête, ligne du dos, 6 taches, 6 pattes et 2 antennes en `ecran`), chacun d'un seul maillage de 2 primitives, à la racine, échelle 1 ; extras `pf_asset = "A13"`, `pf_bug` (1 à 5), `pf_anim = "insecte"` et `pf_course` (règle 33) ; la rotation de l'objet porte l'orientation du support. `bug_tapis` (tapis), `bug_pilier` (face du pilier) et `bug_bibliotheque` (flanc avant de la bibliothèque) se voient en vue isométrique ; `bug_ecran` (mur gauche, sous l'étagère flottante) et `bug_vinyles` (niche de droite du meuble à vinyles) sont invisibles en vue isométrique ; `bug_ecran` se voit depuis `cam_skills`, depuis `cam_education` (environ 620 px au début et au milieu du trajet, 0 à la fin) et à peine depuis `cam_cv` (9 px au plus), `bug_vinyles` depuis `cam_music`. Le script relit la place de chaque support dans `a01.glb` à `a12.glb` (lancer de rayons tout le long du trajet) et s'arrête sur un écart de plus de 0,5 mm ; après l'export, il affiche le compte de la règle 32, relu dans `a01.glb` à `a13.glb`. L'aperçu montre aussi A01 à A12. Fonctions propres au script : `triangles_glb` (reprise d'A12, avec le nom du nœud de chaque triangle), `demi_ellipsoide`, `z_agrandi`, `ligne_dos`, `tache`, `tube`, `insecte`, `rotation`, `creer_bug`, `verifier_supports`, `verifier_placement` et `compte_regle_32`.
  - `a14_eclairage.py` : éclairage précalculé (règle 35). Importe `a01.glb` à `a13.glb`, `a15.glb`, `a16.glb` et `a18.glb`, applique `export/bake/atlas.json`, éclaire la pièce de jour puis de nuit (lumières réglées par des constantes en tête du script) et écrit les deux cartes de lumière et leurs réglages ; une deuxième passe, tiroirs ouverts, tableau effacé et pochettes retirées, puis pochettes sorties, éclaire ce que ces objets découvrent (règle 40) ; les aiguilles de l'horloge ont leur propre passe (règle 43) ; n'exporte aucun `.glb`. Voir « Éclairage précalculé » plus bas.
  - `a15_lampions.py` : deux lampions japonais, un par mur. Les signes viennent de Noto Sans CJK, police libre livrée avec Blender. Après ce script : `npm run piece`, puis le bake.
  - `a16_tableaux.py` : le tableau encadré `deco_tableau_pin` (mur gauche) et deux pochettes au mur droit, sous le liège, `deco_pochette_countryside` et `deco_pochette_oceanside` (règle 42), posées sur leurs tasseaux en noyer. Le script dessine d'abord l'image commune (`lib/affiches.py`, règle 39). Après ce script : `npm run piece`, puis le bake.
  - `a18_ambiance.py` : ambiance de nuit. Enseigne « ON AIR » au-dessus de la platine et liserés des niches du meuble à vinyles (règle 41), guirlande derrière les livres de l'étagère, Rubik's Cube sur le bureau, horloge murale jaune et ses trois aiguilles (règle 43). Lettres et chiffres tracés par le code, sans police. Le script dessine d'abord l'image commune (`lib/affiches.py`) et vérifie que rien ne traverse la pièce. Les lumières sont réglées dans `a14_eclairage.py`. Après ce script : `npm run piece`, puis le bake.
- `scripts/lib/` : librairie commune.
  - `palette.py` : couleurs et conversion sRGB vers linéaire ;
  - `materiaux.py` : un matériau partagé par clé de palette ;
  - `outils.py` : fichier `.blend`, collections, boîtes, extras, UV de bake, budget de triangles ; `biseauter` taille le biseau dans la géométrie (`bmesh.ops.bevel`, règle 19) puis recalcule `UVMap` avec `uv_a_plat`, et `aretes_vives` choisit les arêtes saillantes. Depuis A03 : `cellules` et `toutes` (volume fait de cellules d'une grille, sans face interne), `faces_contre` et `retirer` (faces plaquées contre un mur, le sol ou une autre pièce), `fusionner` (recopie une pièce taillée à part dans le maillage de son objet), `cylindre` (12 côtés au plus, côtés lissés, renvoie les arêtes des bords à biseauter), `triangles_objet` et `doublons` (noms en `.001`). Depuis A04 : `nouveau`, `dans`, `dans_une`, `r6`, `piece` et `pave` (repris d'A03), `assembler` (fusionne des pièces en un objet, une clé de palette par index de matériau, émission par clé), `lisser` (faces lissées, arêtes vives au-delà d'un angle) et `primitives` (appels de dessin d'un maillage) ; `verifier_budget` accepte aussi une liste de collections, additionnées sous un nom (« Triangles A04 : N / 12000 »). Depuis A07 : `ordonner` et `cle_point` (repris d'A06 : recopie une pièce dans un ordre fixe, à appliquer après tout biseau), `ruban` et `union` (repris d'A05, avec `ECHELLE_CDT` : traits plats en onglet et union sans recouvrement), sans changement de calcul. Depuis A09 : `livre` (plats, dos et bloc de pages en retrait, en cellules, debout ou couché, avec `DEBOUT_ROT` et `COUCHE_ROT`) et `tour` (surface de révolution), reprises d'A08 sans changement de calcul. Depuis A10 : `couvrir(bm, idx, idx_biseau=0)` (reprise d'A09 : les faces du biseau, d'index `idx_biseau`, prennent l'index `idx`, la couleur de la pièce), appliquée aussi aux livres fixes d'A08. Depuis A11 : `catmull_rom(points, pas)` (reprise d'A09, le pas devient un argument, sans changement de calcul) ;
  - `apercu.py` : rendu de l'aperçu PNG, sur un sol réfléchissant jamais exporté ; cadre une collection ou une liste de collections. `importer_contexte(glbs)` importe les `.glb` des étapes précédentes dans `APERCU_CONTEXTE` (sous-collection de APERCU, jamais exportée) ; un matériau importé homonyme d'un matériau déjà présent reprend celui-ci, sans `.001` ;
  - `affiches.py` : dessine l'affiche du pin, les cinq pochettes et les couleurs du Rubik's Cube, et les rend dans une seule image, identique à chaque lancement (règle 39) ;
  - `pochettes.py` : fabrique une pochette de morceau (`pochette`, règle 42), pour a10 et a16 ;
  - `export.py` : export `.glb` ;
  - `lire_glb.py` : contrôle d'un `.glb` sans Blender.
- `export/` et `apercus/` : résultats versionnés. `export/room.glb` est la pièce entière, assemblée par `npm run piece` (voir plus bas) ; le site lit ce fichier et les deux cartes de lumière de `export/bake/`.
- `textures/` : `affiches.png`, l'affiche du pin, les cinq pochettes et les couleurs du Rubik's Cube (1022 × 978), dessinées par `a10_meuble_vinyles.py`, `a16_tableaux.py` et `a18_ambiance.py` ; ne pas la modifier à la main.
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

`lire_glb.py <fichier.glb> [noeud] [x y z]` affiche les nœuds, leurs extras, la hiérarchie (parent, origine et rotation autour de la verticale de chaque nœud, dans le repère de la scène, en glTF puis en axes Blender) et la boîte d'un nœud. Les transformations des parents sont composées ; pour un nœud qui a des enfants, il affiche aussi la boîte avec ses enfants. Avec `x y z` (en mètres, Y vertical), il vérifie les dimensions du nœud seul à 0,001 près. Sans nœud, il contrôle `test_dalle`, qui n'existe que dans `a00.glb`.

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a00.glb
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a01.glb mur_droit 3.7 2.58 0.1
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a02.glb mur_pilier 0.408 2.6 0.408
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a03.glb mob_bureau 0.7 0.75 1.6
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a04.glb obj_ecran 0.22 0.5 0.8
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a05.glb obj_carnet 0.2 0.0115 0.28
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a06.glb obj_tableau_blanc 0.065 0.675 1.2
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a07.glb obj_tableau_liege 0.8 0.65 0.025
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a08.glb mob_bibliotheque 0.3 1.9 0.6
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a09.glb deco_etagere 0.2469 0.612 1.2892
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a10.glb mob_meuble_vinyles 1.6 0.7786 0.38
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a11.glb obj_guitares 1.17 1.1988 0.3436
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a12.glb deco_tapis 1.5 0.0085 1.8
```

```bash
python3 assets-3d/scripts/lib/lire_glb.py assets-3d/export/a13.glb bug_ecran 0.0174 0.0435 0.0464
```

Pour la commande suivante, lancer `nvm use` avant :

```bash
npx @gltf-transform/cli inspect assets-3d/export/a00.glb
```

## Assembler la pièce : room.glb

`room.glb` réunit `a01.glb` à `a13.glb`, `a15.glb`, `a16.glb` et `a18.glb` (sans `a00.glb`, scène d'essai) en une seule scène, un seul tampon et un matériau par nom `mat_<clé>`. Les objets cliquables ou animés, les bugs et les points de caméra gardent leur nœud, leur hiérarchie, leurs extras et leur origine (règle 34). Le décor fixe est joint en un maillage par matériau, nommé `decor_<clé>` (règle 32, `outils/regroupement.mjs`). `TEXCOORD_0` est retiré, sauf pour les affiches et les pochettes (règle 39) ; `TEXCOORD_1` est rangé dans un atlas commun de 2048 × 2048 (règle 35, `outils/atlas.mjs`), décrit dans `export/bake/atlas.json`. En dernier, `outils/compression.mjs` compresse la pièce avec `EXT_meshopt_compression` : les objets gardés restent identiques au bit près, le décor est réordonné et arrondi à 4 µm près (règle 44). Tout lecteur de `room.glb` doit donc enregistrer un décodeur Meshopt ; les `.glb` d'étape, que Blender lit pour le bake, ne sont pas compressés. Le script affiche la densité de l'atlas, le poids avant et après compression et les appels de dessin, et s'arrête au-delà de 105 appels ou de 5 Mo. Le script s'arrête si deux matériaux du même nom diffèrent ou si deux nœuds ont le même nom. À relancer, depuis la racine du dépôt, dès qu'un de ces fichiers change :

```bash
npm run piece
```

Le test `tests/unitaires/assemblage.test.ts` échoue si `room.glb` ou `atlas.json` n'est plus à jour, ou si les cartes de lumière ont été calculées avec un autre atlas.

## Éclairage précalculé

À refaire dès que la géométrie ou `atlas.json` change (pas pour la seule compression, règle 44), **dans cet ordre** :

1. `npm run piece`, qui écrit `room.glb` et `atlas.json` ;
2. le bake, qui lit `atlas.json` et dure environ 20 minutes sur le processeur.

Premier lancement, sans `.blend` :

```bash
"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 --python assets-3d/scripts/a14_eclairage.py
```

Lancements suivants :

```bash
"$BLENDER_BIN" -b assets-3d/blend/a14_eclairage.blend --factory-startup --python-exit-code 1 --python assets-3d/scripts/a14_eclairage.py
```

Pour un essai rapide, ajouter par exemple `-- --echantillons 32 --modes nuit` ; refaire ensuite un bake complet, car l'essai remplace les cartes.

Le dossier `export/bake/` contient :

- `atlas.json` : pour chaque maillage, son échelle et la place de chacun de ses îlots ;
- `jour.webp` et `nuit.webp` : la lumière reçue, sans la couleur des matériaux, divisée par un facteur ;
- `eclairage.json` : facteurs, part de texels écrêtés, réglages des lumières et empreinte d'`atlas.json`.

Les aperçus `apercus/a14_jour.png` et `a14_nuit.png` montrent ce que le site doit afficher : couleur × carte × facteur, plus l'émission.
