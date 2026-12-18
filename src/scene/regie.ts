import { MathUtils, Vector3 } from 'three';
import { placeLibre } from '../mise-en-page';
import { sommetsMonde, type Piece } from './lecture';
import { facteurRecul, proportionNecessaire } from './recul';
import {
  adoucir,
  copier,
  DUREE_MOUVEMENT,
  interpoler,
  ROTATION_MAX,
  vueEnsemble,
  vueSection,
  ZOOM_MAX,
  ZOOM_MIN,
  type Vue,
} from './vues';

/** Ce que la caméra vise : la pièce entière, ou la vue d'une section. */
export type Visee = { type: 'ensemble' } | { type: 'section'; cle: string };

/**
 * Régie de la caméra : calcule la vue visée à partir de la mise en page du moment,
 * et le mouvement de la vue en cours vers elle.
 */
export class Regie {
  visee: Visee = { type: 'ensemble' };
  rotation = 0;
  zoom = 1;
  private depart: Vue | null = null;
  private debut = 0;
  private duree = DUREE_MOUVEMENT;
  private courante: Vue | null = null;
  readonly necessaire = new Map<string, number>();

  constructor(
    readonly piece: Piece,
    private readonly pointsEnsemble: Vector3[],
  ) {
    for (const [cle, point] of piece.vues) {
      const racines = piece.cliquables.filter((c) => c.cle === cle).map((c) => c.racine);
      this.necessaire.set(cle, proportionNecessaire(sommetsMonde(racines), point));
    }
  }

  /** Multiplicateur de distance d'une vue de section pour une place libre donnée. */
  recul(cle: string, largeurLibre: number, hauteurLibre: number): number {
    const n = this.necessaire.get(cle);
    return n === undefined ? 1 : facteurRecul(n, largeurLibre / hauteurLibre);
  }

  /** Vue visée, pour un canevas de cette taille. */
  vueVisee(largeur: number, hauteur: number): Vue {
    if (this.visee.type === 'section') {
      const point = this.piece.vues.get(this.visee.cle);
      if (point) {
        const cadre = placeLibre(largeur, hauteur, true);
        return vueSection(point, this.recul(point.cle, cadre.largeur, cadre.hauteur), cadre);
      }
    }
    const cadre = placeLibre(largeur, hauteur, this.visee.type === 'section');
    return vueEnsemble(this.pointsEnsemble, this.rotation, this.zoom, cadre);
  }

  /** Change de visée ; le mouvement repart de la vue en cours. */
  viser(visee: Visee, maintenant: number, immediat: boolean): void {
    this.visee = visee;
    this.depart = this.courante ? copier(this.courante) : null;
    this.debut = maintenant;
    this.duree = immediat ? 0 : DUREE_MOUVEMENT;
  }

  /** Vue à l'instant donné, et fin du mouvement. */
  avancer(maintenant: number, largeur: number, hauteur: number): { vue: Vue; fini: boolean } {
    const but = this.vueVisee(largeur, hauteur);
    const t = this.duree > 0 ? (maintenant - this.debut) / this.duree : 1;
    let vue = but;
    let fini = true;
    if (this.depart && t < 1) {
      vue = interpoler(this.depart, but, adoucir(t));
      fini = false;
    } else {
      this.depart = null;
    }
    this.courante = vue;
    return { vue, fini };
  }

  get enMouvement(): boolean {
    return this.depart !== null;
  }

  tourner(degres: number): void {
    this.rotation = MathUtils.clamp(this.rotation + degres, -ROTATION_MAX, ROTATION_MAX);
  }

  zoomer(facteur: number): void {
    this.zoom = MathUtils.clamp(this.zoom * facteur, ZOOM_MIN, ZOOM_MAX);
  }
}
