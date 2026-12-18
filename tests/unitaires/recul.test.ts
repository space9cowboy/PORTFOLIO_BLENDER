import { beforeAll, describe, expect, it } from 'vitest';
import { placeLibre } from '../../src/mise-en-page';
import { lirePiece, sommetsMonde, type Piece } from '../../src/scene/lecture';
import { facteurRecul, proportionNecessaire } from '../../src/scene/recul';
import { chargerScene } from './piece';

/** Essai du conseil : reculs attendus, les autres vues valent 1. */
const ATTENDUS = {
  ordinateur: { largeur: 1440, hauteur: 900, reculs: { about: 1.01, skills: 1.31, music: 1.36 } },
  telephone: { largeur: 390, hauteur: 844, reculs: { about: 1.28, skills: 1.66, music: 1.72 } },
} as const;

let piece: Piece;

beforeAll(async () => {
  piece = lirePiece(await chargerScene());
});

describe('recul des vues de section', () => {
  for (const [format, { largeur, hauteur, reculs }] of Object.entries(ATTENDUS)) {
    it(`donne les reculs attendus en ${largeur} × ${hauteur} (${format})`, () => {
      const libre = placeLibre(largeur, hauteur, true);
      const disponible = libre.largeur / libre.hauteur;
      expect(piece.vues.size).toBe(12);
      for (const [cle, vue] of piece.vues) {
        const racines = piece.cliquables.filter((c) => c.cle === cle).map((c) => c.racine);
        const recul = facteurRecul(proportionNecessaire(sommetsMonde(racines), vue), disponible);
        const attendu = (reculs as Record<string, number>)[cle] ?? 1;
        expect(Math.abs(recul - attendu), `${cle} : ${recul.toFixed(3)}`).toBeLessThanOrEqual(0.02);
      }
    });
  }

  it('ne recule jamais quand la place est assez large', () => {
    expect(facteurRecul(1.2, 1.5)).toBe(1);
    expect(facteurRecul(1.6, 0.8)).toBe(2);
  });
});
