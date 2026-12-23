import { type Object3D, PerspectiveCamera, Vector3 } from 'three';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  Bugs,
  DUREE_CAPTURE,
  DUREE_DEMI_TOUR,
  Episodes,
  poseMarche,
  VITESSE_BUG,
  ZONE_DOIGT,
  ZONE_SOURIS,
} from '../../src/scene/bugs';
import { Cadence, INTERVALLE_BUGS } from '../../src/scene/cadence';
import { disque } from '../../src/scene/controle';
import { RAYON_DOIGT, RAYON_SOURIS, Selecteur } from '../../src/scene/clic';
import { coinsDesMaillages, lirePiece, type Piece } from '../../src/scene/lecture';
import { Regie } from '../../src/scene/regie';
import { appliquer } from '../../src/scene/vues';
import { chargerScene } from './piece';

let scene: Object3D;
let piece: Piece;
let bugs: Bugs;

beforeEach(async () => {
  scene = await chargerScene();
  piece = lirePiece(scene);
  bugs = new Bugs(piece.bugs);
});

describe('marche', () => {
  const course = 0.3;
  const aller = course / VITESSE_BUG;
  const pose = (t: number) => poseMarche(course, t);

  it('va à 4 cm/s, fait demi-tour sur place, revient, refait demi-tour', () => {
    expect(VITESSE_BUG).toBe(0.04);
    expect(pose(0)).toEqual({ x: 0, angle: 0 });
    expect(pose(1).x).toBeCloseTo(0.04, 9);
    expect(pose(1).angle).toBe(0);
    expect(pose(aller + DUREE_DEMI_TOUR / 2).x).toBe(course);
    expect(pose(aller + DUREE_DEMI_TOUR / 2).angle).toBeCloseTo(90, 6);
    expect(pose(aller + DUREE_DEMI_TOUR + 1).x).toBeCloseTo(course - 0.04, 9);
    expect(pose(aller + DUREE_DEMI_TOUR + 1).angle).toBeCloseTo(180, 6);
    expect(pose(2 * aller + 1.5 * DUREE_DEMI_TOUR)).toMatchObject({ x: 0 });
    expect(pose(2 * aller + 1.5 * DUREE_DEMI_TOUR).angle).toBeCloseTo(270, 6);
    expect(pose(2 * (aller + DUREE_DEMI_TOUR) + 1).x).toBeCloseTo(0.04, 6);
  });

  it('ne sort jamais de sa course', () => {
    for (let t = 0; t < 60; t += 0.05) {
      expect(pose(t).x).toBeGreaterThanOrEqual(0);
      expect(pose(t).x).toBeLessThanOrEqual(course);
    }
  });
});

describe('épisodes', () => {
  const releve = (graine: number) => {
    const e = new Episodes(graine);
    return Array.from({ length: 1200 }, (_, i) => e.lire(i / 10));
  };

  it('sont les mêmes à graine égale, différents sinon', () => {
    expect(releve(3)).toEqual(releve(3));
    expect(releve(3)).not.toEqual(releve(4));
  });

  it('alternent 4 à 10 s de pause et 3 à 6 s de marche', () => {
    const e = new Episodes(2);
    let t = 0;
    for (let i = 0; i < 40; i++) {
      const { marche, reste } = e.lire(t + 1e-6);
      expect(marche).toBe(i % 2 === 1);
      expect(reste).toBeGreaterThan(marche ? 2.99 : 3.99);
      expect(reste).toBeLessThanOrEqual(marche ? 6 : 10);
      t += reste;
    }
  });

  it('le temps de marche n’avance pas pendant une pause', () => {
    const e = new Episodes(1);
    const { reste } = e.lire(0);
    expect(e.lire(reste / 2).tempsMarche).toBe(0);
    expect(e.lire(reste + 1).tempsMarche).toBeCloseTo(1, 6);
  });

  it('laissent plus de 3 s de pause commune, plusieurs fois par minute environ', () => {
    let debut: number | null = null;
    let pauses = 0;
    for (let t = 0; t < 180; t += 0.05) {
      if (bugs.avancer(t, false).attente !== 0) debut ??= t;
      else {
        if (debut !== null && t - debut > 3) pauses++;
        debut = null;
      }
    }
    expect(pauses).toBeGreaterThanOrEqual(2);
  });
});

