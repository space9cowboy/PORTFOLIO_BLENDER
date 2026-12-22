import { Raycaster, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { accelererRayons } from '../../src/scene/blocs';
import { chargerScene } from './piece';

describe('lancer de rayons par blocs', () => {
  it('touche les mêmes triangles, aux mêmes distances, que le lancer complet', async () => {
    const [complete, parBlocs] = [await chargerScene(), await chargerScene()];
    accelererRayons(parBlocs);
    complete.updateMatrixWorld(true);
    parBlocs.updateMatrixWorld(true);
    const lanceur = new Raycaster();
    const origine = new Vector3(10, 10, 8);
    const resume = (scene: typeof complete) =>
      lanceur
        .intersectObject(scene, true)
        .map((t) => `${t.distance.toFixed(9)} ${t.object.name} ${t.faceIndex}`)
        .sort();
    let total = 0;
    for (let i = 0; i < 20; i++) {
      for (let j = 0; j < 20; j++) {
        const cible = new Vector3((i + 0.31) * 0.18, (j + 0.37) * 0.13, -3.7 + i * 0.09);
        lanceur.set(origine, cible.sub(origine).normalize());
        const attendu = resume(complete);
        expect(resume(parBlocs)).toEqual(attendu);
        total += attendu.length;
      }
    }
    expect(total).toBeGreaterThan(400);
  });
});
