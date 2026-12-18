import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { Node as NoeudGltf, NodeIO } from '@gltf-transform/core';
import { beforeAll, describe, expect, it } from 'vitest';
import { assembler, SOURCES } from '../../outils/assembler-piece.mjs';
import { DOSSIER_EXPORT, FICHIER_PIECE } from './piece';

const io = new NodeIO();
let piece: Awaited<ReturnType<NodeIO['read']>>;

function triangles(doc: typeof piece): number {
  let n = 0;
  for (const m of doc.getRoot().listMeshes()) {
    for (const p of m.listPrimitives()) {
      const idx = p.getIndices();
      n += (idx ? idx.getCount() : (p.getAttribute('POSITION')?.getCount() ?? 0)) / 3;
    }
  }
  return n;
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
});

describe('assemblage de room.glb', () => {
  it('a les nombres attendus', () => {
    const r = piece.getRoot();
    expect(r.listScenes()).toHaveLength(1);
    expect(r.listBuffers()).toHaveLength(1);
    expect(r.listNodes()).toHaveLength(80);
    expect(r.listMeshes().flatMap((m) => m.listPrimitives())).toHaveLength(130);
    expect(r.listMaterials()).toHaveLength(14);
    expect(triangles(piece)).toBe(55671);
  });

  it('a un matériau par nom mat_<clé>, sans coordonnées de texture', () => {
    const r = piece.getRoot();
    const noms = r.listMaterials().map((m) => m.getName());
    expect(new Set(noms).size).toBe(noms.length);
    for (const nom of noms) expect(nom).toMatch(/^mat_[a-z_]+$/);
    for (const p of r.listMeshes().flatMap((m) => m.listPrimitives())) {
      expect(p.listSemantics().sort()).toEqual(['NORMAL', 'POSITION']);
    }
  });

  it('garde les nœuds, la hiérarchie, les extras et les transformations des sources', async () => {
    const attendus = new Map<string, ReturnType<typeof decrire>>();
    for (const nom of SOURCES) {
      const source = await io.read(join(DOSSIER_EXPORT, nom));
      for (const n of source.getRoot().listNodes()) attendus.set(n.getName(), decrire(n));
    }
    const noeuds = piece.getRoot().listNodes();
    expect(noeuds.map((n) => n.getName()).sort()).toEqual([...attendus.keys()].sort());
    for (const n of noeuds) expect(decrire(n), n.getName()).toEqual(attendus.get(n.getName()));
  });

  it('est à jour : le refaire depuis les sources donne le même fichier', async () => {
    const refait = await io.writeBinary(await assembler(io));
    expect(Buffer.from(refait).equals(readFileSync(FICHIER_PIECE))).toBe(true);
  });
});
