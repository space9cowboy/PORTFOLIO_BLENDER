import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  Box3,
  Mesh,
  MeshLambertMaterial,
  MeshStandardMaterial,
  type Object3D,
  Texture,
} from 'three';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  cleDePalette,
  ECLAIRAGE,
  Eclairage,
  intensiteCarte,
  type Mode,
} from '../../src/scene/eclairage';
import { chargerScene, DOSSIER_EXPORT } from './piece';

const json = JSON.parse(readFileSync(join(DOSSIER_EXPORT, 'bake', 'eclairage.json'), 'utf8')) as {
  cartes: Record<Mode, { facteur: number; texels_ecretes: number }>;
  lumieres: Record<Mode, { fond_page: string; emission_site: Record<string, number> }>;
};

let scene: Object3D;

function materiaux(): (MeshLambertMaterial | MeshStandardMaterial)[] {
  const liste = new Set<MeshLambertMaterial | MeshStandardMaterial>();
  scene.traverse((o) => {
    if ((o as Mesh).isMesh) liste.add((o as Mesh).material as MeshLambertMaterial);
  });
  return [...liste];
}

beforeEach(async () => {
  scene = await chargerScene();
});

describe('éclairage précalculé', () => {
  it('affiche les mêmes émissions et le même fond que les aperçus d’A14', () => {
    for (const mode of ['jour', 'nuit'] as const) {
      expect(ECLAIRAGE[mode].emission).toEqual(json.lumieres[mode].emission_site);
      expect(ECLAIRAGE[mode].fond).toBe(json.lumieres[mode].fond_page);
    }
  });

  it('a un facteur en puissance de 2, et 0,5 % de texels écrêtés au plus', () => {
    for (const mode of ['jour', 'nuit'] as const) {
      const { facteur, texels_ecretes } = json.cartes[mode];
      expect(Number.isInteger(Math.log2(facteur))).toBe(true);
      expect(texels_ecretes).toBeLessThanOrEqual(0.005);
      expect(intensiteCarte(mode)).toBeCloseTo(facteur * Math.PI, 10);
    }
  });

  it('éclaire chaque matériau avec la carte, et garde sa couleur', () => {
    const couleurs = new Map(materiaux().map((m) => [m.name, m.color.getHex()]));
    const eclairage = new Eclairage(scene);
    const apres = materiaux();
    expect(apres).toHaveLength(couleurs.size);
    const [jour, nuit] = [new Texture(), new Texture()];
    eclairage.appliquer('jour', jour);
    for (const m of apres) {
      expect(m.lightMap).toBe(jour);
      expect(m.color.getHex(), m.name).toBe(couleurs.get(m.name));
      // Les affiches gardent leur image (règle 39).
      expect(m.map !== null, m.name).toBe(cleDePalette(m) === 'affiches');
      expect(m instanceof MeshStandardMaterial, m.name).toBe(cleDePalette(m) === 'chrome');
    }
    eclairage.appliquer('nuit', nuit);
    for (const m of apres) {
      expect(m.lightMap).toBe(nuit);
      expect(m.emissiveIntensity).toBe(ECLAIRAGE.nuit.emission[cleDePalette(m)] ?? 0);
    }
  });

  it('lit la carte à l’intérieur des triangles, sans points noirs sur leurs bords', () => {
    new Eclairage(scene);
    for (const m of materiaux().filter((x) => x instanceof MeshLambertMaterial)) {
      const shader = {
        vertexShader: '#include <uv_pars_vertex>',
        fragmentShader: '#include <uv_pars_fragment>',
      };
      m.onBeforeCompile(shader as never, null as never);
      expect(shader.vertexShader).toContain('centroid varying vec2 vLightMapUv');
      expect(shader.fragmentShader).toContain('centroid varying vec2 vLightMapUv');
    }
  });

  it('éteint les lampions le jour et les allume la nuit', () => {
    expect(ECLAIRAGE.jour.emission.papier).toBe(0);
    expect(ECLAIRAGE.nuit.emission.papier).toBeGreaterThan(0.5);
    expect(materiaux().map(cleDePalette)).toContain('papier');
  });

  it('éteint l’enseigne et les liserés le jour, les allume la nuit, dans le décor fixe', () => {
    expect(ECLAIRAGE.jour.emission.neon).toBe(0);
    expect(ECLAIRAGE.nuit.emission.neon).toBeGreaterThan(0.5);
    const neons: Object3D[] = [];
    scene.traverse((o) => {
      if (
        (o as Mesh).isMesh &&
        cleDePalette((o as Mesh).material as MeshLambertMaterial) === 'neon'
      )
        neons.push(o);
    });
    expect(neons.map((o) => o.name)).toEqual(['decor_neon']);
    expect(neons.map((o) => ((o as Mesh).material as MeshLambertMaterial).color.getHex())).toEqual([
      0xff2a38,
    ]);
    // Plus de lettres au mur gauche : tout le néon est contre le mur droit (z < −3), sous 0,9 m.
    const boite = new Box3().setFromObject(neons[0] as Object3D);
    expect(boite.max.z).toBeLessThan(-3);
    expect(boite.max.y).toBeLessThan(0.9);
  });

  it('allume la bande du haut des murs comme la LED le jour, et l’éteint la nuit', () => {
    expect(ECLAIRAGE.jour.emission.lisere).toBe(ECLAIRAGE.jour.emission.led);
    expect(ECLAIRAGE.nuit.emission.lisere).toBe(0);
    const couleur = (cle: string) =>
      materiaux()
        .find((m) => cleDePalette(m) === cle)
        ?.color.getHex();
    expect(couleur('lisere')).toBeDefined();
    expect(couleur('lisere')).toBe(couleur('led'));
  });

  it('allume plus la LED et l’écran la nuit, et éteint la fenêtre', () => {
    const { jour, nuit } = ECLAIRAGE;
    expect(nuit.emission.led).toBeGreaterThan(jour.emission.led ?? 0);
    expect(nuit.emission.ecran_allume).toBeGreaterThan(jour.emission.ecran_allume ?? 0);
    expect(jour.emission.ecran_allume).toBeGreaterThan(0);
    expect(jour.emission.fenetre).toBeGreaterThan(0);
    expect(nuit.emission.fenetre).toBe(0);
    expect(nuit.reflets).toBeLessThan(jour.reflets);
  });
});
