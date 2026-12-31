import { type Object3D, Vector3 } from 'three';
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  angleDe,
  anglesA,
  avantSeconde,
  Horloge,
  lireAiguilles,
  type NomAiguille,
  poserAiguille,
} from '../../src/scene/horloge';
import { chargerScene } from './piece';

const NOMS: NomAiguille[] = ['heures', 'minutes', 'secondes'];

let scene: Object3D;
let aiguilles: Map<NomAiguille, Object3D>;

/** Heure locale d'un jour quelconque. */
const heure = (h: number, m: number, s: number, ms = 0) => new Date(2026, 11, 30, h, m, s, ms);

beforeAll(async () => {
  scene = await chargerScene();
  aiguilles = lireAiguilles(scene);
});

describe('aiguilles de room.glb (règle 43)', () => {
  it('sont trois, à la racine, sans section, sur le même axe', () => {
    expect([...aiguilles.keys()].sort()).toEqual([...NOMS].sort());
    const axes = [...aiguilles.values()].map((o) => {
      expect(o.userData).toMatchObject({ pf_anim: 'aiguille' });
      expect(o.userData.pf_section).toBeUndefined();
      expect(o.parent).toBe(scene);
      return o.position;
    });
    // Repère du site : x, hauteur, −y de la pièce. Centre demandé : y 0,89 ; z 2,17.
    for (const p of axes) {
      expect(p.x).toBeCloseTo(axes[0]?.x ?? NaN, 6);
      expect(p.y).toBeCloseTo(2.17, 2);
      expect(p.z).toBeCloseTo(-0.89, 2);
    }
  });

  it('sont au repos sur 1 h 25', () => {
    const repos = anglesA(heure(1, 25, 0));
    for (const [nom, o] of aiguilles) {
      const ecart = Math.abs(angleDe(o.quaternion) - repos[nom]);
      expect(Math.min(ecart, 360 - ecart), nom).toBeLessThan(0.01);
    }
  });
});

describe('angles des aiguilles', () => {
  it.each([
    ['midi', heure(12, 0, 0), 0, 0, 0],
    ['minuit', heure(0, 0, 0), 0, 0, 0],
    ['1 h 25', heure(1, 25, 0), 42.5, 150, 0],
    ['15 h', heure(15, 0, 0), 90, 0, 0],
    ['18 h 30 min 30 s', heure(18, 30, 30), 195.25, 183, 180],
    ['23 h 59 min 59 s', heure(23, 59, 59), 359.99167, 359.9, 354],
  ])('à %s', (_, date, heures, minutes, secondes) => {
    const a = anglesA(date);
    expect(a.heures).toBeCloseTo(heures, 4);
    expect(a.minutes).toBeCloseTo(minutes, 4);
    expect(a.secondes).toBeCloseTo(secondes, 4);
  });

  it('avance par secondes entières', () => {
    expect(anglesA(heure(8, 0, 7, 0))).toEqual(anglesA(heure(8, 0, 7, 999)));
    expect(avantSeconde(12_000)).toBe(1000);
    expect(avantSeconde(12_999)).toBe(1);
  });

  it('tourne dans le bon sens, vu de la pièce', () => {
    // Vue de la pièce, contre le mur gauche : la droite est −z du site (+y de la pièce).
    for (const [nom, o] of aiguilles) {
      const pointe = (degres: number) => {
        poserAiguille(o, degres);
        expect(angleDe(o.quaternion), nom).toBeCloseTo(degres, 6);
        return new Vector3(0, 1, 0).applyQuaternion(o.quaternion);
      };
      expect(pointe(0).y).toBeCloseTo(1, 6);
      expect(pointe(90).z).toBeCloseTo(-1, 6); // 3 h : à droite
      expect(pointe(180).y).toBeCloseTo(-1, 6);
      expect(pointe(270).z).toBeCloseTo(1, 6); // 9 h : à gauche
    }
  });
});

describe('images demandées par l’horloge', () => {
  const page = { hidden: false };

  beforeEach(() => {
    page.hidden = false;
    vi.stubGlobal('document', page);
    vi.useFakeTimers({ now: heure(9, 59, 58, 400) });
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  /** Horloge dont chaque image demandée est rendue aussitôt. */
  function demarrer() {
    const demandes = vi.fn(() => horloge.avancer());
    const horloge: Horloge = new Horloge(scene, demandes);
    horloge.avancer();
    return { horloge, demandes };
  }

  it('une par seconde pleine, même si d’autres images passent entre-temps', () => {
    const { horloge, demandes } = demarrer();
    vi.advanceTimersByTime(650);
    expect(demandes).toHaveBeenCalledTimes(1);
    expect(horloge.angles().secondes).toBeCloseTo(354, 6);
    vi.advanceTimersByTime(300);
    horloge.avancer(); // une image demandée par autre chose
    vi.advanceTimersByTime(700);
    expect(demandes).toHaveBeenCalledTimes(2);
    expect(horloge.angles()).toMatchObject({ heures: expect.closeTo(300, 4) as number });
    vi.advanceTimersByTime(10_000);
    expect(demandes).toHaveBeenCalledTimes(12);
    horloge.annuler();
  });

  it('aucune quand l’onglet est caché, une tout de suite au retour', () => {
    const { horloge, demandes } = demarrer();
    page.hidden = true;
    horloge.suivreOnglet();
    vi.advanceTimersByTime(3_600_000);
    expect(demandes).not.toHaveBeenCalled();
    page.hidden = false;
    horloge.suivreOnglet();
    expect(demandes).toHaveBeenCalledTimes(1);
    expect(horloge.angles().heures).toBeCloseTo(anglesA(new Date()).heures, 4);
    horloge.annuler();
  });
});
