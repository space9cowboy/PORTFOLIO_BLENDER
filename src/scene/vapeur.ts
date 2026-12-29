import { Color, Mesh, type PerspectiveCamera, PlaneGeometry, ShaderMaterial, Vector3 } from 'three';
import type { Mode } from './eclairage';
import type { Piece } from './lecture';

/**
 * Vapeur du café : trois volutes calculées dans un seul rectangle transparent, donc un seul
 * appel de dessin. Elle est posée à côté de la pièce, pas dedans : ni les clics, ni les
 * surfaces, ni le cadrage ne la voient.
 */

/** Section dont l'objet cliquable est le mug. */
export const SECTION_VAPEUR = 'contact';
/** Surface du café, au-dessus de l'origine du mug, en mètres. */
export const HAUTEUR_CAFE = 0.078;
/** Hauteur de la vapeur, à partir du café, en mètres. */
export const HAUTEUR_VAPEUR = 0.12;
/** Largeur du rectangle : celle du café (rayon 3,6 cm), pour ne pas traverser la paroi. */
const LARGEUR_VAPEUR = 0.072;

/** Fondus, en secondes. */
export const APPARITION = 1.2;
export const DISPARITION = 0.5;

/** Les volutes naissent à tour de rôle ; chacune vit ce temps, en secondes. */
export const VOLUTES = 3;
export const VIE_VOLUTE = 6;

/** Teinte et opacité la plus forte de chaque mode. */
const TEINTES: Record<Mode, { couleur: string; opacite: number }> = {
  jour: { couleur: '#FFF8EE', opacite: 0.6 },
  nuit: { couleur: '#C9CCDD', opacite: 0.4 },
};

function rampe(a: number, b: number, x: number): number {
  const u = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return u * u * (3 - 2 * u);
}

/** Opacité d'une volute selon son âge, de 0 (naissance) à 1 (fin). */
export function opaciteVolute(age: number): number {
  return rampe(0, 0.25, age) * (1 - rampe(0.6, 1, age));
}

/** Âge d'une volute à un instant, et nombre qui change sa forme à chaque naissance. */
export function voluteA(temps: number, rang: number): { age: number; graine: number } {
  const vies = temps / VIE_VOLUTE + rang / VOLUTES;
  const vie = Math.floor(vies);
  // Suite du nombre d'or : des formes toujours différentes, sans hasard.
  return { age: vies - vie, graine: ((vie * VOLUTES + rang) * 0.618034) % 1 };
}

/** Centre de la surface du café : l'origine de l'objet est sur l'axe du mug. */
export function positionCafe(piece: Piece): Vector3 | null {
  const mug = piece.cliquables.find((c) => c.cle === SECTION_VAPEUR);
  if (!mug) return null;
  const position = mug.racine.getWorldPosition(new Vector3());
  position.y += HAUTEUR_CAFE;
  return position;
}

const SOMMETS = /* glsl */ `
varying vec2 vPlace;
void main() {
  vPlace = vec2(uv.x * 2.0 - 1.0, uv.y);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const FRAGMENTS = /* glsl */ `
varying vec2 vPlace;
uniform vec3 uCouleur;
uniform float uOpacite;
uniform float uTemps;
uniform vec3 uAges;
uniform vec3 uOpacites;
uniform vec3 uGraines;

// Un filet qui ondule de plus en plus large en montant, d'autant plus flou qu'il est haut.
float filet(vec2 p, float depart, float graine, float finesse) {
  float phase = 6.2832 * graine;
  float centre = depart * (1.0 - 0.4 * p.y)
    + (0.05 + 0.24 * p.y) * sin(5.0 * p.y - 1.1 * uTemps + phase)
    + 0.10 * p.y * sin(11.0 * p.y - 1.7 * uTemps + 2.0 * phase);
  float ecart = (p.x - centre) / (finesse * mix(0.6, 2.0, p.y));
  return exp(-ecart * ecart);
}

float volute(vec2 p, float age, float graine) {
  // La volute part du café, monte, puis s'en détache.
  float tete = 1.6 * age;
  float corps = (1.0 - smoothstep(tete - 0.5, tete, p.y))
    * smoothstep(tete - 1.3, tete - 0.7, p.y);
  float depart = 0.7 * (graine - 0.5);
  return corps * (0.75 * filet(p, depart, graine, 0.07)
    + 0.40 * filet(p, depart + 0.10, graine + 0.13, 0.15));
}

