import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { type Node as NoeudGltf, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { beforeAll, describe, expect, it } from 'vitest';
import { assembler, SOURCES } from '../../outils/assembler-piece.mjs';
import { ecrireAtlas } from '../../outils/atlas.mjs';
import { DOSSIER_EXPORT, FICHIER_PIECE } from './piece';

type DocumentGltf = Awaited<ReturnType<NodeIO['read']>>;
/** Ancre u, ancre v, décalage u, décalage v, puis case en pixels : x, y, largeur, hauteur. */
type Ilot = [number, number, number, number, number, number, number, number];
interface Atlas {
  taille: number;
  ecart: number;
  densite: number;
  noeuds: Record<string, { echelle: number; ilots: Ilot[] }>;
}

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression])
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const FICHIER_ATLAS = join(DOSSIER_EXPORT, 'bake', 'atlas.json');
const atlas = JSON.parse(readFileSync(FICHIER_ATLAS, 'utf8')) as Atlas;
let piece: DocumentGltf;
/** Nœuds des fichiers a01 à a13, a15, a16 et a18, par nom. */
const sources = new Map<string, NoeudGltf>();

/** Vrai si le nœud ou l'un de ses parents est cliquable, animé ou un bug caché (règle 32). */
function interactif(n: NoeudGltf | null): boolean {
  for (let p = n; p; p = p.getParentNode()) {
    const e = p.getExtras();
    if ('pf_section' in e || 'pf_anim' in e || 'pf_bug' in e) return true;
  }
  return false;
}

const primitives = (noeuds: NoeudGltf[]) =>
  noeuds.flatMap((n) => n.getMesh()?.listPrimitives() ?? []);

function triangles(noeuds: NoeudGltf[]): number {
  return primitives(noeuds).reduce((s, p) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0);
}

function tableau(p: ReturnType<typeof primitives>[number], semantique: string) {
  const t = p.getAttribute(semantique)?.getArray();
  if (!t) throw new Error(`${semantique} absent`);
  return t;
}

function decrire(n: NoeudGltf) {
  return {
    parent: n.getParentNode()?.getName() ?? null,
    extras: n.getExtras(),
    translation: n.getTranslation(),
    rotation: n.getRotation(),
    echelle: n.getScale(),
    primitives: n.getMesh()?.listPrimitives().length ?? 0,
    materiaux: n
      .getMesh()
      ?.listPrimitives()
      .map((p) => p.getMaterial()?.getName() ?? null),
  };
}

beforeAll(async () => {
  piece = await io.read(FICHIER_PIECE);
  for (const nom of SOURCES) {
    const source = await io.read(join(DOSSIER_EXPORT, nom));
    for (const n of source.getRoot().listNodes()) sources.set(n.getName(), n);
  }
});

describe('assemblage de room.glb', () => {
  it('a les nombres attendus, et 105 appels de dessin au plus', () => {
    const r = piece.getRoot();
    expect(r.listScenes()).toHaveLength(1);
    expect(r.listBuffers()).toHaveLength(1);
    expect(r.listNodes()).toHaveLength(82);
    expect(r.listMaterials()).toHaveLength(20);
    expect(triangles(r.listNodes())).toBe(62616);
    expect(primitives(r.listNodes())).toHaveLength(104);
    expect(primitives(r.listNodes()).length).toBeLessThanOrEqual(105);
  });

  it('a un matériau par nom mat_<clé>, et une image pour les seules affiches', () => {
    const r = piece.getRoot();
    const noms = r.listMaterials().map((m) => m.getName());
    expect(new Set(noms).size).toBe(noms.length);
    for (const nom of noms) expect(nom).toMatch(/^mat_[a-z_]+$/);
    for (const p of r.listMeshes().flatMap((m) => m.listPrimitives())) {
      const m = p.getMaterial();
      const affiches = m?.getName() === 'mat_affiches';
      expect(m?.getBaseColorTexture() != null, m?.getName()).toBe(affiches);
      expect(p.listSemantics().sort()).toEqual([
        'NORMAL',
        'POSITION',
        ...(affiches ? ['TEXCOORD_0'] : []),
        'TEXCOORD_1',
      ]);
    }
    expect(r.listTextures()).toHaveLength(1);
  });

  it('est à jour : le refaire depuis les sources donne les mêmes fichiers', async () => {
    const refait = await assembler(io);
    const octets = await io.writeBinary(refait.piece);
    expect(Buffer.from(octets).equals(readFileSync(FICHIER_PIECE))).toBe(true);
    expect(ecrireAtlas(refait.atlas)).toBe(readFileSync(FICHIER_ATLAS, 'utf8'));
  });
});

