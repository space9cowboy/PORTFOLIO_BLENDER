import {
  Box3,
  MathUtils,
  Mesh,
  type Object3D,
  type PerspectiveCamera,
  Quaternion,
  Raycaster,
  Vector2,
  Vector3,
} from 'three';
import { echantillons, type Selecteur } from './clic';
import { maillages } from './lecture';
import { adoucir } from './vues';

/** Bugs cachés (règle 33 des assets) : marche, épisodes, capture et choix au clic. */

/** Vitesse de marche, en mètres par seconde. */
export const VITESSE_BUG = 0.04;
/** Durées, en secondes. */
export const DUREE_DEMI_TOUR = 0.6;
export const DUREE_CAPTURE = 0.3;
const MARCHE = [3, 6] as const;
const PAUSE = [4, 10] as const;
/** Un clic à cette distance du centre d'un bug, en pixels, l'attrape. */
export const ZONE_SOURIS = 10;
export const ZONE_DOIGT = 20;
/** Décale les graines : avec celle-ci, les cinq bugs ont souvent une pause en commun. */
const GRAINE = 961;

const AXE_X = new Vector3(1, 0, 0);
const AXE_Y = new Vector3(0, 1, 0);

/**
 * Place sur le trajet après `temps` secondes de marche : l'abscisse, en mètres, et
 * l'orientation, en degrés. Aller, demi-tour sur place, retour, demi-tour, et ainsi de suite.
 */
export function poseMarche(course: number, temps: number): { x: number; angle: number } {
  const aller = course / VITESSE_BUG;
  const t = temps % (2 * (aller + DUREE_DEMI_TOUR));
  const retour = t >= aller + DUREE_DEMI_TOUR;
  const s = retour ? t - aller - DUREE_DEMI_TOUR : t;
  const fait = Math.min(1, s / aller) * course;
  const tour = s > aller ? 180 * adoucir((s - aller) / DUREE_DEMI_TOUR) : 0;
  return { x: retour ? course - fait : fait, angle: (retour ? 180 : 0) + tour };
}

