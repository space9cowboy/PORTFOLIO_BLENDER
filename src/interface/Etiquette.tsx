import { useEtat } from '../contexte';
import { TEXTES } from '../i18n';
import { estCleSection } from '../i18n/types';

/** Étiquette HTML qui donne le nom de la section survolée à la souris. */
export function Etiquette() {
  const survol = useEtat((e) => e.survol);
  const langue = useEtat((e) => e.langue);
  const nuit = useEtat((e) => e.nuit);
  if (!survol) return null;
  const t = TEXTES[langue];
  const texte = estCleSection(survol.cle)
    ? t.sections[survol.cle].titre
    : nuit
      ? t.jourNuit.passerJour
      : t.jourNuit.passerNuit;
  return (
    <div
      className="etiquette"
      aria-hidden="true"
      style={{ transform: `translate(${survol.x + 14}px, ${survol.y + 16}px)` }}
    >
      {texte}
    </div>
  );
}
