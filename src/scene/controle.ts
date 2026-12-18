import { Box3, PerspectiveCamera, Vector3 } from 'three';
import type { Cadre } from '../mise-en-page';
import type { Selecteur } from './clic';
import type { Piece } from './lecture';

/** Outils du mode de contrôle (`?debug=1`) : zones visibles et essais de clics. */
export interface Zone {
  x: number;
  y: number;
  /** Surface visible approchée, en pixels. */
  pixels: number;
}

interface Contexte {
  piece: Piece;
  selecteur: Selecteur;
  camera: PerspectiveCamera;
  largeur: number;
  hauteur: number;
  cadre: Cadre;
}

function boiteEcran(c: Contexte, cle: string): Cadre | null {
  let x0 = Infinity;
  let y0 = Infinity;
  let x1 = -Infinity;
  let y1 = -Infinity;
  const p = new Vector3();
  for (const cl of c.piece.cliquables.filter((k) => k.cle === cle)) {
    const b = new Box3().setFromObject(cl.racine);
    for (let i = 0; i < 8; i++) {
      p.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z);
      p.project(c.camera);
      const x = ((p.x + 1) / 2) * c.largeur;
      const y = ((1 - p.y) / 2) * c.hauteur;
      x0 = Math.min(x0, x);
      y0 = Math.min(y0, y);
      x1 = Math.max(x1, x);
      y1 = Math.max(y1, y);
    }
  }
  const g = Math.max(x0, c.cadre.gauche);
  const h = Math.max(y0, c.cadre.haut);
  const d = Math.min(x1, c.cadre.gauche + c.cadre.largeur);
  const b = Math.min(y1, c.cadre.haut + c.cadre.hauteur);
  if (!(d > g && b > h)) return null;
  return { gauche: g, haut: h, largeur: d - g, hauteur: b - h };
}

/** Pixels où un rayon touche l'objet de la section, triés du centre de la zone vers le bord. */
function pixelsVisibles(c: Contexte, cle: string): { points: [number, number][]; pas: number } {
  const boite = boiteEcran(c, cle);
  if (!boite) return { points: [], pas: 1 };
  const pas = Math.max(1, Math.ceil(Math.sqrt((boite.largeur * boite.hauteur) / 4000)));
  const points: [number, number][] = [];
  for (let y = Math.floor(boite.haut) + 0.5; y < boite.haut + boite.hauteur; y += pas) {
    for (let x = Math.floor(boite.gauche) + 0.5; x < boite.gauche + boite.largeur; x += pas) {
      if (c.selecteur.toucher(c.camera, x, y, c.largeur, c.hauteur)?.cle === cle)
        points.push([x, y]);
    }
  }
  if (points.length === 0) return { points, pas };
  const cx = points.reduce((s, p) => s + p[0], 0) / points.length;
  const cy = points.reduce((s, p) => s + p[1], 0) / points.length;
  points.sort((a, b) => Math.hypot(a[0] - cx, a[1] - cy) - Math.hypot(b[0] - cx, b[1] - cy));
  return { points, pas };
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
    if (c.selecteur.choisirAuPoint(c.camera, x, y, c.largeur, c.hauteur, rayon)?.cle === cle) {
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
    if (c.selecteur.choisirAuPoint(c.camera, x, y, c.largeur, c.hauteur, rayon)?.cle === cle)
      avec++;
    if (c.selecteur.choisirAuPoint(c.camera, x, y, c.largeur, c.hauteur, 0)?.cle === cle) sans++;
  }
  return { cle, zone, avec, sans, total: 36 };
}