/** Suite de nombres entre 0 et 1, toujours la même pour une graine (mulberry32). */
function suite(graine: number): () => number {
  let a = graine >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Pauses et marches d'un bug, l'une après l'autre, en commençant par une pause. */
export class Episodes {
  private readonly tirer: () => number;
  private marche = true;
  private debut = 0;
  private fin = 0;
  /** Temps de marche des épisodes déjà finis. */
  private cumul = 0;

  constructor(graine: number) {
    this.tirer = suite(graine);
    this.suivant();
  }

  private suivant(): void {
    if (this.marche) this.cumul += this.fin - this.debut;
    this.marche = !this.marche;
    this.debut = this.fin;
    const [min, max] = this.marche ? MARCHE : PAUSE;
    this.fin = this.debut + MathUtils.lerp(min, max, this.tirer());
  }

  /** État à un instant ; les instants demandés doivent se suivre. */
  lire(temps: number): { marche: boolean; reste: number; tempsMarche: number } {
    while (temps >= this.fin) this.suivant();
    return {
      marche: this.marche,
      reste: this.fin - temps,
      tempsMarche: this.cumul + (this.marche ? temps - this.debut : 0),
    };
  }
}

export interface Bug {
  objet: Object3D;
  /** Valeur de `pf_bug`. */
  numero: number;
  course: number;
  /** Vrai pendant un épisode de marche. */
  marche: boolean;
  /** Instant de la capture, ou null. */
  attrape: number | null;
}

/** Ce qu'il faut pour savoir où un bug se voit à l'écran. */
export interface Ecran {
  camera: PerspectiveCamera;
  largeur: number;
  hauteur: number;
}

interface Interne extends Bug {
  position: Vector3;
  quaternion: Quaternion;
  episodes: Episodes;
  /** Centre du corps, dans le repère du bug. */
  centre: Vector3;
}

export class Bugs {
  readonly liste: readonly Bug[];
  private readonly internes: Interne[];
  private readonly rayons = new Raycaster();
  /** À retirer de l'heure : la première image, puis le temps passé figé. */
  private decalage: number | null = null;
  private gel: number | null = null;

  constructor(racines: Object3D[]) {
    this.internes = racines.map((objet) => {
      objet.updateWorldMatrix(true, true);
      const numero = Number(objet.userData.pf_bug);
      const boite = new Box3().setFromObject(objet);
      return {
        objet,
        numero,
        course: Number(objet.userData.pf_course) || 0,
        marche: false,
        attrape: null,
        position: objet.position.clone(),
        quaternion: objet.quaternion.clone(),
        episodes: new Episodes(GRAINE * 100 + numero),
        centre: objet.worldToLocal(boite.getCenter(new Vector3())),
      };
    });
    this.liste = this.internes;
  }

  /**
   * Place les bugs à cet instant. `vif` : une capture est en cours, à montrer à pleine
   * cadence. `attente` : 0 si un bug marche, sinon le temps avant la prochaine marche ;
   * null si plus rien ne bougera.
   */
  avancer(maintenant: number, immobile: boolean): { vif: boolean; attente: number | null } {
    this.decalage ??= maintenant;
    if (immobile) this.gel ??= maintenant;
    else if (this.gel !== null) {
      this.decalage += maintenant - this.gel;
      this.gel = null;
    }
    const temps = (this.gel ?? maintenant) - this.decalage;
    let vif = false;
    let attente: number | null = null;
    for (const b of this.internes) {
      if (b.attrape !== null) {
        const reste = 1 - (maintenant - b.attrape) / DUREE_CAPTURE;
        if (b.objet.visible) b.objet.scale.setScalar(Math.max(0.001, reste));
        if (reste <= 1e-6) b.objet.visible = false;
        else if (b.objet.visible) vif = true;
        continue;
      }
      const { marche, reste, tempsMarche } = b.episodes.lire(temps);
      const { x, angle } = poseMarche(b.course, tempsMarche);
      b.objet.position
        .copy(b.position)
        .addScaledVector(AXE_X.clone().applyQuaternion(b.quaternion), x);
      b.objet.quaternion
        .copy(b.quaternion)
        .multiply(new Quaternion().setFromAxisAngle(AXE_Y, MathUtils.degToRad(angle)));
      b.marche = marche && !immobile;
      if (!immobile) attente = Math.min(attente ?? Infinity, marche ? 0 : reste);
    }
    return { vif, attente };
  }

  /** Attrape un bug : vrai s'il ne l'était pas encore. */
  attraper(bug: Bug, maintenant: number, immediat: boolean): boolean {
    if (bug.attrape !== null) return false;
    bug.attrape = maintenant;
    bug.marche = false;
    if (immediat) bug.objet.visible = false;
    return true;
  }

  /** Centre du bug à l'écran, en pixels. */
  centre(ecran: Ecran, bug: Bug): { x: number; y: number } {
    const p = this.centreMonde(bug).project(ecran.camera);
    return { x: ((p.x + 1) / 2) * ecran.largeur, y: ((1 - p.y) / 2) * ecran.hauteur };
  }

  private centreMonde(bug: Bug): Vector3 {
    const interne = this.internes.find((b) => b === bug);
    bug.objet.updateWorldMatrix(true, true);
    return bug.objet.localToWorld((interne?.centre ?? new Vector3()).clone());
  }

  /** Distance de la caméra au bug par le pixel (x, y), si rien ne le cache ; sinon null. */
  private toucher(
    ecran: Ecran & { selecteur: Selecteur },
    bug: Bug,
    x: number,
    y: number,
  ): number | null {
    const { camera, largeur, hauteur, selecteur } = ecran;
    this.rayons.setFromCamera(new Vector2((x / largeur) * 2 - 1, -(y / hauteur) * 2 + 1), camera);
    const touches: { distance: number }[] = [];
    for (const m of maillages(bug.objet)) {
      const liste: Parameters<Mesh['raycast']>[1] = [];
      Mesh.prototype.raycast.call(m, this.rayons, liste);
      touches.push(...liste);
    }
    if (touches.length === 0) return null;
    const distance = Math.min(...touches.map((t) => t.distance));
    return distance <= selecteur.distance(camera, x, y, largeur, hauteur) ? distance : null;
  }

  /** Vrai si au moins un point du corps se voit à l'écran. */
  visible(ecran: Ecran & { selecteur: Selecteur }, bug: Bug): boolean {
    if (bug.attrape !== null) return false;
    const { x, y } = this.centre(ecran, bug);
    if (!(x >= 0 && y >= 0 && x <= ecran.largeur && y <= ecran.hauteur)) return false;
    if (this.centreMonde(bug).project(ecran.camera).z > 1) return false; // derrière la caméra
    const rayon = this.rayonEcran(ecran, bug);
    return echantillons(x, y, rayon).some(([px, py]) => this.toucher(ecran, bug, px, py) !== null);
  }

  /** Demi-largeur du corps à l'écran, en pixels. */
  private rayonEcran(ecran: Ecran, bug: Bug): number {
    const c = this.centreMonde(bug);
    const bord = c
      .clone()
      .addScaledVector(new Vector3().setFromMatrixColumn(ecran.camera.matrixWorld, 0), 0.02);
    return ((bord.project(ecran.camera).x - c.project(ecran.camera).x) / 2) * ecran.largeur;
  }

  /**
   * Bug visé par un clic : assez près de son centre (`zone`), ou touché par un des points
   * testés autour du clic (`rayon`). Il doit se voir à l'écran. Le plus proche gagne.
   */
  choisir(
    ecran: Ecran & { selecteur: Selecteur },
    x: number,
    y: number,
    zone: number,
    rayon: number,
  ): Bug | null {
    const candidats = this.internes
      .filter((b) => b.attrape === null)
      .map((bug) => {
        const c = this.centre(ecran, bug);
        return { bug, distance: Math.hypot(c.x - x, c.y - y) };
      })
      .sort((a, b) => a.distance - b.distance);
    for (const { bug, distance } of candidats) {
      if (distance <= zone) {
        if (this.visible(ecran, bug)) return bug;
      } else if (distance <= 4 * this.rayonEcran(ecran, bug) + rayon) {
        const points = echantillons(x, y, rayon);
        if (points.some(([px, py]) => this.toucher(ecran, bug, px, py) !== null)) return bug;
      }
    }
    return null;
  }
}
