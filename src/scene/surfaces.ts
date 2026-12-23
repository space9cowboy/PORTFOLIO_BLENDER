import { Box3, type PerspectiveCamera, Vector3 } from 'three';
import type { Cadre } from '../mise-en-page';
import type { Selecteur } from './clic';
import type { Cliquable, Piece } from './lecture';

/** Mesure, par lancer de rayons, de la surface visible des objets à l'écran. */
export interface Champ {
  piece: Piece;
  selecteur: Selecteur;
  camera: PerspectiveCamera;
  largeur: number;
  hauteur: number;
  /** Partie de l'écran que ni l'en-tête ni le panneau ne couvrent. */
  cadre: Cadre;
}

/** Rayons lancés au plus par objet pour estimer sa surface. */
const RAYONS_PAR_OBJET = 200;
/** En dessous de ce nombre de touches, la grille est resserrée. */
const TOUCHES_MIN = 12;

function boiteEcran(c: Champ, cle: string): Cadre | null {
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

/** Pixels d'une grille où un rayon touche l'objet, avec le pas de la grille. */
export function pixelsTouches(
  c: Champ,
  cle: string,
  rayonsMax: number,
): { points: [number, number][]; pas: number } {
  const boite = boiteEcran(c, cle);
  if (!boite) return { points: [], pas: 1 };
  const pas = Math.max(1, Math.ceil(Math.sqrt((boite.largeur * boite.hauteur) / rayonsMax)));
  const points: [number, number][] = [];
  for (let y = Math.floor(boite.haut) + 0.5; y < boite.haut + boite.hauteur; y += pas) {
    for (let x = Math.floor(boite.gauche) + 0.5; x < boite.gauche + boite.largeur; x += pas) {
      if (c.selecteur.toucher(c.camera, x, y, c.largeur, c.hauteur)?.cle === cle)
        points.push([x, y]);
    }
  }
  return { points, pas };
}

/** Surfaces visibles des objets, mesurées une fois par vue et par taille d'écran. */
export class Surfaces {
  /** Nombre de vues mesurées (mode de contrôle et tests). */
  mesures = 0;
  private vue = '';
  /** Objets de la vue en cours qui restent à mesurer. */
  private restants: string[] = [];
  private enCours = new Map<string, number>();
  /** Dernières mesures complètes. */
  private completes = new Map<string, number>();

  /** Mesure un objet de plus, pour étaler le travail ; vrai s'il en reste. */
  preparer(c: Champ): boolean {
    const { matrixWorld, projectionMatrix } = c.camera;
    const vue = [c.largeur, c.hauteur, ...matrixWorld.elements, ...projectionMatrix.elements]
      .map((v) => v.toFixed(4))
      .join(' ');
    if (vue !== this.vue) {
      this.vue = vue;
      this.mesures++;
      this.restants = c.piece.cliquables.map(({ cle }) => cle);
      this.enCours = new Map();
    }
    const cle = this.restants.pop();
    if (cle === undefined) return false;
    this.enCours.set(cle, this.mesurer(c, cle));
    if (this.restants.length > 0) return true;
    this.completes = this.enCours;
    return false;
  }

  /**
   * Surface de chaque objet, en pixels ; finit la mesure si besoin. Pendant un mouvement de
   * la caméra (`enMouvement`), les dernières mesures complètes servent encore.
   */
  lire(c: Champ, enMouvement = false): (objet: Cliquable) => number {
    if (!(enMouvement && this.completes.size > 0)) while (this.preparer(c));
    const { completes } = this;
    return (objet) => completes.get(objet.cle) ?? 0;
  }

  private mesurer(c: Champ, cle: string): number {
    let mesure = pixelsTouches(c, cle, RAYONS_PAR_OBJET);
    // Un objet presque caché par d'autres passe entre les mailles : une grille plus fine.
    if (mesure.pas > 1 && mesure.points.length < TOUCHES_MIN) {
      mesure = pixelsTouches(c, cle, 8 * RAYONS_PAR_OBJET);
    }
    return Math.max(1, mesure.points.length) * mesure.pas * mesure.pas;
  }
}
