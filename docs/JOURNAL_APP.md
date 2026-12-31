# Journal de PORTFOLIO_BLENDER

Une entrée par étape, la plus récente en haut.

## A19 · Compression de la pièce (2026-12-31)

- **Résumé** : `room.glb` est compressé avec Meshopt à la fin de `npm run piece`, et le site le lit avec le décodeur de three. Premier chargement de 3,23 Mo au lieu de 4,99 : il reste 1,77 Mo avant la limite. Objets cliquables et animés identiques au bit près, rendu inchangé, 104 appels de dessin, aucun bake. Dépendances de développement : `meshoptimizer` 1.2.0 et `@gltf-transform/extensions` 4.5.1. Tests : 157 Vitest, 194 Playwright.
- **Fichiers créés** : `outils/compression.mjs`, `tests/unitaires/compression.test.ts`, `tests/e2e/compression.spec.ts`, `docs/rapports/A19.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A19.md](rapports/A19.md)

## A18b · Ambiance de nuit (2026-12-30)

- **Résumé** : une enseigne « ON AIR », des liserés rouges dans le meuble à vinyles et une guirlande remplacent le néon « LOÏC » et la bande lumineuse du haut des murs, éteinte la nuit. Un Rubik's Cube rejoint le bureau. Une horloge murale donne l'heure du visiteur, avec une image par seconde et aucune quand l'onglet est caché. Cartes de lumière, image de repli et image de partage refaites. 104 appels de dessin en vue d'ensemble (nouvelle limite : 105) ; premier chargement de 4,99 Mo, à 12 666 octets de la limite. Tests : 151 Vitest, 192 Playwright.
- **Fichiers créés** : `assets-3d/scripts/a18_ambiance.py`, `src/scene/horloge.ts`, `tests/unitaires/horloge.test.ts`, `tests/e2e/horloge.spec.ts`, `docs/rapports/A18b.md`.
- **Fichiers supprimés** : `assets-3d/scripts/a18_neon.py`.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A18b.md](rapports/A18b.md)

## A18 · Pochettes et néon (2026-12-29)

- **Résumé** : chaque morceau du lecteur a sa pochette dans la pièce : deux au mur, à la place de l'affiche de la montagne, et trois dans le meuble à vinyles. Un support vide attend près de la platine. Un néon « LOÏC » s'allume la nuit au-dessus de la bibliothèque. Les pochettes ne bougent pas encore (P06). Cartes de lumière, image de repli et image de partage refaites. 99 appels de dessin en vue d'ensemble, pour 100 interdits ; premier chargement de 4,94 Mo. Tests : 138 Vitest, 184 Playwright.
- **Fichiers créés** : `assets-3d/scripts/a18_neon.py`, `assets-3d/scripts/lib/pochettes.py`, `assets-3d/export/a18.glb`, `assets-3d/apercus/a18.png`, `tests/unitaires/pochettes.test.ts`, `docs/rapports/A18.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A18.md](rapports/A18.md)

## P05 · Ambiance (2026-12-29)

