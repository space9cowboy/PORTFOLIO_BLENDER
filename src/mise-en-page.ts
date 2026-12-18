/** Mise en page commune à l'interface HTML et au cadrage 3D. */

/** Hauteur de l'en-tête, en pixels CSS. */
export const HAUTEUR_ENTETE = 56;
/** Largeur du panneau sur ordinateur. */
export const LARGEUR_PANNEAU = 400;
/** Marge autour du panneau sur ordinateur. */
export const MARGE_PANNEAU = 10;
/** En dessous de cette largeur, le panneau devient une feuille en bas de l'écran. */
export const LARGEUR_ETROITE = 768;
/** Hauteur de la feuille, en fraction de la hauteur de l'écran. */
export const PART_FEUILLE = 0.45;

/** Rectangle en pixels CSS, mesuré depuis le coin haut gauche du canevas. */
export interface Cadre {
  gauche: number;
  haut: number;
  largeur: number;
  hauteur: number;
}

export function estEtroit(largeur: number): boolean {
  return largeur < LARGEUR_ETROITE;
}

export function hauteurFeuille(hauteur: number): number {
  return Math.round(hauteur * PART_FEUILLE);
}

/** Partie de l'écran que ni l'en-tête ni le panneau ne couvrent. */
export function placeLibre(largeur: number, hauteur: number, panneauOuvert: boolean): Cadre {
  const haut = HAUTEUR_ENTETE;
  const sousEntete = Math.max(1, hauteur - haut);
  if (!panneauOuvert) return { gauche: 0, haut, largeur, hauteur: sousEntete };
  if (estEtroit(largeur)) {
    return { gauche: 0, haut, largeur, hauteur: Math.max(1, sousEntete - hauteurFeuille(hauteur)) };
  }
  const couvert = LARGEUR_PANNEAU + 2 * MARGE_PANNEAU;
  return { gauche: 0, haut, largeur: Math.max(1, largeur - couvert), hauteur: sousEntete };
}
