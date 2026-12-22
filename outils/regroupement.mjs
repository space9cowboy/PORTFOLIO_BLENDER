// Regroupement du décor fixe (règle 32 des assets) : un maillage par matériau, à la racine.

const EXTRAS_GARDES = ['pf_section', 'pf_anim', 'pf_bug'];
const PREFIXES_GARDES = ['cam_', 'cible_'];
/** Étape qui produit les maillages regroupés (règle 5). */
const ETAPE = 'A14';

/** Vrai si le nœud, ou l'un de ses parents, est cliquable, animé ou un bug caché. */
export function estGarde(noeud) {
  for (let n = noeud; n; n = n.getParentNode()) {
    const extras = n.getExtras();
    if (EXTRAS_GARDES.some((cle) => extras[cle] !== undefined)) return true;
  }
  return PREFIXES_GARDES.some((p) => noeud.getName().startsWith(p));
}

/** Transpose de l'inverse (à un facteur près) de la partie 3 × 3 d'une matrice 4 × 4. */
function matriceNormales(m) {
  const [a, b, c, , d, e, f, , g, h, i] = m;
  return [
    [e * i - f * h, f * g - d * i, d * h - e * g],
    [h * c - i * b, i * a - g * c, g * b - h * a],
    [b * f - c * e, c * d - a * f, a * e - b * d],
  ];
}

function joindre(doc, tampon, cle, materiau, morceaux) {
  const total = morceaux.reduce((s, { prim }) => s + prim.getAttribute('POSITION').getCount(), 0);
  const nIndices = morceaux.reduce((s, { prim }) => s + prim.getIndices().getCount(), 0);
  const positions = new Float32Array(total * 3);
  const normales = new Float32Array(total * 3);
  const carte = new Float32Array(total * 2);
  // Carte de rendu : gardée seulement par les matériaux à image (règle 39).
  const rendu = materiau.getBaseColorTexture() ? new Float32Array(total * 2) : null;
  const indices = total > 65535 ? new Uint32Array(nIndices) : new Uint16Array(nIndices);
  let s0 = 0;
  let i0 = 0;
  for (const { prim, matrice: m } of morceaux) {
    const P = prim.getAttribute('POSITION').getArray();
    const N = prim.getAttribute('NORMAL').getArray();
    const colonnes = matriceNormales(m);
    const n = P.length / 3;
    for (let s = 0; s < n; s++) {
      const [x, y, z] = [P[3 * s], P[3 * s + 1], P[3 * s + 2]];
      const [nx, ny, nz] = [N[3 * s], N[3 * s + 1], N[3 * s + 2]];
      const r = [0, 1, 2].map(
        (j) => colonnes[0][j] * nx + colonnes[1][j] * ny + colonnes[2][j] * nz,
      );
      const l = Math.hypot(...r) || 1;
      for (let j = 0; j < 3; j++) {
        positions[3 * (s0 + s) + j] = m[j] * x + m[4 + j] * y + m[8 + j] * z + m[12 + j];
        normales[3 * (s0 + s) + j] = r[j] / l;
      }
    }
    carte.set(prim.getAttribute('TEXCOORD_1').getArray(), 2 * s0);
    rendu?.set(prim.getAttribute('TEXCOORD_0').getArray(), 2 * s0);
    for (const i of prim.getIndices().getArray()) indices[i0++] = s0 + i;
    s0 += n;
  }
  const accesseur = (type, tableau) =>
    doc.createAccessor().setType(type).setArray(tableau).setBuffer(tampon);
  const primitive = doc
    .createPrimitive()
    .setAttribute('POSITION', accesseur('VEC3', positions))
    .setAttribute('NORMAL', accesseur('VEC3', normales))
    .setAttribute('TEXCOORD_1', accesseur('VEC2', carte))
    .setIndices(accesseur('SCALAR', indices))
    .setMaterial(materiau);
  if (rendu) primitive.setAttribute('TEXCOORD_0', accesseur('VEC2', rendu));
  const nom = `decor_${cle}`;
  return doc
    .createNode(nom)
    .setMesh(doc.createMesh(nom).addPrimitive(primitive))
    .setExtras({ pf_asset: ETAPE });
}

/** Joint tous les maillages de décor fixe ; renvoie les noms des nœuds regroupés. */
export function regrouperDecor(doc, scene) {
  const racine = doc.getRoot();
  const tampon = racine.listBuffers()[0];
  const decor = racine.listNodes().filter((n) => n.getMesh() && !estGarde(n));
  const parMateriau = new Map();
  for (const n of decor) {
    const matrice = n.getWorldMatrix();
    for (const prim of n.getMesh().listPrimitives()) {
      const materiau = prim.getMaterial();
      if (!parMateriau.has(materiau)) parMateriau.set(materiau, []);
      parMateriau.get(materiau).push({ prim, matrice });
    }
  }
  const groupes = [...parMateriau]
    .map(([materiau, morceaux]) => ({
      cle: materiau.getName().replace(/^mat_/, ''),
      materiau,
      morceaux,
    }))
    .sort((a, b) => (a.cle < b.cle ? -1 : 1));
  for (const { cle, materiau, morceaux } of groupes) {
    scene.addChild(joindre(doc, tampon, cle, materiau, morceaux));
  }
  const noms = decor.map((n) => n.getName());
  for (const n of decor) {
    const maillage = n.getMesh();
    n.setMesh(null);
    for (const prim of maillage.listPrimitives()) prim.dispose();
    maillage.dispose();
    // Un nœud qui a des enfants reste, vide : ses enfants gardent leur parent.
    if (n.listChildren().length === 0) n.dispose();
  }
  return noms;
}