- **Résumé** : une vapeur légère monte du mug dans la vue Contact, en un seul appel de dessin et à 30 images par seconde au plus ; elle est absente si le visiteur demande moins d'animations. Le panneau Musique a un vrai lecteur : cinq morceaux de TAD (CC0), lancés seulement par un clic, avec un bouton dans l'en-tête ; le disque suit la musique. Deux onglets relient Musique et Guitare. Aucun morceau n'est téléchargé avant l'ouverture ; premier chargement de 4,89 Mo. Comportement sur un vrai iPhone à vérifier. Tests : 132 Vitest, 184 Playwright.
- **Fichiers créés** : `src/scene/vapeur.ts`, `src/musique/` (catalogue, lecteur, durée), `src/interface/` (`LecteurMusique.tsx`, `Onglets.tsx`, `Icones.tsx`, `Lien.tsx`, `LienExterne.tsx`, `clic-simple.ts`), `src/sons/` (cinq MP3 fournis par Loïc), `tests/unitaires/vapeur.test.ts`, `tests/unitaires/musique.test.ts`, `tests/e2e/vapeur.spec.ts`, `tests/e2e/musique.spec.ts`, `docs/rapports/P05.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/P05.md](rapports/P05.md)

## P04 · Finitions (2026-12-28)

- **Résumé** : les pages découvertes du carnet n'ont plus de taches, de jour comme de nuit : elles lisent la marge vide de la page dans la carte de lumière, et non plus l'ombre de son dessin. Le titre des panneaux garde le focus mais perd son cadre orange ; les autres éléments gardent le leur au clavier. Ni bake, ni appel de dessin en plus ; premier chargement de 4,87 Mo. Tests : 113 Vitest, 136 Playwright.
- **Fichiers créés** : `docs/rapports/P04.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : `src/scene/pages.ts`, `src/styles.css`, `tests/unitaires/animations.test.ts`, `tests/e2e/studio.spec.ts`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/P04.md](rapports/P04.md)

## P03c · Le doigt sous Linux (2026-12-28)

- **Résumé** : le test de défilement échouait encore sur GitHub. `Input.synthesizeScrollGesture` ne fait rien défiler sous Linux, même sur une page vide : l'explication « gestes perdus » de P03b était fausse. Le test envoie maintenant de vrais appuis (`Input.dispatchTouchEvent`). Reproduit puis vérifié sous Linux, avec le Chromium 1243 (la CI a le 1260) : `contenu.spec.ts`, 20 sur 20 ; panneau bloqué exprès, le test échoue. Le site ne change pas.
- **Fichiers créés**, **supprimés** : aucun.
- **Fichiers modifiés** : `tests/e2e/contenu.spec.ts`, `docs/JOURNAL_APP.md`.

## P03b · Tests stables sur la CI (2026-12-23)

- **Résumé** : deux tests verts en local échouaient sur GitHub. Le survol d'un bug visait un point que le bug avait déjà quitté : les bugs sont maintenant immobiles dans ce test, et dans celui des cinq bugs sur ordinateur, qui avait le même défaut. Le défilement au doigt répète le geste et ses vérifications ensemble, car le rendu logiciel perd des gestes et retarde des touches ; l'échec exact de la CI n'a pas été reproduit. La mesure de la vitesse du disque, fragile elle aussi sur une machine lente, est corrigée. Ni changement du site, ni relance de test, ni limite de temps globale relevée.
- **Fichiers créés** : aucun.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : `tests/e2e/animations.spec.ts`, `tests/e2e/bugs.spec.ts`, `tests/e2e/contenu.spec.ts`, `docs/rapports/P03.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/P03.md](rapports/P03.md), partie 12

## P03 · Contenu des panneaux (2026-12-23)

- **Résumé** : les 12 panneaux affichent leurs textes en français et en anglais, les deux CV se téléchargent, et le panneau Contact donne l'e-mail, LinkedIn et GitHub. Un contenu long défile sans bouger la pièce, bouton de retour toujours visible. Le site n'a plus `noindex` et porte `hreflang` et Open Graph ; l'image de repli et l'image de partage montrent la pièce actuelle. Premier chargement de 4,87 Mo. Tests : 113 Vitest, 134 Playwright.
- **Fichiers créés** : `public/cv/` (deux CV), `public/partage.jpg`, `src/i18n/liens.ts`, `src/interface/Contenu.tsx`, `tests/textes.ts`, `tests/unitaires/contenu.test.ts`, `tests/e2e/contenu.spec.ts`, `docs/rapports/P03.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/P03.md](rapports/P03.md)

## A17 · Lumière des tiroirs et du tableau blanc (2026-12-22)

