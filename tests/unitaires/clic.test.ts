import { describe, expect, it } from 'vitest';
import { choisir, echantillons, RAYON_DOIGT, RAYON_SOURIS } from '../../src/scene/clic';

const bureau = { nom: 'bureau', taille: 1.6 };
const mug = { nom: 'mug', taille: 0.12 };
const lampe = { nom: 'lampe', taille: 0.3 };
const chaise = { nom: 'chaise', taille: 1.1 };

describe('tolérance du clic', () => {
  it('teste le point, 8 directions à mi-rayon et 8 au rayon', () => {
    const e = echantillons(100, 50, RAYON_SOURIS);
    expect(e).toHaveLength(17);
    expect(e[0]).toEqual([100, 50]);
    const distances = e.slice(1).map(([x, y]) => Math.round(Math.hypot(x - 100, y - 50) * 1000));
    expect(distances.filter((d) => d === 3000)).toHaveLength(8);
    expect(distances.filter((d) => d === 6000)).toHaveLength(8);
    expect(echantillons(0, 0, 0)).toHaveLength(1);
    expect(RAYON_DOIGT).toBe(14);
  });

  it('garde la section touchée par le point si rien de petit n’est autour', () => {
    expect(choisir(bureau, [bureau, chaise])).toBe(bureau);
  });

  it('cède la section touchée à un petit objet trouvé autour', () => {
    expect(choisir(bureau, [bureau, mug])).toBe(mug);
  });

  it('ne cède pas un petit objet à un objet plus grand', () => {
    expect(choisir(mug, [lampe, bureau])).toBe(mug);
  });

  it('prend la plus petite section trouvée autour quand le point ne touche rien', () => {
    expect(choisir(null, [bureau, lampe, mug])).toBe(mug);
    expect(choisir(null, [])).toBeNull();
  });
});
