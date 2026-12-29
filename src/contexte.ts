import { createContext, useContext } from 'react';
import { useStore } from 'zustand';
import type { Etat, MagasinEtat } from './etat';
import type { EtatLecteur, Lecteur } from './musique/lecteur';
import type { Navigation } from './navigation';

export interface Contexte {
  etat: MagasinEtat;
  navigation: Navigation;
  lecteur: Lecteur;
  debug: boolean;
}

export const ContexteStudio = createContext<Contexte | null>(null);

export function useStudio(): Contexte {
  const c = useContext(ContexteStudio);
  if (!c) throw new Error('ContexteStudio manquant');
  return c;
}

export function useEtat<T>(choix: (e: Etat) => T): T {
  return useStore(useStudio().etat, choix);
}

export function useLecteur<T>(choix: (e: EtatLecteur) => T): T {
  return useStore(useStudio().lecteur.magasin, choix);
}