- **Résumé** : les tiroirs ouverts n'ont plus de taches, et le tableau effacé ne garde plus la trace de l'écriture, de jour comme de nuit. Les cartes de lumière sont refaites avec une deuxième passe (règle 40 des assets) ; ni la pièce ni le code du site ne changent.
- **Fichiers créés** : `docs/rapports/A17.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A17.md](rapports/A17.md)

## P02 · Animations et bugs à attraper (2026-12-22)

- **Résumé** : les objets d'une section bougent quand elle s'ouvre (tiroirs, assise, page, écriture, fiches, livres, disque, cordes, raquette, ballon) et reviennent au repos quand elle se ferme. Cinq bugs marchent dans la pièce ; un clic les attrape, un compteur les compte. Un « petit objet » se mesure maintenant en pixels (règle 13) : sur téléphone, le bureau passe de 18 à 25/36 et le carnet de 16 à 25/36, le mug de 25 à 22/36 (accepté par Loïc). 93 appels de dessin en vue d'ensemble ; premier chargement de 4,86 Mo ; aucune image rendue quand rien ne bouge. drei retiré, script de fsevents refusé. Tests : 86 Vitest, 114 Playwright.
- **Fichiers créés** : `src/scene/animations.ts`, `src/scene/bugs.ts`, `src/scene/cadence.ts`, `src/scene/pages.ts`, `src/scene/surfaces.ts`, `src/interface/Compteur.tsx`, `tests/unitaires/animations.test.ts`, `tests/unitaires/bugs.test.ts`, `tests/e2e/animations.spec.ts`, `tests/e2e/bugs.spec.ts`, `docs/rapports/P02.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/P02.md](rapports/P02.md)

## A14b · Test du mouvement stable sur la CI (2026-12-22)

- **Résumé** : sur GitHub, le test « le mouvement dure, sauf si le visiteur demande moins d'animations » échouait sur téléphone. Sur cette machine lente, une image pouvait arriver plus de 1,2 s après le clic : le mouvement finissait en une seule image, avant que le test ne regarde. Le test observe maintenant le mouvement dans la page, dès le clic, et vérifie qu'il a commencé et qu'il a duré au moins 1,2 s. Ni changement du site, ni tentative en plus, ni limite de temps relevée.
- **Fichiers créés** : aucun.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : `tests/e2e/studio.spec.ts`, `tests/e2e/outils.ts`, `docs/rapports/A14.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A14.md](rapports/A14.md), partie 12

## A16b · Affiches originales générées par script (2026-12-22)

- **Résumé** : les deux tableaux portent maintenant des affiches originales, dessinées par `lib/affiches.py` : un pin (« MATSU ») et une montagne (« 七転び八起き »). Les visuels d'A16, que Loïc n'avait pas le droit de publier, sont retirés du projet. Places, tailles et cadres inchangés. Bake refait : 16 minutes sur un Mac au repos, mêmes octets que les deux précédents (46 et 60 minutes, Mac occupé). Toujours 93 appels de dessin en vue d'ensemble ; premier chargement de 4,84 Mo. Accord entre Blender et le site à 1,2 % près au pire sur les trois zones habituelles.
- **Fichiers créés** : `assets-3d/scripts/lib/affiches.py`, `assets-3d/textures/affiches.png`.
- **Fichiers supprimés** : la première image des affiches.
- **Fichiers modifiés** : voir le rapport. Dans l'entrée A16 ci-dessous, seules les mentions des anciens visuels sont retirées.
- **Rapport** : [docs/rapports/A16.md](rapports/A16.md), partie 6

## A16 · Tableaux et raquette au mur (2026-12-21)

- **Résumé** : deux tableaux encadrés aux murs, et la raquette accrochée au-dessus des guitares (même branche qu'A14 et A15). 93 appels de dessin en vue d'ensemble ; premier chargement de 4,86 Mo.
- **Fichiers créés** : `assets-3d/scripts/a16_tableaux.py`, `assets-3d/export/a16.glb`, `assets-3d/apercus/a16.png`, `docs/rapports/A16.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A16.md](rapports/A16.md)

