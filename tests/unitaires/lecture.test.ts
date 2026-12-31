import type { Mesh, Object3D } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ORDRE_SECTIONS } from '../../src/i18n/types';
import { estDansUnBug, lirePiece, remonterSection, type Piece } from '../../src/scene/lecture';
import { chargerScene } from './piece';

let scene: Object3D;
let piece: Piece;

beforeAll(async () => {
  scene = await chargerScene();
  piece = lirePiece(scene);
});

describe('lecture des extras', () => {
  it('trouve 13 objets cliquables', () => {
    expect(piece.cliquables).toHaveLength(13);
    for (const c of piece.cliquables) expect(c.taille).toBeGreaterThan(0);
  });

  it('trouve 12 vues avec caméra et cible, une par entrée du menu', () => {
    expect(piece.vues.size).toBe(12);
    expect([...piece.vues.keys()].sort()).toEqual([...ORDRE_SECTIONS].sort());
    for (const v of piece.vues.values())
      expect(v.position.distanceTo(v.cible)).toBeGreaterThan(0.2);
  });

  it('donne à chaque objet sa clé : pf_vue, sinon pf_section', () => {
    for (const c of piece.cliquables) {
      const vue = c.racine.userData.pf_vue as string | undefined;
      expect(c.cle).toBe(vue ?? c.section);
    }
  });

  it('laisse sans caméra la seule section qui agit sur place (règle 23)', () => {
    const sansVue = piece.cliquables.filter((c) => !piece.vues.has(c.cle));
    expect(sansVue.map((c) => c.section)).toEqual(['lamp']);
  });

  it('remonte de chaque maillage enfant au premier parent qui porte pf_section', () => {
    let enfants = 0;
    for (const c of piece.cliquables) {
      c.racine.traverse((o) => {
        if (!(o as Mesh).isMesh) return;
        expect(remonterSection(o)).toBe(c.racine);
        if (o.parent !== c.racine && o !== c.racine) enfants++;
      });
    }
    expect(enfants).toBeGreaterThan(10);
    const animes: Object3D[] = [];
    scene.traverse((o) => {
      if (o.userData.pf_anim && !o.userData.pf_section && !o.userData.pf_bug) animes.push(o);
    });
    // Les deux pochettes du mur ne sont dans aucun objet cliquable (règle 42 des assets).
    const auMur = animes.filter((a) => a.userData.pf_anim === 'pochette' && !remonterSection(a));
    expect(auMur).toHaveLength(2);
    // Les trois aiguilles de l'horloge non plus : elles tournent sans clic (règle 43).
    const aiguilles = animes.filter((a) => a.userData.pf_anim === 'aiguille');
    expect(aiguilles).toHaveLength(3);
    for (const a of aiguilles) expect(remonterSection(a)).toBeNull();
    for (const a of animes) {
      if (!auMur.includes(a) && !aiguilles.includes(a))
        expect(remonterSection(a)?.userData.pf_section).toBeTruthy();
    }
  });

  it('repère les 5 bugs, hors de toute section', () => {
    expect(piece.bugs).toHaveLength(5);
    for (const b of piece.bugs) {
      expect(estDansUnBug(b)).toBe(true);
      expect(remonterSection(b)).toBeNull();
    }
  });
});
