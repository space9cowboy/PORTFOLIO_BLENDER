import { describe, expect, it } from 'vitest';
import { adresse, langueDuChemin, langueDuNavigateur, sectionDeLAncre } from '../../src/adresses';
import { TEXTES } from '../../src/i18n';
import { LANGUES, ORDRE_SECTIONS } from '../../src/i18n/types';

describe('adresses et langues', () => {
  it('lit la langue du chemin', () => {
    expect(langueDuChemin('/fr/')).toBe('fr');
    expect(langueDuChemin('/en/index.html')).toBe('en');
    expect(langueDuChemin('/')).toBeNull();
    expect(langueDuChemin('/de/')).toBeNull();
  });

  it('suit la langue du navigateur, français par défaut', () => {
    expect(langueDuNavigateur(['en-US', 'fr'])).toBe('en');
    expect(langueDuNavigateur(['fr-FR', 'en'])).toBe('fr');
    expect(langueDuNavigateur(['de-DE', 'en-GB'])).toBe('en');
    expect(langueDuNavigateur(['de-DE'])).toBe('fr');
    expect(langueDuNavigateur([])).toBe('fr');
  });

  it('donne les ancres demandées, dans l’ordre du menu', () => {
    expect(ORDRE_SECTIONS.map((c) => TEXTES.fr.sections[c].ancre)).toEqual([
      'a-propos',
      'competences',
      'experiences',
      'projets',
      'formation',
      'cv',
      'musique',
      'guitares',
      'tennis',
      'basket',
      'dessin',
      'contact',
    ]);
    expect(ORDRE_SECTIONS.map((c) => TEXTES.en.sections[c].ancre)).toEqual([
      'about',
      'skills',
      'experience',
      'projects',
      'education',
      'resume',
      'music',
      'guitars',
      'tennis',
      'basketball',
      'drawing',
      'contact',
    ]);
  });

  it('fait l’aller-retour entre section et adresse dans les deux langues', () => {
    for (const l of LANGUES) {
      for (const cle of ORDRE_SECTIONS) {
        const a = adresse(l, cle);
        expect(a.startsWith(`/${l}/#`)).toBe(true);
        expect(sectionDeLAncre(a.slice(a.indexOf('#')), l)).toBe(cle);
      }
      expect(adresse(l, null)).toBe(`/${l}/`);
    }
  });

  it('reconnaît l’ancre de l’autre langue, et ignore une ancre inconnue', () => {
    expect(sectionDeLAncre('#skills', 'fr')).toBe('skills');
    expect(sectionDeLAncre('#competences', 'en')).toBe('skills');
    expect(sectionDeLAncre('#inconnue', 'fr')).toBeNull();
    expect(sectionDeLAncre('', 'fr')).toBeNull();
    expect(sectionDeLAncre('#', 'en')).toBeNull();
  });

  it('a des ancres uniques et des titres non vides', () => {
    for (const l of LANGUES) {
      const ancres = ORDRE_SECTIONS.map((c) => TEXTES[l].sections[c].ancre);
      expect(new Set(ancres).size).toBe(ancres.length);
      for (const c of ORDRE_SECTIONS) expect(TEXTES[l].sections[c].titre.length).toBeGreaterThan(0);
    }
  });
});

describe('recherche dans l’adresse', () => {
  it('place la recherche avant l’ancre', () => {
    expect(adresse('en', 'skills', '?debug=1')).toBe('/en/?debug=1#skills');
    expect(adresse('fr', null, '?debug=1')).toBe('/fr/?debug=1');
  });
});
