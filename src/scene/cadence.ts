/** Temps entre deux images quand seuls des bugs ou la vapeur bougent : 30 par seconde au plus. */
export const INTERVALLE_BUGS = 1 / 30;
/** Avance tolérée sur l'échéance, pour ne pas sauter une image de l'écran pour rien. */
const TOLERANCE = 0.004;

/** Décide quand demander l'image suivante, sans dépasser 30 images par seconde en moyenne. */
export class Cadence {
  private echeance = 0;

  /** Une image vient d'être rendue. */
  rendue(maintenant: number): void {
    this.echeance = Math.max(this.echeance, maintenant - TOLERANCE) + INTERVALLE_BUGS;
  }

  /** Vrai si une image demandée maintenant, donc rendue au prochain tic, arrive à l'heure. */
  prete(maintenant: number, tic: number): boolean {
    return maintenant + tic >= this.echeance - TOLERANCE;
  }
}

/**
 * Demande les images dont les bugs et la vapeur ont besoin, et aucune autre : à 30 images par
 * seconde quand l'un d'eux bouge, une seule à la fin de la pause quand tout est arrêté.
 */
export class Reveil {
  private readonly cadence = new Cadence();
  private minuterie: ReturnType<typeof setTimeout> | undefined;
  private tic = 0;

  constructor(private readonly demander: () => void) {}

  /** À appeler à chaque image, avec le temps avant le prochain mouvement (0 : en cours). */
  programmer(maintenant: number, attente: number | null): void {
    this.annuler();
    this.cadence.rendue(maintenant);
    if (attente === null) return;
    if (attente > 0) {
      this.minuterie = setTimeout(this.demander, attente * 1000);
      return;
    }
    let precedent = performance.now() / 1000;
    const attendre = () => {
      const t = performance.now() / 1000;
      if (this.cadence.prete(t, t - precedent)) return this.demander();
      precedent = t;
      this.tic = requestAnimationFrame(attendre);
    };
    this.tic = requestAnimationFrame(attendre);
  }

  annuler(): void {
    clearTimeout(this.minuterie);
    cancelAnimationFrame(this.tic);
  }
}
