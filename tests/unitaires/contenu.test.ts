import { statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { TEXTES } from '../../src/i18n';
import { LIENS } from '../../src/i18n/liens';
import { LANGUES, ORDRE_SECTIONS } from '../../src/i18n/types';
import { chaines } from '../textes';

/** Forme d'un contenu sans ses textes : clés et longueurs des listes. */
function forme(valeur: unknown): unknown {
  if (Array.isArray(valeur)) return valeur.map(forme);
  if (valeur && typeof valeur === 'object') {
    return Object.fromEntries(Object.entries(valeur).map(([c, v]) => [c, forme(v)]));
  }
  return typeof valeur;
}

/** Huit chiffres ou plus, séparés au plus par des espaces, points, tirets ou parenthèses. */
const TELEPHONE = /\d(?:[\s.\-()/]*\d){7,}/;

describe('contenu des panneaux', () => {
  for (const langue of LANGUES) {
    it.each([...ORDRE_SECTIONS])(`${langue} : la section %s a un contenu`, (cle) => {
      const textes = chaines(TEXTES[langue].sections[cle].contenu);
      expect(textes.length).toBeGreaterThan(0);
      for (const t of textes) {
        expect(t.trim()).not.toBe('');
        expect(t).not.toMatch(/à venir|coming soon|<\/?[a-z]/i);
      }
    });
  }

  it('a la même forme dans les deux langues', () => {
    for (const cle of ORDRE_SECTIONS) {
      expect(forme(TEXTES.en.sections[cle].contenu), cle).toEqual(
        forme(TEXTES.fr.sections[cle].contenu),
      );
    }
  });

  it('ne donne aucun numéro de téléphone', () => {
    // Le motif reconnaît bien un numéro, écrit de plusieurs façons.
    for (const numero of ['01 23 45 67 89', '+33 (0)1.23.45.67.89', '0123456789']) {
      expect(numero).toMatch(TELEPHONE);
    }
    for (const t of [...chaines(TEXTES), ...chaines(LIENS)]) {
      expect(t).not.toMatch(TELEPHONE);
      expect(t).not.toMatch(/^tel:/);
    }
  });
});

describe('image de repli', () => {
  it('pèse 300 Ko au plus', () => {
    expect(statSync('src/images/piece-repli.jpg').size).toBeLessThanOrEqual(300_000);
  });
});
