# PORTFOLIO_BLENDER

Nouveau portfolio de Loïc Rabearivony : un site web en 3D dont les scènes sont produites avec Blender, publié sur Vercel.

Le concept s'appelle « Le Studio » : une chambre-bureau en vue isométrique, où des objets cliquables ouvrent les sections du portfolio. Au clic, la caméra s'approche et un panneau s'ouvre.

## Version de Node

Node 24, épinglée dans `.nvmrc`. Pour l'activer :

```bash
nvm use
```

## Installation

```bash
npm ci
```

Pour les tests de bout en bout, installer une fois le Chromium de Playwright :

```bash
npx playwright install chromium
```

## Commandes

| Commande | Rôle |
| --- | --- |
| `npm run dev` | Site en développement, sur `http://localhost:5173/fr/` |
| `npm run build` | Typecheck puis construction du site dans `dist/` |
| `npm run preview` | Sert le site construit, sur `http://localhost:4173/` |
| `npm run typecheck` | TypeScript strict, sans rien produire |
| `npm run lint` | ESLint, aucun avertissement toléré |
| `npm run format:check` | Prettier, sans rien modifier (`npm run format` corrige) |
| `npm test` | Tests unitaires (Vitest) |
| `npm run e2e` | Tests de bout en bout (Playwright, Chromium), en 1440 × 900 et en 390 × 844 tactile ; construit et sert le site lui-même |
| `npm run piece` | Assemble `assets-3d/export/room.glb` et l'atlas de la carte de lumière à partir de `a01.glb` à `a13.glb`, de `a15.glb`, de `a16.glb` et de `a18.glb`, puis compresse `room.glb` avec Meshopt ; à faire suivre du bake si la géométrie ou l'atlas change ([assets-3d/README.md](assets-3d/README.md)) |

Pour ouvrir le site depuis un téléphone sur le même réseau Wi-Fi :

```bash
npm run dev -- --host
```

puis ouvrir sur le téléphone l'adresse « Network » affichée par Vite, suivie de `/fr/`.

