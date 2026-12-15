# Journal des assets 3D

Une entrée par étape Axx, la plus récente en haut : date, étape, résumé, triangles par collection et budget, poids du `.glb`, écarts.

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
