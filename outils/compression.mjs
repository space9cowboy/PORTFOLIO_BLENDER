// Compression de room.glb avec EXT_meshopt_compression (règle 44 des assets).
// - Objets gardés (cliquables, animés, bugs) : aucune quantification des positions ni des
//   normales, ordre des sommets et des triangles inchangé. Les nœuds ne changent donc jamais.
// - Décor regroupé : triangles et sommets réordonnés, positions arrondies à 4 µm près,
//   normales à 0,75° près.
// - TEXCOORD_1 : arrondie, bien plus finement qu'un huitième de texel.
// Tout reste en nombres à virgule flottante une fois décodé : aucune échelle ni aucun décalage à
// porter sur les nœuds, et pas besoin de l'extension KHR_mesh_quantization.
import { Accessor, BufferUtils, Extension, Primitive, PropertyType } from '@gltf-transform/core';
import { dedup } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import { estGarde } from './regroupement.mjs';

const NOM = 'EXT_meshopt_compression';
const { FLOAT } = Accessor.ComponentType;
/** Cibles WebGL d'une vue : sommets, indices. */
const SOMMETS = 34962;
const INDICES = 34963;

/**
 * Bits de mantisse, signe compris, du filtre exponentiel. L'exposant est commun à toute une
 * composante : une carte (0 à 1) sur n bits est donc juste à 2^-n près.
 */
export const REGLAGES = {
  /** Écart de 0,001 texel au plus. */
  carteGardes: 21,
  /** Écart de 0,008 texel au plus. */
  carteDecor: 18,
  /** Pièce de moins de 4 m : écart de 4 µm au plus. */
  positionsDecor: 20,
  /** Écart d'angle de 0,75° au plus. */
  normalesDecor: 8,
};

/**
 * Extension d'écriture. Celle de @gltf-transform/extensions ne convient pas : elle peut faire
 * tourner les trois sommets d'un triangle, ne filtre pas TEXCOORD_1 et écrit une vue par
 * accesseur. Le fichier produit suit la même norme : tout lecteur de l'extension le lit.
 */
class EcritureMeshopt extends Extension {
  static EXTENSION_NAME = NOM;
  extensionName = NOM;
  prewriteTypes = [PropertyType.ACCESSOR, PropertyType.BUFFER];
  /** Codage de chaque accesseur : { mode, filtre, bits }. */
  codages = new Map();

  prewrite(contexte, type) {
    if (type === PropertyType.ACCESSOR) this.decrire(contexte);
    else this.encoder(contexte);
    return this;
  }

  /** Range les accesseurs codés de la même façon dans une même vue. */
  decrire(contexte) {
    const { json } = contexte.jsonDoc;
    // Tampon de repli, sans données : la norme en demande un pour décrire les vues décodées.
    this.repli = this.document.createBuffer();
    this.vues = new Map();
    for (const [accesseur, codage] of this.codages) {
      const def = contexte.createAccessorDef(accesseur);
      const { octets, pas } = coder(accesseur, codage, def);
      const { mode, filtre } = codage;
      const cle = [mode, filtre, pas, def.componentType].join();
      let vue = this.vues.get(cle);
      if (!vue) this.vues.set(cle, (vue = { mode, filtre, pas, n: 0, morceaux: [], defs: [] }));
      def.byteOffset = vue.n * pas;
      vue.n += accesseur.getCount();
      vue.morceaux.push(octets);
      vue.defs.push(def);
      contexte.accessorIndexMap.set(accesseur, json.accessors.length);
      json.accessors.push(def);
    }
  }

  encoder(contexte) {
    const [tampon] = this.document.getRoot().listBuffers();
    const autres = contexte.otherBufferViews.get(tampon) ?? [];
    for (const vue of this.vues.values()) {
      const brut = BufferUtils.concat(vue.morceaux);
      const code = MeshoptEncoder.encodeGltfBuffer(brut, vue.n, vue.pas, vue.mode);
      vue.longueur = code.byteLength;
      vue.donnees = BufferUtils.pad(code);
      autres.push(vue.donnees);
    }
    contexte.otherBufferViews.set(tampon, autres);
  }

  write(contexte) {
    const { json } = contexte.jsonDoc;
    const repli = contexte.bufferIndexMap.get(this.repli);
    let decalage = 0;
    for (const { mode, filtre, pas, n, defs, donnees, longueur } of this.vues.values()) {
      const numero = contexte.otherBufferViewsIndexMap.get(donnees);
      for (const def of defs) def.bufferView = numero;
      const { buffer, byteOffset } = json.bufferViews[numero];
      const sommets = mode === 'ATTRIBUTES';
      json.bufferViews[numero] = {
        buffer: repli,
        byteOffset: decalage,
        byteLength: n * pas,
        ...(sommets && { byteStride: pas }),
        target: sommets ? SOMMETS : INDICES,
        extensions: {
          [NOM]: {
            buffer,
            byteOffset: byteOffset ?? 0,
            byteLength: longueur,
            byteStride: pas,
            count: n,
            mode,
            ...(filtre && { filter: filtre }),
          },
        },
      };
      decalage += BufferUtils.padNumber(n * pas);
    }
    json.buffers[repli] = { byteLength: decalage, extensions: { [NOM]: { fallback: true } } };
    this.repli.dispose();
    return this;
  }

