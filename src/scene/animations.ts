import { BufferAttribute, MathUtils, type Mesh, type Object3D, Quaternion, Vector3 } from 'three';
import { cleDeVue, estDansUnBug, remonterSection, type Piece } from './lecture';
import { adoucir } from './vues';

/**
 * Mouvements des objets d'une section (règles 21, 22, 24 à 28, 30 et 38 des assets).
 * Chaque objet animé est résumé par une valeur : `valeurA` la donne à un instant,
 * `poseA` en déduit la pose à partir du repos lu dans le .glb.
 */
export type TypeAnim =
  | 'tiroir'
  | 'pivot'
  | 'page'
  | 'ecriture'
  | 'fiche'
  | 'livre'
  | 'rotation'
  | 'cordes'
  | 'balance'
  | 'rebond';

/** Durée de chaque mouvement, en secondes (`rotation` : arrêt du disque). */
export const DUREES: Record<TypeAnim, number> = {
  tiroir: 0.6,
  pivot: 0.8,
  page: 0.9,
  ecriture: 2.5,
  fiche: 0.8,
  livre: 0.5,
  rotation: 1,
  cordes: 1.5,
  balance: 2.5,
  rebond: 1.6,
};
/** Écart de départ entre deux objets du même type, en secondes. */
const ECARTS: Partial<Record<TypeAnim, number>> = { tiroir: 0.15, fiche: 0.15, livre: 0.12 };

/** Rotation de l'assise, en degrés. */
export const PIVOT_ANGLE = 30;
/** Avance d'une fiche, en mètres. */
export const FICHE_AVANCE = 0.15;
/** Vitesse du disque, en degrés par seconde (33 tours 1/3 par minute). */
export const VITESSE_DISQUE = 200;
/** Écart des cordes au milieu, en mètres. */
export const CORDES_MAX = 0.0015;
/** Balancement de la raquette, en degrés, de chaque côté. */
export const BALANCE_MAX = 8;

/** Allers-retours pendant la durée du mouvement. */
const OSCILLATIONS_CORDES = 15;
const OSCILLATIONS_BALANCE = 3;
/** Mise en route du disque, en secondes. */
const LANCEMENT_DISQUE = 0.5;
/** Retour au repos d'un mouvement qui s'éteint tout seul, ou fin de l'écriture. */
const DUREE_EXTINCTION = 0.4;
/** Un mouvement rejoué efface la pose en cours en douceur, pendant ce temps. */
const DUREE_RACCORD = 0.25;

/** Ils partent du repos et y reviennent seuls ; un clic les rejoue. */
const PASSAGERS: readonly TypeAnim[] = ['cordes', 'balance', 'rebond'];

/** Avant de l'assise au repos, dans son repère (A03 : le dossier est du côté de +X). */
const AVANT_ASSISE = new Vector3(-1, 0, 0);

const AXE_X = new Vector3(1, 0, 0);
const AXE_Y = new Vector3(0, 1, 0);
const AXE_Z = new Vector3(0, 0, 1);

export interface Repos {
  type: TypeAnim;
  position: Vector3;
  quaternion: Quaternion;
  /** `pf_course`, en mètres (0 si absent). */
  course: number;
  /** Nombre de triangles de l'objet. */
  triangles: number;
  /** Sens de rotation : +1 ou −1. */
  sens: number;
}

export interface Pose {
  position: Vector3;
  quaternion: Quaternion;
  /** Triangles affichés, du premier au dernier. */
  triangles: number;
  /** Écart des cordes en leur milieu, en mètres. */
  deformation: number;
}

/** Valeur au repos : l'écriture est entière, tout le reste est à zéro. */
export function valeurRepos(type: TypeAnim): number {
  return type === 'ecriture' ? 1 : 0;
}

/**
 * Oscillation qui s'éteint, entre −1 et 1, pour u de 0 à 1 : elle part de 0, atteint 1 au
 * premier quart de tour, faiblit et finit à 0.
 */
export function amorti(u: number, oscillations: number): number {
  if (u <= 0 || u >= 1) return 0;
  const quart = 1 / (4 * oscillations);
  const force = u <= quart ? 1 : Math.pow(1 - (u - quart) / (1 - quart), 1.5);
  return force * Math.sin(2 * Math.PI * oscillations * u);
}

/** Hauteurs des trois rebonds, en part de `pf_course`. */
const REBONDS = [1, 0.36, 0.13];

/** Hauteur du ballon, en part de `pf_course`, pour u de 0 à 1 : une parabole par rebond. */
export function hauteurRebond(u: number): number {
  if (u <= 0 || u >= 1) return 0;
  const durees = REBONDS.map(Math.sqrt); // la durée d'une chute suit la racine de sa hauteur
  let reste = u * durees.reduce((s, d) => s + d, 0);
  for (let i = 0; i < REBONDS.length; i++) {
    const duree = durees[i] ?? 1;
    if (reste < duree) {
      const s = reste / duree;
      return (REBONDS[i] ?? 0) * 4 * s * (1 - s);
    }
    reste -= duree;
  }
  return 0;
}

