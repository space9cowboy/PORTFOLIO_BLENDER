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

export interface TexteSection {
  /** Titre affiché dans le menu, l'étiquette et le panneau. */
  titre: string;
  /** Ancre de l'adresse, sans le « # ». */
  ancre: string;
}

/** Textes d'une langue : une clé manquante est une erreur de typecheck. */
export interface Textes {
  langue: Langue;
  page: { titre: string; description: string };
  nom: string;
  menu: { titre: string; ouvrir: string; passions: string };
  jourNuit: { jour: string; nuit: string; passerJour: string; passerNuit: string };
  langues: { choisir: string; fr: string; en: string; frLong: string; enLong: string };
  panneau: { retour: string; contenu: string };
  chargement: { texte: string; erreur: string; reessayer: string };
  sansWebgl: { image: string; message: string };
  scene: { description: string };
  bugs: { compteur: (attrapes: number, total: number) => string; tous: string };
  sections: Record<CleSection, TexteSection>;
}
