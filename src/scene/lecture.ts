import { Box3, Mesh, Object3D, Vector3 } from 'three';

/**
 * Lecture de la pièce à partir des extras du .glb (règles 16, 20, 23, 31 et 33).
 * Aucun nom d'objet n'est écrit ici : seuls les extras et les préfixes
 * des points de caméra (`cam_`, `cible_`) sont lus.
 */
export const PREFIXE_CAMERA = 'cam_';
export const PREFIXE_CIBLE = 'cible_';

export interface Cliquable {
  /** Objet qui porte `pf_section`. */
  racine: Object3D;
  /** Valeur de `pf_section`. */
  section: string;
  /** Clé de la vue : `pf_vue` s'il existe, sinon `pf_section` (règle 31). */
  cle: string;
  /** Plus grande dimension de l'objet et de ses enfants, en mètres. */
  taille: number;
}

export interface PointDeVue {
  cle: string;
  position: Vector3;
  cible: Vector3;
}

export interface Piece {
  cliquables: Cliquable[];
  vues: Map<string, PointDeVue>;
  bugs: Object3D[];
}

function texte(o: Object3D, cle: string): string | null {
  const v: unknown = o.userData[cle];
  return typeof v === 'string' && v.length > 0 ? v : null;
}

/** Premier objet, en remontant aux parents, qui porte `pf_section`. */
export function remonterSection(o: Object3D | null): Object3D | null {
  for (let n = o; n; n = n.parent) {
    if (texte(n, 'pf_section')) return n;
  }
  return null;
}

/** Vrai si l'objet ou l'un de ses parents est un bug caché (`pf_bug`). */
export function estDansUnBug(o: Object3D | null): boolean {
  for (let n = o; n; n = n.parent) {
    if (n.userData.pf_bug !== undefined) return true;
  }
  return false;
}

/** Clé de vue d'un objet cliquable. */
export function cleDeVue(racine: Object3D): string | null {
  return texte(racine, 'pf_vue') ?? texte(racine, 'pf_section');
}

export function lirePiece(scene: Object3D): Piece {
  scene.updateMatrixWorld(true);
  const cliquables: Cliquable[] = [];
  const positions = new Map<string, Vector3>();
  const cibles = new Map<string, Vector3>();
  const bugs: Object3D[] = [];

  scene.traverse((o) => {
    const section = texte(o, 'pf_section');
    if (section) {
      const boite = new Box3().setFromObject(o);
      const t = boite.getSize(new Vector3());
      cliquables.push({
        racine: o,
        section,
        cle: cleDeVue(o) ?? section,
        taille: Math.max(t.x, t.y, t.z),
      });
    }
    if (o.userData.pf_bug !== undefined) bugs.push(o);
    if (o.name.startsWith(PREFIXE_CAMERA)) {
      positions.set(o.name.slice(PREFIXE_CAMERA.length), o.getWorldPosition(new Vector3()));
    } else if (o.name.startsWith(PREFIXE_CIBLE)) {
      cibles.set(o.name.slice(PREFIXE_CIBLE.length), o.getWorldPosition(new Vector3()));
    }
  });

  const vues = new Map<string, PointDeVue>();
  for (const [cle, position] of positions) {
    const cible = cibles.get(cle);
    if (cible) vues.set(cle, { cle, position, cible });
  }
  return { cliquables, vues, bugs };
}

/** Maillages d'un objet et de ses enfants. */
export function maillages(racine: Object3D): Mesh[] {
  const liste: Mesh[] = [];
  racine.traverse((o) => {
    if ((o as Mesh).isMesh) liste.push(o as Mesh);
  });
  return liste;
}

/** Sommets d'un objet et de ses enfants, dans le repère de la scène. */
export function sommetsMonde(racines: Object3D[]): Vector3[] {
  const points: Vector3[] = [];
  for (const r of racines) {
    r.updateMatrixWorld(true);
    for (const m of maillages(r)) {
      const pos = m.geometry.getAttribute('position');
      for (let i = 0; i < pos.count; i++) {
        points.push(new Vector3().fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld));
      }
    }
  }
  return points;
}

/** Coins des boîtes de chaque maillage : nuage réduit pour cadrer la pièce. */
export function coinsDesMaillages(scene: Object3D): Vector3[] {
  scene.updateMatrixWorld(true);
  const points: Vector3[] = [];
  scene.traverse((o) => {
    const m = o as Mesh;
    if (!m.isMesh) return;
    m.geometry.computeBoundingBox();
    const b = m.geometry.boundingBox;
    if (!b) return;
    for (let i = 0; i < 8; i++) {
      points.push(
        new Vector3(
          i & 1 ? b.max.x : b.min.x,
          i & 2 ? b.max.y : b.min.y,
          i & 4 ? b.max.z : b.min.z,
        ).applyMatrix4(m.matrixWorld),
      );
    }
  });
  return points;
}
