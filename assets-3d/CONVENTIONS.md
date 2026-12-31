# Conventions des assets 3D

Règles propres aux assets du « Studio », en complément de [docs/CONVENTIONS_APP.md](../docs/CONVENTIONS_APP.md). On ne change jamais le numéro d'une règle : une règle abandonnée est barrée et remplacée par une nouvelle, ajoutée à la suite.

## Règles de production

1. **Palette** : la table ci-dessous est la source unique, recopiée dans `scripts/lib/palette.py`. Les scripts ne contiennent aucune autre couleur en dur. Les valeurs sont en sRGB (hexadécimal) ; la librairie les convertit en linéaire pour Blender.

   | Clé | Rôle | Hex |
   | --- | --- | --- |
   | mur_lumiere | Murs, côté lumière | #E9D3BF |
   | mur_ombre | Murs, côté ombre | #C8A68C |
   | parquet | Sol, parquet clair | #D69A63 |
   | brique | Pilier en briques | #6B3A2A |
   | brique_joint | Joints de briques | #4A2A20 |
   | blanc_meuble | Bureau, caisson | #F1ECE4 |
   | noyer | Étagères, bibliothèques | #5E3F2D |
   | tapis | Tapis | #E8D8C3 |
   | chaise | Chaise ergonomique | #DAD6CF |
   | chrome | Métal, piètement | #B8BCC0 |
   | accent | Vases, lampe champignon | #D4562B |
   | plante | Plantes | #6E8A48 |
   | fenetre | Fenêtre éclairée | #FFF0D2 |
   | led | Lumière LED et lampe | #FFB45C |
   | fond | Fond et sol réfléchissant | #B7BDB2 |
   | lisere | Bande au sommet des murs, éteinte la nuit | #FFB45C |
   | neon | Lettres « ON AIR » et liserés du meuble à vinyles, allumés la nuit (règle 41) | #FF2A38 |
   | jaune | Boîtier et cadran de l'horloge murale | #F2B705 |
   | ecran | Écran éteint | #1E2126 |
   | ecran_allume | Face avant de la dalle de l'écran, allumée | #8FB2FF |
   | papier | Papier des lampions, face de l'enseigne | #FFDC93 |
   | affiches | Affiche du pin, pochettes et cases du Rubik's Cube, couleur moyenne (règle 39) | #C4B5A6 |

2. **Matériaux** : un matériau Principled BSDF par clé de palette, nommé `mat_<clé>`, partagé entre les objets (pas de copie `.001`). Rugosité par défaut 0,6 ; `chrome` a un métallique de 1,0 et une rugosité de 0,25 ; `fenetre`, `led`, `lisere`, `neon` et `ecran` peuvent recevoir une émission. Pas de texture image avant le bake (A14) ; depuis, une seule : celle de la règle 39.
3. **Préfixes d'objets** :
   - `sol_`, `mur_` : structure ;
   - `mob_` : mobilier ;
   - `obj_` : objet cliquable, porte `pf_section` ;
   - `deco_` : décor sans interaction ;
   - `cam_` : objet vide, point de caméra ;
   - `lum_` : lumière, jamais exportée ;
   - `test_` : scène d'essai d'A00 seulement.
