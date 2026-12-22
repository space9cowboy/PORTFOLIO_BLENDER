// Atlas de la carte de lumière (règle 35 des assets).
// Chaque îlot de la carte `uv_bake` (TEXCOORD_1) de chaque maillage reçoit une case dans un
// atlas commun : mise à l'échelle et décalage seulement, sans rotation. L'échelle d'un
// maillage est proportionnelle à √(surface 3D ÷ surface occupée dans sa carte), pour que la
// densité soit la même partout.

/** Côté de la carte de lumière, en pixels. */
export const TAILLE_ATLAS = 2048;
/** Séparation minimale entre deux cases, en pixels. */
export const ECART_CASES = 4;
/** Carte UV du bake dans les .glb. */
export const CARTE_BAKE = 'TEXCOORD_1';

const arrondir = (v) => Math.round(v * 1e9) / 1e9;

function aireTriangle(P, a, b, c) {
  const e = [0, 1, 2].map((j) => P[3 * b + j] - P[3 * a + j]);
  const f = [0, 1, 2].map((j) => P[3 * c + j] - P[3 * a + j]);
  return (
    Math.hypot(e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]) / 2
  );
}

function aireUv(T, a, b, c) {
  return (
    Math.abs(
      (T[2 * b] - T[2 * a]) * (T[2 * c + 1] - T[2 * a + 1]) -
        (T[2 * b + 1] - T[2 * a + 1]) * (T[2 * c] - T[2 * a]),
    ) / 2
  );
}

/**
 * Îlots de la carte `uv_bake` d'un maillage : les triangles qui ont un point de carte commun.
 * Les primitives sont lues ensemble : un îlot peut porter plusieurs matériaux.
 */
export function lireIlots(maillage) {
  const parent = [];
  const points = new Map();
  const chef = (i) => {
    while (parent[i] !== i) {
      parent[i] = parent[parent[i]];
      i = parent[i];
    }
    return i;
  };
  let aire3d = 0;
  let aireCarte = 0;
  const parPrimitive = maillage.listPrimitives().map((prim) => {
    const P = prim.getAttribute('POSITION').getArray();
    const T = prim.getAttribute(CARTE_BAKE).getArray();
    const I = prim.getIndices().getArray();
    const numeros = new Array(T.length / 2);
    for (let s = 0; s < numeros.length; s++) {
      const cle = `${T[2 * s]},${T[2 * s + 1]}`;
      let n = points.get(cle);
      if (n === undefined) {
        n = parent.length;
        parent.push(n);
        points.set(cle, n);
      }
      numeros[s] = n;
    }
    for (let k = 0; k < I.length; k += 3) {
      const [a, b, c] = [I[k], I[k + 1], I[k + 2]];
      parent[chef(numeros[b])] = chef(numeros[a]);
      parent[chef(numeros[c])] = chef(numeros[a]);
      aire3d += aireTriangle(P, a, b, c);
      aireCarte += aireUv(T, a, b, c);
    }
    return { T, numeros };
  });

  const ilots = new Map();
  const sommets = parPrimitive.map(({ T, numeros }) =>
    numeros.map((n, s) => {
      const r = chef(n);
      const [u, v] = [T[2 * s], T[2 * s + 1]];
      let ilot = ilots.get(r);
      if (!ilot) {
        ilot = { ancre: [u, v], u0: u, v0: v, u1: u, v1: v };
        ilots.set(r, ilot);
      }
      ilot.u0 = Math.min(ilot.u0, u);
      ilot.v0 = Math.min(ilot.v0, v);
      ilot.u1 = Math.max(ilot.u1, u);
      ilot.v1 = Math.max(ilot.v1, v);
      return ilot;
    }),
  );
  return { ilots: [...ilots.values()], sommets, aire3d, aireCarte };
}

/**
 * Rangement en étagères : les cases les plus hautes d'abord, chacune dans la première
 * étagère où elle tient. Renvoie null si tout ne tient pas.
 */
export function ranger(cases, taille, ecart) {
  const ordre = cases
    .map((c, i) => ({ ...c, i }))
    .sort((a, b) => b.hauteur - a.hauteur || b.largeur - a.largeur || a.i - b.i);
  const etageres = [];
  const places = new Array(cases.length);
  let bas = 0;
  for (const c of ordre) {
    if (c.largeur > taille) return null;
    let e = etageres.find((x) => x.x + c.largeur <= taille && c.hauteur <= x.hauteur);
    if (!e) {
      if (bas + c.hauteur > taille) return null;
      e = { x: 0, y: bas, hauteur: c.hauteur };
      bas += c.hauteur + ecart;
      etageres.push(e);
    }
    places[c.i] = { x: e.x, y: e.y, largeur: c.largeur, hauteur: c.hauteur };
    e.x += c.largeur + ecart;
  }
  return places;
}

