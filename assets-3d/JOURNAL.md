# Journal des assets 3D

Une entrée par étape Axx, la plus récente en haut : date, étape, résumé, triangles par collection et budget, poids du `.glb`, écarts.

## A19 · Compression de la pièce (2026-12-31)

- **Résumé** : `npm run piece` finit par compresser `room.glb` avec `EXT_meshopt_compression` (`outils/compression.mjs`). Objets gardés identiques au bit près ; décor réordonné, positions à 4 µm près, normales à 0,75° près ; `TEXCOORD_1` à 0,008 texel près. Règles 10, 18 et 35 mises à jour, règle 44 ajoutée.
- **Triangles, `.glb` d'étape et atlas** : inchangés.
- **room.glb** : 1 456 132 octets (3 241 432 avant), empreinte `75622eae…`, identique sur deux lancements ; 82 nœuds, 62 616 triangles, 20 matériaux, 1 texture, **104 appels de dessin**.
- **Bake** : aucun, cartes inchangées.
- **Écarts** : extension d'écriture maison, celle de gltf-transform changeant les objets gardés. Détails dans [le rapport](../docs/rapports/A19.md).

## A18b · Ambiance de nuit (2026-12-30)

- **Résumé** : le néon « LOÏC » est retiré. `a18_neon.py` devient `a18_ambiance.py` : enseigne « ON AIR » (`deco_enseigne`), liserés des niches (`deco_lisere_vinyles`), guirlande (`deco_guirlande`), Rubik's Cube (`deco_cube`), horloge murale (`deco_horloge_murale`) et ses trois aiguilles animées. La bande du haut des murs passe en `lisere`, éteinte la nuit. Clés de palette `lisere` (#FFB45C) et `jaune` (#F2B705) ajoutées, `neon` devient rouge (#FF2A38). Règles 2, 8, 18, 32, 34, 35, 37 et 39 mises à jour, règle 41 réécrite, règle 43 ajoutée.
- **Triangles** : A18 2 179 / 10 000 (budget pris sur A03, 20 000 → 14 000).
- **`.glb`** : a01 341 656 octets (`9a34b600…`), a10 429 300 (`1f28f03b…`), a16 108 648 (`ffe6150d…`), a18 180 044 (`04657d52…`), identiques sur deux lancements. Les autres sont inchangés.
- **Image** : `textures/affiches.png`, 1022 × 978, 71 866 octets, empreinte `b7c360f4…`.
- **room.glb** : 3 241 432 octets, empreinte `e3ed4a63…` ; 82 nœuds, 62 616 triangles, 20 matériaux, 1 texture, **104 appels de dessin** (105 au plus) ; 120 texels par mètre.
- **Bake** refait, avec une passe à part pour les aiguilles : deux lancements identiques à l'octet, 21 et 28 minutes. `jour.webp` 431 298 octets, `nuit.webp` 379 800 octets, facteur 2 pour les deux.
- **Écarts** : cases du cube sur ses trois faces visibles seulement. Détails dans [le rapport](../docs/rapports/A18b.md).

## A18 · Pochettes et néon (2026-12-29)

- **Résumé** : cinq pochettes, une par morceau du lecteur, dessinées par script. `deco_pochette_countryside` et `deco_pochette_oceanside` remplacent l'affiche de la montagne et son cadre ; rainy-forest, cat-caffe et morning-rain sont trois des 59 pochettes du meuble. La pochette exposée noire laisse la place à un support vide (`pf_pose`). Néon « LOÏC » (`deco_neon`, A18) au mur gauche, éteint le jour, allumé la nuit. Clés de palette `neon` (#FF6A3D) et `affiches` (#C4B5A6) changées. Règles 8, 34, 35, 39 et 40 mises à jour, règles 41 et 42 ajoutées.
- **Triangles** : `A18_NEON` 966 / 4 000, pris sur A12 (25 000 → 21 000) ; A10 4 891 / 15 000 ; A16 326 / 500.
- **`.glb`** : a10 429 032 octets (`987fa5bc…`), a16 108 380 (`3a951bcc…`), a18 50 904 (`3bc16066…`), identiques sur deux lancements. Les autres sont inchangés.
- **Image** : `textures/affiches.png`, 1022 × 978, 71 600 octets, empreinte `7a9a3cfc…`.
- **room.glb** : 3 199 044 octets, empreinte `b082cafc…` ; 77 nœuds, 61 403 triangles, 18 matériaux, 1 texture, **99 appels de dessin** ; 120 texels par mètre.
- **Bake** refait, avec deux passes de plus pour les pochettes (retirées, sorties) : deux lancements identiques à l'octet, 20 minutes chacun. `jour.webp` 425 268 octets, `nuit.webp` 341 648 octets, facteur 2 pour les deux.
- **Écarts** : les aperçus d'A11, A12, A13 et A15 montrent encore l'ancien décor. Détails dans [le rapport](../docs/rapports/A18.md).

## A17 · Lumière des tiroirs et du tableau blanc (2026-12-22)

- **Résumé** : `a14_eclairage.py` fait une deuxième passe, tiroirs ouverts et écriture retirée, pour éclairer ce que ces objets découvrent. Elle remplace 2,5 % de la carte. Règle 40 ajoutée.
- **Triangles, `.glb` et atlas** : inchangés (`room.glb` `50a29747…`).
- **Bake** refait : deux lancements identiques à l'octet, 16 minutes chacun. `jour.webp` 422 276 octets, `nuit.webp` 330 712 octets, facteur 2 pour les deux.
- **Écarts** : aucun. Détails dans [le rapport](../docs/rapports/A17.md).

## A16b · Affiches originales générées par script (2026-12-22)

- **Résumé** : `textures/affiches.png` (884 × 519, 80 489 octets, empreinte `41f6651e…`) est dessinée par `scripts/lib/affiches.py`, sans image ni tracé importé, et remplace les visuels d'A16. Le tableau du mur gauche s'appelle `deco_tableau_pin`. Couleur de palette `affiches` : `#A2ADB5`. Règle 39 mise à jour.
- **a16.glb** : 116 988 octets, empreinte `c3e5c1db…` ; sommets, UV et triangles inchangés (356 triangles). Les autres `.glb` d'étape sont identiques à l'octet.
- **room.glb** : 3 150 724 octets, empreinte `50a29747…` ; 60 345 triangles, 17 matériaux, 1 texture, **93 appels de dessin**.
- **Bake** refait : trois lancements identiques à l'octet, en 46 et 60 minutes (Mac occupé), puis 16 minutes (Mac au repos). `jour.webp` 423 066 octets, `nuit.webp` 332 496 octets, facteur 2 pour les deux.
- **Écarts** : les deux premiers bakes dépassaient la limite de 45 minutes, d'où le troisième. Dans l'entrée A16 ci-dessous, seules les mentions des anciens visuels sont retirées. Détails dans [le rapport](../docs/rapports/A16.md).

## A16 · Tableaux et raquette au mur (2026-12-21)

