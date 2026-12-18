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
| `npm run piece` | Assemble `assets-3d/export/room.glb` à partir de `a01.glb` à `a13.glb` |

Pour ouvrir le site depuis un téléphone sur le même réseau Wi-Fi :

```bash
npm run dev -- --host
```

puis ouvrir sur le téléphone l'adresse « Network » affichée par Vite, suivie de `/fr/`.

**Mode de contrôle** : ajouter `?debug=1` à l'adresse (par exemple `/fr/?debug=1`) affiche les images par seconde, les appels de dessin, les triangles et la vue en cours, et expose `window.__studio` pour les tests. Sans ce paramètre, rien de tout cela n'existe.

## Adresses

- `/` envoie vers la langue du navigateur (français par défaut) ;
- `/fr/` et `/en/` : une vraie page HTML par langue, la même application ;
- une ancre ouvre une section : `/fr/#competences`, `/en/#skills`. Une ancre inconnue donne la vue d'ensemble.

## Organisation du dépôt

- `index.html`, `fr/index.html`, `en/index.html` : les trois pages du site ;
- `src/` : l'application (Vite, React, TypeScript, React Three Fiber, Zustand)
  - `i18n/` : textes, un fichier par langue (`fr.ts`, `en.ts`) avec le même type ;
  - `scene/` : la 3D (lecture des extras, vues et caméra, recul, clic, lumière, mode de contrôle) ;
  - `interface/` : en-tête, panneau, chargement, image de repli, étiquette ;
  - `images/` : image de repli sans WebGL ;
- `outils/assembler-piece.mjs` : assemblage de `room.glb` ;
- `tests/unitaires/` (Vitest) et `tests/e2e/` (Playwright) ;
- `.github/workflows/ci.yml` : intégration continue ;
- `docs/` : conventions, journal, écarts au modèle et rapports d'étape ;
- `assets-3d/` : scripts Blender, exports `.glb` et aperçus PNG.

## Conventions

Les règles de travail sont dans [docs/CONVENTIONS_APP.md](docs/CONVENTIONS_APP.md).
