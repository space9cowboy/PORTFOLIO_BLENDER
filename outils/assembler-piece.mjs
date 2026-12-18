// Assemble la pièce entière : a01.glb à a13.glb → room.glb (règle 34 des assets).
// Une seule scène, un seul tampon, un matériau par nom `mat_<clé>`.
// Tous les nœuds, la hiérarchie, les extras et les transformations sont gardés.
// Les coordonnées de texture sont retirées : aucune texture avant A14.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { mergeDocuments, prune } from '@gltf-transform/functions';

const racine = join(dirname(fileURLToPath(import.meta.url)), '..');
const dossier = join(racine, 'assets-3d', 'export');

/** Fichiers sources, dans l'ordre d'assemblage (a00 est la scène d'essai, exclue). */
export const SOURCES = Array.from(
  { length: 13 },
  (_, i) => `a${String(i + 1).padStart(2, '0')}.glb`,
);

/** Attributs retirés : aucune texture avant le bake d'A14. */
const ATTRIBUTS_RETIRES = ['TEXCOORD_0', 'TEXCOORD_1'];

function arreter(message) {
  console.error(`ERREUR : ${message}`);
  process.exit(1);
}

/** Assemble les sources et renvoie le document glTF de la pièce. */
export async function assembler(io = new NodeIO()) {
  const piece = await io.read(join(dossier, SOURCES[0]));
  for (const nom of SOURCES.slice(1)) {
    mergeDocuments(piece, await io.read(join(dossier, nom)));
  }
  const racineDoc = piece.getRoot();

  // Une seule scène : les nœuds racines des scènes suivantes passent dans la première.
  const [scene, ...autres] = racineDoc.listScenes();
  for (const s of autres) {
    for (const n of s.listChildren()) scene.addChild(n);
    s.dispose();
  }
  scene.setName('piece');
  racineDoc.setDefaultScene(scene);

  // Noms de nœuds uniques.
  const noms = new Set();
  for (const n of racineDoc.listNodes()) {
    if (noms.has(n.getName())) arreter(`deux nœuds s'appellent « ${n.getName()} »`);
    noms.add(n.getName());
  }

  // Un matériau par nom ; deux matériaux du même nom doivent être identiques.
  const parNom = new Map();
  for (const m of racineDoc.listMaterials()) {
    const premier = parNom.get(m.getName());
    if (!premier) {
      parNom.set(m.getName(), m);
      continue;
    }
    if (!premier.equals(m)) arreter(`deux matériaux « ${m.getName()} » diffèrent`);
    for (const maillage of racineDoc.listMeshes()) {
      for (const prim of maillage.listPrimitives()) {
        if (prim.getMaterial() === m) prim.setMaterial(premier);
      }
    }
    m.dispose();
  }

  // Coordonnées de texture retirées.
  for (const maillage of racineDoc.listMeshes()) {
    for (const prim of maillage.listPrimitives()) {
      for (const sem of ATTRIBUTS_RETIRES) {
        if (prim.getAttribute(sem)) prim.setAttribute(sem, null);
      }
    }
  }

  // Un seul tampon.
  const [tampon, ...tampons] = racineDoc.listBuffers();
  for (const acc of racineDoc.listAccessors()) acc.setBuffer(tampon);
  for (const t of tampons) t.dispose();
  tampon.setURI('');

  // Retire seulement ce qui n'est plus utilisé (accesseurs UV, matériaux en double) ;
  // les nœuds vides (points de caméra) sont gardés.
  await piece.transform(
    prune({
      propertyTypes: [
        PropertyType.ACCESSOR,
        PropertyType.MATERIAL,
        PropertyType.TEXTURE,
        PropertyType.BUFFER,
      ],
      keepLeaves: true,
    }),
  );
  return piece;
}

async function principal() {
  const io = new NodeIO();
  const piece = await assembler(io);
  const octets = await io.writeBinary(piece);
  const cible = join(dossier, 'room.glb');
  const { writeFileSync } = await import('node:fs');
  writeFileSync(cible, octets);
  const r = piece.getRoot();
  let prims = 0;
  let triangles = 0;
  for (const m of r.listMeshes()) {
    for (const p of m.listPrimitives()) {
      prims += 1;
      const idx = p.getIndices();
      triangles += (idx ? idx.getCount() : p.getAttribute('POSITION').getCount()) / 3;
    }
  }
  const empreinte = createHash('sha256').update(readFileSync(cible)).digest('hex');
  console.log(`room.glb écrit : ${octets.byteLength} octets`);
  console.log(
    `nœuds ${r.listNodes().length} · primitives ${prims} · matériaux ${r.listMaterials().length} · triangles ${triangles} · tampons ${r.listBuffers().length} · scènes ${r.listScenes().length}`,
  );
  console.log(`empreinte ${empreinte}`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  await principal();
}