/** Part de la déformation le long d'une corde : 1 au milieu (s = 0), 0 aux bouts (s = ±1). */
export function formeCorde(s: number): number {
  return Math.abs(s) >= 1 ? 0 : Math.cos((Math.PI * s) / 2);
}

/** Pose d'un objet animé, à partir de son repos et de sa valeur. */
export function poseA(repos: Repos, valeur: number): Pose {
  const pose: Pose = {
    position: repos.position.clone(),
    quaternion: repos.quaternion.clone(),
    triangles: repos.triangles,
    deformation: 0,
  };
  const glisser = (axe: Vector3, distance: number) =>
    pose.position.addScaledVector(axe.clone().applyQuaternion(repos.quaternion), distance);
  const tourner = (axe: Vector3, degres: number) =>
    pose.quaternion.multiply(
      new Quaternion().setFromAxisAngle(axe, MathUtils.degToRad(degres * repos.sens)),
    );
  switch (repos.type) {
    case 'tiroir':
    case 'livre':
      glisser(AXE_X, repos.course * valeur);
      break;
    case 'pivot':
      tourner(AXE_Y, PIVOT_ANGLE * valeur);
      break;
    case 'page':
      tourner(AXE_X, 180 * valeur);
      break;
    case 'fiche':
      glisser(AXE_Z, FICHE_AVANCE * valeur);
      pose.quaternion.slerp(new Quaternion(), valeur);
      break;
    case 'ecriture':
      pose.triangles = Math.round(repos.triangles * valeur);
      break;
    case 'rotation':
      tourner(AXE_Y, valeur); // la valeur est l'angle, en degrés
      break;
    case 'cordes':
      pose.deformation = CORDES_MAX * valeur;
      break;
    case 'balance':
      tourner(AXE_Z, BALANCE_MAX * valeur);
      break;
    case 'rebond':
      glisser(AXE_Y, repos.course * valeur);
      break;
  }
  return pose;
}

/** Ce qui fait évoluer la valeur d'un objet. */
export type Mouvement =
  /** Rien ne bouge. */
  | { genre: 'fixe'; valeur: number }
  /** D'une valeur à une autre, à partir de `debut` (`lineaire` : à vitesse constante). */
  | {
      genre: 'trajet';
      de: number;
      vers: number;
      debut: number;
      duree: number;
      lineaire?: boolean;
    }
  /** Mouvement qui s'éteint seul, ajouté à ce qui reste de la pose précédente. */
  | { genre: 'passager'; debut: number; residu: number }
  /** Disque : la vitesse passe de `v0` à `v1` en `duree`, puis reste à `v1`. */
  | { genre: 'disque'; debut: number; angle: number; v0: number; v1: number; duree: number };

/** Valeur d'un mouvement à un instant, et s'il est fini. */
export function valeurA(
  type: TypeAnim,
  m: Mouvement,
  maintenant: number,
): { valeur: number; fini: boolean } {
  if (m.genre === 'fixe') return { valeur: m.valeur, fini: true };
  const t = Math.max(0, maintenant - m.debut);
  if (m.genre === 'trajet') {
    const u = m.duree > 0 ? Math.min(1, t / m.duree) : 1;
    if (u >= 1) return { valeur: m.vers, fini: true };
    return {
      valeur: MathUtils.lerp(m.de, m.vers, m.lineaire ? u : adoucir(u)),
      fini: false,
    };
  }
  if (m.genre === 'passager') {
    const u = t / DUREES[type];
    if (u >= 1) return { valeur: 0, fini: true };
    const base =
      type === 'rebond'
        ? hauteurRebond(u)
        : amorti(u, type === 'cordes' ? OSCILLATIONS_CORDES : OSCILLATIONS_BALANCE);
    const reste = m.residu * (1 - adoucir(t / DUREE_RACCORD));
    return { valeur: MathUtils.clamp(base + reste, -1, 1), fini: false };
  }
  const a = Math.min(t, m.duree);
  const angle = m.angle + m.v0 * a + ((m.v1 - m.v0) * a * a) / (2 * m.duree) + m.v1 * (t - a);
  return { valeur: angle, fini: m.v1 === 0 && t >= m.duree };
}

/** Vitesse du disque à un instant, en degrés par seconde. */
function vitesseDisque(m: Mouvement, maintenant: number): number {
  if (m.genre !== 'disque') return 0;
  return MathUtils.lerp(m.v0, m.v1, MathUtils.clamp((maintenant - m.debut) / m.duree, 0, 1));
}