4. **Collections** : PIECE, MOBILIER, OBJETS, DECOR et CAMERAS sont exportées ; LUMIERES et APERCU ne le sont jamais. Chaque étape Axx range ses objets dans une sous-collection à son nom (par exemple `A03_BUREAU_CHAISE` dans MOBILIER) et ne supprime que celle-là. Un nom de collection est unique dans un .blend : la sous-collection d'une étape dans CAMERAS porte le suffixe `_CAMERAS` (par exemple `A06_TABLEAU_BLANC_CAMERAS`).
5. **Extras** :
   - `pf_section` (texte : about, skills, experience, projects, education, cv, music, tennis, basket, drawing, contact, lamp) sur l'objet racine cliquable ;
   - `pf_anim` (texte : tiroir, pivot, rotation, rebond, balance) sur un objet animé, avec son origine sur le pivot ;
   - `pf_asset` (texte : identifiant de l'étape, par exemple `A03`) sur chaque objet exporté.
6. ~~**Biseaux** : arêtes vives interdites sur les meubles ; modificateur Bevel (largeur de 0,005 à 0,02 m selon la taille, 2 segments au plus), appliqué à l'export.~~ Remplacée par la règle 19 (A02).
7. **UV de bake** : chaque maillage exporté reçoit une deuxième carte UV nommée `uv_bake`, sans chevauchement (Smart UV Project, marge 0,02), en plus de `UVMap`. Le bake lui-même est fait en A14.
8. **Budgets de triangles par étape** (dépassement = ERREUR dans la console, et le script échoue) :

   | Étape | Budget |
   | --- | --- |
   | A01 | 6 000 |
   | A02 | 8 000 |
   | A03 | 14 000 |
   | A04 | 12 000 |
   | A05 | 6 000 |
   | A06 | 3 000 |
   | A07 | 4 000 |
   | A08 | 18 000 |
   | A09 | 10 000 |
   | A10 | 15 000 |
   | A11 | 15 000 |
   | A12 | 21 000 |
   | A13 | 2 000 |
   | A15 | 5 000 |
   | A16 | 500 |
   | A18 | 10 000 |
   | Réserve | 500 |
   | **Total** | **150 000** |

9. **Aperçu** : chaque étape rend `assets-3d/apercus/<axx>.png`, 1600 × 1200, caméra orthographique en vue isométrique (rotation X 54,7356°, Y 0°, Z 45°, placée du côté x > 3,6, y < 0, cadrée sur la pièce entière ou sur l'asset), éclairage de la collection APERCU : un soleil chaud (#FFD9A8, venant de l'avant droit de la pièce, direction (1 ; −0,45 ; 0,9), `ORIGINE_SOLEIL` dans `scripts/lib/apercu.py` : il éclaire la face intérieure du mur droit et n'entre pas par la fenêtre ; la lumière du jour à travers la fenêtre sera réglée en A14) et un ciel de monde #B7BDB2. Moteur EEVEE, 16 échantillons. Sous la pièce, un plan `apercu_sol_fond` de 30 × 30 m (matériau à part `mat_apercu_sol_fond`, couleur `fond`, rugosité 0,15, spéculaire 1,0) donne un reflet léger ; le traçage de rayons d'EEVEE est activé (`use_raytracing`, méthode `SCREEN`), ce qui adoucit aussi la lumière dans la pièce. Avec le traçage, le PNG peut varier de quelques pixels d'un lancement à l'autre : seul le .glb doit être identique à l'octet.
10. **Export** : `assets-3d/export/<axx>.glb` pour une étape d'essai ; la pièce entière sera `room.glb` (assemblage décidé plus tard). Contrôle par `npx @gltf-transform/cli inspect`, sortie collée dans le rapport. Les `.glb` d'étape ne sont jamais compressés : Blender les lit pour le bake. Seul `room.glb` l'est, avec Meshopt, à la fin de `npm run piece` (depuis A19, règle 44) ; ni KTX2, ni Draco.

## Décisions de base

11. **Scripts seulement** : les assets sont produits uniquement par des scripts Python (bpy), lancés sans fenêtre avec la commande de [README.md](README.md). Si le `.blend` n'existe pas, le script le crée et le sauvegarde. Rien ne se modifie à la main dans un `.blend`. Aucun add-on tiers.
12. **Idempotence** : chaque script supprime puis reconstruit seulement ses propres collections ; le relancer donne le même résultat, sans doublon. Tout aléatoire a une graine fixe. Les scripts importent `scripts/lib` en ajoutant son dossier au `sys.path` à partir de `__file__`.
13. **Unités et axes** : 1 unité = 1 m ; Z vers le haut dans Blender ; export glTF en +Y vers le haut. Origine d'un objet au sol, au centre de sa base, sauf objet animé (origine sur son pivot).
14. **Noms** : objets en snake_case sans accents ; collections en MAJUSCULES.
15. **Fichiers exportés** : glTF binaire (`.glb`), modificateurs appliqués, propriétés personnalisées (extras) exportées, sans caméras ni lumières, limité aux collections voulues. Les `.blend` ne sont pas versionnés ; les `.glb` (`export/`) et les aperçus PNG (`apercus/`) le sont.
16. **Lecture par le site** : `pf_section` repère un objet cliquable ; des objets vides `cam_<section>` donnent les points de caméra. Aucun nom d'objet n'est codé en dur dans le site.
17. **Pièce** : 3,6 m × 3,6 m, hauteur 2,6 m, dalle de sol de 0,12 m. Deux murs seulement : le mur gauche le long de l'axe Y en x = 0, le mur droit le long de l'axe X en y = 3,6. La surface utile va de (0, 0) à (3,6, 3,6), dessus à z = 0. Les faces intérieures des murs sont en x = 0 et y = 3,6, et leur épaisseur (0,1 m) est à l'extérieur. La dalle passe sous les murs : elle va de (−0,1, 0) à (3,6, 3,7). Vue en 3/4 depuis le coin avant (caméra du côté x > 3,6, y < 0).
18. **Budgets de la pièce** : 150 000 triangles au plus pour toute la pièce ; `room.glb` de 5 Mo au plus une fois compressé, ce que fait `npm run piece` (depuis A19, règle 44) ; 105 appels de dessin au plus (décision de Loïc en A18b ; moins de 100 avant).
19. **Biseaux** (remplace la règle 6) : arêtes vives interdites sur les meubles et les menuiseries. Le biseau est taillé dans la géométrie avec `bmesh.ops.bevel`, avant le calcul des cartes UV ; jamais par le modificateur Bevel, dont le bruit dans les UV change le .glb d'un lancement à l'autre (constaté en A01). Largeur : de 0,005 à 0,02 m selon la taille pour un meuble ; 0,003 m pour une petite pièce (lame de parquet, cadre, croisillon). 2 segments au plus. Seule exception : la scène d'essai d'A00, figée.
20. **Cibles de caméra** (complète les règles 3 et 16) : chaque point `cam_<section>` a un objet vide `cible_<section>`, sans rotation, dans la même sous-collection `_CAMERAS`. Le site place la caméra sur `cam_<section>` et la fait regarder vers `cible_<section>`.
21. **Course d'un tiroir** (complète la règle 5) : un objet `pf_anim = "tiroir"` porte l'extra `pf_course` (nombre, en mètres), sa course d'ouverture conseillée. Il glisse le long de son axe X local, vers x positif (le même axe dans Blender et dans le .glb).
22. **Page qui tourne** (complète la règle 5) : `pf_anim = "page"` marque une page, objet enfant de son carnet, avec son origine sur la reliure. Elle tourne autour de son axe X local, de 0° (posée à droite) à +180° (posée à gauche) ; même axe et même sens dans Blender et dans le .glb.
23. **Section sans caméra** (complète les règles 16 et 20) : un objet `pf_section` sans point `cam_<section>` agit sur place au clic, sans déplacer la caméra. C'est le cas de `lamp`, qui bascule le jour et la nuit.
24. **Écriture qui se trace** (complète la règle 5) : `pf_anim = "ecriture"` marque un dessin fait d'une seule primitive, enfant de son support, dont les triangles sont rangés dans l'ordre du tracé. Le site le fait apparaître en affichant de plus en plus de triangles, du premier au dernier ; l'objet ne bouge pas. L'optimisation d'A14 ne doit pas changer l'ordre de ces triangles.
25. **Fiche qui se décroche** (complète la règle 5) : `pf_anim = "fiche"` marque une fiche punaisée, objet enfant de son tableau, avec son origine au centre de son dos. Elle s'éloigne du tableau le long de son axe local sortant (y négatif dans Blender, z positif dans le .glb). Son inclinaison est portée par la rotation de l'objet, pour que le site puisse la redresser. Quand un tableau porte plusieurs fiches, le site les lit de gauche à droite.
26. **Livre qui sort** (complète les règles 5 et 21) : `pf_anim = "livre"` marque un livre rangé debout, objet enfant de son meuble, avec son origine au milieu du bas de son dos (la face visible). Il glisse le long de son axe X local, vers x positif (le même axe dans Blender et dans le .glb), de la longueur donnée par l'extra `pf_course` (nombre, en mètres). Quand un meuble porte plusieurs livres mobiles, le site les lit de gauche à droite, vus de face.
27. **Disque qui tourne** (complète la règle 5) : `pf_anim = "rotation"` marque un disque, objet enfant de son meuble, avec son origine sur son axe. Il tourne sur lui-même autour de son axe vertical local (Z dans Blender, Y dans le .glb), dans le sens des aiguilles d'une montre vu de dessus, à 33 tours 1/3 par minute (200° par seconde). Le site le fait tourner quand la musique joue et l'arrête quand elle est coupée.
28. **Cordes qui vibrent** (complète la règle 5) : `pf_anim = "cordes"` marque les cordes d'un instrument, objet enfant de l'objet qui porte l'instrument, avec son origine au milieu de leur longueur. Les cordes suivent l'axe Z local de l'objet des cordes (Y dans le .glb) et sont découpées en segments ; si l'instrument est penché, c'est la rotation de l'objet des cordes qui porte l'inclinaison. Le site les déforme le long de l'axe X local, en travers des cordes : au plus 1,5 mm au milieu, rien aux deux bouts. L'objet lui-même ne bouge pas.
29. ~~**Objet qui bascule** (complète la règle 5) : `pf_anim = "bascule"` marque un objet posé et penché contre un autre, avec son origine au sol, sous son pied. Son inclinaison est portée par sa rotation. Au clic, il pivote autour de son axe local X (X aussi dans le .glb), de 6° au plus, dans le sens qui l'écarte de son appui, puis revient à sa position de départ.~~ Remplacée par la règle 38 (A16) : la raquette n'est plus posée au sol.
30. **Ballon qui rebondit** (complète les règles 5 et 21) : `pf_anim = "rebond"` marque un ballon, avec son origine au sol, sous son centre. Il monte et descend le long de l'axe vertical (Z dans Blender, Y dans le .glb) ; l'extra `pf_course` (nombre, en mètres) donne la hauteur du premier rebond. Il revient à sa position de départ.
31. **Vue propre** (complète les règles 16 et 20) : quand deux objets ouvrent la même section, l'un d'eux peut porter l'extra `pf_vue` (texte). Au clic, le site place alors la caméra sur `cam_<pf_vue>`, la fait regarder vers `cible_<pf_vue>`, et peut ouvrir l'onglet du même nom dans le panneau de la section. Sans `pf_vue`, la règle 16 s'applique.
32. **Décor fixe et appels de dessin** (complète la règle 18) : un maillage est du décor fixe quand ni lui ni aucun de ses parents ne porte `pf_section` ou `pf_anim`. En A14, tout le décor fixe de la pièce est regroupé en un maillage par matériau ; les autres objets ne sont jamais regroupés. Les appels de dessin de la règle 18 se comptent après ce regroupement : primitives des objets cliquables ou animés, plus nombre de matériaux du décor fixe. Les aiguilles de l'horloge (règle 43) comptent comme objets animés : un appel chacune. Chaque étape affiche ce nombre.
33. **Bug caché** (complète les règles 3, 5, 16 et 21) : le préfixe `bug_` et l'extra `pf_bug` (nombre entier, de 1 à 5) marquent un insecte caché, cliquable sans ouvrir de section ni déplacer la caméra. `pf_anim = "insecte"` : il marche tout droit le long de son axe X local, vers x positif (le même axe dans Blender et dans le .glb), de 0 à `pf_course` (nombre, en mètres), fait demi-tour sur place autour de son axe sortant (Z local dans Blender, Y local dans le .glb), revient à son point de départ, refait demi-tour et recommence. Son origine est sur son support, sous son corps, au début du trajet, et la rotation de l'objet porte l'orientation du support. Au clic, il s'arrête et disparaît, et le site compte un bug corrigé. Si le visiteur a demandé moins d'animations, il reste immobile.
34. **Assemblage de la pièce** (complète la règle 10) : `room.glb` est produit par `npm run piece` à partir de `a01.glb` à `a13.glb`, de `a15.glb`, de `a16.glb` et de `a18.glb` (`a18_ambiance.py`), sans changer ni nœud, ni hiérarchie, ni extra, ni origine. Il n'est jamais modifié à la main ; il est refait dès qu'un de ces fichiers change.
35. **Éclairage précalculé** (complète les règles 7, 10, 18, 32 et 34) : `npm run piece` place chaque îlot de la carte `uv_bake` de chaque maillage dans une case d'un atlas commun (mise à l'échelle et décalage seulement, écrits dans `assets-3d/export/bake/atlas.json`), puis regroupe le décor fixe en un maillage par matériau. Un îlot est un morceau de la carte dont les triangles se touchent ; le ranger îlot par îlot, et non maillage par maillage, donne au moins 100 texels par mètre en 2048 × 2048 (décision de Loïc en A14). `assets-3d/scripts/a14_eclairage.py` importe `a01.glb` à `a13.glb`, `a15.glb`, `a16.glb` et `a18.glb`, applique `atlas.json` et précalcule avec Cycles deux cartes de lumière (jour et nuit) : lumière diffuse directe et indirecte, sans la couleur des matériaux, en WebP de 2048 × 2048 dans `assets-3d/export/bake/`, avec leur facteur d'échelle dans `eclairage.json`. La force d'émission de chaque matériau, dont `lisere` et `neon`, y est aussi écrite, et le site utilise la même. Le site les applique comme `lightMap` sur le canal UV 1. Les lumières `lum_` ne sont jamais exportées. Pas de KTX2. Les cartes sont refaites dès que la géométrie ou `atlas.json` change, pas pour la seule compression de `room.glb` (règle 44, A19).
36. **Écran allumé** (complète les règles 1 et 2) : la clé de palette `ecran_allume` (#8FB2FF) est réservée à la face avant de la dalle de l'écran, avec le premier segment de son biseau, qui partage ses sommets lissés (décision de Loïc en A14). Son matériau émet de la lumière, plus fort la nuit que le jour. Le matériau `ecran` reste éteint.
37. **Lampions** (complète les règles 1 et 2) : la clé de palette `papier` (#FFDC93) est réservée au papier des lampions et, depuis A18b, à la face de l'enseigne « ON AIR » (règle 41). Son matériau n'émet rien le jour et émet de la lumière la nuit. Les lampions sont du décor fixe : ils suivent la bascule jour et nuit du site, sans être cliquables.
38. **Objet qui se balance** (complète la règle 5, remplace la règle 29) : `pf_anim = "balance"` marque un objet accroché à un mur, avec son origine sur l'axe de son crochet, au ras du mur. Au clic, il se balance dans le plan du mur, autour de l'axe qui sort du mur (Y dans Blender, Z dans le .glb pour le mur du fond), de 8° au plus de chaque côté, de moins en moins fort, puis revient à sa position de départ. Le crochet, rond et centré sur cet axe, peut faire partie de l'objet.
39. **Affiches et pochettes** (complète les règles 1, 2, 32 et 35) : la clé de palette `affiches` est réservée à l'affiche du pin, aux cinq pochettes des morceaux et aux cases du Rubik's Cube (`deco_cube`), toutes rangées dans une seule image, `assets-3d/textures/affiches.png`, de 1024 × 1024 pixels et 120 000 octets au plus, lue avec la carte `UVMap` (`TEXCOORD_0`). Cette image est dessinée par `scripts/lib/affiches.py`, appelé par `a10_meuble_vinyles.py`, `a16_tableaux.py` et `a18_ambiance.py` : formes et textes tracés par le code, polices livrées avec Blender, couleurs de la palette et au plus six teintes propres, déclarées en tête du module, plus les six aplats du cube (`CUBE`). Les pochettes sont des scènes sans texte ; leur dos et leurs tranches lisent une couleur unie de leur scène, dans la même image. Aucune image ni aucun tracé importé. C'est la seule texture image des assets. Dans le décor fixe, elle ne coûte qu'un appel de dessin ; chaque pochette en coûte un de plus. Sa couleur de palette, la moyenne de l'image, ne sert qu'à la lumière renvoyée pendant le bake. `npm run piece` ne garde `TEXCOORD_0` que pour ce matériau.
40. **Ce que les objets animés découvrent** (complète la règle 35) : les faces fermées au repos seraient noires dans les cartes de lumière. `a14_eclairage.py` fait donc une deuxième passe, avec les mêmes lumières : objets `pf_anim = "tiroir"` ouverts de leur `pf_course`, objets `pf_anim = "ecriture"` retirés. Elle remplace dans la carte les texels des tiroirs et de leur meuble que rien ne montre tiroirs fermés, et tous ceux du tableau qui porte l'écriture. Tout le reste garde la lumière de la pièce au repos. Un nouvel objet de ces deux types est pris en compte sans rien changer au script. Les pochettes (règle 42) ont leurs propres passes : retirées, pour ce qu'elles cachent au repos (fond des niches, pochettes voisines, mur, tasseaux) ; puis seules, hors de leur place, pour leurs faces fermées au repos.
41. **Enseigne et liserés rouges** (complète les règles 1, 2, 32 et 35 ; réécrite en A18b, où le néon « LOÏC » est retiré) : la clé de palette `neon` est réservée aux lettres « ON AIR » de l'enseigne (`deco_enseigne`, un caisson au mur droit, au-dessus de la platine) et aux liserés des quatre niches du meuble à vinyles (`deco_lisere_vinyles`), produits par `a18_ambiance.py`. Les lettres sont des traits tracés par le code, sans police. Le jour, rien n'émet, mais les formes et le mot restent lisibles ; la nuit, le matériau émet de la lumière et le bake éclaire en rouge le mur, la platine, les niches et le parquet (`lum_enseigne_*`, `lum_niche_*`). Comme les lampions (règle 37), l'enseigne, les liserés et la guirlande (`deco_guirlande`, ampoules en `led`) sont du décor fixe : ils suivent la bascule jour et nuit du site, sans être cliquables.
42. **Pochettes des morceaux** (complète les règles 5, 21, 32 et 39) : `pf_anim = "pochette"` marque la pochette d'un morceau, un objet fermé d'une seule primitive (`affiches`), de 0,315 m de côté. L'extra `pf_morceau` (texte) est l'identifiant du morceau dans le catalogue du site (`src/musique/catalogue.ts`). Repère local, le même pour toutes : la scène regarde vers y négatif dans Blender (z positif dans le .glb), son haut est vers z (y dans le .glb), sa droite vers x.
    - **Rangée dans un meuble** : objet enfant du meuble, avec son origine au milieu du bas de la tranche visible. Elle sort le long de son axe X local, vers x **négatif** (le même axe dans Blender et dans le .glb), de la longueur donnée par `pf_course` (nombre, en mètres). C'est l'inverse des tiroirs et des livres : la tranche visible est à gauche de la scène.
    - **Au mur** : objet à la racine, sans `pf_section` ni `pf_course`, avec son origine au centre de son dos. Elle s'éloigne du mur vers y local négatif (z positif dans le .glb). Le tasseau qui la porte est du décor fixe.
    - **Support** : un objet vide portant `pf_pose` (texte, ici `platine`) dit où poser une pochette. Le centre du dos de la pochette vient sur son origine, avec sa rotation ; pour une pochette rangée, ce point est à (0,1575 ; moitié de l'épaisseur ; 0,1575) de son origine dans Blender, soit (0,1575 ; 0,1575 ; moins la moitié de l'épaisseur) dans le .glb.
43. **Aiguilles d'une horloge** (complète les règles 5, 16, 32 et 40) : `pf_anim = "aiguille"` marque une aiguille, objet à la racine, sans `pf_section`. L'extra `pf_aiguille` (texte) dit laquelle : `heures`, `minutes` ou `secondes`. Son origine est sur l'axe de l'horloge.
    - **Axe et sens** : sans rotation, l'aiguille montre midi. Elle tourne autour de son axe X local, l'axe qui sort du mur gauche, d'un angle **négatif** pour aller dans le sens des aiguilles d'une montre vu de la pièce (le même axe et le même signe dans Blender et dans le .glb). Au repos, l'horloge marque 1 h 25.
    - **Site** : il lui donne l'heure locale du visiteur, même si celui-ci a demandé moins d'animations. Elle n'est pas cliquable.
    - **Bake** : les aiguilles sont calculées dans une passe à part, sans ombre portée, pour qu'aucune ombre ne reste peinte sur le cadran.
44. **Compression de la pièce** (complète les règles 10, 18, 24, 32, 34 et 35) : `npm run piece` finit par compresser `room.glb` avec `EXT_meshopt_compression`, déclarée requise (`outils/compression.mjs`). Deux lancements donnent les mêmes octets.
    - **Objets gardés intacts** : un nœud qui porte `pf_anim`, `pf_section`, `pf_pose` ou `pf_bug`, un point `cam_*` ou `cible_*`, et tous leurs descendants gardent exactement leur translation, leur rotation et leur échelle. Leurs positions, leurs normales et l'ordre de leurs sommets et de leurs triangles (règle 24) ne changent pas non plus, au bit près.
    - **Décor regroupé** : sommets et triangles réordonnés, positions arrondies à 4 µm près au plus, normales à 0,75° près. Tout reste en nombres à virgule flottante une fois décodé : aucun nœud ne reçoit d'échelle ni de décalage de compensation.
    - **Carte de lumière** : `TEXCOORD_1` garde une précision d'au moins 1/8 de texel sur 2048 (14 bits ou plus). Réglage retenu : 21 bits pour les objets gardés, 18 pour le décor, soit 0,008 texel au plus.
    - **Lecture** : tout lecteur de `room.glb` enregistre le décodeur Meshopt. Le site prend celui de three (`three/examples/jsm/libs/meshopt_decoder.module.js`) ; les outils et les tests gltf-transform prennent celui de `meshoptimizer`, avec `EXTMeshoptCompression`.
    - **Sources** : `a01.glb` à `a18.glb` ne sont jamais compressés, et `room.glb` n'est jamais réimporté dans Blender pour le bake.
