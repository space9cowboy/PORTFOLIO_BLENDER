import type { Langue } from './types';

/** Adresses affichées dans les panneaux : les mêmes dans toutes les langues. */
export const LIENS = {
  courriel: 'rabetsanta@gmail.com',
  linkedin: 'https://www.linkedin.com/in/loic-rabearivony/',
  github: 'https://github.com/space9cowboy',
} as const;

/** Fichiers de `public/cv/`, un par langue. */
export const FICHIERS_CV: Record<Langue, string> = {
  fr: '/cv/Loic-Rabearivony-CV-FR.pdf',
  en: '/cv/Loic-Rabearivony-CV-EN.pdf',
};
