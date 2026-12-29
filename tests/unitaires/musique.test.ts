import { existsSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { TEXTES } from '../../src/i18n';
import { LANGUES } from '../../src/i18n/types';
import { CATALOGUE, voisin } from '../../src/musique/catalogue';
import { horloge } from '../../src/musique/duree';

describe('catalogue', () => {
  it('donne les cinq morceaux dans l’ordre, avec leur crédit et leur fichier', () => {
    expect(CATALOGUE.map((m) => m.titre)).toEqual([
      'Countryside',
      'Oceanside',
      'Rainy Forest',
      'Cat caffe',
      'Morning rain',
    ]);
    expect(new Set(CATALOGUE.map((m) => m.id)).size).toBe(CATALOGUE.length);
    for (const m of CATALOGUE) {
      expect(m).toMatchObject({ auteur: 'TAD', licence: 'CC0' });
      expect(m.page).toBe('https://opengameart.org/content/lofi-compilation');
      const fichier = `src/sons/${m.id}.mp3`;
      expect(m.fichier).toContain(fichier);
      expect(existsSync(fichier)).toBe(true);
      expect(statSync(fichier).size).toBeLessThanOrEqual(3_000_000);
      expect(m.duree).toBeGreaterThan(60);
    }
  });

  it('se parcourt en boucle, dans les deux sens', () => {
    const ids = CATALOGUE.map((m) => m.id);
    expect(ids.map((id) => voisin(id, 1).id)).toEqual([...ids.slice(1), ids[0]]);
    expect(ids.map((id) => voisin(id, -1).id)).toEqual([ids.at(-1), ...ids.slice(0, -1)]);
  });
});

describe('textes de la musique', () => {
  it('sont complets dans les deux langues, et traduits', () => {
    const cles = Object.keys(TEXTES.fr.musique).sort();
    expect(Object.keys(TEXTES.en.musique).sort()).toEqual(cles);
    for (const l of LANGUES) {
      for (const [cle, t] of Object.entries(TEXTES[l].musique)) {
        if (typeof t === 'string') expect(t.trim(), `${l} ${cle}`).not.toBe('');
      }
    }
    expect(TEXTES.en.musique.erreur).not.toBe(TEXTES.fr.musique.erreur);
    expect(TEXTES.fr.musique.credit('TAD', 'CC0')).toBe('Musique de TAD, licence CC0.');
    expect(TEXTES.en.musique.credit('TAD', 'CC0')).toBe('Music by TAD, CC0 licence.');
  });

  it('disent la position de façon lisible', () => {
    expect(TEXTES.fr.musique.position(72.9, 150)).toBe('1 min 12 sur 2 min 30');
    expect(TEXTES.en.musique.position(72.9, 150)).toBe('1 min 12 of 2 min 30');
    expect(TEXTES.fr.musique.position(0, 64)).toBe('0 min 00 sur 1 min 04');
  });

  it('écrivent le temps comme une horloge', () => {
    expect([0, 9.99, 60, 132.9].map(horloge)).toEqual(['0:00', '0:09', '1:00', '2:12']);
  });
});