describe('bugs de la pièce', () => {
  it('avancent le long de leur axe X, et leur orientation suit', () => {
    const depart = piece.bugs.map((b) => [b.position.clone(), b.quaternion.clone()] as const);
    let bouge = 0;
    for (let t = 0; t < 60; t += 0.25) {
      bugs.avancer(t, false);
      piece.bugs.forEach((b, i) => {
        const [p, q] = depart[i] ?? [b.position, b.quaternion];
        const d = b.position.clone().sub(p).applyQuaternion(q.clone().invert());
        expect(Math.hypot(d.y, d.z)).toBeLessThan(1e-6);
        expect(d.x).toBeGreaterThanOrEqual(-1e-6);
        expect(d.x).toBeLessThanOrEqual((b.userData.pf_course as number) + 1e-6);
        bouge = Math.max(bouge, d.x);
        const axe = new Vector3(0, 1, 0);
        expect(
          axe.clone().applyQuaternion(b.quaternion).distanceTo(axe.applyQuaternion(q)),
        ).toBeLessThan(1e-5);
      });
    }
    expect(bouge).toBeGreaterThan(0.1);
  });

  it('restent immobiles si le visiteur demande moins d’animations, sans demander d’image', () => {
    const depart = piece.bugs.map((b) => b.position.clone());
    for (let t = 0; t < 60; t++) {
      expect(bugs.avancer(t, true)).toEqual({ vif: false, attente: null });
      piece.bugs.forEach((b, i) => expect(b.position).toEqual(depart[i]));
    }
    // Et ils reprennent où ils en étaient, sans saut.
    bugs.avancer(60.01, false);
    piece.bugs.forEach((b, i) => expect(b.position).toEqual(depart[i]));
  });

  it('attrapé : s’arrête, rétrécit en 0,3 s, puis n’est plus là ; une seule fois', () => {
    let t = 0;
    while (bugs.avancer(t, false).attente !== 0) t += 0.05;
    const b = bugs.liste.find((x) => x.marche);
    if (!b) throw new Error('un bug doit marcher');
    const place = b.objet.position.clone();
    expect(bugs.attraper(b, t, false)).toBe(true);
    expect(bugs.attraper(b, t, false)).toBe(false);
    expect(bugs.avancer(t + DUREE_CAPTURE / 2, false).vif).toBe(true);
    expect(b.objet.position).toEqual(place);
    expect(b.objet.scale.x).toBeGreaterThan(0);
    expect(b.objet.scale.x).toBeLessThan(1);
    bugs.avancer(t + DUREE_CAPTURE, false);
    expect(b.objet.visible).toBe(false);
    const autre = bugs.liste.find((x) => x !== b);
    if (!autre) throw new Error();
    bugs.attraper(autre, t + 1, true);
    expect(autre.objet.visible).toBe(false);
  });
});

describe('clic sur un bug', () => {
  it('le bug passe avant la section qui le porte ; à 30 px, la section répond', () => {
    for (const [l, h, zone, rayon] of [
      [1440, 900, ZONE_SOURIS, RAYON_SOURIS],
      [390, 844, ZONE_DOIGT, RAYON_DOIGT],
    ] as const) {
      const regie = new Regie(piece, coinsDesMaillages(scene));
      regie.viser({ type: 'ensemble' }, 0, true);
      const camera = new PerspectiveCamera();
      appliquer(camera, regie.avancer(1, l, h).vue, l, h);
      const selecteur = new Selecteur(scene, piece.cliquables);
      const choisir = (x: number, y: number) =>
        bugs.choisir({ selecteur, camera, largeur: l, hauteur: h }, x, y, zone, rayon);
      const visibles = bugs.liste.filter((b) =>
        bugs.visible({ selecteur, camera, largeur: l, hauteur: h }, b),
      );
      expect(visibles.map((b) => b.numero).sort()).toEqual([1, 2, 3]);
      for (const b of visibles) {
        const c = bugs.centre({ camera, largeur: l, hauteur: h }, b);
        for (const [x, y] of disque(c.x, c.y, zone * 0.8)) expect(choisir(x, y)).toBe(b);
        expect(choisir(c.x + 60, c.y)).not.toBe(b);
      }
      const porte = visibles.find((b) => b.numero === 3);
      if (!porte) throw new Error();
      const c = bugs.centre({ camera, largeur: l, hauteur: h }, porte);
      expect(choisir(c.x, c.y + 30)).toBeNull();
      expect(selecteur.toucher(camera, c.x, c.y + 30, l, h)?.cle).toBe('education');
      bugs.attraper(porte, 0, true);
      expect(choisir(c.x, c.y)).toBeNull();
      bugs = new Bugs(piece.bugs);
      porte.objet.visible = true;
    }
  });
});

describe('cadence des bugs', () => {
  it('ne dépasse jamais 30 images par seconde, quelle que soit la fréquence de l’écran', () => {
    for (const hz of [30, 60, 75, 90, 120, 144]) {
      const cadence = new Cadence();
      const tic = 1 / hz;
      let images = 0;
      cadence.rendue(0);
      for (let i = 1; i <= hz * 10; i++) {
        // `prete` décide au tic i ; l'image part au tic suivant.
        if (cadence.prete(i * tic, tic)) {
          i++;
          cadence.rendue(i * tic);
          images++;
        }
      }
      expect(images / 10, `${hz} Hz`).toBeLessThanOrEqual(30.1);
      expect(images / 10, `${hz} Hz`).toBeGreaterThan(14);
      if (hz === 60 || hz === 120) expect(images / 10).toBeGreaterThan(29);
    }
    expect(INTERVALLE_BUGS).toBeCloseTo(1 / 30, 9);
  });
});