  read() {
    throw new Error('extension d’écriture seulement');
  }
}

/** Octets d'un accesseur avant l'encodage, après son filtre ; ajuste sa description. */
function coder(accesseur, { filtre, bits }, def) {
  const tableau = accesseur.getArray();
  const n = accesseur.getCount();
  const taille = accesseur.getElementSize();
  if (filtre === 'EXPONENTIAL') {
    if (accesseur.getComponentType() !== FLOAT) throw new Error('filtre réservé aux flottants');
    const pas = 4 * taille;
    const octets = MeshoptEncoder.encodeFilterExp(tableau, n, pas, bits, 'SharedComponent');
    if (def.min) [def.min, def.max] = bornes(octets, taille);
    return { octets, pas };
  }
  return { octets: BufferUtils.toView(tableau), pas: tableau.byteLength / n };
}

/** Bornes des valeurs que rendra le décodeur : mantisse sur 24 bits, exposant sur 8. */
function bornes(octets, taille) {
  const mots = new Int32Array(octets.buffer, octets.byteOffset, octets.byteLength / 4);
  const min = new Array(taille).fill(Infinity);
  const max = new Array(taille).fill(-Infinity);
  mots.forEach((mot, i) => {
    const valeur = ((mot << 8) >> 8) * 2 ** (mot >> 24);
    min[i % taille] = Math.min(min[i % taille], valeur);
    max[i % taille] = Math.max(max[i % taille], valeur);
  });
  return [min, max];
}

/** Donne à une primitive ses propres accesseurs, sans partage avec une autre. */
function separer(primitive) {
  const partage = (a) => a.listParents().filter((p) => p instanceof Primitive).length > 1;
  if (partage(primitive.getIndices())) primitive.setIndices(primitive.getIndices().clone());
  for (const semantique of primitive.listSemantics()) {
    const accesseur = primitive.getAttribute(semantique);
    if (partage(accesseur)) primitive.setAttribute(semantique, accesseur.clone());
  }
}

/** Réordonne les triangles, puis les sommets, d'une primitive : même forme, moins d'octets. */
function reordonner(primitive) {
  const indices = primitive.getIndices();
  const ordre = new Uint32Array(indices.getArray());
  const [places, n] = MeshoptEncoder.reorderMesh(ordre, true, true);
  if (n !== primitive.getAttribute('POSITION').getCount()) throw new Error('sommet inutilisé');
  indices.setArray(n > 65535 ? ordre : new Uint16Array(ordre));
  for (const accesseur of primitive.listAttributes()) {
    const taille = accesseur.getElementSize();
    const avant = accesseur.getArray();
    const apres = new avant.constructor(avant.length);
    places.forEach((place, s) => {
      for (let j = 0; j < taille; j++) apres[taille * place + j] = avant[taille * s + j];
    });
    accesseur.setArray(apres);
  }
}

/** Codage d'un attribut, selon que son objet est gardé ou regroupé dans le décor. */
function codageDe(semantique, garde, r) {
  const mode = 'ATTRIBUTES';
  const exp = (bits) => (bits ? { mode, filtre: 'EXPONENTIAL', bits } : { mode });
  if (semantique === 'TEXCOORD_1') return exp(garde ? r.carteGardes : r.carteDecor);
  if (garde || semantique === 'TEXCOORD_0') return { mode };
  if (semantique === 'POSITION') return exp(r.positionsDecor);
  if (semantique === 'NORMAL') return exp(r.normalesDecor);
  return { mode };
}

/** Prépare la compression du document ; elle a lieu quand il est écrit. */
export async function compresser(doc, reglages = REGLAGES) {
  await MeshoptEncoder.ready;
  const racine = doc.getRoot();
  // Les bugs et d'autres objets répétés ont les mêmes sommets : une seule copie.
  await doc.transform(dedup({ propertyTypes: [PropertyType.ACCESSOR] }));

  const ecriture = doc.createExtension(EcritureMeshopt).setRequired(true);
  for (const noeud of racine.listNodes()) {
    const garde = estGarde(noeud);
    for (const primitive of noeud.getMesh()?.listPrimitives() ?? []) {
      if (primitive.getMode() !== Primitive.Mode.TRIANGLES) throw new Error('triangles attendus');
      // Les affiches gardent aussi leur ordre : quelques centaines d'octets seulement.
      const fixe = garde || primitive.getAttribute('TEXCOORD_0') !== null;
      if (!garde) separer(primitive); // codé autrement que les objets gardés
      if (!fixe) reordonner(primitive);
      // TRIANGLES peut faire tourner les sommets d'un triangle ; INDICES garde tout.
      ecriture.codages.set(primitive.getIndices(), { mode: fixe ? 'INDICES' : 'TRIANGLES' });
      for (const semantique of primitive.listSemantics()) {
        const accesseur = primitive.getAttribute(semantique);
        ecriture.codages.set(accesseur, codageDe(semantique, garde, reglages));
      }
    }
  }
}
