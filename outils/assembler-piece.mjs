// Assemble la pièce entière : a01.glb à a13.glb, a15.glb, a16.glb et a18.glb → room.glb et bake/atlas.json
// (règles 32, 34 et 35 des assets).
// Une seule scène, un seul tampon, un matériau par nom `mat_<clé>`.
// Les objets cliquables ou animés et les points de caméra gardent leurs nœuds, leur
// hiérarchie, leurs extras et leurs transformations. Le décor fixe est regroupé en un
// maillage par matériau, après la mise en atlas de la carte de lumière (TEXCOORD_1).
// En dernier, la pièce est compressée avec Meshopt (compression.mjs, règle 44).
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { EXTMeshoptCompression } from '@gltf-transform/extensions';
import { mergeDocuments, prune } from '@gltf-transform/functions';
import { creerAtlas, densites, ecrireAtlas } from './atlas.mjs';
import { compresser, REGLAGES } from './compression.mjs';
import { estGarde, regrouperDecor } from './regroupement.mjs';

const racine = join(dirname(fileURLToPath(import.meta.url)), '..');
const dossier = join(racine, 'assets-3d', 'export');

/** Fichiers sources, dans l'ordre d'assemblage (a00 est la scène d'essai, a14 et a17 le bake : exclus). */
export const SOURCES = [...Array.from({ length: 13 }, (_, i) => i + 1), 15, 16, 18].map(
  (n) => `a${String(n).padStart(2, '0')}.glb`,
);

/** Attribut retiré : la carte de rendu ne sert qu'aux matériaux à image (règle 39). */
const ATTRIBUTS_RETIRES = ['TEXCOORD_0'];
/** Limites de la règle 18 (105 appels au plus depuis A18b). */
const APPELS_MAX = 105;
const OCTETS_MAX = 5_000_000;

function arreter(message) {
  console.error(`ERREUR : ${message}`);
  process.exit(1);
}

function compter(doc) {
  const maillages = doc
    .getRoot()
    .listNodes()
    .flatMap((n) => n.getMesh() ?? []);
  const prims = maillages.flatMap((m) => m.listPrimitives());
  return {
    noeuds: doc.getRoot().listNodes().length,
    maillages: maillages.length,
    primitives: prims.length,
    triangles: prims.reduce((s, p) => s + p.getIndices().getCount() / 3, 0),
  };
}

/**
 * Assemble les sources : document glTF de la pièce, atlas et mesures.
 * @param {NodeIO} io
 * @param {typeof REGLAGES | null} reglages Compression faite à l'écriture ; null : aucune.
 */
export async function assembler(io = new NodeIO(), reglages = REGLAGES) {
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

  // Carte de rendu retirée, sauf pour les matériaux à image.
  for (const maillage of racineDoc.listMeshes()) {
    for (const prim of maillage.listPrimitives()) {
      if (prim.getMaterial().getBaseColorTexture()) continue;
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

  // Atlas de la carte de lumière, puis décor fixe regroupé par matériau.
  const avant = compter(piece);
  const porteurs = racineDoc.listNodes().filter((n) => n.getMesh());
  const atlas = creerAtlas(porteurs);
  const densite = densites(porteurs);
  const regroupes = regrouperDecor(piece, scene);

  // Retire seulement ce qui n'est plus utilisé (accesseurs UV, matériaux en double) ;
  // les nœuds vides (points de caméra) et la carte de lumière sont gardés.
  await piece.transform(
    prune({
      propertyTypes: [
        PropertyType.ACCESSOR,
        PropertyType.MATERIAL,
        PropertyType.TEXTURE,
        PropertyType.BUFFER,
      ],
      keepLeaves: true,
      keepAttributes: true,
    }),
  );
  if (reglages) await compresser(piece, reglages);
  return { piece, atlas, avant, apres: compter(piece), densite, regroupes };
}

async function principal() {
  const io = new NodeIO().registerExtensions([EXTMeshoptCompression]);
  const brute = await assembler(io, null);
  const octetsBruts = (await io.writeBinary(brute.piece)).byteLength;
  const { piece, atlas, avant, apres, densite, regroupes } = await assembler(io);
  const octets = await io.writeBinary(piece);
  const cible = join(dossier, 'room.glb');
  writeFileSync(cible, octets);
  mkdirSync(join(dossier, 'bake'), { recursive: true });
  const cibleAtlas = join(dossier, 'bake', 'atlas.json');
  writeFileSync(cibleAtlas, ecrireAtlas(atlas));

  const r = piece.getRoot();
  const ligne = (c) =>
    `nœuds ${c.noeuds} · maillages ${c.maillages} · primitives ${c.primitives} · triangles ${c.triangles}`;
  console.log(`avant regroupement : ${ligne(avant)}`);
  console.log(
    `après regroupement : ${ligne(apres)} (${regroupes.length} maillages de décor joints)`,
  );
  console.log(
    `matériaux ${r.listMaterials().length} · tampons ${r.listBuffers().length} · scènes ${r.listScenes().length}`,
  );

  const tri = [...densite].sort((a, b) => a.densite - b.densite);
  const texte = (d) => `${d.densite.toFixed(1)} (${d.nom})`;
  console.log(
    `atlas : ${Object.values(atlas.noeuds).reduce((s, n) => s + n.ilots.length, 0)} îlots, densité visée ${atlas.densite} texels/m ; ` +
      `minimale ${texte(tri[0])}, médiane ${texte(tri[tri.length >> 1])}, maximale ${texte(tri.at(-1))}`,
  );
  for (const d of densite.filter((x) => /^(mur_(gauche|droit)|sol_)/.test(x.nom)))
    console.log(`  ${d.nom} : ${d.densite.toFixed(1)} texels/m`);

  const gardees = r
    .listNodes()
    .filter((n) => n.getMesh() && estGarde(n))
    .reduce((s, n) => s + n.getMesh().listPrimitives().length, 0);
  const appels = apres.primitives;
  console.log(
    `appels de dessin : ${gardees} primitives cliquables ou animées + ${appels - gardees} matériaux du décor = ${appels} (${APPELS_MAX} au plus)`,
  );
  const empreinte = (f) => createHash('sha256').update(readFileSync(f)).digest('hex');
  console.log(`compression : ${octetsBruts} octets avant, ${octets.byteLength} après (règle 44)`);
  console.log(`room.glb : ${octets.byteLength} octets, empreinte ${empreinte(cible)}`);
  console.log(`atlas.json : empreinte ${empreinte(cibleAtlas)}`);
  if (appels > APPELS_MAX) arreter(`${appels} appels de dessin (règle 18)`);
  if (octets.byteLength > OCTETS_MAX) arreter(`room.glb dépasse ${OCTETS_MAX} octets (règle 18)`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  await principal();
}
