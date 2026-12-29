import { useEffect, useRef, useState } from 'react';
import { useEtat, useLecteur, useStudio } from '../contexte';
import { TEXTES } from '../i18n';
import { CATALOGUE, morceauDe } from '../musique/catalogue';
import { horloge } from '../musique/duree';
import { IconeLecture, IconePause, IconePrecedent, IconeStop, IconeSuivant } from './Icones';
import { LienExterne } from './LienExterne';

/** Barre de progression. Pendant qu'on la déplace, elle montre la place choisie, pas la musique. */
function Progression({ duree }: { duree: number }) {
  const { lecteur } = useStudio();
  const t = TEXTES[useEtat((e) => e.langue)].musique;
  const temps = useLecteur((e) => e.temps);
  const [choisi, setChoisi] = useState<number | null>(null);
  const barre = useRef<HTMLInputElement>(null);
  const appui = useRef('');

  // `change` natif : la barre est relâchée, ou une touche l'a déplacée. (Celui de React arrive
  // à chaque pas.)
  useEffect(() => {
    const el = barre.current;
    if (!el) return;
    const valider = () => {
      lecteur.allerA(Number(el.value));
      setChoisi(null);
    };
    el.addEventListener('change', valider);
    return () => el.removeEventListener('change', valider);
  }, [lecteur]);

  const valeur = Math.min(Math.floor(choisi ?? temps), Math.floor(duree));
  return (
    <div className="progression">
      <input
        ref={barre}
        type="range"
        min={0}
        max={Math.floor(duree)}
        step={1}
        value={valeur}
        aria-label={t.progression}
        aria-valuetext={t.position(valeur, duree)}
        onPointerDown={() => {
          appui.current = String(valeur);
          setChoisi(valeur);
        }}
        onChange={(ev) => setChoisi(Number(ev.target.value))}
        onPointerUp={(ev) => {
          // Relâchée là où elle était, la barre n'envoie pas `change` : elle suit de nouveau.
          const { value } = ev.currentTarget;
          if (value !== appui.current) lecteur.allerA(Number(value));
          setChoisi(null);
        }}
        // Geste repris par le système : la place choisie est abandonnée.
        onPointerCancel={() => setChoisi(null)}
        onBlur={() => setChoisi(null)}
      />
      <div className="progression-temps" aria-hidden="true">
        <span className="temps-ecoule">{horloge(valeur)}</span>
        <span className="temps-total">{horloge(duree)}</span>
      </div>
    </div>
  );
}

/** Lecteur de la section Musique : il commande `lecteur`, qui continue sans lui. */
export function LecteurMusique() {
  const { lecteur } = useStudio();
  const t = TEXTES[useEtat((e) => e.langue)].musique;
  const id = useLecteur((e) => e.morceau);
  const joue = useLecteur((e) => e.joue);
  const attente = useLecteur((e) => e.attente);
  const erreur = useLecteur((e) => e.erreur);
  const morceau = morceauDe(id);
  const action = joue ? t.pause : t.lecture;
  return (
    <section className="lecteur" aria-label={t.lecteur}>
      <div className="lecteur-tete">
        <div className="lecteur-morceau">
          <h3>{morceau.titre}</h3>
          <p className="details">{morceau.auteur}</p>
        </div>
        <div className="lecteur-commandes">
          <button
            type="button"
            aria-label={t.precedent}
            title={t.precedent}
            onClick={() => lecteur.precedent()}
          >
            <IconePrecedent />
          </button>
          <button
            type="button"
            className="lecteur-principal"
            aria-label={action}
            title={action}
            aria-busy={attente}
            onClick={() => lecteur.basculer()}
          >
            {joue ? <IconePause /> : <IconeLecture />}
          </button>
          <button type="button" aria-label={t.stop} title={t.stop} onClick={() => lecteur.stop()}>
            <IconeStop />
          </button>
          <button
            type="button"
            aria-label={t.suivant}
            title={t.suivant}
            onClick={() => lecteur.suivant()}
          >
            <IconeSuivant />
          </button>
        </div>
      </div>
      <Progression key={id} duree={morceau.duree} />
      {erreur && (
        <p className="lecteur-erreur" role="alert">
          {t.erreur}
        </p>
      )}
      <ol className="morceaux" aria-label={t.morceaux}>
        {CATALOGUE.map((m) => (
          <li key={m.id}>
            <button
              type="button"
              aria-current={m.id === id ? 'true' : undefined}
              onClick={() => lecteur.lancer(m.id)}
            >
              <span className="morceau-marque">{m.id === id && <IconeLecture taille={12} />}</span>
              <span className="morceau-titre">{m.titre}</span>
              <span className="morceau-duree">{horloge(m.duree)}</span>
            </button>
          </li>
        ))}
      </ol>
      <p className="credit">
        {t.credit(morceau.auteur, morceau.licence)}{' '}
        <LienExterne href={morceau.page} texte={t.page} />
      </p>
    </section>
  );
}
