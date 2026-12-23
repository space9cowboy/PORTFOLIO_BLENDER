import { create } from 'zustand';
import type { CleSection, Langue } from './i18n/types';

export type EtatChargement = 'attente' | 'pret' | 'erreur' | 'sans-webgl';

export interface Etat {
  langue: Langue;
  section: CleSection | null;
  nuit: boolean;
  /** Vrai quand la carte de lumière de nuit est chargée : sans elle, la nuit attend. */
  nuitPrete: boolean;
  /** Vrai quand le visiteur a demandé la nuit avant que sa carte soit là. */
  nuitDemandee: boolean;
  chargement: EtatChargement;
  /** Progression du téléchargement de la pièce, de 0 à 1 (null si inconnue). */
  progression: number | null;
  /** Numéro de l'essai de chargement : l'augmenter relance le téléchargement. */
  essai: number;
  /** Objet survolé à la souris (clé de sa vue), et position de l’étiquette. */
  survol: { cle: string; x: number; y: number } | null;
  /** Vrai quand la caméra a fini son mouvement. */
  mouvementFini: boolean;
  menuOuvert: boolean;
  /** Numéros des bugs attrapés, dans l'ordre. Oubliés à la fin de la visite. */
  bugsAttrapes: number[];
  bugsTotal: number;

  definirLangue: (langue: Langue) => void;
  definirSection: (section: CleSection | null) => void;
  basculerNuit: () => void;
  definirNuitPrete: () => void;
  definirChargement: (etat: EtatChargement, progression?: number | null) => void;
  reessayer: () => void;
  definirSurvol: (survol: Etat['survol']) => void;
  definirMouvementFini: (fini: boolean) => void;
  definirMenuOuvert: (ouvert: boolean) => void;
  definirBugsTotal: (total: number) => void;
  attraperBug: (numero: number) => void;
}

export function creerEtat(langue: Langue, section: CleSection | null) {
  return create<Etat>()((set) => ({
    langue,
    section,
    nuit: false,
    nuitPrete: false,
    nuitDemandee: false,
    chargement: 'attente',
    progression: 0,
    essai: 0,
    survol: null,
    mouvementFini: true,
    menuOuvert: false,
    bugsAttrapes: [],
    bugsTotal: 0,
    definirLangue: (l) => set({ langue: l }),
    definirSection: (s) => set({ section: s, menuOuvert: false }),
    basculerNuit: () =>
      set((e) => (e.nuit || e.nuitPrete ? { nuit: !e.nuit } : { nuitDemandee: !e.nuitDemandee })),
    definirNuitPrete: () =>
      set((e) => ({ nuitPrete: true, nuit: e.nuit || e.nuitDemandee, nuitDemandee: false })),
    definirChargement: (etat, progression = null) => set({ chargement: etat, progression }),
    reessayer: () => set((e) => ({ chargement: 'attente', progression: 0, essai: e.essai + 1 })),
    definirSurvol: (survol) => set({ survol }),
    definirMouvementFini: (fini) => set({ mouvementFini: fini }),
    definirMenuOuvert: (ouvert) => set({ menuOuvert: ouvert }),
    definirBugsTotal: (total) => set({ bugsTotal: total }),
    attraperBug: (numero) =>
      set((e) =>
        e.bugsAttrapes.includes(numero) ? e : { bugsAttrapes: [...e.bugsAttrapes, numero] },
      ),
  }));
}

export type MagasinEtat = ReturnType<typeof creerEtat>;
