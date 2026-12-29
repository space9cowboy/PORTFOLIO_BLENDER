/** Langues du site. */
export const LANGUES = ['fr', 'en'] as const;
export type Langue = (typeof LANGUES)[number];

/** Clés des sections, dans l'ordre du menu (avant le groupe des passions). */
export const SECTIONS_PRINCIPALES = [
  'about',
  'skills',
  'experience',
  'projects',
  'education',
  'cv',
] as const;

/** Clés du groupe « Passions », dans l'ordre du menu. */
export const SECTIONS_PASSIONS = ['music', 'guitares', 'tennis', 'basket', 'drawing'] as const;

/** Dernière entrée du menu. */
export const SECTIONS_FIN = ['contact'] as const;

export type CleSection =
  | (typeof SECTIONS_PRINCIPALES)[number]
  | (typeof SECTIONS_PASSIONS)[number]
  | (typeof SECTIONS_FIN)[number];

/** Toutes les sections, dans l'ordre du menu. */
export const ORDRE_SECTIONS: readonly CleSection[] = [
  ...SECTIONS_PRINCIPALES,
  ...SECTIONS_PASSIONS,
  ...SECTIONS_FIN,
];

export function estCleSection(cle: string): cle is CleSection {
  return (ORDRE_SECTIONS as readonly string[]).includes(cle);
}

/** Un titre suivi d'une liste courte. */
export interface Groupe {
  titre: string;
  elements: readonly string[];
}

export interface Experience {
  poste: string;
  lieu: string;
  dates: string;
  points: readonly string[];
}

export interface Projet {
  nom: string;
  precision?: string;
  paragraphes: readonly string[];
}

export interface Diplome {
  nom: string;
  lieu: string;
  dates: string;
}

/** Contenu du panneau de chaque section. */
export interface Contenus {
  about: { accroche: string; texte: string };
  skills: Record<'qa' | 'front' | 'back' | 'data' | 'outils', Groupe>;
  experience: Record<'idecsi' | 'lemonway', Experience>;
  projects: Record<'soundlab' | 'portfolio', Projet>;
  education: {
    diplomes: Record<'ia' | 'applications' | 'web' | 'commerce', Diplome>;
    langues: Groupe;
  };
  cv: { accroche: string; texte: string; telecharger: Record<Langue, string> };
  music: { paragraphes: readonly string[] };
  guitares: { paragraphes: readonly string[] };
  tennis: { paragraphes: readonly string[] };
  basket: { paragraphes: readonly string[] };
  drawing: { paragraphes: readonly string[] };
  contact: { accroche: string; courriel: string; linkedin: string; github: string };
}

export interface TexteSection<C extends CleSection> {
  /** Titre affiché dans le menu, l'étiquette et le panneau. */
  titre: string;
  /** Ancre de l'adresse, sans le « # ». */
  ancre: string;
  contenu: Contenus[C];
}

/** Textes d'une langue : une clé manquante est une erreur de typecheck. */
export interface Textes {
  langue: Langue;
  page: { titre: string; description: string };
  nom: string;
  menu: { titre: string; ouvrir: string; passions: string };
  jourNuit: { jour: string; nuit: string; passerJour: string; passerNuit: string };
  langues: { choisir: string; fr: string; en: string; frLong: string; enLong: string };
  panneau: { retour: string };
  chargement: { texte: string; erreur: string; reessayer: string };
  sansWebgl: { image: string; message: string };
  scene: { description: string };
  bugs: { compteur: (attrapes: number, total: number) => string; tous: string };
  musique: {
    /** Nom du groupe de liens « Musique » et « Guitare et basse ». */
    onglets: string;
    lecteur: string;
    lecture: string;
    pause: string;
    stop: string;
    precedent: string;
    suivant: string;
    progression: string;
    /** Position lue par un lecteur d'écran : « 1 min 12 sur 2 min 30 ». */
    position: (temps: number, duree: number) => string;
    morceaux: string;
    credit: (auteur: string, licence: string) => string;
    page: string;
    erreur: string;
    /** Bouton de l'en-tête. */
    couper: string;
    relancer: string;
  };
  sections: { [C in CleSection]: TexteSection<C> };
}
