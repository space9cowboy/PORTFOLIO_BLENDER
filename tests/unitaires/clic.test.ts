import { PerspectiveCamera } from 'three';
import { describe, expect, it } from 'vitest';
import { placeLibre } from '../../src/mise-en-page';
import { accelererRayons } from '../../src/scene/blocs';
import {
  choisir,
  echantillons,
  RAYON_DOIGT,
  RAYON_SOURIS,
  Selecteur,
  SEUIL_PETIT,
} from '../../src/scene/clic';
import { essaiClics } from '../../src/scene/controle';
import { coinsDesMaillages, lirePiece } from '../../src/scene/lecture';
import { Regie } from '../../src/scene/regie';
import { Surfaces } from '../../src/scene/surfaces';
import { appliquer } from '../../src/scene/vues';
import { chargerScene } from './piece';

/** Objets et leur surface visible, en pixels, comme sur un téléphone. */
const surfaces = { bureau: 2616, chaise: 1160, mug: 30, lampe: 110, carnet: 126 };
type Nom = keyof typeof surfaces;
const surface = (n: Nom) => surfaces[n];
/** Touches des 17 points : le centre, 8 à mi-rayon, 8 au rayon. */
const touches = (centre: Nom | null, mi: (Nom | null)[] = [], bord: (Nom | null)[] = []) => [
  centre,
  ...Array.from({ length: 8 }, (_, i) => mi[i] ?? null),
  ...Array.from({ length: 8 }, (_, i) => bord[i] ?? null),
];

describe('tolérance du clic', () => {
  it('teste le point, 8 directions à mi-rayon et 8 au rayon', () => {
    const e = echantillons(100, 50, RAYON_SOURIS);
    expect(e).toHaveLength(17);
    expect(e[0]).toEqual([100, 50]);
    const distances = e.slice(1).map(([x, y]) => Math.round(Math.hypot(x - 100, y - 50) * 1000));
    expect(distances.filter((d) => d === 3000)).toHaveLength(8);
    expect(distances.filter((d) => d === 6000)).toHaveLength(8);
    expect(echantillons(0, 0, 0)).toHaveLength(1);
    expect(RAYON_DOIGT).toBe(14);
  });

  it('garde la section touchée par le point si rien de petit n’est autour', () => {
    expect(choisir(touches('bureau', ['bureau', 'chaise']), surface)).toBe('bureau');
  });

  it('cède la section touchée à un petit objet trouvé autour', () => {
    expect(choisir(touches('bureau', [], ['mug']), surface)).toBe('mug');
  });

  it('garde toujours un petit objet touché par le point', () => {
    expect(choisir(touches('carnet', ['mug', 'mug'], ['lampe']), surface)).toBe('carnet');
  });

  it('entre petits objets, prend celui dont le doigt couvre la plus grande part', () => {
    // Un point sur le mug, sept sur le carnet, quatre fois plus grand.
    const carnet = Array.from({ length: 7 }, () => 'carnet' as const);
    expect(choisir(touches('bureau', carnet, ['mug']), surface)).toBe('carnet');
    expect(choisir(touches('bureau', ['carnet'], ['mug']), surface)).toBe('mug');
  });

  it('est petit sous le seuil en pixels, dans la vue en cours', () => {
    const autour = touches('bureau', ['chaise']);
    expect(SEUIL_PETIT).toBe(1000);
    expect(choisir(autour, surface)).toBe('bureau');
    expect(choisir(autour, (n) => (n === 'chaise' ? SEUIL_PETIT - 1 : surface(n)))).toBe('chaise');
    expect(choisir(autour, (n) => (n === 'chaise' ? SEUIL_PETIT : surface(n)))).toBe('bureau');
  });

  it('dans le vide, prend l’objet le plus couvert, et rien s’il n’y a rien', () => {
    expect(choisir(touches(null, ['mug', 'bureau']), surface)).toBe('mug');
    expect(choisir(touches(null), surface)).toBeNull();
  });
});

