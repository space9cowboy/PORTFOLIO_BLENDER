import { adresse } from '../adresses';
import { useEtat, useStudio } from '../contexte';
import { TEXTES } from '../i18n';
import type { CleSection } from '../i18n/types';
import { clicSimple } from './clic-simple';

/** Lien vers une section, dans le menu et dans les onglets. `auClic` : clic simple seulement. */
export function Lien({ cle, auClic }: { cle: CleSection; auClic?: (cle: CleSection) => void }) {
  const { navigation } = useStudio();
  const langue = useEtat((e) => e.langue);
  const ouverte = useEtat((e) => e.section === cle);
  return (
    <a
      href={adresse(langue, cle)}
      aria-current={ouverte ? 'page' : undefined}
      data-section={cle}
      onClick={(ev) => {
        if (!clicSimple(ev)) return;
        ev.preventDefault();
        auClic?.(cle);
        navigation.allerA(cle);
      }}
    >
      {TEXTES[langue].sections[cle].titre}
    </a>
  );
}
