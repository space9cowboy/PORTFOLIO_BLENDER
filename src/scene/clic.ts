import { Object3D, PerspectiveCamera, Raycaster, Vector2 } from 'three';
import { remonterSection, type Cliquable } from './lecture';

/** Au-delà de ce déplacement (pixels), un appui suivi d'un relâchement est un glissement. */
export const SEUIL_GLISSEMENT = 6;
/** Rayon de tolérance autour du point visé, en pixels. */
export const RAYON_SOURIS = 6;
export const RAYON_DOIGT = 14;
/** Un objet est petit quand sa plus grande dimension est sous ce seuil, en mètres. */
export const SEUIL_PETIT = 0.5;

/** Le point, puis 8 directions à mi-rayon, puis 8 directions au rayon. */
export function echantillons(x: number, y: number, rayon: number): [number, number][] {
  const points: [number, number][] = [[x, y]];
  if (rayon <= 0) return points;
  for (const r of [rayon / 2, rayon]) {
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      points.push([x + r * Math.cos(a), y + r * Math.sin(a)]);
    }
  }
  return points;
}

/**
 * Choix de la cible d'un clic.
 * - Si le point touche une section, il ne la perd qu'au profit d'un petit objet
 *   (moins de 0,5 m), plus petit qu'elle, trouvé autour.
 * - Sinon, on prend la plus petite section trouvée autour.
 */
export function choisir<T extends { taille: number }>(centre: T | null, autour: T[]): T | null {
  const plusPetit = (liste: T[]): T | null =>
    liste.reduce<T | null>((m, c) => (m === null || c.taille < m.taille ? c : m), null);
  if (centre) {
    const petits = autour.filter(
      (c) => c !== centre && c.taille < SEUIL_PETIT && c.taille < centre.taille,
    );
    return plusPetit(petits) ?? centre;
  }
  return plusPetit(autour);
}

/** Un seul lancer de rayons sur la pièce, avec la tolérance de choisir(). */
export class Selecteur {
  private readonly rayons = new Raycaster();
  private readonly ndc = new Vector2();
  private readonly parRacine = new Map<Object3D, Cliquable>();

  constructor(
    private readonly scene: Object3D,
    cliquables: Cliquable[],
  ) {
    for (const c of cliquables) this.parRacine.set(c.racine, c);
  }

  /** Objet cliquable touché par un rayon au pixel (x, y) du canevas, ou null. */
  toucher(
    camera: PerspectiveCamera,
    x: number,
    y: number,
    largeur: number,
    hauteur: number,
  ): Cliquable | null {
    this.ndc.set((x / largeur) * 2 - 1, -(y / hauteur) * 2 + 1);
    this.rayons.setFromCamera(this.ndc, camera);
    const touches = this.rayons.intersectObject(this.scene, true);
    const premier = touches[0];
    if (!premier) return null;
    const racine = remonterSection(premier.object);
    return racine ? (this.parRacine.get(racine) ?? null) : null;
  }

  /** Cible d'un clic au pixel (x, y), avec un rayon de tolérance (0 : sans tolérance). */
  choisirAuPoint(
    camera: PerspectiveCamera,
    x: number,
    y: number,
    largeur: number,
    hauteur: number,
    rayon: number,
  ): Cliquable | null {
    const [premier, ...reste] = echantillons(x, y, rayon);
    if (!premier) return null;
    const centre = this.toucher(camera, premier[0], premier[1], largeur, hauteur);
    const autour: Cliquable[] = [];
    for (const [px, py] of reste) {
      const c = this.toucher(camera, px, py, largeur, hauteur);
      if (c && !autour.includes(c)) autour.push(c);
    }
    return choisir(centre, autour);
  }
}
