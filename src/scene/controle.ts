import { pixelsTouches, type Champ, type Surfaces } from './surfaces';

/** Outils du mode de contrôle (`?debug=1`) : zones visibles et essais de clics. */
export interface Zone {
  x: number;
  y: number;
  /** Surface visible approchée, en pixels. */
  pixels: number;
}

interface Contexte extends Champ {
  surfaces: Surfaces;
  /** Vrai si un clic à ce point attrape un bug : il passe avant toute section. */
  bugAuPoint?: (x: number, y: number) => boolean;
}

/** Pixels où un rayon touche l'objet de la section, triés du centre de la zone vers le bord. */
function pixelsVisibles(c: Contexte, cle: string): { points: [number, number][]; pas: number } {
  const { points, pas } = pixelsTouches(c, cle, 4000);
  if (points.length === 0) return { points, pas };
  const cx = points.reduce((s, p) => s + p[0], 0) / points.length;
  const cy = points.reduce((s, p) => s + p[1], 0) / points.length;
  points.sort((a, b) => Math.hypot(a[0] - cx, a[1] - cy) - Math.hypot(b[0] - cx, b[1] - cy));
  return { points, pas };
}

/** Clé de la section qu'un clic à ce point ouvre, ou null. */
function cleAuPoint(c: Contexte, x: number, y: number, rayon: number): string | null {
  if (c.bugAuPoint?.(x, y)) return null;
  const surface = c.surfaces.lire(c);
  return (
    c.selecteur.choisirAuPoint(c.camera, x, y, c.largeur, c.hauteur, rayon, surface)?.cle ?? null
  );
}

/** Centre de la zone visible de l'objet : le pixel visible le plus proche du barycentre. */
export function zoneVisible(c: Contexte, cle: string): Zone | null {
  const { points, pas } = pixelsVisibles(c, cle);
  const premier = points[0];
  return premier ? { x: premier[0], y: premier[1], pixels: points.length * pas * pas } : null;
}

/** Un point visible où un clic, avec la tolérance donnée, ouvre bien la section. */
export function pointCliquable(c: Contexte, cle: string, rayon: number): Zone | null {
  const { points, pas } = pixelsVisibles(c, cle);
  for (const [x, y] of points) {
    if (cleAuPoint(c, x, y, rayon) === cle) {
      return { x, y, pixels: points.length * pas * pas };
    }
  }
  return null;
}

/** 36 points répartis dans un disque de rayon `rayonDisque` autour du centre de la zone. */
export function disque(x: number, y: number, rayonDisque: number, n = 36): [number, number][] {
  const angleOr = Math.PI * (3 - Math.sqrt(5));
  return Array.from({ length: n }, (_, i) => {
    const r = rayonDisque * Math.sqrt((i + 0.5) / n);
    return [x + r * Math.cos(i * angleOr), y + r * Math.sin(i * angleOr)] as [number, number];
  });
}

export interface EssaiClics {
  cle: string;
  zone: Zone | null;
  avec: number;
  sans: number;
  total: number;
}

/** Essai de clics : réussite avec et sans tolérance, sur 36 points autour du centre. */
export function essaiClics(c: Contexte, cle: string, rayon: number): EssaiClics {
  const zone = zoneVisible(c, cle);
  if (!zone) return { cle, zone, avec: 0, sans: 0, total: 36 };
  let avec = 0;
  let sans = 0;
  for (const [x, y] of disque(zone.x, zone.y, rayon)) {
    if (cleAuPoint(c, x, y, rayon) === cle) avec++;
    if (c.selecteur.toucher(c.camera, x, y, c.largeur, c.hauteur)?.cle === cle) sans++;
  }
  return { cle, zone, avec, sans, total: 36 };
}
