import { MathUtils, PerspectiveCamera, Vector3 } from 'three';
import type { Cadre } from '../mise-en-page';
import type { PointDeVue } from './lecture';
import { CHAMP_SECTION } from './recul';

/**
 * Une vue : une cible, une direction (de la cible vers la caméra), un champ vertical
 * et une demi-hauteur cadrée à la cible, plus la place libre où l'image est cadrée.
 * La distance en découle : demi-hauteur / tan(champ / 2).
 */
export interface Vue {
  cible: Vector3;
  direction: Vector3;
  champ: number;
  demiHauteur: number;
  cadre: Cadre;
}

/** Champ de la vue d'ensemble : faible, pour garder l'effet isométrique. */
export const CHAMP_ENSEMBLE = 10;
/** Direction isométrique : 45° en plan, 35,264° au-dessus de l'horizon. */
export const AZIMUT_ISO = 45;
export const ELEVATION_ISO = 35.264;
/** Rotation libre en plan autour de la direction isométrique, en degrés. */
export const ROTATION_MAX = 20;
export const ZOOM_MIN = 1;
export const ZOOM_MAX = 2.5;
/** Marge autour de la pièce dans la vue d'ensemble, de chaque côté. */
export const MARGE_ENSEMBLE = 0.08;
/** Durée d'un changement de vue, en secondes. */
export const DUREE_MOUVEMENT = 1.2;

const HAUT = new Vector3(0, 1, 0);

export function distance(vue: Vue): number {
  return vue.demiHauteur / Math.tan(MathUtils.degToRad(vue.champ) / 2);
}

export function positionCamera(vue: Vue): Vector3 {
  return vue.cible.clone().addScaledVector(vue.direction, distance(vue));
}

export function copier(vue: Vue): Vue {
  return {
    cible: vue.cible.clone(),
    direction: vue.direction.clone(),
    champ: vue.champ,
    demiHauteur: vue.demiHauteur,
    cadre: { ...vue.cadre },
  };
}

/** Accélération et ralentissement doux. */
export function adoucir(t: number): number {
  const u = MathUtils.clamp(t, 0, 1);
  return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
}

function interpolerCadre(a: Cadre, b: Cadre, t: number): Cadre {
  return {
    gauche: MathUtils.lerp(a.gauche, b.gauche, t),
    haut: MathUtils.lerp(a.haut, b.haut, t),
    largeur: MathUtils.lerp(a.largeur, b.largeur, t),
    hauteur: MathUtils.lerp(a.hauteur, b.hauteur, t),
  };
}

/** Interpole cible, direction, champ, logarithme de la demi-hauteur et place libre. */
export function interpoler(a: Vue, b: Vue, t: number): Vue {
  const direction = a.direction.clone().lerp(b.direction, t);
  if (direction.lengthSq() < 1e-8) direction.copy(b.direction);
  return {
    cible: a.cible.clone().lerp(b.cible, t),
    direction: direction.normalize(),
    champ: MathUtils.lerp(a.champ, b.champ, t),
    demiHauteur: Math.exp(MathUtils.lerp(Math.log(a.demiHauteur), Math.log(b.demiHauteur), t)),
    cadre: interpolerCadre(a.cadre, b.cadre, t),
  };
}

/** Place la caméra : l'image est cadrée dans la place libre, la scène continue autour. */
export function appliquer(
  camera: PerspectiveCamera,
  vue: Vue,
  largeur: number,
  hauteur: number,
): void {
  const d = distance(vue);
  camera.position.copy(vue.cible).addScaledVector(vue.direction, d);
  camera.up.copy(HAUT);
  camera.lookAt(vue.cible);
  camera.fov = vue.champ;
  camera.aspect = vue.cadre.largeur / vue.cadre.hauteur;
  camera.near = Math.max(0.02, d * 0.02);
  camera.far = d + 30;
  camera.setViewOffset(
    vue.cadre.largeur,
    vue.cadre.hauteur,
    -vue.cadre.gauche,
    -vue.cadre.haut,
    largeur,
    hauteur,
  );
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
}

/** Vue d'une section, à partir de `cam_<nom>` et `cible_<nom>`, reculée si besoin. */
export function vueSection(point: PointDeVue, recul: number, cadre: Cadre): Vue {
  const direction = point.position.clone().sub(point.cible);
  const longueur = direction.length();
  return {
    cible: point.cible.clone(),
    direction: direction.normalize(),
    champ: CHAMP_SECTION,
    demiHauteur: longueur * Math.tan(MathUtils.degToRad(CHAMP_SECTION) / 2) * recul,
    cadre,
  };
}

/** Direction isométrique, tournée de `rotation` degrés en plan. */
export function directionEnsemble(rotation: number): Vector3 {
  const az = MathUtils.degToRad(AZIMUT_ISO + rotation);
  const el = MathUtils.degToRad(ELEVATION_ISO);
  return new Vector3(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az));
}

/**
 * Vue d'ensemble : la pièce entière centrée dans la place libre avec sa marge,
 * calculée en perspective (quelques passes de correction), puis zoomée vers son centre.
 */
export function vueEnsemble(points: Vector3[], rotation: number, zoom: number, cadre: Cadre): Vue {
  const direction = directionEnsemble(rotation);
  const avant = direction.clone().negate();
  const droite = new Vector3().crossVectors(avant, HAUT).normalize();
  const haut = new Vector3().crossVectors(droite, avant).normalize();
  const proportion = cadre.largeur / cadre.hauteur;
  const tanDemi = Math.tan(MathUtils.degToRad(CHAMP_ENSEMBLE) / 2);

  const centre = new Vector3();
  for (const p of points) centre.add(p);
  centre.divideScalar(Math.max(1, points.length));
  const cible = centre.clone();
  let demiHauteur = 3;
  const rel = new Vector3();

  for (let passe = 0; passe < 6; passe++) {
    const d = demiHauteur / tanDemi;
    const camera = cible.clone().addScaledVector(direction, d);
    let xMin = Infinity;
    let xMax = -Infinity;
    let yMin = Infinity;
    let yMax = -Infinity;
    for (const p of points) {
      rel.subVectors(p, camera);
      const z = rel.dot(avant);
      const x = rel.dot(droite) / (z * tanDemi);
      const y = rel.dot(haut) / (z * tanDemi);
      xMin = Math.min(xMin, x);
      xMax = Math.max(xMax, x);
      yMin = Math.min(yMin, y);
      yMax = Math.max(yMax, y);
    }
    cible.addScaledVector(droite, ((xMin + xMax) / 2) * demiHauteur);
    cible.addScaledVector(haut, ((yMin + yMax) / 2) * demiHauteur);
    const besoin = Math.max((yMax - yMin) / 2, (xMax - xMin) / 2 / proportion);
    demiHauteur *= besoin / (1 - 2 * MARGE_ENSEMBLE);
  }
  return {
    cible,
    direction,
    champ: CHAMP_ENSEMBLE,
    demiHauteur: demiHauteur / MathUtils.clamp(zoom, ZOOM_MIN, ZOOM_MAX),
    cadre,
  };
}