**Mode de contrôle** : ajouter `?debug=1` à l'adresse (par exemple `/fr/?debug=1`) affiche les images par seconde, le nombre d'images rendues, les appels de dessin, les triangles et la vue en cours, et expose `window.__studio` pour les tests (caméra, poses des objets animés, bugs, vapeur, aiguilles de l'horloge, compteur, points cliquables). Sans ce paramètre, rien de tout cela n'existe.

## Adresses

- `/` envoie vers la langue du navigateur (français par défaut) ;
- `/fr/` et `/en/` : une vraie page HTML par langue, la même application ;
- une ancre ouvre une section : `/fr/#competences`, `/en/#skills`. Une ancre inconnue donne la vue d'ensemble.

## Contenus, CV et partage

- **Textes** : ceux des panneaux sont dans `src/i18n/fr.ts` et `src/i18n/en.ts`, sous `contenu` pour chaque section. Leur forme est dans `src/i18n/types.ts` : un texte oublié dans une langue est une erreur de `npm run typecheck`. Les adresses de contact sont dans `src/i18n/liens.ts`.
- **CV** : pour changer un CV, remplacer le fichier dans `public/cv/` en gardant son nom.
- **Partage et moteurs de recherche** : titre, description, langues (`hreflang`) et Open Graph sont écrits dans les trois pages HTML, avec l'adresse `https://loicrabearivony.vercel.app`. L'image de partage est `public/partage.jpg` (1200 × 630).
- **Image de repli** (sans WebGL) : `src/images/piece-repli.jpg`, 300 Ko au plus, tirée de la même capture que l'image de partage.

## Musique

- **Lecteur** : ouvrir la section Musique par un clic (menu ou meuble à vinyles) lance la musique. Elle continue dans les autres sections ; un bouton de l'en-tête la coupe. Aucun son sans clic, et un fichier n'est téléchargé que lorsque son morceau est lancé.
- **Ajouter un morceau** : poser le fichier `.mp3` dans `src/sons/`, puis ajouter une entrée dans `src/musique/catalogue.ts` (identifiant, titre, auteur, licence, page, fichier, durée en secondes). Chaque morceau a aussi sa pochette dans la pièce (règle 42 d'[assets-3d/CONVENTIONS.md](assets-3d/CONVENTIONS.md)) : un test échoue si elle manque. Vérifier la licence avant.
- **Commander la musique** : tout passe par `src/musique/lecteur.ts`, hors de React ; l'interface et la 3D l'utilisent de la même façon.

### Crédits des morceaux

Les cinq morceaux sont de TAD, sous licence [CC0](https://creativecommons.org/publicdomain/zero/1.0/deed.fr), et viennent de [cette page d'OpenGameArt](https://opengameart.org/content/lofi-compilation).

| Titre | Auteur | Licence | Fichier |
| --- | --- | --- | --- |
| Countryside | TAD | CC0 | `src/sons/countryside.mp3` |
| Oceanside | TAD | CC0 | `src/sons/oceanside.mp3` |
| Rainy Forest | TAD | CC0 | `src/sons/rainy-forest.mp3` |
| Cat caffe | TAD | CC0 | `src/sons/cat-caffe.mp3` |
| Morning rain | TAD | CC0 | `src/sons/morning-rain.mp3` |

## Objets animés, vapeur, bugs et horloge

- Les objets d'une section bougent quand la caméra est arrivée, et reviennent au repos quand elle repart. Les axes, les sens et les courses viennent des extras de `room.glb` (règles 21, 22, 24 à 28, 30, 33 et 38 d'[assets-3d/CONVENTIONS.md](assets-3d/CONVENTIONS.md)) ; les durées sont en tête de `src/scene/animations.ts`.
- Le disque de la platine ne tourne que dans la vue Musique, et quand la musique joue.
- De la vapeur monte du mug dans la section Contact. Elle est calculée par le site (`src/scene/vapeur.ts`, réglages en tête), sans objet dans la pièce.
- Cinq bugs marchent dans la pièce : un clic les attrape, et un compteur les compte. Leurs réglages sont en tête de `src/scene/bugs.ts`.
- L'horloge du mur donne l'heure locale du visiteur (`src/scene/horloge.ts`, règle 43). Elle n'est pas cliquable.
- Une image n'est rendue que si quelque chose bouge ; quand seuls des bugs ou la vapeur bougent, 30 par seconde au plus ; quand seule l'horloge avance, une par seconde ; aucune quand l'onglet est caché.
- Si le visiteur a demandé moins d'animations, les objets passent tout de suite à leur pose finale, le disque et les bugs restent immobiles, et il n'y a pas de vapeur. L'horloge, elle, donne toujours l'heure.

## Organisation du dépôt

- `index.html`, `fr/index.html`, `en/index.html` : les trois pages du site ;
- `src/` : l'application (Vite, React, TypeScript, React Three Fiber, Zustand)
  - `i18n/` : textes et contenus, un fichier par langue (`fr.ts`, `en.ts`) avec le même type ; liens et fichiers des CV (`liens.ts`) ;
  - `scene/` : la 3D (lecture des extras, vues et caméra, recul, clic et surfaces à l'écran, objets animés, vapeur, bugs, horloge, cadence des images, éclairage précalculé, mode de contrôle) ;
  - `musique/` : catalogue des morceaux et lecteur, hors de l'interface ;
  - `sons/` : les morceaux ;
  - `interface/` : en-tête, panneau et son contenu, lecteur de musique, onglets, chargement, image de repli, étiquette, compteur de bugs ;
  - `images/` : image de repli sans WebGL ;
- `public/` : fichiers servis tels quels, les deux CV (`cv/`) et l'image de partage ;
- `outils/` : assemblage de `room.glb` (`assembler-piece.mjs`), atlas (`atlas.mjs`), regroupement du décor (`regroupement.mjs`) et compression (`compression.mjs`) ;
- `tests/unitaires/` (Vitest) et `tests/e2e/` (Playwright) ;
- `.github/workflows/ci.yml` : intégration continue ;
- `docs/` : conventions, journal, écarts au modèle et rapports d'étape ;
- `assets-3d/` : scripts Blender, exports `.glb`, affiche et pochettes (dessinées par script), cartes de lumière et aperçus PNG.

## Conventions

Les règles de travail sont dans [docs/CONVENTIONS_APP.md](docs/CONVENTIONS_APP.md).
