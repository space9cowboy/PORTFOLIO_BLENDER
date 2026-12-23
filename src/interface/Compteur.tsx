import { useEffect, useState } from 'react';
import { useEtat } from '../contexte';
import { TEXTES } from '../i18n';

/** Temps d'affichage du message de fin, en millisecondes. */
const DUREE_MESSAGE = 6000;

/**
 * Compteur des bugs attrapés, à partir du premier. La zone est toujours dans la page :
 * un lecteur d'écran n'annonce que ce qui change dans une zone qu'il connaît déjà.
 */
export function Compteur() {
  const langue = useEtat((e) => e.langue);
  const attrapes = useEtat((e) => e.bugsAttrapes.length);
  const total = useEtat((e) => e.bugsTotal);
  const [messagePasse, setMessagePasse] = useState(false);
  const complet = total > 0 && attrapes === total;

  useEffect(() => {
    if (!complet) return;
    const fin = setTimeout(() => setMessagePasse(true), DUREE_MESSAGE);
    return () => clearTimeout(fin);
  }, [complet]);

  const t = TEXTES[langue].bugs;
  return (
    <div className="compteur" aria-live="polite">
      {complet && !messagePasse && <p className="compteur-message">{t.tous}</p>}
      {attrapes > 0 && <p className="compteur-total">{t.compteur(attrapes, total)}</p>}
    </div>
  );
}
