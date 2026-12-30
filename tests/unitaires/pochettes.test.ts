import { type Mesh, MeshLambertMaterial, type Object3D, Texture, Vector3 } from 'three';
import { beforeEach, describe, expect, it } from 'vitest';
import { CATALOGUE } from '../../src/musique/catalogue';
import { Animations } from '../../src/scene/animations';
import { lirePiece, remonterSection } from '../../src/scene/lecture';
import { allumer, eteindre } from '../../src/scene/surbrillance';
import { chargerScene } from './piece';

let scene: Object3D;
let pochettes: Object3D[];

function chercher(garder: (o: Object3D) => boolean): Object3D[] {
  const liste: Object3D[] = [];
  scene.traverse((o) => {
    if (garder(o)) liste.push(o);
  });
  return liste;
}

beforeEach(async () => {
  scene = await chargerScene();
  scene.updateMatrixWorld(true);
  pochettes = chercher((o) => o.userData.pf_anim === 'pochette');
});

describe('pochettes des morceaux', () => {
  it('sont cinq, une par morceau du catalogue', () => {
    expect(pochettes).toHaveLength(5);
    expect(pochettes.map((o) => o.userData.pf_morceau as string).sort()).toEqual(
      CATALOGUE.map((m) => m.id).sort(),
    );
    for (const o of pochettes) {
      expect((o as Mesh).isMesh, o.name).toBe(true);
      expect(((o as Mesh).material as MeshLambertMaterial).name).toBe('mat_affiches');
    }
  });

  it('sont deux au mur, hors de toute section, et trois dans le meuble à vinyles', () => {
    const morceaux = (liste: Object3D[]) =>
      liste.map((o) => o.userData.pf_morceau as string).sort();
    const auMur = pochettes.filter((o) => !remonterSection(o));
    const rangees = pochettes.filter((o) => remonterSection(o));
    expect(morceaux(auMur)).toEqual(['countryside', 'oceanside']);
    expect(morceaux(rangees)).toEqual(['cat-caffe', 'morning-rain', 'rainy-forest']);
    for (const o of rangees) {
      expect(remonterSection(o)?.userData.pf_section).toBe('music');
      expect(o.userData.pf_course).toBeGreaterThan(0.3);
    }
  });

  it('ont un seul support, un point vide près de la platine', () => {
    const supports = chercher((o) => 'pf_pose' in o.userData);
    expect(supports.map((o) => o.userData.pf_pose as string)).toEqual(['platine']);
    const support = supports[0];
    if (!support) throw new Error('support absent');
    expect((support as Mesh).isMesh ?? false).toBe(false);
    const disque = chercher((o) => o.userData.pf_anim === 'rotation')[0];
    if (!disque) throw new Error('disque absent');
    const ecart = support
      .getWorldPosition(new Vector3())
      .distanceTo(disque.getWorldPosition(new Vector3()));
    expect(ecart).toBeLessThan(0.6);
  });

  it('restent immobiles : aucune animation ne les prend', () => {
    const animations = new Animations(scene, lirePiece(scene));
    expect(animations.objets.filter((a) => pochettes.includes(a.objet))).toEqual([]);
  });

  it('gardent leur image quand le meuble est survolé', () => {
    const image = new Texture();
    const pochette = pochettes.find((o) => remonterSection(o)) as Mesh;
    const origine = new MeshLambertMaterial({ map: image });
    pochette.material = origine;
    allumer(remonterSection(pochette) as Object3D);
    const survolee = pochette.material as MeshLambertMaterial;
    expect(survolee).not.toBe(origine);
    expect(survolee.map).toBe(image);
    expect(survolee.emissiveMap).toBe(image);
    eteindre();
    expect(pochette.material).toBe(origine);
  });
});
