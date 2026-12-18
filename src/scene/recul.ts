import { PerspectiveCamera, Vector3 } from 'three';
import type { PointDeVue } from './lecture';

/** Format dans lequel les points de caméra ont été réglés. */
export const PROPORTION_ORIGINE = 16 / 9;
/** Marge ajoutée au plus grand écart horizontal de l'objet. */
export const MARGE_RECUL = 1.06;
/** Champ vertical des vues de section, en degrés. */
export const CHAMP_SECTION = 40;

/**
 * Proportion (largeur / hauteur) nécessaire pour montrer l'objet d'une section :
 * on projette ses sommets dans la vue 16:9 d'origine, on garde ceux qui sont dans l'image,
 * et on relève le plus grand |x| en unités de demi-hauteur.
 */
export function proportionNecessaire(points: Vector3[], vue: PointDeVue): number {
  const camera = new PerspectiveCamera(CHAMP_SECTION, PROPORTION_ORIGINE, 0.01, 100);
  camera.position.copy(vue.position);
  camera.lookAt(vue.cible);
  camera.updateMatrixWorld(true);
  camera.updateProjectionMatrix();
  let plusGrand = 0;
  const q = new Vector3();
  for (const p of points) {
    q.copy(p).project(camera);
    if (q.z < -1 || q.z > 1) continue;
    const x = Math.abs(q.x) * PROPORTION_ORIGINE;
    if (x <= PROPORTION_ORIGINE && Math.abs(q.y) <= 1) plusGrand = Math.max(plusGrand, x);
  }
  return Math.min(PROPORTION_ORIGINE, MARGE_RECUL * plusGrand);
}

/** Multiplicateur de distance : on recule seulement si la place libre est trop étroite. */
export function facteurRecul(necessaire: number, disponible: number): number {
  return disponible < necessaire ? necessaire / disponible : 1;
}
