import { useEtat, useStudio } from '../contexte';
import { TEXTES } from '../i18n';

/** Écran de chargement, avec la progression ; message et bouton en cas d'échec. */
export function Chargement() {
  const { etat } = useStudio();
  const langue = useEtat((e) => e.langue);
  const chargement = useEtat((e) => e.chargement);
  const progression = useEtat((e) => e.progression);
  const t = TEXTES[langue].chargement;
  if (chargement === 'pret' || chargement === 'sans-webgl') return null;
  if (chargement === 'erreur') {
    return (
      <div className="chargement" role="alert">
        <p>{t.erreur}</p>
        <button type="button" onClick={() => etat.getState().reessayer()}>
          {t.reessayer}
        </button>
      </div>
    );
  }
  const pourcent = progression === null ? null : Math.round(progression * 100);
  return (
    <div className="chargement">
      <p id="texte-chargement">{t.texte}</p>
      <div
        className="barre"
        role="progressbar"
        aria-labelledby="texte-chargement"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pourcent ?? undefined}
      >
        <div className="barre-remplie" style={{ width: `${pourcent ?? 30}%` }} />
      </div>
      <p className="pourcent" aria-hidden="true">
        {pourcent === null ? '…' : `${pourcent} %`}
      </p>
    </div>
  );
}