## A15 · Lampions japonais (2026-12-18)

- **Résumé** : deux lampions japonais aux bouts des murs (demande de Loïc pendant A14, même branche), éteints le jour et allumés la nuit. 92 appels de dessin en vue d'ensemble ; premier chargement de 4,73 Mo.
- **Fichiers créés** : `assets-3d/scripts/a15_lampions.py`, `assets-3d/export/a15.glb`, `assets-3d/apercus/a15.png`, `docs/rapports/A15.md`.
- **Fichiers supprimés** : aucun.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A15.md](rapports/A15.md)

## A14 · Éclairage précalculé (2026-12-18)

- **Résumé** : la pièce a sa vraie lumière, de jour et de nuit, calculée une fois dans Blender et affichée par le site comme carte de lumière. Plus de soleil, d'ombres ni d'ambiance en direct : 91 appels de dessin en vue d'ensemble, au lieu de 130 (260 avec les ombres). Premier chargement de 4,54 Mo ; la carte de nuit (0,29 Mo) arrive après l'affichage de la pièce. Accord entre Blender et le site à 0,9 % près au pire sur les trois zones mesurées. La nuit, un clair de lune entre par la fenêtre (demande de Loïc).
- **Fichiers créés** : `assets-3d/scripts/a14_eclairage.py`, `assets-3d/export/bake/` (`atlas.json`, `jour.webp`, `nuit.webp`, `eclairage.json`), `assets-3d/apercus/a14_jour.png`, `assets-3d/apercus/a14_nuit.png`, `outils/atlas.mjs`, `outils/regroupement.mjs`, `src/scene/eclairage.ts`, `src/scene/blocs.ts`, `tests/unitaires/eclairage.test.ts`, `tests/unitaires/blocs.test.ts`, `tests/e2e/eclairage.spec.ts`, `docs/rapports/A14.md`.
- **Fichiers supprimés** : `src/scene/lumiere.ts`, remplacé par `src/scene/eclairage.ts`.
- **Fichiers modifiés** : voir le rapport.
- **Rapport** : [docs/rapports/A14.md](rapports/A14.md)

## P01b · Tests par section pour la CI (2026-12-18)

- **Résumé** : sur GitHub, le test « chaque section s'ouvre depuis le menu » atteignait la limite de 120 s. Les deux tests qui parcouraient les 12 sections en boucle (depuis le menu, depuis la 3D) sont découpés en un test par section, avec les mêmes vérifications. Le plus long test passe de 46,2 s à 8,4 s en local ; on compte 70 tests Playwright au lieu de 26, verts trois fois de suite. Ni timeout relevé, ni retry, ni changement du site.
- **Fichiers créés** : `docs/rapports/P01b.md`.
- **Fichiers modifiés** : `tests/e2e/studio.spec.ts`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/P01b.md](rapports/P01b.md)

## P01 · Première scène (2026-12-18)

