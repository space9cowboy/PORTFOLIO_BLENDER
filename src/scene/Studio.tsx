import { addAfterEffect, useFrame, useThree } from '@react-three/fiber';
import { useCallback, useEffect, useMemo, useRef } from 'react';
import {
  Color,
  type Mesh,
  type Object3D,
  type PerspectiveCamera,
  PMREMGenerator,
  type Texture,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { useStudio } from '../contexte';
import { mesures } from '../debug';
import type { Etat } from '../etat';
import { estCleSection } from '../i18n/types';
import { placeLibre } from '../mise-en-page';
import { Animations } from './animations';
import { accelererRayons } from './blocs';
import { Bugs, ZONE_DOIGT, ZONE_SOURIS } from './bugs';
import { Reveil } from './cadence';
import { RAYON_DOIGT, RAYON_SOURIS, SEUIL_GLISSEMENT, Selecteur } from './clic';
import { disque, essaiClics, pointCliquable, zoneVisible } from './controle';
import { coinsDesMaillages, lirePiece, type Cliquable } from './lecture';
import { eclairerSousLesPages } from './pages';
import { Regie, type Visee } from './regie';
import { Surfaces } from './surfaces';
import { allumer, eteindre, rafraichir } from './surbrillance';
import { positionCafe, SECTION_VAPEUR, Vapeur } from './vapeur';
import { Horloge } from './horloge';
import { chargerCarte, ECLAIRAGE, Eclairage, type Mode } from './eclairage';
import { appliquer, positionCamera } from './vues';

/**
 * Repos de la vue avant de mesurer les surfaces (le temps que les objets d'une section aient
 * fini de bouger), puis pause entre deux objets, en millisecondes.
 */
const REPOS_ENSEMBLE = 150;
const REPOS_SECTION = 3000;
const PAUSE_PREPARATION = 16;

/** Sections sans caméra : elles agissent sur place (règle 23). */
const ACTIONS_SUR_PLACE: Record<string, (etat: Etat) => void> = {
  lamp: (e) => e.basculerNuit(),
};

const MOINS_D_ANIMATIONS = window.matchMedia('(prefers-reduced-motion: reduce)');

function maintenant(): number {
  return performance.now() / 1000;
}

function mouvementReduit(): boolean {
  return MOINS_D_ANIMATIONS.matches;
}

/** Un clic à la souris vise plus juste qu'un doigt. */
function toleranceDe(souris: boolean): { rayon: number; zone: number } {
  return souris
    ? { rayon: RAYON_SOURIS, zone: ZONE_SOURIS }
    : { rayon: RAYON_DOIGT, zone: ZONE_DOIGT };
}

function viseeDe(section: string | null): Visee {
  return section ? { type: 'section', cle: section } : { type: 'ensemble' };
}

export function Studio({ racine, carteJour }: { racine: Object3D; carteJour: Texture }) {
  const { etat, navigation, lecteur, debug } = useStudio();
  const gl = useThree((s) => s.gl);
  const scene = useThree((s) => s.scene);
  const camera = useThree((s) => s.camera) as PerspectiveCamera;
  const invalidate = useThree((s) => s.invalidate);
  const get = useThree((s) => s.get);
  const cartes = useRef<Partial<Record<Mode, Texture>>>({});

  // Lecture de la pièce, une seule fois.
  const { piece, regie, selecteur, surfaces, eclairage, animations, bugs, vapeur } = useMemo(() => {
    accelererRayons(racine);
    eclairerSousLesPages(racine);
    const piece = lirePiece(racine);
    const coins = coinsDesMaillages(racine);
    const regie = new Regie(piece, coins);
    regie.viser(viseeDe(etat.getState().section), maintenant(), true);
    return {
      piece,
      regie,
      selecteur: new Selecteur(racine, piece.cliquables),
      surfaces: new Surfaces(),
      eclairage: new Eclairage(racine),
      animations: new Animations(racine, piece),
      bugs: new Bugs(piece.bugs),
      vapeur: new Vapeur(positionCafe(piece)),
    };
  }, [racine, etat]);

  // Images demandées pour les bugs et la vapeur seulement.
  const reveil = useMemo(() => new Reveil(() => invalidate()), [invalidate]);
  useEffect(() => () => reveil.annuler(), [reveil]);

  useEffect(() => () => vapeur.liberer(), [vapeur]);

  // Horloge du mur : une image par seconde, aucune quand l'onglet est caché.
  const horloge = useMemo(() => new Horloge(racine, () => invalidate()), [racine, invalidate]);
  useEffect(() => {
    document.addEventListener('visibilitychange', horloge.suivreOnglet);
    horloge.suivreOnglet();
    return () => {
      document.removeEventListener('visibilitychange', horloge.suivreOnglet);
      horloge.annuler();
    };
  }, [horloge]);

  useEffect(() => {
    etat.getState().definirBugsTotal(bugs.liste.length);
  }, [etat, bugs]);

  // Le disque suit la musique, d'où qu'elle soit lancée ou coupée.
  const suivreMusique = useCallback(() => {
    const { joue, attente } = lecteur.magasin.getState();
    animations.definirMusique(joue && !attente, maintenant(), mouvementReduit());
    invalidate();
  }, [lecteur, animations, invalidate]);
  useEffect(() => {
    suivreMusique();
    return lecteur.magasin.subscribe((e, avant) => {
      if (e.joue !== avant.joue || e.attente !== avant.attente) suivreMusique();
    });
  }, [lecteur, suivreMusique]);

  // Le visiteur change d'avis sur les animations pendant sa visite.
  useEffect(() => {
    const changement = () => {
      const { ouverte } = animations;
      if (mouvementReduit() && ouverte) {
        animations.fermer(maintenant(), true);
        animations.ouvrir(ouverte, maintenant(), true);
      }
      suivreMusique();
    };
    MOINS_D_ANIMATIONS.addEventListener('change', changement);
    return () => MOINS_D_ANIMATIONS.removeEventListener('change', changement);
  }, [animations, suivreMusique]);

  // Environnement de reflets généré sur place, pour le métal seulement.
  useEffect(() => {
    const pmrem = new PMREMGenerator(gl);
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    eclairage.definirReflets(env);
    pmrem.dispose();
    invalidate();
    return () => {
      eclairage.definirReflets(null);
      env.dispose();
    };
  }, [gl, eclairage, invalidate]);

  // Jour et nuit : la carte de lumière, les émissions, les reflets et le fond changent.
  const appliquerMode = useCallback(
    (nuit: boolean) => {
      const mode: Mode = nuit ? 'nuit' : 'jour';
      const carte = cartes.current[mode];
      if (!carte) return;
      eclairage.appliquer(mode, carte);
      vapeur.definirMode(mode);
      rafraichir();
      scene.background = new Color(ECLAIRAGE[mode].fond);
      invalidate();
    },
    [eclairage, vapeur, scene, invalidate],
  );

  // Carte de nuit : demandée juste après le premier affichage de la pièce. Après un échec,
  // une nouvelle demande du visiteur relance le téléchargement.
  useEffect(() => {
    let arrete = false;
    let enCours = false;
    const charger = () => {
      if (enCours || arrete || cartes.current.nuit) return;
      enCours = true;
      chargerCarte('nuit')
        .then((carte) => {
          if (arrete) return carte.dispose();
          gl.initTexture(carte); // envoyée d'avance : la bascule sera immédiate
          cartes.current.nuit = carte;
          etat.getState().definirNuitPrete();
        })
        .catch((erreur: unknown) => console.warn('Carte de nuit non chargée :', erreur))
        .finally(() => {
          enCours = false;
        });
    };
    let affichee = false;
    const finPremierAffichage = addAfterEffect(() => {
      if (affichee || gl.info.render.calls === 0) return;
      affichee = true;
      performance.mark('piece-affichee');
      setTimeout(charger, 0);
    });
    const finDemande = etat.subscribe((e, avant) => {
      if (affichee && e.nuitDemandee && !avant.nuitDemandee) charger();
    });
    return () => {
      arrete = true;
      finPremierAffichage();
      finDemande();
    };
  }, [etat, gl]);

  // Surfaces des objets à l'écran : mesurées d'avance dès que la vue est au repos, un objet à
  // la fois, pour que le premier clic n'attende pas.
  const champ = useCallback(() => {
    const { width: largeur, height: hauteur } = get().size;
    const cadre = placeLibre(largeur, hauteur, regie.visee.type === 'section');
    return { piece, selecteur, camera, largeur, hauteur, cadre };
  }, [get, piece, selecteur, camera, regie]);
  const preparation = useRef<{ vue: string; minuterie?: ReturnType<typeof setTimeout> }>({
    vue: '',
  });
  const preparerSurfaces = useCallback(() => {
    const p = preparation.current;
    const vue = [...camera.matrixWorld.elements, ...camera.projectionMatrix.elements].join(' ');
    if (vue === p.vue) return;
    p.vue = vue;
    clearTimeout(p.minuterie);
    const etape = () => {
      if (surfaces.preparer(champ())) p.minuterie = setTimeout(etape, PAUSE_PREPARATION);
    };
    const section = regie.visee.type === 'section';
    p.minuterie = setTimeout(etape, section ? REPOS_SECTION : REPOS_ENSEMBLE);
  }, [camera, surfaces, champ, regie]);
  useEffect(() => {
    const p = preparation.current;
    return () => clearTimeout(p.minuterie);
  }, []);

  // Changements d'état : section visée, jour et nuit.
  useEffect(() => {
    cartes.current.jour = carteJour;
    appliquerMode(etat.getState().nuit);
    return etat.subscribe((e, avant) => {
      if (e.section !== avant.section) {
        // Les objets rentrent pendant que la caméra part ; les suivants attendront son arrivée.
        animations.fermer(maintenant(), mouvementReduit());
        regie.viser(viseeDe(e.section), maintenant(), mouvementReduit());
        if (e.section) {
          eteindre();
          e.definirSurvol(null);
        }
        e.definirMouvementFini(false);
        invalidate();
      }
      if (e.nuit !== avant.nuit) {
        appliquerMode(e.nuit);
      }
    });
  }, [etat, regie, animations, carteJour, appliquerMode, invalidate]);

  // Caméra (une seule, en perspective, déplacée par la régie), objets animés, bugs, vapeur et
  // horloge.
  // Une image n'en demande une autre que si quelque chose bouge encore.
  useFrame(() => {
    const t = maintenant();
    const { width, height } = get().size;
    const { vue, fini } = regie.avancer(t, width, height);
    appliquer(camera, vue, width, height);
    if (fini && regie.visee.type === 'section') {
      animations.ouvrir(regie.visee.cle, t, mouvementReduit());
    }
    if (fini) preparerSurfaces();
    horloge.avancer();
    const bouge = animations.avancer(t);
    const { vif, attente } = bugs.avancer(t, mouvementReduit());
    const surLeMug = regie.visee.type === 'section' && regie.visee.cle === SECTION_VAPEUR;
    const fume = vapeur.avancer(t, camera, fini && surLeMug, mouvementReduit());
    reveil.programmer(t, fume ? 0 : attente);
    if (!fini || bouge || vif) invalidate();
    const e = etat.getState();
    if (e.mouvementFini !== fini) e.definirMouvementFini(fini);
  });

  // Mode de contrôle : mesures lues juste après chaque rendu de la pièce.
  useEffect(() => {
    if (!debug) return;
    let n = 0;
    let debut = maintenant();
    return addAfterEffect(() => {
      const t = maintenant();
      const i = gl.info.render;
      n += 1;
      const duree = t - debut;
      const ips = duree >= 0.5 ? Math.round(n / duree) : mesures.getState().ips;
      if (duree >= 0.5) {
        n = 0;
        debut = t;
      }
      mesures.setState({
        ips,
        appels: i.calls,
        triangles: i.triangles,
        vue: regie.visee.type === 'ensemble' ? 'ensemble' : regie.visee.cle,
        images: i.frame,
      });
    });
  }, [debug, gl, regie]);

  // Clic, glissement, molette, pincement et survol : un seul lancer de rayons sur la pièce.
  useEffect(() => {
    const el = gl.domElement;
    const pointeurs = new Map<number, { x: number; y: number }>();
    let depart: { x: number; y: number; id: number; type: string } | null = null;
    let glisse = false;
    let ecart = 0;
    let survole: Cliquable | null = null;
    let surUnBug = false;
    let survolPrevu = false;
    let dernier = { x: 0, y: 0 };
    /** Section activée par le geste en cours, tant qu'il n'est pas fini. */
    let activee: string | null = null;

    const local = (ev: PointerEvent | WheelEvent) => {
      const r = el.getBoundingClientRect();
      return { x: ev.clientX - r.left, y: ev.clientY - r.top };
    };
    const enEnsemble = () => regie.visee.type === 'ensemble';
    /** Ce qu'un clic à ce point atteint : un bug d'abord, sinon une section. */
    const choisir = (x: number, y: number, souris: boolean) => {
      const { width: largeur, height: hauteur } = get().size;
      const { rayon, zone } = toleranceDe(souris);
      const bug = bugs.choisir({ selecteur, camera, largeur, hauteur }, x, y, zone, rayon);
      if (bug) return { bug, section: null };
      const surface = surfaces.lire(champ(), regie.enMouvement);
      return {
        bug,
        section: selecteur.choisirAuPoint(camera, x, y, largeur, hauteur, rayon, surface),
      };
    };
    const curseur = () => {
      el.style.cursor = survole || surUnBug ? 'pointer' : enEnsemble() ? 'grab' : 'default';
    };
    const changerSurvol = (c: Cliquable | null, x: number, y: number) => {
      if (c !== survole) {
        eteindre();
        if (c) allumer(c.racine);
        survole = c;
        invalidate();
      }
      etat.getState().definirSurvol(c ? { cle: c.cle, x, y } : null);
      curseur();
    };
    const survoler = (x: number, y: number) => {
      const { bug, section } = choisir(x, y, true);
      surUnBug = bug !== null;
      changerSurvol(section, x, y);
    };

    const activer = (c: Cliquable) => {
      const e = etat.getState();
      activee = c.cle;
      lecteur.ouvrirParClic(c.cle);
      if (e.section === c.cle) {
        animations.rejouer(c.cle, maintenant(), mouvementReduit());
        invalidate();
        return;
      }
      if (piece.vues.has(c.cle) && estCleSection(c.cle)) {
        navigation.allerA(c.cle);
        return;
      }
      ACTIONS_SUR_PLACE[c.cle]?.(e);
    };

    const appui = (ev: PointerEvent) => {
      if (ev.button !== 0 && ev.pointerType === 'mouse') return;
      activee = null;
      el.setPointerCapture(ev.pointerId);
      const p = local(ev);
      pointeurs.set(ev.pointerId, p);
      if (pointeurs.size === 1) {
        depart = { ...p, id: ev.pointerId, type: ev.pointerType };
        glisse = false;
      } else {
        depart = null;
        const [a, b] = [...pointeurs.values()];
        if (a && b) ecart = Math.hypot(a.x - b.x, a.y - b.y);
      }
    };

    const deplacement = (ev: PointerEvent) => {
      const p = local(ev);
      const precedent = pointeurs.get(ev.pointerId);
      if (precedent) {
        pointeurs.set(ev.pointerId, p);
        if (pointeurs.size === 2 && enEnsemble()) {
          const [a, b] = [...pointeurs.values()];
          if (a && b) {
            const d = Math.hypot(a.x - b.x, a.y - b.y);
            if (ecart > 0) regie.zoomer(d / ecart);
            ecart = d;
            invalidate();
          }
          return;
        }
        if (depart && depart.id === ev.pointerId) {
          if (!glisse && Math.hypot(p.x - depart.x, p.y - depart.y) >= SEUIL_GLISSEMENT) {
            glisse = true;
          }
          if (glisse && enEnsemble()) {
            regie.tourner(-(p.x - precedent.x) * 0.15);
            invalidate();
          }
        }
      }
      if (ev.pointerType === 'mouse' && pointeurs.size === 0) {
        dernier = p;
        if (!survolPrevu) {
          survolPrevu = true;
          requestAnimationFrame(() => {
            survolPrevu = false;
            survoler(dernier.x, dernier.y);
          });
        }
      }
    };

    const relache = (ev: PointerEvent) => {
      const p = local(ev);
      const etaitSeul = pointeurs.size === 1;
      pointeurs.delete(ev.pointerId);
      if (el.hasPointerCapture(ev.pointerId)) el.releasePointerCapture(ev.pointerId);
      if (etaitSeul && depart && depart.id === ev.pointerId && !glisse) {
        const souris = depart.type === 'mouse';
        const { bug, section } = choisir(p.x, p.y, souris);
        if (bug && bugs.attraper(bug, maintenant(), mouvementReduit())) {
          etat.getState().attraperBug(bug.numero);
          if (souris) survoler(p.x, p.y);
          invalidate();
        } else if (section) activer(section);
      }
      if (pointeurs.size === 0) depart = null;
    };

    // Safari peut refuser un son lancé par `pointerup` : `touchend` et `click`, qui le suivent
    // dans le même geste, le demandent de nouveau. Si la musique joue déjà, rien ne change.
    const finDuGeste = () => {
      if (activee) lecteur.ouvrirParClic(activee);
      activee = null;
    };

    const annule = (ev: PointerEvent) => {
      pointeurs.delete(ev.pointerId);
      depart = null;
    };

    const sortie = () => {
      surUnBug = false;
      if (pointeurs.size === 0) changerSurvol(null, 0, 0);
    };

    const molette = (ev: WheelEvent) => {
      if (!enEnsemble()) return;
      ev.preventDefault();
      regie.zoomer(Math.exp(-ev.deltaY * 0.0015));
      invalidate();
    };

    el.addEventListener('pointerdown', appui);
    el.addEventListener('pointermove', deplacement);
    el.addEventListener('pointerup', relache);
    el.addEventListener('touchend', finDuGeste);
    el.addEventListener('click', finDuGeste);
    el.addEventListener('pointercancel', annule);
    el.addEventListener('pointerleave', sortie);
    el.addEventListener('wheel', molette, { passive: false });
    curseur();
    return () => {
      el.removeEventListener('pointerdown', appui);
      el.removeEventListener('pointermove', deplacement);
      el.removeEventListener('pointerup', relache);
      el.removeEventListener('touchend', finDuGeste);
      el.removeEventListener('click', finDuGeste);
      el.removeEventListener('pointercancel', annule);
      el.removeEventListener('pointerleave', sortie);
      el.removeEventListener('wheel', molette);
      eteindre();
    };
  }, [
    gl,
    get,
    camera,
    etat,
    navigation,
    lecteur,
    piece,
    regie,
    selecteur,
    surfaces,
    animations,
    bugs,
    champ,
    invalidate,
  ]);

  // Mode de contrôle : `window.__studio` n'existe qu'avec `?debug=1`.
  useEffect(() => {
    if (!debug) return;
    const contexte = (rayon = 0) => {
      const c = champ();
      // Un peu plus large que la vraie zone : le bug peut avancer avant que le test ne clique.
      const zone = toleranceDe(rayon < RAYON_DOIGT).zone + 10;
      return {
        ...c,
        surfaces,
        bugAuPoint: (x: number, y: number) => bugs.choisir(c, x, y, zone, rayon) !== null,
      };
    };
    let rendusDeControle = 0;
    const cles = [...new Set(piece.cliquables.map((c) => c.cle))];
    const studio = {
      etat: () => {
        const e = etat.getState();
        return { section: e.section, langue: e.langue, nuit: e.nuit, chargement: e.chargement };
      },
      camera: () => ({
        position: camera.position.toArray(),
        champ: camera.fov,
        proportion: camera.aspect,
        visee: regie.visee,
        rotation: regie.rotation,
        zoom: regie.zoom,
      }),
      mouvementFini: () => !regie.enMouvement && etat.getState().mouvementFini,
      cliquables: () =>
        piece.cliquables.map((c) => ({ section: c.section, cle: c.cle, taille: c.taille })),
      vues: () => [...piece.vues.keys()],
      reculs: () => {
        const { width, height } = get().size;
        const cadre = placeLibre(width, height, true);
        return Object.fromEntries(
          [...piece.vues.keys()].map((k) => [k, regie.recul(k, cadre.largeur, cadre.hauteur)]),
        );
      },
      points: (rayon: number) =>
        Object.fromEntries(cles.map((k) => [k, pointCliquable(contexte(rayon), k, rayon)])),
      point: (cle: string, rayon: number) => pointCliquable(contexte(rayon), cle, rayon),
      zone: (cle: string) => zoneVisible(contexte(), cle),
      essaiClics: (rayon: number) =>
        cles.map((k) => essaiClics({ ...champ(), surfaces }, k, rayon)),
      rayons: { souris: RAYON_SOURIS, doigt: RAYON_DOIGT },
      positionVue: () => positionCamera(regie.avancer(maintenant(), 1, 1).vue).toArray(),
      carte: () => {
        let nom = '';
        racine.traverse((o) => {
          const m = (o as Mesh).material;
          if (m && 'lightMap' in m) nom ||= (m.lightMap as Texture | null)?.name ?? '';
        });
        return nom;
      },
      /** Mouvements en cours, hors caméra et bugs. */
      mouvements: () =>
        animations.objets
          .filter((a) => a.mouvement.genre !== 'fixe')
          .map((a) => ({ nom: a.objet.name, type: a.type, cle: a.cle })),
      /** Pose des objets animés d'une section, et leur repos. */
      poses: (cle: string) =>
        animations.objets
          .filter((a) => a.cle === cle)
          .map((a) => ({
            nom: a.objet.name,
            type: a.type,
            position: a.objet.position.toArray(),
            rotation: a.objet.quaternion.toArray(),
            triangles:
              a.type === 'ecriture'
                ? (a.objet as Mesh).geometry.drawRange.count / 3
                : a.repos.triangles,
            deformation: a.deformation,
            repos: {
              position: a.repos.position.toArray(),
              rotation: a.repos.quaternion.toArray(),
              triangles: a.repos.triangles,
              course: a.repos.course,
            },
          })),
      bugs: () => {
        const ecran = champ();
        return bugs.liste.map((b) => ({
          numero: b.numero,
          visible: bugs.visible(ecran, b),
          attrape: b.attrape !== null,
          marche: b.marche,
          position: b.objet.position.toArray(),
          ...bugs.centre(ecran, b),
        }));
      },
      /** Part des 36 points d'un disque autour du centre d'un bug où un clic l'attrape. */
      essaiBug: (numero: number, rayonDisque: number, rayon: number) => {
        const ecran = champ();
        const bug = bugs.liste.find((b) => b.numero === numero);
        if (!bug) return 0;
        const { x, y } = bugs.centre(ecran, bug);
        const { zone } = toleranceDe(rayon < RAYON_DOIGT);
        const points = disque(x, y, rayonDisque);
        return (
          points.filter(([px, py]) => bugs.choisir(ecran, px, py, zone, rayon) === bug).length /
          points.length
        );
      },
      /** Avancement du fondu de la vapeur, de 0 (absente) à 1. */
      vapeur: () => (vapeur.objet.visible ? vapeur.force : 0),
      /** Angle affiché par chaque aiguille de l'horloge, en degrés à partir de midi. */
      aiguilles: () => horloge.angles(),
      compteur: () => ({
        attrapes: etat.getState().bugsAttrapes.length,
        total: etat.getState().bugsTotal,
      }),
      /** Images rendues par le site, sans celles du mode de contrôle. */
      images: () => gl.info.render.frame - rendusDeControle,
      appels: () => {
        rendusDeControle++;
        gl.render(scene, camera);
        return { appels: gl.info.render.calls, triangles: gl.info.render.triangles };
      },
    };
    (window as unknown as { __studio?: typeof studio }).__studio = studio;
    return () => {
      delete (window as unknown as { __studio?: typeof studio }).__studio;
    };
  }, [
    debug,
    piece,
    racine,
    surfaces,
    camera,
    champ,
    get,
    regie,
    animations,
    bugs,
    vapeur,
    horloge,
    etat,
    gl,
    scene,
  ]);

  return (
    <>
      <primitive object={racine} />
      <primitive object={vapeur.objet} />
    </>
  );
}