- **Résumé** : `deco_tableau_pin` (mur gauche) et `deco_tableau_montagne` (mur droit, sous le liège), cadres en `ecran`, affiches dans une image (clé neuve `affiches`). `obj_raquette` (A11) passe du sol au mur du fond, au-dessus des guitares, avec `cam_tennis` et `cible_tennis`. Règles 38 et 39 ajoutées, règle 29 barrée.
- **Triangles** : `A16_TABLEAUX` 356 / 500, pris sur la réserve (500 restants).
- **room.glb** : 3 166 948 octets, empreinte `edfd010c…` ; 70 nœuds, 60 345 triangles, 17 matériaux, 1 texture, **93 appels de dessin**.
- **Bake** refait : deux calculs identiques à l'octet. `jour.webp` 422 970 octets, `nuit.webp` 332 344 octets, facteur 2 pour les deux.
- **Écarts** : le tableau de la montagne est moins large que la marque, pour garder le format de l'affiche. Détails dans [le rapport](../docs/rapports/A16.md).

## A15 · Lampions japonais (2026-12-18)

- **Résumé** : `deco_lampion_gauche` (奇想天外) et `deco_lampion_droit` (共存共栄), en papier (`papier`, clé neuve), baguettes en `noyer`, ferrures et écriture en `ecran`. Décor fixe. Règle 37 ajoutée.
- **Triangles** : `A15_LAMPIONS` 4 234 / 5 000, pris sur la réserve (1 000 restants).
- **room.glb** : 3 038 068 octets, empreinte `92476d03…` ; 69 nœuds, 59 905 triangles, 16 matériaux, **92 appels de dessin**.
- **Bake** refait : deux lancements identiques à l'octet, 16 minutes au plus. `jour.webp` 419 944 octets, `nuit.webp` 325 612 octets, facteur 2 pour les deux.
- **Écarts** : aucun. Détails dans [le rapport](../docs/rapports/A15.md).

## A14 · Éclairage précalculé (2026-12-18)

- **Résumé** : deux cartes de lumière (jour et nuit, WebP de 2048 × 2048) calculées par Cycles dans `scripts/a14_eclairage.py`, sur un atlas commun fabriqué par `npm run piece`. Le décor fixe de `room.glb` est regroupé en un maillage par matériau. La face avant de la dalle d'A04 passe en `ecran_allume`. Règles 35 et 36 ajoutées.
- **room.glb** : 2 855 716 octets, empreinte `0e5d00dc…`. Avant et après regroupement : 80 → 68 nœuds, 56 → 44 maillages, 131 → 91 primitives, 55 671 triangles inchangés, 15 matériaux. **91 appels de dessin** (78 primitives cliquables ou animées + 13 matériaux du décor).
- **Atlas** : 5 855 îlots, 121 texels par mètre partout.
- **Bake** : 512 échantillons, graine 14, 6 rebonds, processeur ; 16 minutes pour les deux modes ; deux lancements identiques à l'octet. `jour.webp` 415 124 octets (facteur 2, 0,075 % de texels écrêtés), `nuit.webp` 292 278 octets (facteur 2, 0,356 %).
- **a04.glb** : 312 832 octets, empreinte `8a527200…` ; seuls 84 triangles de la dalle changent de matériau. Primitives : 19 (18, plus `ecran_allume`). Les autres `.glb` sont identiques à l'octet.
- **Décisions de Loïc** : atlas rangé îlot par îlot (une case par maillage ne donnait que 70 texels par mètre) ; premier segment du biseau de la dalle allumé avec la face avant, pour ne dédoubler aucun sommet ; clair de lune par la fenêtre en mode nuit (`lum_lune` et `lum_lune_ciel`), pour éclairer davantage la pièce.
- **Écarts** : lumières d'appoint en plus de celles du prompt, et remplissage des texels cachés par la lumière voisine. Détails dans [le rapport](../docs/rapports/A14.md).

## P01 · room.glb, la pièce assemblée (2026-12-18)

- **Résumé** : `outils/assembler-piece.mjs` (`npm run piece`, @gltf-transform 4.5.1) assemble `a01.glb` à `a13.glb` en `export/room.glb`, le seul fichier lu par le site. Une scène (`piece`), un tampon, un matériau par nom (les matériaux homonymes sont tous identiques : aucun arrêt). Tous les nœuds sont gardés, objets vides compris, avec leur hiérarchie, leurs extras et leurs transformations ; `TEXCOORD_0` et `TEXCOORD_1` sont retirés. Règle 34 ajoutée.
- **Nombres** : 80 nœuds, 56 maillages, 130 primitives, 14 matériaux, 55 671 triangles, 0 texture, 0 animation. Boîte de la scène : (−0,1 ; −0,12 ; −3,7) à (3,6 ; 2,6 ; 0) en axes glTF.
- **Poids** : 2 254 128 octets (662 992 octets en gzip). Empreinte `bfd70f18105e040ba17cce13aec83a4d71f009bdfed0d881f3544fdc89993f26`, identique sur deux lancements.
- **Appels de dessin** (mesurés dans le site, `?debug=1`) : 130 en vue d'ensemble, 260 quand la carte d'ombres est recalculée (une seule fois au chargement). Au-dessus de 100 tant que le décor n'est pas regroupé (A14) : accepté pour P01.
- **Écarts** : aucun. Les `.glb` d'origine et les aperçus sont inchangés.

## A13 · Easter egg QA (2026-12-16)

- **Résumé** : cinq bugs cachés, de la même forme (une coccinelle générique inventée), dans OBJETS/`A13_EASTER_EGG`, objets à la racine, échelle 1, chacun d'un seul maillage de 2 primitives (`accent`, `ecran`). Extras : `pf_asset = "A13"`, `pf_bug` (entier, 1 à 5), `pf_anim = "insecte"`, `pf_course` (règle 33 ajoutée). Aucune animation, armature ni clé de forme : le site fait marcher les bugs.
  - Insecte (`insecte(echelle)`, cotes à l'échelle 1) : corps en demi-ellipsoïde de 0,0175 × 0,0145 × 0,0135 m (16 côtés, 4 anneaux), tête de 0,0075 × 0,0085 × 0,0085 m (10 côtés, 3 anneaux), ligne du dos et 6 taches posées sur le corps agrandi de 3 %, 6 pattes en deux segments et 2 antennes, tubes fermés à 3 côtés. Corps et tête lissés, le reste net. Le point le plus bas est à 0,40 mm au-dessus du support (0,64 mm à l'échelle 1,6).
- **Triangles** : `A13` 1 740 / 2 000, soit 348 par bug (corps 126, tête 60, ligne 14, taches 48, pattes 84, antennes 16) ; maquette du conseil : 344.
- **Primitives** : 10 / 10 ; cumul de la pièce : 120 + 10 = 130 primitives exportées.
- **Règle 32** : 77 primitives cliquables ou animées (67 + 10) + 13 matériaux du décor fixe = **90 appels de dessin** après regroupement, sous 100.
- **Poids** : `export/a13.glb` 134 808 octets (5 nœuds, 5 maillages, 2 matériaux, aucune texture, aucune animation). Empreinte `05668a15…`, identique sur trois lancements et sans contexte.
- **Origines et trajets** (repère de la pièce, Z vertical ; avant = X local, sortant = Z local) :

  | Objet | pf_bug | Origine | Avant | Sortant | pf_course | Échelle | Support |
  |---|---|---|---|---|---|---|---|
  | `bug_tapis` | 1 | (1,62 ; 1,12 ; 0,008) | +Y | +Z | 0,30 | 1,6 | dessus du tapis |
  | `bug_pilier` | 2 | (0,408 ; 3,40 ; 1,52) | +Z | +X | 0,25 | 1,6 | face +x du pilier |
  | `bug_bibliotheque` | 3 | (0,15 ; 0,75 ; 1,42) | +Z | −Y | 0,30 | 1,6 | flanc avant de la bibliothèque |
  | `bug_ecran` | 4 | (0 ; 1,95 ; 1,302) | +Y | +X | 0,22 | 1 | mur gauche, sous l'étagère flottante |
  | `bug_vinyles` | 5 | (2,226 ; 3,30 ; 0,135) | +Z | −X | 0,17 | 1 | côté droit de la niche de droite du meuble à vinyles |

  Supports relus dans `a01.glb` à `a12.glb` tout le long des trajets : écart 0,000 mm. Trajets contrôlés sans Blender (aller, retour, demi-tours de 15° en 15° aux deux bouts, objets animés en mouvement) : 0 traversée, 0 triangle confondu, distance au support de 0,40 à 0,66 mm.
