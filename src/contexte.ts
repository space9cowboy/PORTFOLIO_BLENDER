import { createContext, useContext } from 'react';
import { useStore } from 'zustand';
import type { Etat, MagasinEtat } from './etat';
import type { Navigation } from './navigation';

export interface Contexte {
  etat: MagasinEtat;
  navigation: Navigation;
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