/**
 * Calcule l'atlas de tous les maillages, change leur TEXCOORD_1 et renvoie ce qui sera
 * écrit dans atlas.json. `noeuds` : nœuds qui portent un maillage, dans un ordre fixe.
 *
 * Pour chaque nœud : `echelle`, et un îlot par ligne : ancre u, ancre v (un point de l'îlot
 * dans sa carte d'origine, pour le reconnaître), décalage u, décalage v, puis sa case en
 * pixels (x, y, largeur, hauteur). Repère glTF : v vers le bas.
 */
export function creerAtlas(noeuds) {
  const lus = noeuds.map((n) => ({ nom: n.getName(), noeud: n, ...lireIlots(n.getMesh()) }));
  const tous = lus.flatMap((m) =>
    m.ilots.map((ilot) => ({ ilot, facteur: Math.sqrt(m.aire3d / m.aireCarte) })),
  );
  const casesPour = (densite) =>
    tous.map(({ ilot, facteur }) => ({
      largeur: Math.max(1, Math.ceil((ilot.u1 - ilot.u0) * facteur * densite)),
      hauteur: Math.max(1, Math.ceil((ilot.v1 - ilot.v0) * facteur * densite)),
    }));

  // Plus grande densité entière (texels par mètre) qui tient dans l'atlas.
  let densite = 1;
  let places = null;
  for (let d = 1; ; d++) {
    const essai = ranger(casesPour(d), TAILLE_ATLAS, ECART_CASES);
    if (!essai) break;
    densite = d;
    places = essai;
  }
  if (!places) throw new Error("l'atlas ne tient pas, même à 1 texel par mètre");

  const atlas = { taille: TAILLE_ATLAS, ecart: ECART_CASES, densite, noeuds: {} };
  let rang = 0;
  for (const m of lus) {
    const echelle = arrondir((Math.sqrt(m.aire3d / m.aireCarte) * densite) / TAILLE_ATLAS);
    const lignes = [];
    for (const ilot of m.ilots) {
      const p = places[rang++];
      // Îlot centré dans sa case : un îlot plus fin qu'un pixel passe par le centre du pixel.
      ilot.du = arrondir(
        (p.x + p.largeur / 2) / TAILLE_ATLAS - (echelle * (ilot.u0 + ilot.u1)) / 2,
      );
      ilot.dv = arrondir(
        (p.y + p.hauteur / 2) / TAILLE_ATLAS - (echelle * (ilot.v0 + ilot.v1)) / 2,
      );
      lignes.push([...ilot.ancre, ilot.du, ilot.dv, p.x, p.y, p.largeur, p.hauteur]);
    }
    atlas.noeuds[m.nom] = { echelle, ilots: lignes };
    m.noeud
      .getMesh()
      .listPrimitives()
      .forEach((prim, i) => {
        const acc = prim.getAttribute(CARTE_BAKE);
        const T = acc.getArray();
        const neuf = new Float32Array(T.length);
        m.sommets[i].forEach((ilot, s) => {
          neuf[2 * s] = T[2 * s] * echelle + ilot.du;
          neuf[2 * s + 1] = T[2 * s + 1] * echelle + ilot.dv;
        });
        acc.setArray(neuf);
      });
  }
  return atlas;
}

/** Densité de chaque maillage dans l'atlas, en texels par mètre. */
export function densites(noeuds) {
  return noeuds.map((n) => {
    let a3 = 0;
    let a2 = 0;
    for (const prim of n.getMesh().listPrimitives()) {
      const P = prim.getAttribute('POSITION').getArray();
      const T = prim.getAttribute(CARTE_BAKE).getArray();
      const I = prim.getIndices().getArray();
      for (let k = 0; k < I.length; k += 3) {
        a3 += aireTriangle(P, I[k], I[k + 1], I[k + 2]);
        a2 += aireUv(T, I[k], I[k + 1], I[k + 2]);
      }
    }
    return { nom: n.getName(), densite: Math.sqrt(a2 / a3) * TAILLE_ATLAS };
  });
}

/** Texte d'atlas.json : un îlot par ligne, pour un fichier lisible et des différences courtes. */
export function ecrireAtlas(atlas) {
  const noeuds = Object.entries(atlas.noeuds).map(
    ([nom, { echelle, ilots }]) =>
      `    ${JSON.stringify(nom)}: {\n      "echelle": ${echelle},\n      "ilots": [\n${ilots
        .map((l) => `        ${JSON.stringify(l)}`)
        .join(',\n')}\n      ]\n    }`,
  );
  return `{\n  "taille": ${atlas.taille},\n  "ecart": ${atlas.ecart},\n  "densite": ${atlas.densite},\n  "noeuds": {\n${noeuds.join(',\n')}\n  }\n}\n`;
}