- **Visibilité** (pixels, vue isométrique 1600 × 1200) : bugs 1, 2 et 3 entiers, 79 à 89 px ; bugs 4 et 5 à 0 px (cachés par l'étagère flottante et par le côté du meuble). `cam_skills` : bug 4 entier, 1 639 px ; `cam_music` : bug 5 entier, 399 à 456 px. Aucun objet cliquable caché à plus de 0,2 %, aucun objet animé caché.
- **Écarts** :
  - fond de la tête fermé par un éventail relevé de 0,4 mm au centre (dans le corps) et non par un disque plat : à plat, il était dans le plan du fond du corps (21 triangles confondus) ; 2 triangles de plus par bug ;
  - 348 triangles par bug au lieu des 344 de la maquette, dont le détail n'est pas donné ;
  - pas de biseau (formes trop petites, exception à la règle 19, décidée dans le prompt) ;
  - pattes et antennes à faces nettes (le prompt ne le précise pas).

  Détails dans [le rapport](../docs/rapports/A13.md).

## A12 · Décor (2026-12-16)

- **Résumé** : neuf objets de décor fixes, rangés dans DECOR/`A12_DECOR`, avec `pf_asset = "A12"` seulement (rien n'est cliquable ni animé), sans rotation, groupés par matériau (règle 32 ajoutée).
  - `deco_tapis` : tapis crème en `tapis` devant la chaise (x 1,42–2,92, y 0,90–2,70, 8 mm), cadre en `accent` de 16 mm à z = 0,0085, à 8 cm du bord ; 65,3 mm de la chaise, assise tournée comprise.
  - `deco_plante_sol` : grande plante dans l'angle avant gauche, pot `blanc_meuble` de 0,30 m, terre et 3 tiges en `noyer` (0,886, 0,660 et 0,519 m) et 25 feuilles en `plante` ; haute de 1,287 m.
  - `deco_plante_meuble` : sansevière de 9 lames en `plante` dans un pot `tapis`, sur le meuble à vinyles, à 23,8 mm de l'appui de fenêtre.
  - `deco_lampe` : lampe champignon `accent` sur le meuble à vinyles, anneau `led` sous le chapeau ; 52,9 mm au moins de la raquette basculée.
  - `deco_vase_beige` : vase crème en `tapis` sur la bibliothèque (z 1,90–2,245).
  - `deco_vase_orange` : vase `accent` sur l'appui de fenêtre, 7 tiges sèches en `parquet` et leurs épis, un sur deux en `parquet` et en `tapis` ; départs des tiges sur un cercle de 6 mm, 3,34 mm de jeu au col.
  - `deco_robot` : petit robot sur l'enceinte du meuble, corps, tête et bras en `blanc_meuble`, pieds, cou, visière et antenne en `ecran`, yeux `led`, plastron et boule d'antenne `accent`.
  - `deco_plante_grasse` : rosette de 20 feuilles en `plante` dans un pot `accent`, sur le bureau.
  - `deco_ampli` : petit ampli de guitare en `ecran` (0,32 × 0,18 × 0,26 m), grille `tapis`, 4 boutons et voyant `led`, poignée, au sol devant les guitares, devant la basse, entre le coin du tapis (30 mm) et le porte-guitare (x 2,44–2,76, y 2,72–2,91).

  Feuilles placées au lancer de rayons contre les tiges, le pot et les triangles d'A01 à A11 (lus dans les `.glb`), avec une liste fixe de 23 variantes, jamais de hasard : grande plante 8 feuilles changées, sansevière 0, plante grasse 4. Règle 32 ajoutée à `CONVENTIONS.md`.
- **Décisions de Loïc** : un petit ampli à côté des guitares, ajouté au prompt ; c'est un 9e objet (`deco_ampli`, 3 primitives), le plafond passe de 21 à 24 primitives. D'abord posé contre le mur derrière le porte-guitare (visible à 15,4 % seulement), il est mis devant la basse. Exception acceptée : il cache 1,90 % de `obj_guitares` depuis `cam_guitares` (limite portée à 2 %) et 0,57 % en isométrique (limite 1 %) : le longeron avant et le pied de la basse, pas les corps.
- **Triangles** : `A12_DECOR` 9 180 / 25 000 (visé : moins de 12 000), dont tapis 34, plante_sol 2 998, plante_meuble 804, lampe 736, vase_beige 608, vase_orange 1 524, robot 722, plante_grasse 1 416, ampli 338.
- **Primitives** : 24 / 24 (2, 3, 3, 2, 1, 3, 4, 3, puis 3 pour l'ampli) ; cumul de la pièce : 96 + 24 = 120 primitives exportées.
- **Règle 32** : 67 primitives cliquables ou animées + 13 matériaux du décor fixe = **80 appels de dessin** après regroupement, sous 100.
- **Poids** : `export/a12.glb` 518 352 octets (9 nœuds, 9 maillages, 8 matériaux, aucune texture, aucune animation). Empreinte `7741240…`, identique sur trois lancements et sans contexte.
- **Origines** (repère de la pièce, Z vertical, sans rotation) : tapis (2,17 ; 1,80 ; 0) ; plante_sol (0,33 ; 0,33 ; 0) ; plante_meuble (1,885 ; 3,395 ; 0,465) ; lampe (2,085 ; 3,40 ; 0,465) ; vase_beige (0,15 ; 1,16 ; 1,90) ; vase_orange (1,60 ; 3,552 ; 0,90) ; robot (0,78 ; 3,44 ; 0,705) ; plante_grasse (0,60 ; 1,575 ; 0,75) ; ampli (2,60 ; 2,82 ; 0).
- **Écarts** :
  - 9e objet et plafond de 24 primitives (décision de Loïc) ; poignée de l'ampli en `ecran` et non en `noyer`, pour tenir 3 primitives ;
  - liste de variantes allongée (azimuts de ±45, ±60 et ±90°, comme A09) : avec les 7 du prompt, trois feuilles basses de la grande plante croisaient une autre tige ;
  - `PG_BASE` 0,040 (0,042 dans le prompt) : les feuilles de la plante grasse flottaient 2 mm au-dessus de la terre ;
  - antenne du robot montée à z = 0,149 (0,146) pour entrer dans sa boule ; yeux sans biseau ;
  - tiges sèches parties de 7 places sur un cercle de 6 mm, et non d'un seul point, pour qu'elles ne se croisent pas ;
  - boutons de l'ampli à 0,01 mm de la face, comme `JEU_FACE` d'A10 ;
  - croisements voulus et comptés : tige et feuille, tige et terre, antenne et boule, tige et épi, tige et fond du vase.
- **Erratum A11** : en vue isométrique, A11 cache 4,8 % de la surface visible du meuble à vinyles, mesurée en pixels ; les 1,70 % du rapport A11 sont une part de points de contrôle.

  Détails dans [le rapport](../docs/rapports/A12.md).

## A11 · Coin musique et sport (2026-12-16)

- **Résumé** : coin des passions, à droite du meuble à vinyles, contre le mur du fond, en trois objets cliquables.
  - `obj_guitares` (section `music`, `pf_vue = "guitares"`, règle 31) : porte-guitare au sol en `ecran` le long du mur du fond (x 2,42–3,59, y 3,1164–3,3664), bâti dans un repère de travail puis porté dans la pièce par `COIN` ; trois instruments tournés vers la pièce, penchés de 10° vers le mur, espacés de 0,38 m, têtes devant l'appui de fenêtre (y ≤ 3,46), dos du manche à 2 mm du tube d'appui, bas du corps à 1 mm au-dessus de son berceau. Basse 5 cordes en `ecran` (x 2,625), guitare électrique en `parquet` à plaque `ecran` (x 3,005), guitare acoustique en `noyer` à table `parquet` (x 3,385). Un seul maillage de 5 primitives (`noyer`, `parquet`, `ecran`, `blanc_meuble`, `chrome`).
  - `obj_guitares_cordes` : les 6 cordes de l'acoustique, objet enfant (`pf_anim = "cordes"`, règle 28), 12 segments par corde ; leur rotation (−10° ; 0 ; 0) porte la pose de la guitare.
  - `obj_raquette` (section `tennis`, `pf_anim = "bascule"`, règle 29) : raquette en `ecran`, posée au sol, penchée de 12° contre le côté droit du meuble à vinyles, à 2 mm de lui, le porte-guitare à sa droite ; cadre, gorge, manche et cordage de 10 × 13 fils.
  - `obj_ballon` (section `basket`, `pf_anim = "rebond"`, `pf_course = 0.45`, règle 30) : ballon de 0,1185 m de rayon en `accent`, 4 lignes plates en `ecran`, posé devant le porte-guitare, assez loin pour ne pas cacher les instruments depuis `cam_guitares`.

  Points de caméra `cam_guitares`, `cam_tennis`, `cam_basket` et leurs cibles. Règles 28 à 31 ajoutées. `catmull_rom` passe d'a09 dans `lib/outils.py`, le pas devient un argument ; A00 à A10, rejoués hors du dépôt, redonnent leurs `.glb` à l'octet.
- **Décisions de Loïc** : le meuble à vinyles d'A10 est décalé de 0,75 m vers la gauche (x 0,65–2,25) pour dégager le coin, et la raquette le suit ; le porte-guitare est placé à côté du meuble, le long du mur du fond (et non le long du mur droit), le meuble restant caché à 1,70 % en isométrique (limite 2 %) ; depuis `cam_cv`, la tête de la raquette peut cacher un peu du bout droit du meuble (0,47 %).
- **Triangles** : `A11_MUSIQUE_SPORT` 8 249 / 15 000 (visé : moins de 14 000), dont :
  - `obj_guitares` 5 321 : basse 2 018, électrique 1 959, acoustique 884, porte-guitare 460 ; par matériau `noyer` 806, `parquet` 1 282, `ecran` 1 979, `blanc_meuble` 198, `chrome` 1 056 ;
  - `obj_guitares_cordes` 600 ; `obj_raquette` 856 ; `obj_ballon` 1 472 (`accent` 960, `ecran` 512).
- **Primitives** : 9 / 9 ; cumul de la pièce : 87 (A01 à A10) + 9 = 96, moins de 100 (règle 18).
- **Poids** : `export/a11.glb` 434 076 octets (10 nœuds dont 6 vides, 4 maillages, 6 matériaux, aucune texture). Empreinte `d1b2e03a…`, identique sur trois lancements et sans contexte.
- **Origines** (repère de la pièce, Z vertical) :
  - `obj_guitares` (3,005 ; 3,2464 ; 0), sans rotation ; `obj_guitares_cordes` (3,3850 ; 3,2814 ; 0,5253), rotation (−10° ; 0 ; 0) ;
  - `obj_raquette` (2,3582 ; 3,41 ; 0,003), rotation (−12° ; 0 ; 90°) ; `obj_ballon` (3,25 ; 2,72 ; 0) ;
  - `cam_guitares` (2,75 ; 1,55 ; 1,45), `cible_guitares` (3,005 ; 3,24 ; 0,60) ; `cam_tennis` (2,75 ; 2,75 ; 1,30), `cible_tennis` (2,29 ; 3,41 ; 0,38) ; `cam_basket` (3,50 ; 1,77 ; 0,80), `cible_basket` (3,25 ; 2,72 ; 0,35).
- **Écarts** :
  - budget de 15 000 triangles (table de la règle 8), et non 20 000 comme le prompt ;
  - porte-guitare le long du mur du fond et instruments espacés de 0,38 m (0,42 m dans le prompt) ;
  - Z0 des instruments abaissé de 0,5 à 1 mm (biseau du corps) pour garder 1 mm sous le corps ;
  - touche de l'acoustique avancée de 0,5 mm ; manche et touche de l'électrique et de la basse d'un seul bloc (sans faces confondues) ;
  - fûts des mécaniques devant la tête, fût et clé derrière ; bloc de sellettes sous les cordes (électrique, basse) ; repères de case mesurés depuis le sillet ;
  - dessous des longerons et des berceaux ouverts.
  Détails dans [le rapport](../docs/rapports/A11.md).

## A10 · Meuble bas et vinyles (2026-12-16)

- **Résumé** : meuble bas à vinyles cliquable `mob_meuble_vinyles` (section `music`), contre le mur droit, sous la fenêtre : x 1,40–3,00, y 3,22–3,60, z 0–0,465 ; avec ce qui est posé dessus, il monte à 0,7786 m. Il est en `noyer` : 5 montants de 0,024 m, tablette basse, dessus, fond de 0,012 m, plinthe en retrait de 0,02 m, biseau de 0,005 m à 2 segments. Ses 4 niches font 0,37 × 0,35 m. Le meuble et tout ce qu'il porte forment un seul maillage :
  - niches 1, 2 et 4 : 27, 18 et 14 pochettes de vinyles (plaques de 0,315 m, biseau de 0,001 m), une avancée de 0,03 m dans les niches 1 et 4 ;
  - niche 3 : 4 livres debout et 3 couchés, faits avec `livre` ;
  - sur le dessus : une enceinte en `blanc_meuble` et ses deux haut-parleurs, une platine (pieds, caisson, plateau, axe, colonne, bras fixe, contrepoids, tête de lecture à 1,5 mm du disque, bouton), et une pochette exposée penchée de 7° contre le mur (disque et trois bandes plats). Rien entre x = 2,52 et 2,98 au-dessus du dessus (place gardée pour A12).

  Le disque `mob_meuble_vinyles_disque` est un objet enfant (`pf_anim = "rotation"`, règle 27 ajoutée). C'est un anneau fermé de 0,150 m de rayon, percé pour l'axe. Son étiquette en `accent` est coupée par une bande vide qui rend la rotation visible. Il est exporté à l'arrêt. Point de caméra `cam_music` et sa cible. `couvrir` passe d'a09 dans `lib/outils.py`, avec un argument `idx_biseau`. L'aperçu montre A01 à A09, importés dans `APERCU_CONTEXTE`.
- **Reprise d'A08** : `couvrir` est appliquée aux 18 livres fixes de `mob_bibliotheque`. Le liseré `noyer` de leur biseau disparaît : `noyer` passe de 1 820 à 1 116 triangles (704 triangles vont à `plante` 350, `accent` 198, `blanc_meuble` 156). Le reste ne change pas : triangles (5 444), primitives (13), nœuds (7), extras, origines et positions des sommets. `a08.glb` fait 304 996 octets (+4, longueurs des accesseurs), empreinte `f96f29bb…`, identique sur trois lancements. A00 à A07 et A09, rejoués hors du dépôt, redonnent leurs `.glb` à l'octet.
- **Triangles** : `A10_MEUBLE_VINYLES` 4 769 / 15 000 (visé : moins de 9 000), dont :
  - par partie : structure 552, pochettes 1 770, livres 708, enceinte 450, platine 710, pochette exposée 80, disque 499 ;
  - `mob_meuble_vinyles` 4 270 : `noyer` 552, `blanc_meuble` 976, `accent` 704, `plante` 640, `ecran` 1 398 ;
  - `mob_meuble_vinyles_disque` 499 : `ecran` 384, `accent` 115.
- **Primitives** : 7 / 7 (meuble 5, disque 2) ; cumul de la pièce : 80 (A01 à A09) + 7 = 87, moins de 100 (règle 18).
- **Poids** : `export/a10.glb` 341 928 octets (4 nœuds dont 2 vides, 2 maillages, 5 matériaux, aucune texture). Empreinte `ea8d3eb9…`.
- **Origines** (repère de la pièce, Z vertical, aucune rotation) :
  - `mob_meuble_vinyles` (2,20 ; 3,60 ; 0) ;
  - `mob_meuble_vinyles_disque` (1,855 ; 3,405 ; 0,538), sur l'axe, au niveau du dessous ;
  - `cam_music` (2,20 ; 2,00 ; 1,22) ; `cible_music` (2,20 ; 3,40 ; 0,43).
- **Écarts** :
  - niche 2 : 18 pochettes, comme le prompt l'annonce. La limite est traitée comme exclue : avec « au plus 2,065 » inclus, une 19e pochette finirait juste en x = 2,065 ;
  - pochettes biseautées à 0,001 m (exception à la règle 19, prévue par le prompt) ; la pochette exposée et la tête de lecture aussi ;
  - pieds, plateau, axe, colonne et sa base, bras, contrepoids, bouton, haut-parleurs et disque sans biseau : ce sont des pièces de révolution ;
  - haut-parleurs posés à 0,01 mm devant la face de l'enceinte (comme `JEU_FACE` d'A08) : sans ce jeu, la face du caisson, en flottants 32 bits, les traversait ;
  - plinthe épaisse comme un montant (0,024 m) ; bras droit et horizontal à z = 0,553 ; contrepoids de 0,034 à 0,056 m derrière la colonne ; dimensions de la tête et des haut-parleurs choisies dans les limites du prompt ;
  - pieds ouverts en haut et en bas (sous le caisson, dont le dessous reste complet, et sur le dessus du meuble).

  Détails dans [le rapport](../docs/rapports/A10.md).
- **Ajout (A11, 2026-12-16)** : décision de Loïc, le meuble est décalé de 0,75 m vers la gauche (x 0,65–2,25) pour laisser la place au porte-guitare d'A11 ; il sort en partie de sous la fenêtre. `DECALAGE_X = -0.75` déplace `mob_meuble_vinyles` (origine (1,45 ; 3,60 ; 0)), son disque (qui suit, origine (1,105 ; 3,405 ; 0,538)), `cible_music` (1,45 ; 3,40 ; 0,43) et les zones de contrôle ; `cam_music` va en (1,60 ; 2,00 ; 1,22), 0,15 m plus à droite que le simple décalage, car le dossier de la chaise cachait sinon le bout gauche du meuble. Maillages et bloc binaire de `a10.glb` inchangés ; seules changent les translations de 3 nœuds ; 341 932 octets, empreinte `189b7c6e…`, identique sur trois lancements. Contrôles d'A10 repris hors du dépôt : 0 erreur. Voir [le rapport A11](../docs/rapports/A11.md).

## A09 · Étagère flottante (2026-12-15)

- **Résumé** : étagère flottante `deco_etagere` (décor : `pf_asset = "A09"` seulement, ni `pf_section`, ni `pf_anim`, ni caméra) sur le mur gauche, entre l'écran et le tableau blanc. Tout est dans un seul objet, qui tient dans x 0–0,2469, y 1,6108–2,90, z 1,018–1,63 :
  - planche en `noyer` (x 0–0,20, y 1,70–2,90, z 1,36–1,395), biseau de 0,005 m à 2 segments, face contre le mur retirée ;
  - trait de LED en `led` sous la planche (x 0,180–0,198, y 1,74–2,86, z 1,350–1,360), sans face du dessus, sans biseau ;
  - 5 livres debout (y 2,02 à 2,204, jeu de 4 mm) et 3 livres couchés empilés (y 2,31–2,53), faits avec `livre`, biseau de 0,003 m ;
  - vase noir en `ecran`, fait avec `tour`, 24 côtés, profil conseillé, intérieur creux ;
  - pothos : pot évasé en `blanc_meuble` (24 côtés) et terre en `noyer` 0,010 m sous le bord, 4 tiges en tubes à 6 côtés (rayon 0,003 à 0,002 m) le long de courbes de Catmull-Rom par les points du prompt, sans décalage ; 53 feuilles en cœur, volumes fermés de 0,001 m pliés de 12° le long de la nervure : 14, 11, 12 et 6 sur les tiges, et une touffe de 10 au-dessus du pot.

  `livre` (avec `DEBOUT_ROT` et `COUCHE_ROT`) et `tour` sont passées d'a08 dans `lib/outils.py`, sans changer les `.glb` d'A00 à A08. L'aperçu montre A01 à A08, importés dans `APERCU_CONTEXTE`.
- **Triangles** : `A09_ETAGERE_FLOTTANTE` 5 904 / 10 000 (visé : moins de 6 000), dont :
  - par partie : planche et LED 76, livres 804, vase 504, pothos 4 520 (pot et terre 216, tiges 1 548, feuilles 2 756) ;
  - par matériau : `plante` 4 586, `ecran` 694, `blanc_meuble` 524, `noyer` 90, `led` 10.
- **Primitives** : 5 / 5 ; cumul de la pièce : 75 (A01 à A08) + 5 = 80, moins de 100 (règle 18).
- **Poids** : `export/a09.glb` 319 684 octets (1 nœud, 1 maillage, 5 matériaux, aucune texture). Empreinte `010a087e…`.
- **Origine** (repère de la pièce, Z vertical, aucune rotation) : `deco_etagere` (0 ; 2,30 ; 1,36), contre le mur, au milieu du dessous de la planche.
- **Écarts** :
  - feuilles sans biseau (exception à la règle 19 prévue par le prompt), trait de LED, vase et pot sans biseau, comme les vases d'A08 ;
  - les 53 feuilles comptent la touffe (43 sur les tiges + 10) ;
  - 14 feuilles tournées (variantes fixes jusqu'à 100°) pour ne rien traverser ; aucune retirée, aucune tige décalée ;
  - 5 feuilles touchent leur propre tige près de l'attache (11,1 mm au plus) ;
  - en vue isométrique, 18 points sur 672 de la face avant de la LED (y 1,8025–1,8275) sont cachés par la tige 4 et ses feuilles, dont 3 par la tige elle-même ;
  - faces du biseau des livres remises à la couleur de leur couverture (`couvrir`) : `biseauter` les met en `noyer` (index 0). Le même défaut existe dans `a08.glb`, non corrigé (question ouverte) ;
  - pages en retrait en haut seulement (`RETRAIT_FOND` nul), comme A08.

  Détails dans [le rapport](../docs/rapports/A09.md).

## A08 · Bibliothèque colonne (2026-12-15)

- **Résumé** : bibliothèque colonne cliquable `mob_bibliotheque` (section `education`), contre le mur gauche, à gauche du bureau : x 0–0,30, y 0,75–1,35, z 0–1,90. Elle est en `noyer` : montants et tablettes de 0,025 m, fond de 0,012 m, plinthe en retrait de 0,02 m, biseau de 0,005 m à 2 segments. Ses 5 niches font 0,338 m de haut. Le meuble, les livres fixes et les petits objets forment un seul maillage :
  - niche 1 : 3 grands livres debout et 2 couchés ;
  - niche 2 : 6 livres debout et un petit vase blanc ;
  - niche 3 : 4 dictionnaires en `plante`, avec 1 à 4 filets, et un vase ventru en `accent` ;
  - niche 4 : les 4 livres-diplômes, et un réveil à cloches sur 17 h 30 ;
  - niche 5 : une bougie allumée et 3 livres couchés.

  Les quatre livres-diplômes `mob_bibliotheque_livre_1` à `_4` sont des objets enfants fermés (`pf_anim = "livre"`, `pf_course = 0.12`). Chacun a deux plats et un dos biseautés à 0,001 m, et un bloc de pages en retrait. Son dos porte deux filets et un sceau. Point de caméra `cam_education` et sa cible. Règle 26 (livre qui sort) ajoutée. `lib/` inchangée. L'aperçu montre A01 à A07, importés dans `APERCU_CONTEXTE`.
- **Triangles** : `A08_BIBLIOTHEQUE` 5 444 / 18 000 (visé : moins de 8 000), dont :
  - 4 556 pour `mob_bibliotheque` : `noyer` 1 820, `accent` 1 090, `blanc_meuble` 988, `plante` 490, `led` 168 ;
  - 222 pour chaque livre-diplôme : couverture 186, `blanc_meuble` 36.
- **Primitives** : 13 / 13 (meuble 5 ; chaque livre 2) ; cumul de la pièce : 62 (A01 à A07) + 13 = 75, moins de 100 (règle 18).
- **Poids** : `export/a08.glb` 304 992 octets (7 nœuds dont 2 vides, 5 maillages, 6 matériaux, aucune texture). Empreinte `676dd0d8…`.
- **Origines** (repère de la pièce, Z vertical, aucune rotation) :
  - `mob_bibliotheque` (0 ; 1,05 ; 0) ;
  - livres, au milieu du bas du dos : `_1` (0,28 ; 0,8425 ; 1,175), `_2` (0,28 ; 0,8995 ; 1,175), `_3` (0,28 ; 0,9495 ; 1,175), `_4` (0,28 ; 1,0035 ; 1,175) ;
  - `cam_education` (1,62 ; 1,05 ; 1,30) ; `cible_education` (0,28 ; 1,05 ; 1,155).
- **Décision de Loïc** : en vue isométrique, la bibliothèque cache le bout gauche du bureau contre le mur, là où x + (y − 1,35) < 0,30. Cela couvre la face du pied-panneau et du chant du plateau en y = 1,5 sur 0,146 m de large, et un triangle de 0,15 m de côté sur le plateau, dans le coin. C'est accepté : c'est l'ombre géométrique du meuble aux positions du prompt.
- **Écarts** :
  - livres fixes : plats et dos de 0,006 m, pages en retrait de 0,005 m en haut seulement, arêtes du retrait sans biseau ;
  - dimensions, couleurs et profondeurs des livres fixes, et formes des vases, choisies dans les limites du prompt ;
  - filets « espacés de 0,014 m » lus de bas à bas ;
  - repères de 12, 3, 6 et 9 h ajoutés au réveil ;
  - cloches sur tiges et pieds inclinés, posés à plat sur une face du boîtier, à 0,01 mm près ;
  - flamme 1 mm au-dessus de la mèche ;
  - faces du creux fermé derrière la plinthe retirées ;
  - tablettes et fond complets sous et derrière les livres mobiles.

  Détails dans [le rapport](../docs/rapports/A08.md).

## A07 · Tableau de liège (2026-12-15)

- **Résumé** : tableau de liège cliquable `obj_tableau_liege` (section `projects`) sur le mur droit, entre le pilier et la fenêtre. Il a un cadre en noyer de 0,8 × 0,65 m, profilé de 0,025 m, biseauté à 0,003 m. Son liège en `parquet` est semé de 60 grains plats en `noyer`, tirés avec une graine fixe. Deux fiches punaisées sont des objets enfants que le site décroche (`pf_anim = "fiche"`) :
  - `obj_tableau_liege_fiche_1` : 9 barres et une courbe à flèche ;
  - `obj_tableau_liege_fiche_2` : une fenêtre de navigateur à 3 pastilles, avec la pièce en isométrique et sa fenêtre.

  Chaque fiche porte aussi un titre et 3 lignes en vagues, et une punaise à 12 côtés. L'inclinaison est portée par la rotation de l'objet (+2° et −3° autour de Y). Point de caméra `cam_projects` et sa cible. Règle 25 (fiche qui se décroche) ajoutée. `ordonner`, `cle_point`, `ruban` et `union` sont passées dans `lib/outils.py`, sans changer les `.glb` d'A00 à A06. L'aperçu montre A01 à A06, importés dans `APERCU_CONTEXTE`.
- **Triangles** : `A07_TABLEAU_LIEGE` 1 622 / 4 000, dont :
  - 405 pour `obj_tableau_liege` : cadre 192, grains 211, liège 2 ;
  - 601 pour `obj_tableau_liege_fiche_1` : feuille 12, dessins `ecran` 450, courbe et flèche 57, punaise 82 ;
  - 616 pour `obj_tableau_liege_fiche_2` : feuille 12, dessins `ecran` 490, pastilles et fenêtre 32, punaise 82.
- **Primitives** : 8 / 8 (tableau 2 : `noyer`, `parquet` ; chaque fiche 3 : `blanc_meuble`, `ecran`, `accent`) ; cumul de la pièce : 54 (A01 à A06) + 8 = 62, moins de 100 (règle 18).
- **Poids** : `export/a07.glb` 95 208 octets (5 nœuds dont 2 vides, 3 maillages, 5 matériaux, aucune texture).
- **Origines** (repère de la pièce, Z vertical) : `obj_tableau_liege` (0,914 ; 3,6 ; 1,40), contre le mur, au milieu du bas du cadre, sans rotation ; `obj_tableau_liege_fiche_1` (0,729 ; 3,583 ; 1,725), centre du dos, rotation Y +2° ; `obj_tableau_liege_fiche_2` (1,099 ; 3,583 ; 1,725), rotation Y −3° ; `cam_projects` (0,914 ; 2,35 ; 1,725) ; `cible_projects` (0,914 ; 3,585 ; 1,725).
- **Écarts** :
  - feuilles sans biseau (2 mm d'épaisseur) ;
  - barres centrées sur u = −0,108 + 0,027 k : elles vont de −0,115 à 0,115 ;
  - coordonnées de la fenêtre, du titre et des lignes prises sur l'axe des traits ;
  - titre et lignes en `ecran` ;
  - pointe de la flèche 12 mm au-delà de (0,100 ; 0,140) ;
  - grains de largeur réelle 4,0 à 8,5 mm (tirage rejeté hors de 4 à 9 mm) ;
  - punaise en léger tronc de cône puis bord adouci, dessus plat ;
  - traits plats réunis par `union` puis nettoyés comme le dessus d'un relief d'A05 ;
  - image (c bis) ajoutée, (d) rendue sans les faces arrière.

  Détails dans [le rapport](../docs/rapports/A07.md).

## A06 · Tableau blanc (2026-12-15)

- **Résumé** : tableau blanc cliquable `obj_tableau_blanc` (section `about`) sur le mur gauche, au-dessus du bureau : cadre chromé de 1,2 × 0,66 m, surface blanche, rebord chromé en L, 3 feutres (`ecran`, `accent`, `plante`) et une brosse posés sur le rebord. Écriture `obj_tableau_blanc_ecriture`, objet enfant d'une seule primitive (`pf_anim = "ecriture"`) : 21 traits plats rangés dans l'ordre du tracé (titre de 3 mots en vagues, soulignement, 3 lignes avec case, coche et mots, pyramide et ses 2 séparations), pour que le site la fasse apparaître triangle après triangle. Point de caméra `cam_about` et sa cible. Règle 24 (écriture qui se trace) ajoutée. L'aperçu montre A01 à A05, importés dans `APERCU_CONTEXTE`. Librairie inchangée.
- **Triangles** : `A06_TABLEAU_BLANC` 1 766 / 3 000, dont 776 pour `obj_tableau_blanc` (cadre 252, rebord 156, surface 2, feutres 92 chacun, brosse 90) et 990 pour `obj_tableau_blanc_ecriture`.
- **Primitives** : 6 / 6 (`obj_tableau_blanc` 5 : `chrome`, `blanc_meuble`, `ecran`, `accent`, `plante` ; `obj_tableau_blanc_ecriture` 1 : `ecran`) ; cumul de la pièce : 48 (A01 à A05) + 6 = 54, moins de 100 (règle 18).
- **Poids** : `export/a06.glb` 104 028 octets (4 nœuds dont 2 vides, 2 maillages, 5 matériaux, aucune texture).
- **Origines** (repère de la pièce, Z vertical) : `obj_tableau_blanc` (0 ; 2,3 ; 1,785), au mur, au bas du rebord ; `obj_tableau_blanc_ecriture` (0 ; 2,3 ; 1,785), position locale nulle, sans rotation ; `cam_about` (1,45 ; 2,3 ; 2,12) ; `cible_about` (0,012 ; 2,3 ; 2,12).
- **Écarts** : feutres posés sur leur capuchon (rayon 0,0078 m, corps 0,8 mm au-dessus du rebord), sans biseau ; dessus de la lèvre et arêtes arrière de ses bouts biseautés à 0,0015 m (à 0,003 m, les biseaux se chevauchaient sur la lèvre de 0,005 m) ; haut des bouts du rebord sans biseau, arête avant du bas du cadre biseautée sur toute sa longueur et dessus du rebord retiré seulement sous l'appui du cadre (x < 0,017), pour ne laisser aucune fente au coin cadre/rebord ; faces du biseau de la brosse remises à la couleur de leur pièce ; pièces biseautées recopiées dans un ordre fixe (`ordonner`), sans quoi `a06.glb` changeait d'un lancement à l'autre ; coche ramenée à 5,88 mm de sa case ; séparations de la pyramide tracées de haut en bas. Détails dans [le rapport](../docs/rapports/A06.md).

## A05 · Objets cliquables du bureau (2026-12-15)

- **Résumé** : trois objets cliquables posés dans les places laissées par A04. Lampe-lanterne `obj_lampe` (section `lamp`, bascule jour et nuit, sans point de caméra) : socle, 4 montants, corps lumineux en `led`, 4 traverses, toit (plaque et tronc de pyramide), anse chromée. Mug `obj_mug` (section `contact`) : 24 côtés, bord arrondi, extérieur vert, intérieur crème, café, anse en C. Carnet de croquis ouvert `obj_carnet` (section `drawing`) : couverture en noyer, deux blocs de pages, la pièce du Studio en isométrique à gauche et une raquette de tennis à droite ; sa page `obj_carnet_page`, objet enfant (`pf_anim = "page"`), porte un cube en fil de fer au recto et un ballon de basket au verso, et tourne de 0 à 180° autour de la reliure. Points de caméra `cam_contact` et `cam_drawing` et leurs cibles. Règles 22 (page qui tourne) et 23 (section sans caméra) ajoutées. L'aperçu montre A01 à A04, importés dans `APERCU_CONTEXTE`. Librairie inchangée.
- **Triangles** : `A05_OBJETS_BUREAU` 3 421 / 6 000, dont 1 511 pour `obj_carnet`, 864 pour `obj_carnet_page`, 534 pour `obj_mug` et 512 pour `obj_lampe`.
- **Primitives** : 11 / 11 (`obj_lampe` 3, `obj_mug` 3, `obj_carnet` 3, `obj_carnet_page` 2) ; cumul de la pièce : 37 (A01 à A04) + 11 = 48, moins de 100 (règle 18).
- **Poids** : `export/a05.glb` 186 604 octets (8 nœuds dont 4 vides, 4 maillages, 7 matériaux, aucune texture).
- **Origines** (repère de la pièce, Z vertical) : `obj_lampe` (0,15 ; 3,0 ; 0,75) ; `obj_mug` (0,50 ; 2,985 ; 0,75) ; `obj_carnet` (0,52 ; 2,75 ; 0,75) ; `obj_carnet_page` (0,52 ; 2,75 ; 0,763), sur la reliure, position locale (0 ; 0 ; 0,013), sans rotation ; `cam_contact` (1,0 ; 2,75 ; 1,1) ; `cible_contact` (0,50 ; 2,985 ; 0,7975) ; `cam_drawing` (0,90 ; 2,75 ; 1,20) ; `cible_drawing` (0,52 ; 2,75 ; 0,763).
- **Écarts** : dessins faits de traits dont l'union est calculée par une triangulation de Delaunay contrainte (aucun recouvrement), dessus soudé à 1 µm et nettoyé avant de tirer les flancs ; anse de la lanterne en demi-cercle sur deux pieds droits (un demi-cercle seul, de z = 0,95 à 1,0, déborderait du dessus du toit) ; anse du mug de section 0,012 m (en x) × 0,008 m (dans son plan), dont les bouts entrent de 1,2 à 2,0 mm dans la paroi (corde du 24-gone), seule traversée au sein d'un objet ; biseaux : socle et plaque 0,003 m à 2 segments, montants 0,001 m sur leurs arêtes verticales, couverture 0,001 m, aucun sur le corps lumineux, les traverses, le tronc de pyramide, les anses, les blocs, la feuille et les traits ; cube dessiné en perspective cavalière (en isométrique, le sommet caché tombe sur le sommet avant) ; épaisseurs des murs et de la dalle exagérées dans le dessin de la pièce ; en vue isométrique et depuis `cam_drawing`, seule la page cache une partie du carnet. Détails dans [le rapport](../docs/rapports/A05.md).

## A04 · Poste informatique (2026-12-15)

- **Résumé** : écran incurvé cliquable `obj_ecran` (section skills) : dalle de 0,8 × 0,35 m courbée sur un rayon de 1,5 m (bords avancés jusqu'à x = 0,2543), 5 fenêtres en relief (corps, barre de titre, 3 lignes), pied et bandeau LED au dos. Décor : grand tapis de bureau, clavier à 59 touches, souris, horloge qui affiche 17:30, pot à 4 crayons et pile de 3 livres. Point de caméra `cam_skills` et sa cible `cible_skills`. Règles 20 (cibles de caméra) et 21 (course d'un tiroir) ; A03 reçoit ses cibles et `pf_course`. L'aperçu montre A01, A02 et A03, importés dans `APERCU_CONTEXTE`.
- **Triangles** : A04 (objets et décor additionnés) 4 088 / 12 000, dont 1 222 pour `obj_ecran`, 1 800 pour `deco_clavier`, 318 pour `deco_livres`, 308 pour `deco_horloge`, 242 pour `deco_pot_crayons`, 176 pour `deco_souris` et 22 pour `deco_tapis_bureau`.
- **Primitives** : 18 / 18 (`obj_ecran` 4, `deco_livres` 4, `deco_horloge` 3, `deco_pot_crayons` 3, `deco_clavier` 2, `deco_souris` 1, `deco_tapis_bureau` 1).
- **Poids** : `export/a04.glb` 311 680 octets (9 nœuds dont 2 vides, 7 maillages, 9 matériaux, aucune texture).
- **Origines** (repère de la pièce, Z vertical) : `obj_ecran` (0,17 ; 2,1 ; 0,75) ; `deco_tapis_bureau` (0,48 ; 2,1 ; 0,75) ; `deco_clavier` (0,53 ; 2,02 ; 0,754) ; `deco_souris` (0,53 ; 2,33 ; 0,754) ; `deco_horloge` (0,2 ; 1,6 ; 0,75) ; `deco_pot_crayons` (0,27 ; 2,62 ; 0,75) ; `deco_livres` (0,1325 ; 2,78 ; 0,75) ; `cam_skills` (1,0 ; 2,1 ; 1,2) ; `cible_skills` (0,2 ; 2,1 ; 1,075).
- **Écarts** : dalle facettée (12 colonnes, sommets sur l'arc) et toutes ses pièces courbées par le même décalage, découpées aux coupes de la dalle ; pas de biseau sur les reliefs de l'écran, le bandeau LED, les chiffres, le tapis, les livres et les crayons ; horloge dont le corps s'arrête à x = 0,224 pour garder les chiffres dans la boîte ; livre du haut réduit à 0,095 × 0,145 m pour reposer entièrement sur celui du dessous ; sur la vue depuis `cam_skills`, l'avant du socle est coupé par le bas de l'image. Détails dans [le rapport](../docs/rapports/A04.md).

## A03 · Bureau et chaise (2026-12-15)

- **Résumé** : bureau blanc contre le mur gauche (plateau 0,7 × 1,6 m, pied-panneau à l'avant, caisson à 5 façades côté pilier, sur socle en retrait), dont les 2 tiroirs du haut sont des objets enfants qui s'ouvrent (bac logé dans une niche de 0,5 m) ; chaise ergonomique devant (étoile chromée à 5 roulettes, colonne, assise, dossier incurvé à cadre et maille en retrait, appui-tête, accoudoirs), dont l'assise est un objet enfant qui pivote. Points de caméra `cam_experience` et `cam_cv`. L'aperçu montre A01 et A02, importés dans `APERCU_CONTEXTE` par la nouvelle fonction `importer_contexte`. `lire_glb.py` compose les transformations des parents et affiche la hiérarchie.
- **Triangles** : `A03_BUREAU_CHAISE` 3 084 / 20 000, dont 484 pour `mob_bureau`, 202 pour chaque tiroir, 826 pour `mob_chaise` et 1 370 pour `mob_chaise_assise`.
- **Poids** : `export/a03.glb` 245 348 octets (7 nœuds dont 2 vides, 5 maillages, 3 matériaux, aucune texture).
- **Origines** (repère de la pièce, Z vertical) : `mob_bureau` (0,35 ; 2,3 ; 0) ; `mob_bureau_tiroir_1` (0,66 ; 2,89 ; 0,6508) et `mob_bureau_tiroir_2` (0,66 ; 2,89 ; 0,5204), centres de la face avant de leur façade ; `mob_chaise` (1,05 ; 2,1 ; 0), tournée de 20° autour de la verticale ; `mob_chaise_assise` (1,05 ; 2,1 ; 0,42), rotation locale nulle ; `cam_experience` (1,7 ; 2,3 ; 1,25) ; `cam_cv` (2,3 ; 1,0 ; 1,4).
- **Course des tiroirs** : 0,40 m conseillée (le bac reste engagé de 0,08 m dans sa niche) ; 0,48 m au plus avant que le bac quitte la niche. Rien ne se coupe de 0,001 à 0,47 m, ni pendant un tour complet de l'assise.
- **Décision de Loïc** : la chaise reste telle quelle, même si son dossier cache la moitié gauche des façades du caisson dans la vue isométrique.
- **Écarts** : façades en relief de 0,005 m entre x = 0,655 et 0,66 (le caisson, façades comprises, s'arrête à 0,66) ; façades mobiles qui débordent leur niche de 0,012 m, posées sur le caisson quand elles sont fermées (83 paires de triangles confondus, dos à dos, dans le plan x = 0,655, à l'intérieur d'A03) ; dos des façades mobiles sans biseau ; biseaux et segments non fixés par le prompt choisis dans la règle 19 ; un sommet de roulette recalé à z = 0 après le biseau. Détails dans [le rapport](../docs/rapports/A03.md).
- **Ajout (A04, 2026-12-15)** : objets vides `cible_experience` (0,66 ; 2,89 ; 0,5856) et `cible_cv` (1,05 ; 2,1 ; 0,7) dans `A03_BUREAU_CHAISE_CAMERAS` (règle 20) ; extra `pf_course = 0.4` sur les deux tiroirs (règle 21, calculé par `PROF_BAC − RECOUVREMENT_BAC`) ; point `cam_experience` baissé de (1,7 ; 2,3 ; 1,25) à (1,7 ; 2,3 ; 0,85), décision de Loïc : plus haut, le chant du plateau cachait les 11 mm du haut du tiroir 1 fermé. `export/a03.glb` passe à 245 648 octets (9 nœuds dont 4 vides) ; maillages, matériaux et bloc binaire inchangés ; seule transformation changée, celle de `cam_experience`. Voir [le rapport A04](../docs/rapports/A04.md).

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
- **Erratum (A03, 2026-12-15)** : `export/a00.glb` pèse 190 384 octets, et non 190 404 ; voir l'erratum du rapport A00.
