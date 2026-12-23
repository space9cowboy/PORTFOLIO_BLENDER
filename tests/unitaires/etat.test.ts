import { Vector3 } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { creerEtat } from '../../src/etat';
import { TEXTES } from '../../src/i18n';
import { placeLibre } from '../../src/mise-en-page';
import { coinsDesMaillages, lirePiece } from '../../src/scene/lecture';
import { Regie } from '../../src/scene/regie';
import {
  appliquer,
  DUREE_MOUVEMENT,
  interpoler,
  MARGE_ENSEMBLE,
  positionCamera,
  vueEnsemble,
  vueSection,
} from '../../src/scene/vues';
import { PerspectiveCamera } from 'three';
import { chargerScene } from './piece';

let regie: Regie;
let coins: Vector3[];

beforeAll(async () => {
  const scene = await chargerScene();
  coins = coinsDesMaillages(scene);
  regie = new Regie(lirePiece(scene), coins);
});

describe('état', () => {
  it('ouvre et ferme une section, bascule jour et nuit, relance le chargement', () => {
    const etat = creerEtat('fr', null);
    etat.getState().definirMenuOuvert(true);
    etat.getState().definirSection('skills');
    expect(etat.getState().section).toBe('skills');
    expect(etat.getState().menuOuvert).toBe(false);
    etat.getState().definirSection(null);
    expect(etat.getState().section).toBeNull();
    etat.getState().definirNuitPrete();
    expect(etat.getState().nuit).toBe(false);
    etat.getState().basculerNuit();
    expect(etat.getState().nuit).toBe(true);
    etat.getState().definirChargement('erreur');
    etat.getState().reessayer();
    expect(etat.getState().chargement).toBe('attente');
    expect(etat.getState().essai).toBe(1);
  });
});

describe('compteur de bugs', () => {
  it('compte chaque bug une fois, sans toucher à la section ouverte', () => {
    const etat = creerEtat('fr', 'skills');
    etat.getState().definirBugsTotal(5);
    expect(etat.getState().bugsAttrapes).toEqual([]);
    etat.getState().attraperBug(3);
    etat.getState().attraperBug(3);
    etat.getState().attraperBug(1);
    expect(etat.getState().bugsAttrapes).toEqual([3, 1]);
    expect(etat.getState().section).toBe('skills');
  });

  it('dit combien de bugs sont corrigés, dans les deux langues', () => {
    expect(TEXTES.fr.bugs.compteur(1, 5)).toBe('Bugs corrigés : 1/5');
    expect(TEXTES.en.bugs.compteur(1, 5)).toBe('Bugs fixed: 1/5');
    expect(TEXTES.fr.bugs.tous).toBe('Tous les bugs sont corrigés. Bien vu !');
    expect(TEXTES.en.bugs.tous).toBe('All bugs fixed. Nice catch!');
  });
});

describe('carte de nuit', () => {
  it('attend la carte : la nuit demandée trop tôt vient quand elle arrive', () => {
    const etat = creerEtat('fr', null);
    etat.getState().basculerNuit();
    expect(etat.getState()).toMatchObject({ nuit: false, nuitDemandee: true });
    etat.getState().definirNuitPrete();
    expect(etat.getState()).toMatchObject({ nuit: true, nuitDemandee: false });
    etat.getState().basculerNuit();
    expect(etat.getState().nuit).toBe(false);
  });

  it('oublie la demande si le visiteur clique une seconde fois avant l’arrivée', () => {
    const etat = creerEtat('fr', null);
    etat.getState().basculerNuit();
    etat.getState().basculerNuit();
    etat.getState().definirNuitPrete();
    expect(etat.getState()).toMatchObject({ nuit: false, nuitDemandee: false });
  });
});