/** Un objet animé de la pièce, avec sa pose de repos. */
export interface ObjetAnime {
  objet: Object3D;
  type: TypeAnim;
  /** Clé de la vue de sa section. */
  cle: string;
  repos: Repos;
  /** Rang de départ parmi les objets du même type de la section. */
  rang: number;
  mouvement: Mouvement;
  /** Abscisses des cordes au repos. */
  cordes: Float32Array | null;
  /** Déformation appliquée à la géométrie, en mètres. */
  deformation: number;
}

function estTypeAnim(t: unknown): t is TypeAnim {
  return typeof t === 'string' && Object.hasOwn(DUREES, t);
}

/** Sens qui tourne l'avant de l'assise vers la caméra par le plus court chemin. */
function sensVersCamera(objet: Object3D, camera: Vector3): number {
  const avant = AVANT_ASSISE.clone().transformDirection(objet.matrixWorld);
  const versCamera = camera.clone().sub(objet.getWorldPosition(new Vector3()));
  return avant.cross(versCamera).y < 0 ? -1 : 1;
}

/** Objets animés de la pièce : la scène leur dit quand s'ouvrir, se fermer ou rejouer. */
export class Animations {
  readonly objets: ObjetAnime[] = [];
  /** Vue dont les objets sont sortis de leur repos. */
  ouverte: string | null = null;
  /** Vrai quand la musique joue : le disque ne tourne que dans ce cas (règle 27). */
  private musique = false;

  constructor(racine: Object3D, piece: Piece) {
    racine.updateMatrixWorld(true);
    racine.traverse((objet) => {
      const type: unknown = objet.userData.pf_anim;
      const section = remonterSection(objet);
      const cle = section && cleDeVue(section);
      if (!estTypeAnim(type) || !cle || estDansUnBug(objet)) return;
      const vue = piece.vues.get(cle);
      const course: unknown = objet.userData.pf_course;
      this.objets.push({
        objet,
        type,
        cle,
        repos: {
          type,
          position: objet.position.clone(),
          quaternion: objet.quaternion.clone(),
          course: typeof course === 'number' ? course : 0,
          triangles: ((objet as Mesh).geometry?.index?.count ?? 0) / 3,
          // Le disque tourne dans le sens des aiguilles d'une montre, vu de dessus.
          sens:
            type === 'rotation'
              ? -1
              : type === 'pivot' && vue
                ? sensVersCamera(objet, vue.position)
                : 1,
        },
        rang: 0,
        mouvement: { genre: 'fixe', valeur: valeurRepos(type) },
        cordes: type === 'cordes' ? preparerCordes(objet as Mesh) : null,
        deformation: 0,
      });
    });
    this.ranger(piece);
  }

  /** Les tiroirs partent de haut en bas, les autres de gauche à droite, vus de la caméra. */
  private ranger(piece: Piece): void {
    const place = (a: ObjetAnime): number => {
      const p = a.objet.getWorldPosition(new Vector3());
      const vue = piece.vues.get(a.cle);
      if (a.type === 'tiroir' || !vue) return -p.y;
      const droite = vue.cible.clone().sub(vue.position).cross(AXE_Y).normalize();
      return p.dot(droite);
    };
    const places = new Map(this.objets.map((a) => [a, place(a)]));
    this.objets.sort((a, b) => (places.get(a) ?? 0) - (places.get(b) ?? 0));
    const rangs = new Map<string, number>();
    for (const a of this.objets) {
      const groupe = `${a.cle}/${a.type}`;
      a.rang = rangs.get(groupe) ?? 0;
      rangs.set(groupe, a.rang + 1);
    }
  }

  /** Ouvre une section : ses objets partent de leur pose en cours vers leur pose finale. */
  ouvrir(cle: string, maintenant: number, immediat: boolean): void {
    if (this.ouverte === cle) return;
    this.fermer(maintenant, immediat);
    this.ouverte = cle;
    for (const a of this.objets) {
      if (a.cle !== cle) continue;
      const { type } = a;
      const { valeur } = valeurA(type, a.mouvement, maintenant);
      if (PASSAGERS.includes(type)) {
        if (!immediat) a.mouvement = { genre: 'passager', debut: maintenant, residu: valeur };
      } else if (type === 'rotation') {
        this.reglerDisque(a, maintenant, immediat);
      } else if (immediat) {
        a.mouvement = { genre: 'fixe', valeur: 1 };
      } else {
        a.mouvement = {
          genre: 'trajet',
          de: type === 'ecriture' ? 0 : valeur,
          vers: 1,
          debut: maintenant + a.rang * (ECARTS[type] ?? 0),
          duree: DUREES[type],
          lineaire: type === 'ecriture',
        };
      }
    }
  }