- **Résumé** : premier code web. Socle Vite, React, TypeScript strict, React Three Fiber, Zustand, ESLint, Prettier, Vitest et Playwright, sous Node 24 (règle 9), avec l'intégration continue. `room.glb` est assemblé à partir d'`a01.glb` à `a13.glb` par `npm run piece` (règle 34 des assets). Le site affiche la pièce en vue isométrique, sous une lumière provisoire. Les 13 objets cliquables (12 vues et la lampe) sont lus dans les extras, sans aucun nom d'objet en dur. Un clic tolérant (ou le menu) amène la caméra sur la vue de la section, cadrée dans la place laissée libre par le panneau. Panneau presque vide, en français et en anglais, sur `/fr/` et `/en/`, sur ordinateur et sur téléphone. Image de repli sans WebGL, mode de contrôle avec `?debug=1`. La règle 2 de Git est remplacée par la règle 12. Tests : 32 Vitest, 26 Playwright.
- **Fichiers créés** : `package.json`, `package-lock.json`, `.npmrc`, `.prettierrc.json`, `.prettierignore`, `eslint.config.js`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.outils.json`, `vite.config.ts`, `vitest.config.ts`, `playwright.config.ts`, `.github/workflows/ci.yml`, `index.html`, `fr/index.html`, `en/index.html`, `outils/assembler-piece.mjs`, `assets-3d/export/room.glb`, `src/` (31 fichiers, dont l’image de repli), `tests/` (10 fichiers), `docs/rapports/P01.md`.
- **Fichiers modifiés** : `.nvmrc`, `README.md`, `CLAUDE.md`, `docs/CONVENTIONS_APP.md` (règles 2, 9 et 12), `assets-3d/CONVENTIONS.md` (règle 34), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/P01.md](rapports/P01.md)

## A13 · Easter egg QA (2026-12-16)

- **Résumé** : cinq petits bugs cachés dans la pièce, en forme de coccinelle générique, prêts à être animés et attrapés par le site : un sur le tapis, un sur le pilier en briques, un sur le flanc de la bibliothèque (les trois se voient dans la vue d'ensemble), un sur le mur gauche sous l'étagère flottante et un au fond de la niche de droite du meuble à vinyles (invisibles dans la vue d'ensemble ; le premier se voit depuis les vues Compétences et Formation, et à peine depuis la vue CV, le second depuis la vue Musique). Règle 33 ajoutée : bug caché (`pf_bug`, `pf_anim = "insecte"`, `pf_course`). La pièce passe à 90 appels de dessin.
- **Fichiers créés** : `assets-3d/scripts/a13_easter_egg.py`, `assets-3d/apercus/a13.png`, `assets-3d/export/a13.glb`, `docs/rapports/A13.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 33), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A13.md](rapports/A13.md)

## A12 · Décor (2026-12-16)