describe('regroupement du décor fixe', () => {
  it('ne regroupe aucun objet cliquable, animé ou bug, ni point de caméra', () => {
    const gardes = [...sources.values()].filter((n) => interactif(n) || !n.getMesh());
    expect(gardes.length).toBeGreaterThan(50);
    const noeuds = new Map(
      piece
        .getRoot()
        .listNodes()
        .map((n) => [n.getName(), n]),
    );
    for (const source of gardes) {
      const n = noeuds.get(source.getName());
      expect(n, source.getName()).toBeDefined();
      if (!n) continue;
      expect(decrire(n), n.getName()).toEqual(decrire(source));
      // Mêmes sommets et mêmes triangles, dans le même ordre (règle 24).
      primitives([source]).forEach((p, i) => {
        const q = primitives([n])[i];
        if (!q) throw new Error(`primitive ${i} absente`);
        expect(tableau(q, 'POSITION'), n.getName()).toEqual(tableau(p, 'POSITION'));
        expect(tableau(q, 'NORMAL'), n.getName()).toEqual(tableau(p, 'NORMAL'));
        expect(q.getIndices()?.getArray(), n.getName()).toEqual(p.getIndices()?.getArray());
      });
    }
    // Le reste : un maillage par matériau, à la racine.
    const autres = [...noeuds.values()].filter((n) => !sources.has(n.getName()));
    expect(autres.length + gardes.length).toBe(noeuds.size);
    for (const n of autres) {
      expect(n.getParentNode()).toBeNull();
      expect(primitives([n])).toHaveLength(1);
      const materiau = primitives([n])[0]?.getMaterial()?.getName();
      expect(n.getName()).toBe(materiau?.replace(/^mat_/, 'decor_'));
      expect(interactif(n)).toBe(false);
    }
    expect(new Set(autres.map((n) => n.getName())).size).toBe(autres.length);
  });

  it('garde la géométrie du décor : triangles et boîte par matériau', () => {
    const decor = [...sources.values()].filter((n) => n.getMesh() && !interactif(n));
    const attendus = new Map<string, { n: number; min: number[]; max: number[] }>();
    for (const n of decor) {
      const m = n.getWorldMatrix();
      for (const p of primitives([n])) {
        const nom = (p.getMaterial()?.getName() ?? '').replace(/^mat_/, 'decor_');
        const b = attendus.get(nom) ?? {
          n: 0,
          min: [Infinity, Infinity, Infinity],
          max: [-Infinity, -Infinity, -Infinity],
        };
        b.n += (p.getIndices()?.getCount() ?? 0) / 3;
        const P = tableau(p, 'POSITION');
        for (let i = 0; i < P.length; i += 3) {
          for (let j = 0; j < 3; j++) {
            const v =
              (m[j] ?? 0) * (P[i] ?? 0) +
              (m[4 + j] ?? 0) * (P[i + 1] ?? 0) +
              (m[8 + j] ?? 0) * (P[i + 2] ?? 0) +
              (m[12 + j] ?? 0);
            b.min[j] = Math.min(b.min[j] ?? v, v);
            b.max[j] = Math.max(b.max[j] ?? v, v);
          }
        }
        attendus.set(nom, b);
      }
    }
    for (const [nom, b] of attendus) {
      const n = piece
        .getRoot()
        .listNodes()
        .find((x) => x.getName() === nom);
      if (!n) throw new Error(`${nom} absent`);
      expect(triangles([n]), nom).toBe(b.n);
      const acces = primitives([n])[0]?.getAttribute('POSITION');
      acces?.getMin([]).forEach((v, j) => expect(v, nom).toBeCloseTo(b.min[j] ?? NaN, 5));
      acces?.getMax([]).forEach((v, j) => expect(v, nom).toBeCloseTo(b.max[j] ?? NaN, 5));
    }
  });

  it('garde la carte de rendu des affiches et des pochettes', () => {
    const uv = (n: NoeudGltf) =>
      primitives([n])
        .filter((p) => p.getMaterial()?.getName() === 'mat_affiches')
        .flatMap((p) => [...tableau(p, 'TEXCOORD_0')]);
    const images = [...sources.values()].filter((n) => uv(n).length > 0);
    const noeuds = piece.getRoot().listNodes();
    const mobiles = images.filter(interactif);
    expect(mobiles).toHaveLength(5);
    for (const source of mobiles) {
      const n = noeuds.find((x) => x.getName() === source.getName());
      expect(n && uv(n), source.getName()).toEqual(uv(source));
    }
    // Dans le décor fixe : l'affiche du pin, et les cases du Rubik's Cube.
    const fixes = images.filter((n) => !interactif(n));
    expect(fixes.map((n) => n.getName())).toEqual(['deco_tableau_pin', 'deco_cube']);
    const decor = noeuds.find((n) => n.getName() === 'decor_affiches');
    expect(decor && uv(decor)).toEqual(fixes.flatMap(uv));
  });
});

