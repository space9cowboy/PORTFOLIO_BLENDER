import { TEXTES } from './i18n';
import { estCleSection, LANGUES, ORDRE_SECTIONS, type CleSection, type Langue } from './i18n/types';

/** Langue d'une adresse `/fr/…` ou `/en/…`, ou null. */
export function langueDuChemin(chemin: string): Langue | null {
  const premier = chemin.split('/').filter(Boolean)[0];
  return LANGUES.find((l) => l === premier) ?? null;
}

/** Langue préférée du navigateur parmi le français et l'anglais ; français par défaut. */
export function langueDuNavigateur(langues: readonly string[]): Langue {
  for (const l of langues) {
    const c = l.toLowerCase();
    if (c.startsWith('fr')) return 'fr';
    if (c.startsWith('en')) return 'en';
  }
  return 'fr';
}

/**
 * Section d'une ancre (« #competences »). L'ancre de l'autre langue est aussi reconnue.
 * Une ancre inconnue donne null : la vue d'ensemble.
 */
export function sectionDeLAncre(ancre: string, langue: Langue): CleSection | null {
  const a = decodeURIComponent(ancre.replace(/^#/, ''));
  if (!a) return null;
  const ordre = [langue, ...LANGUES.filter((l) => l !== langue)];
  for (const l of ordre) {
    const trouvee = ORDRE_SECTIONS.find((cle) => TEXTES[l].sections[cle].ancre === a);
    if (trouvee) return trouvee;
  }
  return null;
}

/**
 * Adresse d'une langue et d'une section : `/fr/#competences`, `/en/`.
 * La recherche éventuelle (`?debug=1`) se place avant l'ancre.
 */
export function adresse(langue: Langue, section: CleSection | null, recherche = ''): string {
  return `/${langue}/` + recherche + (section ? `#${TEXTES[langue].sections[section].ancre}` : '');
}

export { estCleSection };
