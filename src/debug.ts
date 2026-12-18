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
}

export const mesures = create<Mesures>()(() => ({ ips: 0, appels: 0, triangles: 0, vue: '' }));
