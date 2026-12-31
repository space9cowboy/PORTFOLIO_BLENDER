import { readFileSync } from 'node:fs';
import { getBounds, type Node as NoeudGltf, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { beforeAll, describe, expect, it } from 'vitest';
import { assembler } from '../../outils/assembler-piece.mjs';
import { FICHIER_PIECE } from './piece';

type DocumentGltf = Awaited<ReturnType<NodeIO['read']>>;

const nouvelIo = () =>
  new NodeIO()
    .registerExtensions([EXTMeshoptCompression])
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

let piece: DocumentGltf;
/** La même pièce, assemblée sans compression. */
let brute: DocumentGltf;

beforeAll(async () => {
  await MeshoptDecoder.ready;
  piece = await nouvelIo().read(FICHIER_PIECE);
  brute = (await assembler(new NodeIO(), null)).piece;
});

const noeuds = (doc: DocumentGltf) => doc.getRoot().listNodes();
const parNom = (doc: DocumentGltf) => new Map(noeuds(doc).map((n) => [n.getName(), n]));
const primitives = (n: NoeudGltf) => n.getMesh()?.listPrimitives() ?? [];
const triangles = (n: NoeudGltf) =>
  primitives(n).reduce((s, p) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0);

/** Objets gardés intacts (règle 44) : ceux-ci, et tous leurs descendants. */
function garde(noeud: NoeudGltf): boolean {
  for (let n: NoeudGltf | null = noeud; n; n = n.getParentNode()) {
    const extras = n.getExtras();
    if (['pf_anim', 'pf_section', 'pf_pose', 'pf_bug'].some((cle) => cle in extras)) return true;
    if (/^(cam|cible)_/.test(n.getName())) return true;
  }
  return false;
}

describe('compression de room.glb (règle 44)', () => {
  it('déclare EXT_meshopt_compression comme requise', () => {
    const octets = readFileSync(FICHIER_PIECE);
    const json = JSON.parse(octets.toString('utf8', 20, 20 + octets.readUInt32LE(12))) as {
      extensionsUsed: string[];
      extensionsRequired: string[];
    };
    expect(json.extensionsUsed).toEqual(['EXT_meshopt_compression']);
    expect(json.extensionsRequired).toEqual(['EXT_meshopt_compression']);
  });

  it('garde les nœuds, leurs parents, leurs extras, 104 primitives et 62 616 triangles', () => {
    const decrire = (doc: DocumentGltf) =>
      noeuds(doc).map((n) => ({
        nom: n.getName(),
        parent: n.getParentNode()?.getName() ?? null,
        extras: n.getExtras(),
        triangles: triangles(n),
        materiaux: primitives(n).map((p) => p.getMaterial()?.getName()),
      }));
    expect(decrire(piece)).toEqual(decrire(brute));
    expect(noeuds(piece).flatMap(primitives)).toHaveLength(104);
    expect(noeuds(piece).reduce((s, n) => s + triangles(n), 0)).toBe(62616);
  });

  it('ne change aucune transformation des objets gardés', () => {
    const lus = parNom(piece);
    const gardes = noeuds(brute).filter(garde);
    expect(gardes.filter((n) => 'pf_anim' in n.getExtras())).toHaveLength(28);
    for (const avant of gardes) {
      const apres = lus.get(avant.getName());
      expect(apres?.getTranslation(), avant.getName()).toEqual(avant.getTranslation());
      expect(apres?.getRotation(), avant.getName()).toEqual(avant.getRotation());
      expect(apres?.getScale(), avant.getName()).toEqual(avant.getScale());
    }
  });

  it('garde la boîte englobante de chaque maillage, à 1 mm près', () => {
    const lus = parNom(piece);
    const maillages = noeuds(brute).filter((n) => n.getMesh());
    expect(maillages).toHaveLength(57);
    for (const n of maillages) {
      const apres = lus.get(n.getName());
      if (!apres) throw new Error(`${n.getName()} absent`);
      const [a, b] = [getBounds(n), getBounds(apres)];
      for (const [x, y] of [
        [a.min, b.min],
        [a.max, b.max],
      ] as const) {
        x.forEach((v, j) => expect(Math.abs(v - (y[j] ?? NaN)), n.getName()).toBeLessThan(0.001));
      }
    }
  });

  it('garde chaque triangle du décor : sa place, et sa carte de lumière à 1/8 de texel', () => {
    /** Coins d'un triangle : position (m) et carte (texels), dans l'ordre du fichier. */
    const coins = (n: NoeudGltf) =>
      primitives(n).flatMap((p) => {
        const P = p.getAttribute('POSITION')?.getArray() ?? [];
        const T = p.getAttribute('TEXCOORD_1')?.getArray() ?? [];
        const tous = [...(p.getIndices()?.getArray() ?? [])].map((s) => [
          ...[0, 1, 2].map((j) => P[3 * s + j] ?? NaN),
          ...[0, 1].map((j) => (T[2 * s + j] ?? NaN) * 2048),
        ]);
        return Array.from({ length: tous.length / 3 }, (_, i) => tous.slice(3 * i, 3 * i + 3));
      });
    const proche = (a: number[], b: number[]) =>
      a.every((v, j) => Math.abs(v - (b[j] ?? NaN)) < (j < 3 ? 0.00001 : 0.125));
    const lus = parNom(piece);
    for (const n of noeuds(brute).filter((x) => x.getMesh() && !garde(x))) {
      // Rangés par centre dans la carte de lumière, en cases de 1 texel.
      const cases = new Map<string, number[][][]>();
      const centre = (t: number[][], j: number) => t.reduce((s, c) => s + (c[j] ?? NaN), 0) / 3;
      for (const t of coins(n)) {
        const cle = `${Math.floor(centre(t, 3))},${Math.floor(centre(t, 4))}`;
        cases.set(cle, [...(cases.get(cle) ?? []), t]);
      }
      const apres = lus.get(n.getName());
      if (!apres) throw new Error(`${n.getName()} absent`);
      for (const t of coins(apres)) {
        const [u, v] = [centre(t, 3), centre(t, 4)];
        // Les trois sommets peuvent avoir tourné, sans changer le sens de la face.
        const tours = [0, 1, 2].map((k) => [0, 1, 2].map((i) => t[(i + k) % 3] ?? []));
        let trouve = false;
        for (const cu of new Set([Math.floor(u - 0.125), Math.floor(u + 0.125)])) {
          for (const cv of new Set([Math.floor(v - 0.125), Math.floor(v + 0.125)])) {
            const liste = cases.get(`${cu},${cv}`) ?? [];
            const i = liste.findIndex((a) =>
              tours.some((b) => a.every((c, k) => proche(c, b[k] ?? []))),
            );
            if (trouve || i < 0) continue;
            liste.splice(i, 1); // chaque triangle ne sert qu'une fois
            trouve = true;
          }
        }
        if (!trouve) throw new Error(`${n.getName()} : triangle déplacé en (${u}, ${v})`);
      }
    }
  });

  it('donne les mêmes octets à chaque fois', async () => {
    const produire = async () => {
      const io = nouvelIo();
      return Buffer.from(await io.writeBinary((await assembler(io)).piece));
    };
    const [un, deux] = [await produire(), await produire()];
    expect(un.equals(deux)).toBe(true);
    expect(un.equals(readFileSync(FICHIER_PIECE))).toBe(true);
  });
});
