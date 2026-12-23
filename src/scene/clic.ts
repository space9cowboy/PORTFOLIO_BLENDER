import { type Intersection, Object3D, PerspectiveCamera, Raycaster, Vector2 } from 'three';
import { estDansUnBug, remonterSection, type Cliquable } from './lecture';

/** Au-delà de ce déplacement (pixels), un appui suivi d'un relâchement est un glissement. */
export const SEUIL_GLISSEMENT = 6;
/** Rayon de tolérance autour du point visé, en pixels. */
export const RAYON_SOURIS = 6;
export const RAYON_DOIGT = 14;
/** Un objet est petit quand sa surface visible, dans la vue en cours, est sous ce seuil, en px². */
export const SEUIL_PETIT = 1000;
/** Poids d'un point touché : le centre, les 8 points à mi-rayon, les 8 au rayon. */
const POIDS_CENTRE = 0.5;
const POIDS_MI_RAYON = 0.75;
const POIDS_RAYON = 0.5;
/** Part de la surface dans la comparaison : à 1, on compare exactement des parts couvertes. */
const EXPOSANT_SURFACE = 0.9;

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
 * Choix de la cible d'un clic, à partir de ce que touchent les points d'`echantillons()`.
 * - Un petit objet touché par le point lui-même est gardé.
 * - Si le point touche un objet plus grand, celui-ci ne cède la place qu'à un petit objet
 *   trouvé autour ; dans le vide, tous les objets trouvés autour comptent.
 * - Entre plusieurs, on prend celui dont le doigt couvre la plus grande part.
 */
export function choisir<T>(touches: (T | null)[], surface: (c: T) => number): T | null {
  const centre = touches[0] ?? null;
  const petit = (c: T) => surface(c) < SEUIL_PETIT;
  if (centre !== null && petit(centre)) return centre;

  const poids = new Map<T, number>();
  touches.forEach((c, i) => {
    if (c === null || (centre !== null && !petit(c))) return;
    const p = i === 0 ? POIDS_CENTRE : i <= 8 ? POIDS_MI_RAYON : POIDS_RAYON;
    poids.set(c, (poids.get(c) ?? 0) + p);
  });
  let meilleur: T | null = centre;
  let plusGrandePart = 0;
  for (const [c, p] of poids) {
    const part = p / Math.pow(Math.max(1, surface(c)), EXPOSANT_SURFACE);
    if (part > plusGrandePart) [meilleur, plusGrandePart] = [c, part];
  }
  return meilleur;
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

  /** Première surface touchée par un rayon au pixel (x, y) ; les bugs sont traversés. */
  private lancer(
    camera: PerspectiveCamera,
    x: number,
    y: number,
    largeur: number,
    hauteur: number,
  ): Intersection | null {
    this.ndc.set((x / largeur) * 2 - 1, -(y / hauteur) * 2 + 1);
    this.rayons.setFromCamera(this.ndc, camera);
    const touches = this.rayons.intersectObject(this.scene, true);
    return touches.find((t) => !estDansUnBug(t.object)) ?? null;
  }

  /** Distance de la première surface touchée au pixel (x, y), infinie s'il n'y en a pas. */
  distance(
    camera: PerspectiveCamera,
    x: number,
    y: number,
    largeur: number,
    hauteur: number,
  ): number {
    return this.lancer(camera, x, y, largeur, hauteur)?.distance ?? Infinity;
  }

  /** Objet cliquable touché par un rayon au pixel (x, y) du canevas, ou null. */
  toucher(
    camera: PerspectiveCamera,
    x: number,
    y: number,
    largeur: number,
    hauteur: number,
  ): Cliquable | null {
    const premier = this.lancer(camera, x, y, largeur, hauteur);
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
    surface: (c: Cliquable) => number,
  ): Cliquable | null {
    const touches = echantillons(x, y, rayon).map(([px, py]) =>
      this.toucher(camera, px, py, largeur, hauteur),
    );
    return choisir(touches, surface);
  }
}