- **Résumé** : neuf objets de décor fixes, qui ne sont ni cliquables ni animés : un tapis devant la chaise, une grande plante dans l'angle avant gauche, une sansevière, une lampe champignon et un petit robot sur le meuble à vinyles, un vase beige sur la bibliothèque, un vase orange à tiges sèches sur l'appui de fenêtre, une plante grasse sur le bureau, et un petit ampli au sol, devant la basse. Les feuilles sont placées au lancer de rayons, sans hasard. Règle 32 ajoutée : le décor fixe est regroupé par matériau, et la pièce compte 80 appels de dessin. Décision de Loïc : l'ampli, demandé en plus du prompt, est un 9e objet ; le plafond passe de 21 à 24 primitives ; posé devant les guitares, il cache un peu le bas du porte-guitare depuis la vue des guitares (exception acceptée). Erratum A11 : le meuble à vinyles est caché à 4,8 % en isométrique, mesuré en pixels.
- **Fichiers créés** : `assets-3d/scripts/a12_decor.py`, `assets-3d/apercus/a12.png`, `assets-3d/export/a12.glb`, `docs/rapports/A12.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 32), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A12.md](rapports/A12.md)

## A11 · Coin musique et sport (2026-12-16)

- **Résumé** : coin des passions à droite du meuble à vinyles, contre le mur du fond. Un porte-guitare au sol porte une basse 5 cordes, une guitare électrique et une guitare acoustique ; l'ensemble forme un seul objet cliquable (section Musique, vue « guitares »), et seules les cordes de l'acoustique sont un objet à part, qui vibre. Une raquette posée au sol, penchée contre le meuble à vinyles, bascule au clic (section Tennis). Un ballon de basket posé devant le porte-guitare rebondit (section Basket). Trois points de caméra. Règles 28 à 31 ajoutées : cordes qui vibrent, objet qui bascule, ballon qui rebondit, vue propre. `catmull_rom` passe dans la librairie. Décisions de Loïc : le meuble à vinyles d'A10 est décalé de 0,75 m vers la gauche (`a10.glb` et `a10.png` refaits) ; le porte-guitare est placé à côté de lui, le long du mur du fond ; depuis `cam_cv`, la raquette peut cacher un peu du meuble.
- **Fichiers créés** : `assets-3d/scripts/a11_musique_sport.py`, `assets-3d/apercus/a11.png`, `assets-3d/export/a11.glb`, `docs/rapports/A11.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règles 28 à 31), `assets-3d/scripts/lib/outils.py`, `assets-3d/scripts/a09_etagere_flottante.py`, `assets-3d/scripts/a10_meuble_vinyles.py`, `assets-3d/export/a10.glb`, `assets-3d/apercus/a10.png`, `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A11.md](rapports/A11.md)

## A10 · Meuble bas et vinyles (2026-12-16)

- **Résumé** : meuble bas à vinyles cliquable (section Musique) contre le mur droit, sous la fenêtre : 4 niches garnies de 59 pochettes et de 7 livres, et posées dessus, une enceinte, une platine et une pochette exposée, en un seul maillage. Le disque de la platine est un objet enfant que le site fera tourner (règle 27 ajoutée : disque qui tourne). Point de caméra de la section Musique. `couvrir` passe dans la librairie, et le liseré noyer des livres fixes d'A08 est corrigé (`a08.glb` et `a08.png` refaits).
- **Fichiers créés** : `assets-3d/scripts/a10_meuble_vinyles.py`, `assets-3d/apercus/a10.png`, `assets-3d/export/a10.glb`, `docs/rapports/A10.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 27), `assets-3d/scripts/lib/outils.py`, `assets-3d/scripts/a08_bibliotheque.py`, `assets-3d/scripts/a09_etagere_flottante.py`, `assets-3d/export/a08.glb`, `assets-3d/apercus/a08.png`, `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A10.md](rapports/A10.md)

## A09 · Étagère flottante (2026-12-15)

- **Résumé** : étagère flottante en noyer sur le mur gauche, entre l'écran et le tableau blanc, avec un trait de LED dessous, 8 livres (5 debout, 3 couchés), un vase noir et un pothos dont les tiges retombent à gauche de l'écran. C'est un décor : rien n'y est cliquable, et tout tient dans un seul objet de 5 primitives. Deux fonctions d'A08 (`livre` et `tour`) passent dans la librairie, sans changer les `.glb` d'A00 à A08. Aucune règle ajoutée.
- **Fichiers créés** : `assets-3d/scripts/a09_etagere_flottante.py`, `assets-3d/apercus/a09.png`, `assets-3d/export/a09.glb`, `docs/rapports/A09.md`.
- **Fichiers modifiés** : `assets-3d/scripts/lib/outils.py`, `assets-3d/scripts/a08_bibliotheque.py`, `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A09.md](rapports/A09.md)

## A08 · Bibliothèque colonne (2026-12-15)

