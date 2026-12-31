import { MathUtils, type Object3D, Quaternion, Vector3 } from 'three';

/** Valeurs de `pf_aiguille` (règle 43 des assets). */
export type NomAiguille = 'heures' | 'minutes' | 'secondes';

const AXE_X = new Vector3(1, 0, 0);
/** Une minuterie peut finir un peu trop tôt : ce délai, en ms, évite une image pour rien. */
const RETARD = 5;

/**
 * Angle de chaque aiguille à l'heure locale, en degrés, dans le sens des aiguilles d'une montre
 * à partir de midi. La trotteuse avance d'une seconde entière à la fois.
 */
export function anglesA(date: Date): Record<NomAiguille, number> {
  const s = date.getSeconds();
  const m = date.getMinutes() + s / 60;
  const h = (date.getHours() % 12) + m / 60;
  return { heures: h * 30, minutes: m * 6, secondes: s * 6 };
}

/** Temps avant la prochaine seconde pleine, en millisecondes. */
export function avantSeconde(maintenant: number): number {
  return 1000 - (maintenant % 1000);
}

/** Aiguilles de la pièce, lues dans les extras du .glb : aucun nom d'objet n'est écrit ici. */
export function lireAiguilles(racine: Object3D): Map<NomAiguille, Object3D> {
  const trouvees = new Map<NomAiguille, Object3D>();
  racine.traverse((o) => {
    const nom: unknown = o.userData.pf_aiguille;
    if (o.userData.pf_anim !== 'aiguille') return;
    if (nom === 'heures' || nom === 'minutes' || nom === 'secondes') trouvees.set(nom, o);
  });
  return trouvees;
}

/** Tourne une aiguille, dessinée vers midi, autour de l'axe de l'horloge : son X local. */
export function poserAiguille(objet: Object3D, degres: number): void {
  objet.quaternion.setFromAxisAngle(AXE_X, -MathUtils.degToRad(degres));
}

/** Angle affiché par une aiguille, en degrés, de 0 à 360. */
export function angleDe(q: Quaternion): number {
  return MathUtils.euclideanModulo(-MathUtils.radToDeg(2 * Math.atan2(q.x, q.w)), 360);
}

/**
 * L'horloge du mur donne l'heure du visiteur, même quand il réduit les animations. Elle
 * demande une image à chaque seconde pleine, et aucune quand l'onglet est caché.
 */
export class Horloge {
  private readonly aiguilles: Map<NomAiguille, Object3D>;
  private minuterie: ReturnType<typeof setTimeout> | undefined;

  constructor(
    racine: Object3D,
    private readonly demander: () => void,
  ) {
    this.aiguilles = lireAiguilles(racine);
  }

  /** À appeler à chaque image : met l'horloge à l'heure et prévoit la seconde suivante. */
  avancer(): void {
    const date = new Date();
    const angles = anglesA(date);
    for (const [nom, objet] of this.aiguilles) poserAiguille(objet, angles[nom]);
    this.annuler();
    if (document.hidden || this.aiguilles.size === 0) return;
    this.minuterie = setTimeout(this.demander, avantSeconde(date.getTime()) + RETARD);
  }

  /** L'onglet se cache ou revient : plus aucune image, ou une tout de suite, à la bonne heure. */
  readonly suivreOnglet = (): void => {
    if (document.hidden) this.annuler();
    else this.demander();
  };

  annuler(): void {
    clearTimeout(this.minuterie);
  }

  /** Mode de contrôle : angle affiché par chaque aiguille. */
  angles(): Record<string, number> {
    return Object.fromEntries([...this.aiguilles].map(([nom, o]) => [nom, angleDe(o.quaternion)]));
  }
}
