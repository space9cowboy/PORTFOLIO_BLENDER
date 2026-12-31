import {
  Color,
  LinearFilter,
  type Material,
  Mesh,
  MeshLambertMaterial,
  MeshStandardMaterial,
  type Object3D,
  ShaderChunk,
  SRGBColorSpace,
  type Texture,
  TextureLoader,
} from 'three';
import { cartes } from '../../assets-3d/export/bake/eclairage.json';
import urlJour from '../../assets-3d/export/bake/jour.webp?url';
import urlNuit from '../../assets-3d/export/bake/nuit.webp?url';

export type Mode = 'jour' | 'nuit';

/**
 * Réglages de chaque mode (règle 35 des assets). La lumière vient des cartes précalculées ;
 * seuls le fond, les reflets du chrome et l'émission se règlent ici.
 * `emission` : force par clé de palette, ajoutée à couleur × lumière. Les mêmes valeurs
 * servent aux aperçus d'A14 (`emission_site`, dans eclairage.json) : un test les compare.
 */
export const ECLAIRAGE: Record<
  Mode,
  { fond: string; reflets: number; emission: Record<string, number> }
> = {
  jour: {
    fond: '#B7BDB2',
    reflets: 0.45,
    emission: { led: 0.1, lisere: 0.1, fenetre: 0.3, ecran_allume: 0.2, papier: 0, neon: 0 },
  },
  nuit: {
    fond: '#141A28',
    reflets: 0.04,
    emission: { led: 0.9, lisere: 0, fenetre: 0, ecran_allume: 0.9, papier: 0.85, neon: 1 },
  },
};

/** Clé de palette d'un matériau `mat_<clé>` (règle 2). */
export function cleDePalette(m: Material): string {
  return m.name.replace(/^mat_/, '');
}

/** Télécharge la carte de lumière d'un mode. */
export async function chargerCarte(mode: Mode): Promise<Texture> {
  const carte = await new TextureLoader().loadAsync(mode === 'jour' ? urlJour : urlNuit);
  carte.name = mode;
  carte.channel = 1;
  carte.colorSpace = SRGBColorSpace;
  // Les cartes UV d'un .glb comptent v vers le bas, comme les lignes de l'image.
  carte.flipY = false;
  // Pas de mipmaps : ils mélangeraient des cases voisines de l'atlas.
  carte.generateMipmaps = false;
  carte.minFilter = LinearFilter;
  return carte;
}

/**
 * Intensité de la carte. Le .webp contient la lumière divisée par `facteur`, dans une unité
 * où une lumière de 1 affiche exactement la couleur du matériau ; three.js divise par π la
 * lumière reçue par une surface mate, d'où le π.
 */
export function intensiteCarte(mode: Mode): number {
  return cartes[mode].facteur * Math.PI;
}

/**
 * Lit la carte de lumière à l'intérieur du triangle (`centroid`). Sans cela, au bord d'un
 * triangle plus fin qu'un pixel, l'anticrénelage la lit au centre du pixel, hors de la case
 * de l'atlas : des points noirs apparaissent le long des lames du parquet.
 */
function lireDansLeTriangle(shader: { vertexShader: string; fragmentShader: string }): void {
  for (const [etape, bloc] of [
    ['vertexShader', 'uv_pars_vertex'],
    ['fragmentShader', 'uv_pars_fragment'],
  ] as const) {
    shader[etape] = shader[etape].replace(
      `#include <${bloc}>`,
      ShaderChunk[bloc].replace('varying vec2 vLightMapUv', 'centroid varying vec2 vLightMapUv'),
    );
  }
}

/** Matériaux de la pièce, éclairés par les cartes précalculées. */
export class Eclairage {
  private readonly materiaux: (MeshLambertMaterial | MeshStandardMaterial)[];

  /**
   * Remplace les matériaux du .glb. Les matériaux mats deviennent des MeshLambertMaterial :
   * MeshStandardMaterial retire à la lumière diffuse la part du reflet, qui dépend de
   * l'angle de vue, et la couleur ne serait plus « couleur × carte ». Seul le métal garde
   * ses reflets.
   */
  constructor(racine: Object3D) {
    const neufs = new Map<Material, MeshLambertMaterial | MeshStandardMaterial>();
    const convertir = (m: Material) => {
      if (m instanceof MeshLambertMaterial) neufs.set(m, m); // déjà remplacé (mode strict de React)
      if (!(m instanceof MeshStandardMaterial)) return m;
      let neuf = neufs.get(m);
      if (!neuf) {
        neuf =
          m.metalness > 0.5
            ? m
            : new MeshLambertMaterial({ color: m.color, map: m.map, side: m.side });
        neuf.name = m.name;
        neuf.onBeforeCompile = lireDansLeTriangle;
        neufs.set(m, neuf);
      }
      return neuf;
    };
    racine.traverse((o) => {
      const mesh = o as Mesh;
      if (!mesh.isMesh) return;
      mesh.material = Array.isArray(mesh.material)
        ? mesh.material.map(convertir)
        : convertir(mesh.material);
    });
    this.materiaux = [...neufs.values()];
  }

  /** Donne au métal son environnement de reflets (sans lui, le chrome sort noir). */
  definirReflets(environnement: Texture | null): void {
    for (const m of this.materiaux) {
      if (!(m instanceof MeshStandardMaterial)) continue;
      m.envMap = environnement;
      m.needsUpdate = true;
    }
  }

  /** Applique la carte et les réglages d'un mode à tous les matériaux. */
  appliquer(mode: Mode, carte: Texture): void {
    const { reflets, emission } = ECLAIRAGE[mode];
    for (const m of this.materiaux) {
      if (!m.lightMap) m.needsUpdate = true;
      m.lightMap = carte;
      m.lightMapIntensity = intensiteCarte(mode);
      m.emissive = new Color(m.color);
      m.emissiveIntensity = emission[cleDePalette(m)] ?? 0;
      m.envMapIntensity = reflets;
    }
  }
}
