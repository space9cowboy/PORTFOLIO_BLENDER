import { useEffect, useId, useRef, useState, type MouseEvent } from 'react';
import { adresse } from '../adresses';
import { useEtat, useStudio } from '../contexte';
import { TEXTES } from '../i18n';
import {
  LANGUES,
  SECTIONS_FIN,
  SECTIONS_PASSIONS,
  SECTIONS_PRINCIPALES,
  type CleSection,
  type Langue,
} from '../i18n/types';

/** Un clic simple est pris en charge par l'application ; un clic avec modificateur reste un lien. */
function clicSimple(ev: MouseEvent): boolean {
  return !(ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0);
}

function Lien({ cle }: { cle: CleSection }) {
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
        navigation.allerA(cle);
      }}
    >
      {TEXTES[langue].sections[cle].titre}
    </a>
  );
}

function IconeJourNuit({ nuit }: { nuit: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
      {nuit ? (
        <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" fill="currentColor" />
      ) : (
        <g fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <circle cx="12" cy="12" r="4.2" fill="currentColor" />
          <path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6" />
        </g>
      )}
    </svg>
  );
}

export function Entete() {
  const { etat, navigation } = useStudio();
  const langue = useEtat((e) => e.langue);
  const section = useEtat((e) => e.section);
  const nuit = useEtat((e) => e.nuit);
  const nuitDemandee = useEtat((e) => e.nuitDemandee);
  const menuOuvert = useEtat((e) => e.menuOuvert);
  const t = TEXTES[langue];
  const idMenu = useId();
  const idPassions = useId();
  const [passionsOuvertes, setPassionsOuvertes] = useState(false);
  const groupe = useRef<HTMLLIElement>(null);

  // Le sous-menu des passions se referme quand le focus ou un clic le quitte.
  useEffect(() => {
    if (!passionsOuvertes) return;
    const dehors = (ev: Event) => {
      if (groupe.current && !groupe.current.contains(ev.target as Node)) {
        setPassionsOuvertes(false);
      }
    };
    document.addEventListener('pointerdown', dehors);
    document.addEventListener('focusin', dehors);
    return () => {
      document.removeEventListener('pointerdown', dehors);
      document.removeEventListener('focusin', dehors);
    };
  }, [passionsOuvertes]);

  const fermerMenus = () => {
    setPassionsOuvertes(false);
    etat.getState().definirMenuOuvert(false);
  };

  return (
    <header className="entete">
      <a
        className="entete-nom"
        href={adresse(langue, null)}
        onClick={(ev) => {
          if (!clicSimple(ev)) return;
          ev.preventDefault();
          fermerMenus();
          navigation.allerA(null);
        }}
      >
        {t.nom}
      </a>

      <button
        type="button"
        className="bouton-menu"
        aria-expanded={menuOuvert}
        aria-controls={idMenu}
        onClick={() => etat.getState().definirMenuOuvert(!menuOuvert)}
      >
        {t.menu.ouvrir}
      </button>

      <nav
        id={idMenu}
        className={`menu${menuOuvert ? ' menu-ouvert' : ''}`}
        aria-label={t.menu.titre}
        onClick={(ev) => {
          if ((ev.target as HTMLElement).closest('a')) fermerMenus();
        }}
        onKeyDown={(ev) => {
          if (ev.key === 'Escape' && (menuOuvert || passionsOuvertes)) {
            ev.stopPropagation();
            fermerMenus();
          }
        }}
      >
        <ul>
          {SECTIONS_PRINCIPALES.map((cle) => (
            <li key={cle}>
              <Lien cle={cle} />
            </li>
          ))}
          <li
            ref={groupe}
            className={`groupe${passionsOuvertes ? ' groupe-ouvert' : ''}${
              section && (SECTIONS_PASSIONS as readonly string[]).includes(section)
                ? ' groupe-actif'
                : ''
            }`}
          >
            <button
              type="button"
              className="groupe-titre"
              aria-expanded={passionsOuvertes}
              aria-controls={idPassions}
              onClick={() => setPassionsOuvertes(!passionsOuvertes)}
            >
              {t.menu.passions}
            </button>
            <span className="groupe-etiquette" aria-hidden="true">
              {t.menu.passions}
            </span>
            <ul id={idPassions} aria-label={t.menu.passions}>
              {SECTIONS_PASSIONS.map((cle) => (
                <li key={cle}>
                  <Lien cle={cle} />
                </li>
              ))}
            </ul>
          </li>
          {SECTIONS_FIN.map((cle) => (
            <li key={cle}>
              <Lien cle={cle} />
            </li>
          ))}
        </ul>
      </nav>

      <div className="entete-outils">
        <button
          type="button"
          className="bouton-jour-nuit"
          aria-busy={nuitDemandee}
          aria-label={nuit ? t.jourNuit.passerJour : t.jourNuit.passerNuit}
          title={nuit ? t.jourNuit.passerJour : t.jourNuit.passerNuit}
          onClick={() => etat.getState().basculerNuit()}
        >
          <IconeJourNuit nuit={nuit} />
          <span className="texte-large">{nuit ? t.jourNuit.nuit : t.jourNuit.jour}</span>
        </button>
        <ul className="langues" aria-label={t.langues.choisir}>
          {LANGUES.map((l: Langue) => (
            <li key={l}>
              <a
                href={adresse(l, section)}
                hrefLang={l}
                lang={l}
                aria-current={l === langue ? 'true' : undefined}
                aria-label={l === 'fr' ? t.langues.frLong : t.langues.enLong}
                onClick={(ev) => {
                  if (!clicSimple(ev)) return;
                  ev.preventDefault();
                  navigation.changerLangue(l);
                }}
              >
                {l === 'fr' ? t.langues.fr : t.langues.en}
              </a>
            </li>
          ))}
        </ul>
      </div>
    </header>
  );
}
