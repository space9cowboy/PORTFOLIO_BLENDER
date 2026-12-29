import { create } from 'zustand';
import type { CleSection } from '../i18n/types';
import { CATALOGUE, morceauDe, voisin } from './catalogue';

/** Section dont l'ouverture par un clic lance la musique. */
const SECTION_MUSIQUE: CleSection = 'music';
const VOLUME = 0.4;

export interface EtatLecteur {
  /** Identifiant du morceau choisi. */
  morceau: string;
  /** Vrai si le morceau est lancé, même s'il attend encore ses données. */
  joue: boolean;
  /** Vrai s'il est lancé mais que rien ne sort encore : téléchargement en cours. */
  attente: boolean;
  /** Vrai de la première lecture jusqu'à Stop : l'en-tête montre alors son bouton. */
  actif: boolean;
  erreur: boolean;
  /** Position dans le morceau, en secondes. */
  temps: number;
}

/**
 * Lecteur de musique, hors de React : l'interface et la 3D le commandent et lisent `magasin`.
 * L'état suit l'élément audio, jamais l'inverse : si le système coupe le son, il le dit.
 */
export class Lecteur {
  readonly magasin = create<EtatLecteur>()(() => ({
    morceau: CATALOGUE[0].id,
    joue: false,
    attente: false,
    actif: false,
    erreur: false,
    temps: 0,
  }));
  /** Morceau dont l'élément audio porte le fichier ; aucun avant le premier lancement. */
  private charge: string | null = null;
  /** Position à rejoindre dès que le fichier est connu. */
  private depart = 0;
  /** Vrai si la musique jouait quand la page a été cachée. */
  private reprendre = false;

  constructor(private readonly audio: HTMLAudioElement) {
    audio.preload = 'none';
    audio.volume = VOLUME;
    for (const type of ['play', 'pause', 'waiting', 'timeupdate', 'seeked'] as const) {
      audio.addEventListener(type, () => this.suivre());
    }
    audio.addEventListener('playing', () => {
      this.suivre();
      if (!audio.paused) this.magasin.setState({ actif: true, erreur: false });
    });
    audio.addEventListener('loadedmetadata', () => {
      if (this.depart > 0) audio.currentTime = this.depart;
      this.depart = 0;
    });
    audio.addEventListener('ended', () => this.changer(voisin(this.etat.morceau, 1).id, true));
    audio.addEventListener('error', () => this.echouer());
    document.addEventListener('visibilitychange', () => this.surVisibilite());
  }

  private get etat(): EtatLecteur {
    return this.magasin.getState();
  }

  /** Lance le morceau choisi, ou le reprend où il en était ; s'il joue déjà, rien ne change. */
  lire(): void {
    const { audio } = this;
    this.reprendre = false;
    if (!audio.paused && !audio.error) return;
    const { morceau, temps } = this.etat;
    if (this.charge !== morceau || audio.error) {
      this.charge = morceau;
      this.depart = temps;
      audio.src = morceauDe(morceau).fichier; // relance aussi un téléchargement échoué
    }
    this.magasin.setState({ erreur: false });
    // Un refus du navigateur laisse le lecteur prêt ; un échec arrive par l'événement `error`.
    audio.play().catch(() => this.suivre());
    this.suivre();
  }

  pause(): void {
    this.reprendre = false;
    this.audio.pause();
    this.suivre();
  }

  basculer(): void {
    if (this.etat.joue) this.pause();
    else this.lire();
  }

  /** Arrête et revient au début ; l'en-tête n'a plus de bouton. */
  stop(): void {
    this.pause();
    this.allerA(0);
    this.magasin.setState({ actif: false, erreur: false });
  }

  /** Lance un morceau de la liste, depuis son début s'il n'était pas déjà choisi. */
  lancer(id: string): void {
    if (id === this.etat.morceau) this.lire();
    else this.changer(id, true);
  }

  /** Morceau voisin : il joue si la musique jouait, sinon il attend Lecture. */
  suivant(): void {
    this.changer(voisin(this.etat.morceau, 1).id, this.etat.joue);
  }

  precedent(): void {
    this.changer(voisin(this.etat.morceau, -1).id, this.etat.joue);
  }

  /** Va à une position du morceau, en secondes. */
  allerA(temps: number): void {
    const { audio } = this;
    if (this.charge === this.etat.morceau && audio.readyState >= 1) audio.currentTime = temps;
    else this.depart = temps;
    this.magasin.setState({ temps });
  }

  /** À appeler pendant le clic qui ouvre une section : celle de la musique la lance. */
  ouvrirParClic(cle: string): void {
    if (cle === SECTION_MUSIQUE) this.lire();
  }

  private changer(id: string, jouer: boolean): void {
    this.audio.pause();
    this.magasin.setState({ morceau: id, temps: 0, erreur: false });
    this.depart = 0;
    if (id !== this.charge) this.charge = null;
    else this.allerA(0);
    if (jouer) this.lire();
    else this.suivre();
  }

  /** Recopie l'état réel de l'élément audio. */
  private suivre(): void {
    const { audio } = this;
    if (audio.ended) return; // le morceau suivant part aussitôt
    const joue = !audio.paused && !audio.error;
    const attente = joue && audio.readyState < 3;
    const arrive = this.charge === this.etat.morceau && audio.readyState >= 1 && !this.depart;
    const temps = arrive ? audio.currentTime : this.etat.temps;
    this.magasin.setState({ joue, attente, temps });
  }

  private echouer(): void {
    this.audio.pause();
    this.suivre();
    this.magasin.setState({ erreur: true });
  }

  /** Page cachée : pause. Au retour, reprise seulement si la musique jouait. */
  private surVisibilite(): void {
    if (document.visibilityState === 'hidden') {
      if (!this.etat.joue) return;
      this.pause();
      this.reprendre = true;
    } else if (this.reprendre) this.lire();
  }
}
