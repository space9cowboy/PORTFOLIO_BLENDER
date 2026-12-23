import { create } from 'zustand';

/** Mode de contrôle : seulement avec `?debug=1`. */
export function modeControle(recherche: string): boolean {
  return new URLSearchParams(recherche).get('debug') === '1';
}

export interface Mesures {
  ips: number;
  appels: number;
  triangles: number;
  vue: string;
  /** Images rendues depuis le chargement. */
  images: number;
}

export const mesures = create<Mesures>()(() => ({
  ips: 0,
  appels: 0,
  triangles: 0,
  vue: '',
  images: 0,
}));
