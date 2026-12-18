import { adresse, langueDuChemin, sectionDeLAncre } from './adresses';
import { TEXTES } from './i18n';
import type { CleSection, Langue } from './i18n/types';
import type { MagasinEtat } from './etat';

/**
 * Lien entre l'adresse du navigateur et l'état : chaque section ouverte et chaque
 * changement de langue ajoute une entrée à l'historique ; Précédent les défait.
 */
export class Navigation {
  constructor(private readonly etat: MagasinEtat) {}

  /** Lit l'adresse courante, la remet au propre et écoute l'historique. */
  demarrer(): () => void {
    this.lireAdresse();
    const surRetour = () => this.lireAdresse();
    window.addEventListener('popstate', surRetour);
    window.addEventListener('hashchange', surRetour);
    return () => {
      window.removeEventListener('popstate', surRetour);
      window.removeEventListener('hashchange', surRetour);
    };
  }

  private lireAdresse(): void {
    const langue = langueDuChemin(location.pathname) ?? this.etat.getState().langue;
    const section = sectionDeLAncre(location.hash, langue);
    const propre = adresse(langue, section, location.search);
    if (location.pathname + location.search + location.hash !== propre) {
      history.replaceState(null, '', propre);
    }
    const e = this.etat.getState();
    if (e.langue !== langue) e.definirLangue(langue);
    if (e.section !== section) e.definirSection(section);
    appliquerLangueDocument(langue);
  }

  allerA(section: CleSection | null): void {
    const { langue, section: actuelle } = this.etat.getState();
    if (section === actuelle) return;
    history.pushState(null, '', adresse(langue, section, location.search));
    this.etat.getState().definirSection(section);
  }

  changerLangue(langue: Langue): void {
    const { langue: actuelle, section } = this.etat.getState();
    if (langue === actuelle) return;
    history.pushState(null, '', adresse(langue, section, location.search));
    this.etat.getState().definirLangue(langue);
    appliquerLangueDocument(langue);
  }
}

/** Langue, titre et description de la page. */
export function appliquerLangueDocument(langue: Langue): void {
  const t = TEXTES[langue];
  document.documentElement.lang = langue;
  document.title = t.page.titre;
  document.querySelector('meta[name="description"]')?.setAttribute('content', t.page.description);
}
