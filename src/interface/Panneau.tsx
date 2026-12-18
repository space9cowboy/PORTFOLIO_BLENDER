import { useEffect, useRef } from 'react';
import { useEtat, useStudio } from '../contexte';
import { TEXTES } from '../i18n';

/** Panneau de section, façon papier : bouton de retour, titre, « Contenu à venir. ». */
export function Panneau() {
  const { navigation } = useStudio();
  const langue = useEtat((e) => e.langue);
  const section = useEtat((e) => e.section);
  const titre = useRef<HTMLHeadingElement>(null);
  const retourFocus = useRef<HTMLElement | null>(null);
  const t = TEXTES[langue];

  // À l'ouverture, le focus va au titre ; à la fermeture, il revient d'où il venait.
  useEffect(() => {
    if (!section) return;
    const actif = document.activeElement;
    if (
      actif instanceof HTMLElement &&
      actif !== document.body &&
      !titre.current?.contains(actif)
    ) {
      if (!retourFocus.current) retourFocus.current = actif;
    }
    titre.current?.focus();
  }, [section]);

  useEffect(() => {
    if (section) return;
    const cible = retourFocus.current;
    retourFocus.current = null;
    if (cible && cible.isConnected && cible.offsetParent !== null) cible.focus();
    else document.querySelector<HTMLElement>('main')?.focus();
  }, [section]);

  // Échap ferme le panneau.
  useEffect(() => {
    if (!section) return;
    const touche = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape' && !ev.defaultPrevented) navigation.allerA(null);
    };
    document.addEventListener('keydown', touche);
    return () => document.removeEventListener('keydown', touche);
  }, [section, navigation]);

  if (!section) return null;
  return (
    <aside className="panneau" aria-labelledby="titre-panneau" data-section={section}>
      <button type="button" className="bouton-retour" onClick={() => navigation.allerA(null)}>
        <span aria-hidden="true">←</span> {t.panneau.retour}
      </button>
      <h2 id="titre-panneau" ref={titre} tabIndex={-1}>
        {t.sections[section].titre}
      </h2>
      <p>{t.panneau.contenu}</p>
    </aside>
  );
}