  /** Ramène au repos les objets de la section ouverte, tous ensemble. */
  fermer(maintenant: number, immediat: boolean): void {
    this.ouverte = null;
    for (const a of this.objets) {
      const { type, mouvement } = a;
      const repos = valeurRepos(type);
      if (immediat) {
        a.mouvement = { genre: 'fixe', valeur: repos };
        continue;
      }
      if (type === 'rotation') {
        this.reglerDisque(a, maintenant, false);
        continue;
      }
      const { valeur } = valeurA(type, mouvement, maintenant);
      if (valeur === repos && mouvement.genre === 'fixe') continue;
      if (mouvement.genre === 'trajet' && mouvement.vers === repos && type !== 'ecriture') continue;
      a.mouvement = {
        genre: 'trajet',
        de: valeur,
        vers: repos,
        debut: maintenant,
        duree: PASSAGERS.includes(type) || type === 'ecriture' ? DUREE_EXTINCTION : DUREES[type],
      };
    }
  }

  /** Clic sur la raquette, le ballon ou les cordes quand leur section est déjà ouverte. */
  rejouer(cle: string, maintenant: number, immediat: boolean): void {
    if (this.ouverte !== cle || immediat) return;
    for (const a of this.objets) {
      if (a.cle !== cle || !PASSAGERS.includes(a.type)) continue;
      const { valeur } = valeurA(a.type, a.mouvement, maintenant);
      a.mouvement = { genre: 'passager', debut: maintenant, residu: valeur };
    }
  }

  /** La musique se lance ou se coupe : le disque suit, si sa section est ouverte. */
  definirMusique(joue: boolean, maintenant: number, immediat: boolean): void {
    this.musique = joue;
    for (const a of this.objets) {
      if (a.type === 'rotation') this.reglerDisque(a, maintenant, immediat);
    }
  }

  /** Applique les poses à cet instant ; vrai tant qu'un objet bouge encore. */
  avancer(maintenant: number): boolean {
    let bouge = false;
    for (const a of this.objets) {
      const { valeur, fini } = valeurA(a.type, a.mouvement, maintenant);
      appliquerPose(a, poseA(a.repos, valeur));
      if (fini) a.mouvement = { genre: 'fixe', valeur };
      else bouge = true;
    }
    return bouge;
  }

  /** Le disque tourne dans sa vue quand la musique joue ; sinon, il ralentit et s'arrête. */
  private reglerDisque(a: ObjetAnime, maintenant: number, immediat: boolean): void {
    const tourne = this.musique && this.ouverte === a.cle && !immediat;
    const tournait = a.mouvement.genre === 'disque' && a.mouvement.v1 !== 0;
    if (tourne === tournait) return;
    if (tourne) this.lancerDisque(a, maintenant, VITESSE_DISQUE, LANCEMENT_DISQUE);
    else this.lancerDisque(a, maintenant, 0, DUREES.rotation);
  }

  private lancerDisque(a: ObjetAnime, maintenant: number, v1: number, duree: number): void {
    a.mouvement = {
      genre: 'disque',
      debut: maintenant,
      angle: valeurA(a.type, a.mouvement, maintenant).valeur % 360,
      v0: vitesseDisque(a.mouvement, maintenant),
      v1,
      duree,
    };
  }
}

/** Donne aux cordes leurs propres positions, modifiables, et rend leurs abscisses au repos. */
function preparerCordes(mesh: Mesh): Float32Array {
  const source = mesh.geometry.getAttribute('position');
  const copie = new BufferAttribute(new Float32Array(source.count * 3), 3);
  const abscisses = new Float32Array(source.count);
  for (let i = 0; i < source.count; i++) {
    copie.setXYZ(i, source.getX(i), source.getY(i), source.getZ(i));
    abscisses[i] = source.getX(i);
  }
  mesh.geometry.setAttribute('position', copie);
  return abscisses;
}

function deformerCordes(mesh: Mesh, abscisses: Float32Array, ecart: number): void {
  const positions = mesh.geometry.getAttribute('position');
  if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
  const boite = mesh.geometry.boundingBox;
  const demi = boite ? Math.max(-boite.min.y, boite.max.y) : 1;
  for (let i = 0; i < positions.count; i++) {
    positions.setX(i, (abscisses[i] ?? 0) + ecart * formeCorde(positions.getY(i) / demi));
  }
  positions.needsUpdate = true;
}

function appliquerPose(a: ObjetAnime, pose: Pose): void {
  a.objet.position.copy(pose.position);
  a.objet.quaternion.copy(pose.quaternion);
  if (a.type === 'ecriture') (a.objet as Mesh).geometry.setDrawRange(0, pose.triangles * 3);
  if (a.cordes && a.deformation !== pose.deformation) {
    deformerCordes(a.objet as Mesh, a.cordes, pose.deformation);
    a.deformation = pose.deformation;
  }
}