- **Résumé** : bibliothèque colonne cliquable (section Formation et langues) contre le mur gauche, à gauche du bureau, avec 5 niches garnies : livres, dictionnaires en série, vases, réveil sur 17 h 30 et bougie allumée. Quatre livres-diplômes, reconnaissables à leurs filets et à leur sceau, sont des objets enfants que le site pourra faire sortir un par un. Point de caméra de la bibliothèque. Règle 26 ajoutée : livre qui sort. Décision de Loïc : la bibliothèque peut cacher le bout gauche du bureau en vue isométrique.
- **Fichiers créés** : `assets-3d/scripts/a08_bibliotheque.py`, `assets-3d/apercus/a08.png`, `assets-3d/export/a08.glb`, `docs/rapports/A08.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 26), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A08.md](rapports/A08.md)

## A07 · Tableau de liège (2026-12-15)

- **Résumé** : tableau de liège cliquable (section Projets) sur le mur droit, entre le pilier et la fenêtre, avec deux fiches punaisées et inclinées que le site pourra décrocher et redresser. Elles montrent SoundLab Analytics (barres et courbe) et ce portfolio (navigateur et pièce isométrique), sans aucun texte. Point de caméra du tableau. Règle 25 ajoutée : fiche qui se décroche. Quatre fonctions d'A05 et d'A06 passent dans la librairie, sans changer les `.glb` d'A00 à A06.
- **Fichiers créés** : `assets-3d/scripts/a07_tableau_liege.py`, `assets-3d/apercus/a07.png`, `assets-3d/export/a07.glb`, `docs/rapports/A07.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 25), `assets-3d/scripts/lib/outils.py`, `assets-3d/scripts/a05_objets_bureau.py`, `assets-3d/scripts/a06_tableau_blanc.py`, `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A07.md](rapports/A07.md)

## A06 · Tableau blanc (2026-12-15)

- **Résumé** : tableau blanc cliquable (section À propos) sur le mur gauche, au-dessus du bureau, avec ses feutres et sa brosse sur le rebord. Son écriture (titre, liste de 3 lignes cochées, pyramide) est un objet enfant d'une seule primitive, dont les triangles sont rangés dans l'ordre du tracé : le site pourra l'écrire en affichant de plus en plus de triangles. Point de caméra du tableau. Règle 24 ajoutée : écriture qui se trace.
- **Fichiers créés** : `assets-3d/scripts/a06_tableau_blanc.py`, `assets-3d/apercus/a06.png`, `assets-3d/export/a06.glb`, `docs/rapports/A06.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 24), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A06.md](rapports/A06.md)

## A05 · Objets cliquables du bureau (2026-12-15)

- **Résumé** : trois objets cliquables sur le bureau : lampe-lanterne (bascule jour et nuit, sans déplacement de caméra), mug (section Contact) et carnet de croquis ouvert (section Dessin & 3D), dont une page tourne vraiment autour de la reliure. Quatre dessins en relief (la pièce du Studio, une raquette, un cube, un ballon de basket), lisibles depuis la chaise. Points de caméra du mug et du carnet. Deux règles ajoutées : page qui tourne (22) et section sans caméra (23).
- **Fichiers créés** : `assets-3d/scripts/a05_objets_bureau.py`, `assets-3d/apercus/a05.png`, `assets-3d/export/a05.glb`, `docs/rapports/A05.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règles 22 et 23), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A05.md](rapports/A05.md)

## A04 · Poste informatique (2026-12-15)

- **Résumé** : écran incurvé cliquable (section Compétences) à 5 fenêtres en relief, et son décor sur le bureau : tapis, clavier, souris, horloge, pot à crayons, livres. Le site reçoit une cible par point de caméra (`cible_<section>`, règle 20) et la course des tiroirs (`pf_course`, règle 21), ajoutées aussi à A03 sans changer ses maillages ; le point de caméra Expériences d'A03 est baissé à 0,85 m pour que le plateau ne cache plus le haut du premier tiroir.
- **Fichiers créés** : `assets-3d/scripts/a04_poste_informatique.py`, `assets-3d/apercus/a04.png`, `assets-3d/export/a04.glb`, `docs/rapports/A04.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règles 20 et 21), `assets-3d/scripts/a03_bureau_chaise.py`, `assets-3d/export/a03.glb`, `assets-3d/scripts/lib/outils.py`, `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A04.md](rapports/A04.md)

## A03 · Bureau et chaise (2026-12-15)

- **Résumé** : bureau blanc et son caisson à 5 tiroirs, dont les 2 du haut s'ouvrent (section Expériences), et chaise ergonomique dont l'assise pivote (section CV) : premiers objets cliquables et animés, avec leurs extras, leur hiérarchie et leurs origines prouvés dans `a03.glb`. Points de caméra `cam_experience` et `cam_cv`. Erratum du poids d'`a00.glb` ajouté au journal des assets.
- **Fichiers créés** : `assets-3d/scripts/a03_bureau_chaise.py`, `assets-3d/apercus/a03.png`, `assets-3d/export/a03.glb`, `docs/rapports/A03.md`.
- **Fichiers modifiés** : `assets-3d/scripts/lib/outils.py`, `assets-3d/scripts/lib/apercu.py`, `assets-3d/scripts/lib/lire_glb.py`, `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A03.md](rapports/A03.md)

