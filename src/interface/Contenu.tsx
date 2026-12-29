import type { ReactNode } from 'react';
import { TEXTES } from '../i18n';
import { FICHIERS_CV, LIENS } from '../i18n/liens';
import { LANGUES, type CleSection, type Groupe, type Langue } from '../i18n/types';
import { LecteurMusique } from './LecteurMusique';
import { LienExterne } from './LienExterne';
import { Onglets } from './Onglets';

function Paragraphes({ textes }: { textes: readonly string[] }) {
  return textes.map((t) => <p key={t}>{t}</p>);
}

/** Un bloc daté ou décrit : titre, ligne de détails, puis le reste. */
function Bloc(props: { titre: string; details?: string | undefined; children?: ReactNode }) {
  return (
    <section>
      <h3>{props.titre}</h3>
      {props.details && <p className="details">{props.details}</p>}
      {props.children}
    </section>
  );
}

function ListeCourte({ groupe }: { groupe: Groupe }) {
  return (
    <Bloc titre={groupe.titre}>
      <ul className="liste-courte">
        {groupe.elements.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </Bloc>
  );
}

/** Contenu d'une section, dans la langue en cours. */
export function Contenu({ cle, langue }: { cle: CleSection; langue: Langue }) {
  const { sections } = TEXTES[langue];
  switch (cle) {
    case 'about': {
      const c = sections.about.contenu;
      return (
        <>
          <p className="accroche">{c.accroche}</p>
          <p>{c.texte}</p>
        </>
      );
    }
    case 'skills':
      return Object.entries(sections.skills.contenu).map(([id, groupe]) => (
        <ListeCourte key={id} groupe={groupe} />
      ));
    case 'experience':
      return Object.entries(sections.experience.contenu).map(([id, e]) => (
        <Bloc key={id} titre={e.poste} details={`${e.lieu} · ${e.dates}`}>
          <ul>
            {e.points.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </Bloc>
      ));
    case 'projects':
      return Object.entries(sections.projects.contenu).map(([id, p]) => (
        <Bloc key={id} titre={p.nom} details={p.precision}>
          <Paragraphes textes={p.paragraphes} />
        </Bloc>
      ));
    case 'education': {
      const c = sections.education.contenu;
      return (
        <>
          {Object.entries(c.diplomes).map(([id, d]) => (
            <Bloc key={id} titre={d.nom} details={`${d.lieu} · ${d.dates}`} />
          ))}
          <ListeCourte groupe={c.langues} />
        </>
      );
    }
    case 'cv': {
      const c = sections.cv.contenu;
      // Le CV de la langue en cours vient en premier.
      const ordre = [langue, ...LANGUES.filter((l) => l !== langue)];
      return (
        <>
          <p className="accroche">{c.accroche}</p>
          <p>{c.texte}</p>
          <ul className="telechargements">
            {ordre.map((l) => (
              <li key={l}>
                <a href={FICHIERS_CV[l]} hrefLang={l} type="application/pdf" download>
                  {c.telecharger[l]}
                </a>
              </li>
            ))}
          </ul>
        </>
      );
    }
    case 'contact': {
      const c = sections.contact.contenu;
      return (
        <>
          <p className="accroche">{c.accroche}</p>
          <dl>
            <dt>{c.courriel}</dt>
            <dd>
              <a href={`mailto:${LIENS.courriel}`}>{LIENS.courriel}</a>
            </dd>
            <dt>{c.linkedin}</dt>
            <dd>
              <LienExterne href={LIENS.linkedin} />
            </dd>
            <dt>{c.github}</dt>
            <dd>
              <LienExterne href={LIENS.github} />
            </dd>
          </dl>
        </>
      );
    }
    case 'music':
      return (
        <>
          <Onglets />
          <LecteurMusique />
          <Paragraphes textes={sections.music.contenu.paragraphes} />
        </>
      );
    case 'guitares':
      return (
        <>
          <Onglets />
          <Paragraphes textes={sections.guitares.contenu.paragraphes} />
        </>
      );
    case 'tennis':
    case 'basket':
    case 'drawing':
      return <Paragraphes textes={sections[cle].contenu.paragraphes} />;
  }
}