describe('atlas de la carte de lumière', () => {
  const cases = Object.entries(atlas.noeuds).flatMap(([nom, { ilots }]) =>
    ilots.map(([, , , , x, y, l, h]) => ({ nom, x, y, l, h })),
  );

  it('a une case par îlot, dans la carte de 2048 pixels', () => {
    expect(atlas.taille).toBe(2048);
    expect(atlas.ecart).toBeGreaterThanOrEqual(4);
    const maillages = [...sources.values()].filter((n) => n.getMesh());
    expect(Object.keys(atlas.noeuds).sort()).toEqual(maillages.map((n) => n.getName()).sort());
    for (const c of cases) {
      const dedans = c.x >= 0 && c.y >= 0 && c.x + c.l <= 2048 && c.y + c.h <= 2048;
      expect(dedans, JSON.stringify(c)).toBe(true);
    }
  });

  it('sépare deux cases d’au moins 4 pixels, sans chevauchement', () => {
    // Chaque case, agrandie de 4 pixels à droite et en bas, ne couvre aucune autre case.
    const n = 2048 + 4;
    const carte = new Int32Array(n * n).fill(-1);
    const conflits: string[] = [];
    cases.forEach((c, i) => {
      for (let y = c.y; y < Math.min(n, c.y + c.h + 4); y++) {
        for (let x = c.x; x < Math.min(n, c.x + c.l + 4); x++) {
          const autre = carte[y * n + x] ?? -1;
          if (autre >= 0) conflits.push(`${c.nom} et ${cases[autre]?.nom}`);
          carte[y * n + x] = i;
        }
      }
    });
    expect([...new Set(conflits)]).toEqual([]);
  });

  it('place chaque TEXCOORD_1 dans la case de son îlot, par échelle et décalage', async () => {
    const { atlas: refait } = await assembler(io);
    expect(Object.keys(refait.noeuds)).toEqual(Object.keys(atlas.noeuds));
    for (const n of piece.getRoot().listNodes()) {
      const donnees = atlas.noeuds[n.getName()];
      const source = sources.get(n.getName());
      if (!donnees || !source) continue; // décor regroupé : vérifié juste après
      const s = donnees.echelle;
      primitives([n]).forEach((p, k) => {
        const origine = primitives([source])[k];
        if (!origine) throw new Error('primitive absente');
        const T = tableau(p, 'TEXCOORD_1');
        const T0 = tableau(origine, 'TEXCOORD_1');
        for (let i = 0; i < T.length; i += 2) {
          const [u, v, u0, v0] = [T[i] ?? 0, T[i + 1] ?? 0, T0[i] ?? 0, T0[i + 1] ?? 0];
          const bon = donnees.ilots.some(
            ([, , du, dv, x, y, l, h]) =>
              Math.abs(u0 * s + du - u) < 1e-6 &&
              Math.abs(v0 * s + dv - v) < 1e-6 &&
              u * 2048 >= x - 0.001 &&
              u * 2048 <= x + l + 0.001 &&
              v * 2048 >= y - 0.001 &&
              v * 2048 <= y + h + 0.001,
          );
          if (!bon) throw new Error(`${n.getName()} : (${u}, ${v}) hors de sa case`);
        }
      });
    }
    // Décor regroupé : chaque point de carte est dans une case d'un maillage du décor.
    const decor = new Set(
      [...sources.values()].filter((n) => n.getMesh() && !interactif(n)).map((n) => n.getName()),
    );
    const masque = new Uint8Array(2048 * 2048);
    for (const c of cases.filter((x) => decor.has(x.nom))) {
      for (let y = c.y; y < c.y + c.h; y++) {
        masque.fill(1, y * 2048 + c.x, y * 2048 + c.x + c.l);
      }
    }
    const regroupes = piece
      .getRoot()
      .listNodes()
      .filter((n) => !sources.has(n.getName()));
    for (const p of primitives(regroupes)) {
      const T = tableau(p, 'TEXCOORD_1');
      for (let i = 0; i < T.length; i += 2) {
        const [x, y] = [(T[i] ?? -1) * 2048, (T[i + 1] ?? -1) * 2048];
        const bon = [x - 0.01, x + 0.01].some((a) =>
          [y - 0.01, y + 0.01].some((b) => masque[Math.floor(b) * 2048 + Math.floor(a)] === 1),
        );
        if (!bon) throw new Error(`décor : (${x}, ${y}) hors des cases`);
      }
    }
  });

  it('donne au moins 100 texels par mètre partout', async () => {
    const { densite } = await assembler(io);
    for (const d of densite) expect(d.densite, d.nom).toBeGreaterThanOrEqual(100);
  });
});

describe('cartes de lumière', () => {
  const eclairage = JSON.parse(
    readFileSync(join(DOSSIER_EXPORT, 'bake', 'eclairage.json'), 'utf8'),
  ) as { atlas_sha256: string; cartes: Record<string, { fichier: string }> };

  it('ont été calculées avec cet atlas', () => {
    const empreinte = createHash('sha256').update(readFileSync(FICHIER_ATLAS)).digest('hex');
    expect(eclairage.atlas_sha256).toBe(empreinte);
  });

  it('sont deux WebP de 2048 × 2048', () => {
    expect(Object.keys(eclairage.cartes)).toEqual(['jour', 'nuit']);
    for (const { fichier } of Object.values(eclairage.cartes)) {
      const o = readFileSync(join(DOSSIER_EXPORT, 'bake', fichier));
      // En-tête étendu (VP8X, avec profil sRGB) : largeur et hauteur moins un, sur 3 octets.
      expect(o.toString('latin1', 0, 4) + o.toString('latin1', 8, 16)).toBe('RIFFWEBPVP8X');
      expect(o.readUIntLE(24, 3) + 1).toBe(2048);
      expect(o.readUIntLE(27, 3) + 1).toBe(2048);
    }
  });
});