describe('surfaces visibles', () => {
  it('se mesurent une fois par vue et par taille d’écran', async () => {
    const scene = await chargerScene();
    accelererRayons(scene);
    const piece = lirePiece(scene);
    const regie = new Regie(piece, coinsDesMaillages(scene));
    const selecteur = new Selecteur(scene, piece.cliquables);
    const surfaces = new Surfaces();
    const camera = new PerspectiveCamera();
    const contexte = (largeur: number, hauteur: number, cle: string | null) => {
      regie.viser(cle ? { type: 'section', cle } : { type: 'ensemble' }, 0, true);
      appliquer(camera, regie.avancer(1, largeur, hauteur).vue, largeur, hauteur);
      const cadre = placeLibre(largeur, hauteur, cle !== null);
      return { piece, selecteur, surfaces, camera, largeur, hauteur, cadre };
    };
    const mug = piece.cliquables.find((c) => c.cle === 'contact');
    const bibliotheque = piece.cliquables.find((c) => c.cle === 'education');
    if (!mug || !bibliotheque) throw new Error('objets attendus');

    const grand = contexte(1440, 900, null);
    const surOrdinateur = surfaces.lire(grand)(mug);
    expect(surOrdinateur).toBeGreaterThan(100);
    expect(surOrdinateur).toBeLessThan(SEUIL_PETIT);
    expect(surfaces.lire(grand)(bibliotheque)).toBeGreaterThan(10_000);
    expect(surfaces.mesures).toBe(1);

    const petit = contexte(390, 844, null);
    expect(surfaces.lire(petit)(mug)).toBeLessThan(surOrdinateur);
    expect(surfaces.lire(petit)(mug)).toBeGreaterThan(0);
    expect(surfaces.mesures).toBe(2);

    // Dans sa propre vue, le mug n'est plus petit.
    expect(surfaces.lire(contexte(1440, 900, 'contact'))(mug)).toBeGreaterThan(SEUIL_PETIT);
    expect(surfaces.mesures).toBe(3);
  });

  it('se préparent un objet à la fois, avec le même résultat', async () => {
    const scene = await chargerScene();
    accelererRayons(scene);
    const piece = lirePiece(scene);
    const regie = new Regie(piece, coinsDesMaillages(scene));
    const selecteur = new Selecteur(scene, piece.cliquables);
    const camera = new PerspectiveCamera();
    regie.viser({ type: 'ensemble' }, 0, true);
    appliquer(camera, regie.avancer(1, 1440, 900).vue, 1440, 900);
    const cadre = placeLibre(1440, 900, false);
    const champ = { piece, selecteur, camera, largeur: 1440, hauteur: 900, cadre };
    const etale = new Surfaces();
    let pas = 1;
    while (etale.preparer(champ)) pas++;
    expect(pas).toBe(piece.cliquables.length);
    expect(etale.preparer(champ)).toBe(false);
    const dUnCoup = new Surfaces();
    for (const c of piece.cliquables) {
      expect(etale.lire(champ)(c)).toBe(dUnCoup.lire(champ)(c));
    }
    expect(etale.mesures).toBe(1);
  });

  it('la pièce entière : chaque objet s’atteint, dans les deux formats', async () => {
    const scene = await chargerScene();
    accelererRayons(scene);
    const piece = lirePiece(scene);
    const regie = new Regie(piece, coinsDesMaillages(scene));
    const selecteur = new Selecteur(scene, piece.cliquables);
    regie.viser({ type: 'ensemble' }, 0, true);
    for (const [largeur, hauteur, rayon] of [
      [1440, 900, RAYON_SOURIS],
      [390, 844, RAYON_DOIGT],
    ] as const) {
      const camera = new PerspectiveCamera();
      appliquer(camera, regie.avancer(1, largeur, hauteur).vue, largeur, hauteur);
      const cadre = placeLibre(largeur, hauteur, false);
      const contexte = {
        piece,
        selecteur,
        surfaces: new Surfaces(),
        camera,
        largeur,
        hauteur,
        cadre,
      };
      for (const { cle } of piece.cliquables) {
        const seuil = rayon === RAYON_SOURIS ? 34 : (SEUILS_TELEPHONE[cle] ?? 34);
        expect(essaiClics(contexte, cle, rayon).avec, `${cle}, ${largeur}`).toBeGreaterThanOrEqual(
          seuil,
        );
      }
    }
  });
});

/**
 * Points atteints sur 36 au moins, sur téléphone (décision de Loïc en P02 : le mug peut
 * descendre à 22, soit 61 %, pour que le bureau et le carnet passent 24).
 */
const SEUILS_TELEPHONE: Record<string, number> = {
  experience: 24,
  drawing: 24,
  tennis: 24,
  contact: 22,
  skills: 29,
  cv: 32,
  lamp: 26,
};