void main() {
  float reste = 1.0;
  for (int i = 0; i < 3; i++) {
    reste *= 1.0 - clamp(uOpacites[i] * volute(vPlace, uAges[i], uGraines[i]), 0.0, 1.0);
  }
  // Tous les bords du rectangle sont transparents.
  float bords = smoothstep(0.0, 0.12, vPlace.y) * (1.0 - smoothstep(0.65, 1.0, vPlace.y))
    * (1.0 - smoothstep(0.6, 1.0, abs(vPlace.x)));
  gl_FragColor = vec4(uCouleur, (1.0 - reste) * bords * uOpacite);
  #include <colorspace_fragment>
}`;

export class Vapeur {
  readonly objet: Mesh<PlaneGeometry, ShaderMaterial>;
  /** Avancement du fondu, de 0 (absente) à 1. */
  force = 0;
  private readonly uniformes = {
    uCouleur: { value: new Color() },
    uOpacite: { value: 0 },
    uTemps: { value: 0 },
    uAges: { value: new Vector3() },
    uOpacites: { value: new Vector3() },
    uGraines: { value: new Vector3() },
  };
  private opaciteMax = 0;
  private voulue = false;
  private precedent = 0;
  private naissance = 0;

  constructor(private readonly cafe: Vector3 | null) {
    const plan = new PlaneGeometry(LARGEUR_VAPEUR, HAUTEUR_VAPEUR);
    plan.translate(0, HAUTEUR_VAPEUR / 2, 0);
    this.objet = new Mesh(
      plan,
      new ShaderMaterial({
        uniforms: this.uniformes,
        vertexShader: SOMMETS,
        fragmentShader: FRAGMENTS,
        transparent: true,
        depthWrite: false,
      }),
    );
    if (cafe) this.objet.position.copy(cafe);
    this.objet.visible = false;
    this.objet.raycast = () => {};
    this.definirMode('jour');
  }

  definirMode(mode: Mode): void {
    const { couleur, opacite } = TEINTES[mode];
    this.uniformes.uCouleur.value.set(couleur);
    this.opaciteMax = opacite;
    this.uniformes.uOpacite.value = this.force * opacite;
  }

  /**
   * Place la vapeur à cet instant ; vrai tant qu'elle a besoin d'images. `voulue` : la caméra
   * est arrivée sur le mug. `immediat` : le visiteur a demandé moins d'animations.
   */
  avancer(
    maintenant: number,
    camera: PerspectiveCamera,
    voulue: boolean,
    immediat: boolean,
  ): boolean {
    if (!this.cafe || immediat) {
      this.voulue = false;
      this.force = 0;
      this.objet.visible = false;
      return false;
    }
    // Le fondu avance dans le sens demandé à l'image précédente.
    const duree = this.voulue ? APPARITION : -DISPARITION;
    this.force = Math.min(1, Math.max(0, this.force + (maintenant - this.precedent) / duree));
    if (voulue && !this.voulue && this.force === 0) this.naissance = maintenant;
    this.voulue = voulue;
    this.precedent = maintenant;
    this.objet.visible = this.force > 0;
    if (this.objet.visible) this.dessiner(maintenant - this.naissance, camera);
    return voulue || this.objet.visible;
  }

  private dessiner(temps: number, camera: PerspectiveCamera): void {
    const { uOpacite, uTemps, uAges, uOpacites, uGraines } = this.uniformes;
    uOpacite.value = this.force * this.opaciteMax;
    uTemps.value = temps;
    for (let i = 0; i < VOLUTES; i++) {
      const { age, graine } = voluteA(temps, i);
      uAges.value.setComponent(i, age);
      uOpacites.value.setComponent(i, opaciteVolute(age));
      uGraines.value.setComponent(i, graine);
    }
    // Le rectangle reste debout et se tourne vers la caméra.
    const { x, z } = this.objet.position;
    this.objet.rotation.y = Math.atan2(camera.position.x - x, camera.position.z - z);
  }

  liberer(): void {
    this.objet.geometry.dispose();
    this.objet.material.dispose();
  }
}