describe('vues et mouvement', () => {
  it('cadre toute la pièce dans la place libre, avec sa marge', () => {
    for (const [l, h] of [
      [1440, 900],
      [390, 844],
    ] as const) {
      const cadre = placeLibre(l, h, false);
      const camera = new PerspectiveCamera();
      appliquer(camera, vueEnsemble(coins, 0, 1, cadre), l, h);
      let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity];
      for (const p of coins) {
        const q = p.clone().project(camera);
        const x = ((q.x + 1) / 2) * l;
        const y = ((1 - q.y) / 2) * h;
        [x0, y0, x1, y1] = [Math.min(x0, x), Math.min(y0, y), Math.max(x1, x), Math.max(y1, y)];
      }
      const mx = MARGE_ENSEMBLE * cadre.largeur;
      const my = MARGE_ENSEMBLE * cadre.hauteur;
      expect(x0).toBeGreaterThanOrEqual(cadre.gauche + mx - 1);
      expect(x1).toBeLessThanOrEqual(cadre.gauche + cadre.largeur - mx + 1);
      expect(y0).toBeGreaterThanOrEqual(cadre.haut + my - 1);
      expect(y1).toBeLessThanOrEqual(cadre.haut + cadre.hauteur - my + 1);
      // Centrée : la marge serrée est atteinte des deux côtés d'un même axe.
      expect(Math.abs(x0 - cadre.gauche - (cadre.gauche + cadre.largeur - x1))).toBeLessThan(2);
      expect(Math.abs(y0 - cadre.haut - (cadre.haut + cadre.hauteur - y1))).toBeLessThan(2);
    }
  });

  it('place la caméra de section sur cam_<nom>, tournée vers cible_<nom>', () => {
    const cadre = placeLibre(1440, 900, true);
    for (const [cle, point] of regie.piece.vues) {
      const vue = vueSection(point, 1, cadre);
      expect(positionCamera(vue).distanceTo(point.position), cle).toBeLessThan(1e-6);
      expect(vue.cible.distanceTo(point.cible), cle).toBeLessThan(1e-9);
      const reculee = positionCamera(vueSection(point, 1.5, cadre));
      expect(reculee.distanceTo(point.cible), cle).toBeCloseTo(
        1.5 * point.position.distanceTo(point.cible),
        6,
      );
    }
  });

  it('interpole le logarithme de la demi-hauteur', () => {
    const cadre = { gauche: 0, haut: 0, largeur: 100, hauteur: 100 };
    const a = {
      cible: new Vector3(),
      direction: new Vector3(0, 0, 1),
      champ: 10,
      demiHauteur: 1,
      cadre,
    };
    const b = { ...a, champ: 40, demiHauteur: 4 };
    const m = interpoler(a, b, 0.5);
    expect(m.demiHauteur).toBeCloseTo(2, 6);
    expect(m.champ).toBeCloseTo(25, 6);
  });

  it('va de la pièce à une section en 1,2 s, et repart de la vue en cours', () => {
    regie.viser({ type: 'ensemble' }, 0, true);
    expect(regie.avancer(0, 1440, 900).fini).toBe(true);
    regie.viser({ type: 'section', cle: 'skills' }, 0, false);
    expect(regie.avancer(DUREE_MOUVEMENT / 2, 1440, 900).fini).toBe(false);
    const milieu = positionCamera(regie.avancer(DUREE_MOUVEMENT / 2, 1440, 900).vue);
    regie.viser({ type: 'section', cle: 'music' }, DUREE_MOUVEMENT / 2, false);
    const depart = positionCamera(regie.avancer(DUREE_MOUVEMENT / 2, 1440, 900).vue);
    expect(depart.distanceTo(milieu)).toBeLessThan(1e-6);
    const fin = regie.avancer(DUREE_MOUVEMENT * 2, 1440, 900);
    expect(fin.fini).toBe(true);
    expect(positionCamera(fin.vue).distanceTo(positionCamera(regie.vueVisee(1440, 900)))).toBe(0);
  });

  it('change de vue tout de suite quand le visiteur demande moins d’animations', () => {
    regie.viser({ type: 'ensemble' }, 10, true);
    expect(regie.avancer(10, 390, 844).fini).toBe(true);
  });

  it('limite la rotation à ±20° et le zoom de 1 à 2,5', () => {
    regie.tourner(50);
    expect(regie.rotation).toBe(20);
    regie.tourner(-100);
    expect(regie.rotation).toBe(-20);
    regie.zoomer(10);
    expect(regie.zoom).toBe(2.5);
    regie.zoomer(0.01);
    expect(regie.zoom).toBe(1);
  });
});