## A02 · Pilier et fenêtre (2026-12-15)

- **Résumé** : pilier en briques dans l'angle du fond, fenêtre à 3 × 3 carreaux et son appui dans l'ouverture du mur droit. Biseau taillé en bmesh (nouvelle règle 19, qui remplace la 6), règle 9 complétée, erratum du poids d'`a00.glb` dans le rapport A00.
- **Fichiers créés** : `assets-3d/scripts/a02_pilier_fenetre.py`, `assets-3d/apercus/a02.png`, `assets-3d/export/a02.glb`, `docs/rapports/A02.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règles 6, 9 et 19), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `assets-3d/scripts/lib/outils.py`, `assets-3d/scripts/lib/apercu.py`, `docs/rapports/A00.md` (erratum), `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A02.md](rapports/A02.md)

## A01 · La pièce (2026-12-14)

- **Résumé** : structure de la pièce (dalle, parquet, deux murs, ouverture de la fenêtre, liseré lumineux), sur laquelle les assets suivants seront posés. Aperçu sur un sol réfléchissant, avec le traçage de rayons d'EEVEE.
- **Fichiers créés** : `assets-3d/scripts/a01_piece.py`, `assets-3d/apercus/a01.png`, `assets-3d/export/a01.glb`, `docs/rapports/A01.md`.
- **Fichiers modifiés** : `assets-3d/CONVENTIONS.md` (règle 4), `assets-3d/README.md`, `assets-3d/JOURNAL.md`, `assets-3d/scripts/lib/apercu.py`, `assets-3d/scripts/lib/lire_glb.py`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A01.md](rapports/A01.md)

## A00 · Socle du pipeline Blender (2026-12-14)

- **Résumé** : conventions des assets 3D, librairie Python commune et scène d'essai. La chaîne script → `.blend` → aperçu PNG → `.glb` avec extras est prouvée de bout en bout. Aucun code web, aucune dépendance dans le dépôt.
- **Fichiers créés** : `assets-3d/CONVENTIONS.md`, `assets-3d/JOURNAL.md`, `assets-3d/scripts/a00_socle.py`, six modules dans `assets-3d/scripts/lib/`, `assets-3d/apercus/a00.png`, `assets-3d/export/a00.glb`, `docs/rapports/A00.md`.
- **Fichiers modifiés** : `assets-3d/README.md`, `docs/JOURNAL_APP.md`.
- **Rapport** : [docs/rapports/A00.md](rapports/A00.md)

## P00 · Socle de documentation (2026-12-14)

- **Résumé** : mise en place des conventions, du journal, du suivi des écarts au modèle, du format des rapports, des consignes pour Claude Code et de l'arborescence des assets 3D. Aucun code, aucune dépendance.
- **Fichiers créés** : `CLAUDE.md`, `.gitignore`, `.nvmrc`, `docs/CONVENTIONS_APP.md`, `docs/CORE_PATCHES.md`, `docs/JOURNAL_APP.md`, `docs/rapports/README.md`, `docs/rapports/P00.md`, `assets-3d/README.md`, et un `.gitkeep` dans `assets-3d/scripts/lib/`, `assets-3d/export/` et `assets-3d/apercus/`.
- **Fichier modifié** : `README.md`.
- **Rapport** : [docs/rapports/P00.md](rapports/P00.md)
