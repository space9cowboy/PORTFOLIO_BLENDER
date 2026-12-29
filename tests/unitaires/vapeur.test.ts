import { type Mesh, type Object3D, PerspectiveCamera, Vector3 } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { lirePiece, maillages, type Piece } from '../../src/scene/lecture';
import {
  APPARITION,
  DISPARITION,
  HAUTEUR_CAFE,
  HAUTEUR_VAPEUR,
  opaciteVolute,
  positionCafe,
  Vapeur,
  VIE_VOLUTE,
  VOLUTES,
  voluteA,
} from '../../src/scene/vapeur';
import { chargerScene } from './piece';

let scene: Object3D;
let piece: Piece;
const camera = new PerspectiveCamera();

beforeAll(async () => {
  scene = await chargerScene();
  piece = lirePiece(scene);
  camera.position.set(3, 2, 3);
});

function vapeur(): Vapeur {
  const v = new Vapeur(positionCafe(piece));
  v.avancer(0, camera, false, false);
  return v;
}

describe('vie d’une volute', () => {
  it('naît et finit transparente, sans saut, et n’est jamais plus qu’opaque', () => {
    expect(opaciteVolute(0)).toBe(0);
    expect(opaciteVolute(1)).toBe(0);
    let avant = 0;
    let max = 0;
    for (let i = 1; i <= 1000; i++) {
      const o = opaciteVolute(i / 1000);
      expect(Math.abs(o - avant)).toBeLessThan(0.02);
      max = Math.max(max, o);
      avant = o;
    }
    expect(max).toBeGreaterThan(0.9);
    expect(max).toBeLessThanOrEqual(1);
  });

  it('recommence après sa durée de vie, avec une autre forme', () => {
    const [un, deux] = [voluteA(1, 0), voluteA(1 + VIE_VOLUTE, 0)];
    expect(deux.age).toBeCloseTo(un.age, 9);
    expect(deux.graine).not.toBe(un.graine);
  });

  it('il y a toujours une volute visible', () => {
    for (let t = 0; t < 2 * VIE_VOLUTE; t += 0.05) {
      const opacites = Array.from({ length: VOLUTES }, (_, i) => opaciteVolute(voluteA(t, i).age));
      expect(Math.max(...opacites)).toBeGreaterThan(0.5);
    }
  });
});

describe('fondu de la vapeur', () => {
  it('apparaît en fondu, disparaît en fondu, et ne coûte rien hors de Contact', () => {
    const v = vapeur();
    expect(v.objet.visible).toBe(false);
    expect(v.avancer(1, camera, true, false)).toBe(true);
    expect(v.force).toBe(0);
    v.avancer(1 + APPARITION / 2, camera, true, false);
    expect(v.force).toBeCloseTo(0.5, 6);
    expect(v.objet.visible).toBe(true);
    expect(v.avancer(1 + APPARITION, camera, true, false)).toBe(true); // elle ondule encore
    expect(v.force).toBe(1);
    v.avancer(20, camera, false, false);
    expect(v.force).toBe(1); // au départ, rien ne saute
    v.avancer(20 + DISPARITION / 2, camera, false, false);
    expect(v.force).toBeCloseTo(0.5, 6);
    expect(v.avancer(20 + DISPARITION, camera, false, false)).toBe(false);
    expect(v.force).toBe(0);
    expect(v.objet.visible).toBe(false);
  });

  it('interrompue, repart de sa force en cours', () => {
    const v = vapeur();
    v.avancer(0, camera, true, false);
    v.avancer(APPARITION * 0.3, camera, true, false);
    v.avancer(APPARITION * 0.3, camera, false, false);
    expect(v.force).toBeCloseTo(0.3, 6);
    v.avancer(APPARITION * 0.3 + DISPARITION * 0.1, camera, false, false);
    expect(v.force).toBeCloseTo(0.2, 6);
  });

  it('moins d’animations : aucune vapeur, même demandée en pleine visite', () => {
    const v = vapeur();
    expect(v.avancer(0, camera, true, true)).toBe(false);
    v.avancer(1, camera, true, false);
    v.avancer(1 + APPARITION, camera, true, false);
    expect(v.objet.visible).toBe(true);
    expect(v.avancer(1.1 + APPARITION, camera, true, true)).toBe(false);
    expect(v.objet.visible).toBe(false);
    // Le réglage est retiré : elle revient, en fondu.
    expect(v.avancer(5, camera, true, false)).toBe(true);
    expect(v.force).toBe(0);
  });
});

describe('place de la vapeur', () => {
  it('est à la surface du café, sur l’axe du mug : l’origine de l’objet, pas sa boîte', () => {
    const mug = piece.cliquables.find((c) => c.cle === 'contact')?.racine;
    if (!mug) throw new Error('objet de contact absent');
    const origine = mug.getWorldPosition(new Vector3());
    const cafe = positionCafe(piece);
    expect(cafe?.x).toBeCloseTo(origine.x, 9);
    expect(cafe?.z).toBeCloseTo(origine.z, 9);
    expect((cafe?.y ?? 0) - origine.y).toBeCloseTo(HAUTEUR_CAFE, 9);
    expect(vapeur().objet.position.distanceTo(cafe ?? new Vector3())).toBe(0);
  });

  it('monte de 10 à 12 cm, sort du mug, et ne traverse pas sa paroi', () => {
    expect(HAUTEUR_VAPEUR).toBeGreaterThanOrEqual(0.1);
    expect(HAUTEUR_VAPEUR).toBeLessThanOrEqual(0.12);
    const { geometry } = vapeur().objet;
    geometry.computeBoundingBox();
    expect(geometry.boundingBox?.min.y).toBeCloseTo(0, 6);
    expect(geometry.boundingBox?.max.y).toBeCloseTo(HAUTEUR_VAPEUR, 6);
    expect(geometry.boundingBox?.max.x).toBeLessThanOrEqual(0.036);
  });

  it('suit l’objet s’il change de place, et ne fait rien sans lui', () => {
    const deplace: Piece = {
      ...piece,
      cliquables: piece.cliquables.filter((c) => c.cle !== 'contact'),
    };
    expect(positionCafe(deplace)).toBeNull();
    const sans = new Vapeur(null);
    expect(sans.avancer(0, camera, true, false)).toBe(false);
    expect(sans.objet.visible).toBe(false);
  });

  it('ne se clique pas, n’écrit pas la profondeur, reste hors de la pièce', () => {
    const { objet } = vapeur();
    const touches: never[] = [];
    objet.raycast({} as never, touches);
    expect(touches).toHaveLength(0);
    expect(objet.material.depthWrite).toBe(false);
    expect(objet.material.transparent).toBe(true);
    expect(maillages(scene)).not.toContain(objet as Mesh);
  });
});
