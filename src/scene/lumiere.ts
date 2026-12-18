import { Vector3 } from 'three';

/** Éclairage provisoire (l'éclairage final est précalculé en A14). */
export const LUMIERE = {
  jour: {
    fond: '#B7BDB2',
    soleil: '#FFD9A8',
    intensiteSoleil: 2.2,
    ciel: '#FFF4E6',
    sol: '#C8A68C',
    intensiteAmbiance: 1.1,
    reflets: 0.22,
  },
  nuit: {
    fond: '#1F232B',
    soleil: '#FFD9A8',
    intensiteSoleil: 0,
    ciel: '#FFB45C',
    sol: '#3A2A20',
    intensiteAmbiance: 0.35,
    reflets: 0.05,
  },
} as const;

/** Direction d'où vient le soleil, dans le repère du .glb (Y vers le haut). */
export const DIRECTION_SOLEIL = new Vector3(1, 0.9, 0.45).normalize();
