import { useEtat } from '../contexte';
import { TEXTES } from '../i18n';
import type { CleSection } from '../i18n/types';
import { Lien } from './Lien';

const VUES: readonly CleSection[] = ['music', 'guitares'];

/** Liens entre les deux vues de la musique. Ils ne lancent rien : une pause reste une pause. */
export function Onglets() {
  const langue = useEtat((e) => e.langue);
  return (
    <nav className="onglets" aria-label={TEXTES[langue].musique.onglets}>
      {VUES.map((cle) => (
        <Lien key={cle} cle={cle} />
      ))}
    </nav>
  );
}
