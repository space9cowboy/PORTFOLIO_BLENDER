import { addAfterEffect, useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import {
  Color,
  DirectionalLight,
  Mesh,
  type Object3D,
  PerspectiveCamera,
  PMREMGenerator,
  Vector3,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { useStudio } from '../contexte';
import { mesures } from '../debug';
import type { Etat } from '../etat';
import { estCleSection } from '../i18n/types';
import { placeLibre } from '../mise-en-page';
import { RAYON_DOIGT, RAYON_SOURIS, SEUIL_GLISSEMENT, Selecteur } from './clic';
import { essaiClics, pointCliquable, zoneVisible } from './controle';
import { coinsDesMaillages, estDansUnBug, lirePiece, type Cliquable } from './lecture';
import { Regie, type Visee } from './regie';
import { allumer, eteindre } from './surbrillance';
import { DIRECTION_SOLEIL, LUMIERE } from './lumiere';
import { appliquer, positionCamera } from './vues';

/** Sections sans caméra : elles agissent sur place (règle 23). */
const ACTIONS_SUR_PLACE: Record<string, (etat: Etat) => void> = {
  lamp: (e) => e.basculerNuit(),
};

function maintenant(): number {
  return performance.now() / 1000;
}

function mouvementReduit(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function viseeDe(section: string | null): Visee {
  return section ? { type: 'section', cle: section } : { type: 'ensemble' };
}

export function Studio({ racine }: { racine: Object3D }) {
  const { etat, navigation, debug } = useStudio();
  const gl = useThree((s) => s.gl);
  const scene = useThree((s) => s.scene);
  const camera = useThree((s) => s.camera) as PerspectiveCamera;
  const invalidate = useThree((s) => s.invalidate);
  const get = useThree((s) => s.get);
  const soleil = useRef<DirectionalLight>(null);

  // Lecture de la pièce, une seule fois.
  const { piece, regie, selecteur, centre } = useMemo(() => {
    racine.traverse((o) => {
      const m = o as Mesh;
      if (!m.isMesh) return;
      m.castShadow = true;
      m.receiveShadow = true;
      // Les bugs ne répondent pas en P01 : le rayon les traverse.
      if (estDansUnBug(m)) m.raycast = () => {};
    });
    const piece = lirePiece(racine);
    const coins = coinsDesMaillages(racine);
    const centre = coins.reduce((s, p) => s.add(p), new Vector3()).divideScalar(coins.length);
    const regie = new Regie(piece, coins);
    regie.viser(viseeDe(etat.getState().section), maintenant(), true);
    return { piece, regie, selecteur: new Selecteur(racine, piece.cliquables), centre };
  }, [racine, etat]);

  // Environnement de reflets généré sur place (sans lui, le chrome sort noir).
  useEffect(() => {
    const pmrem = new PMREMGenerator(gl);
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = env;
    pmrem.dispose();
    return () => {
      scene.environment = null;
      env.dispose();
    };
  }, [gl, scene]);

  // Soleil : cible au centre de la pièce, ombres calculées une seule fois.
  useEffect(() => {
    const s = soleil.current;
    if (!s) return;
    s.position.copy(centre).addScaledVector(DIRECTION_SOLEIL, 8);
    s.target.position.copy(centre);
    scene.add(s.target);
    s.target.updateMatrixWorld();
    const ombre = s.shadow.camera;
    ombre.left = -3.6;
    ombre.right = 3.6;
    ombre.top = 3.6;
    ombre.bottom = -3.6;
    ombre.near = 2;
    ombre.far = 16;
    ombre.updateProjectionMatrix();
    gl.shadowMap.autoUpdate = false;
    gl.shadowMap.needsUpdate = true;
    invalidate();
    return () => {
      scene.remove(s.target);
    };
  }, [centre, gl, scene, invalidate]);

  // Jour et nuit.
  const nuitInitiale = etat.getState().nuit;
  const appliquerLumiere = useRef((nuit: boolean) => {
    const l = nuit ? LUMIERE.nuit : LUMIERE.jour;
    scene.background = new Color(l.fond);
    scene.environmentIntensity = l.reflets;
    if (soleil.current) soleil.current.intensity = l.intensiteSoleil;
    const amb = scene.getObjectByName('studio_ambiance') as unknown as {
      color: Color;
      groundColor: Color;
      intensity: number;
    } | null;
    if (amb) {
      amb.color.set(l.ciel);
      amb.groundColor.set(l.sol);
      amb.intensity = l.intensiteAmbiance;
    }
  });

  // Changements d'état : section visée, jour et nuit.
  useEffect(() => {
    appliquerLumiere.current(etat.getState().nuit);
    gl.shadowMap.needsUpdate = true;
    invalidate();
    return etat.subscribe((e, avant) => {
      if (e.section !== avant.section) {
        regie.viser(viseeDe(e.section), maintenant(), mouvementReduit());
        if (e.section) {
          eteindre();
          e.definirSurvol(null);
        }
        e.definirMouvementFini(false);
        invalidate();
      }
      if (e.nuit !== avant.nuit) {
        appliquerLumiere.current(e.nuit);
        invalidate();
      }
    });
  }, [etat, regie, gl, invalidate]);

  // Caméra : une seule, en perspective, déplacée par la régie.
  useFrame(() => {
    const { width, height } = get().size;
    const { vue, fini } = regie.avancer(maintenant(), width, height);
    appliquer(camera, vue, width, height);
    if (!fini) invalidate();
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
    let survolPrevu = false;
    let dernier = { x: 0, y: 0 };

    const local = (ev: PointerEvent | WheelEvent) => {
      const r = el.getBoundingClientRect();
      return { x: ev.clientX - r.left, y: ev.clientY - r.top };
    };
    const enEnsemble = () => regie.visee.type === 'ensemble';
    const choisir = (x: number, y: number, rayon: number) => {
      const { width, height } = get().size;
      return selecteur.choisirAuPoint(camera, x, y, width, height, rayon);
    };
    const curseur = () => {
      el.style.cursor = survole ? 'pointer' : enEnsemble() ? 'grab' : 'default';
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

    const activer = (c: Cliquable) => {
      const e = etat.getState();
      if (piece.vues.has(c.cle) && estCleSection(c.cle)) {
        navigation.allerA(c.cle);
        return;
      }
      ACTIONS_SUR_PLACE[c.cle]?.(e);
    };

    const appui = (ev: PointerEvent) => {
      if (ev.button !== 0 && ev.pointerType === 'mouse') return;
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
            changerSurvol(choisir(dernier.x, dernier.y, RAYON_SOURIS), dernier.x, dernier.y);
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
        const rayon = depart.type === 'mouse' ? RAYON_SOURIS : RAYON_DOIGT;
        const c = choisir(p.x, p.y, rayon);
        if (c) activer(c);
      }
      if (pointeurs.size === 0) depart = null;
    };

    const annule = (ev: PointerEvent) => {
      pointeurs.delete(ev.pointerId);
      depart = null;
    };

    const sortie = () => {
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
    el.addEventListener('pointercancel', annule);
    el.addEventListener('pointerleave', sortie);
    el.addEventListener('wheel', molette, { passive: false });
    curseur();
    return () => {
      el.removeEventListener('pointerdown', appui);
      el.removeEventListener('pointermove', deplacement);
      el.removeEventListener('pointerup', relache);
      el.removeEventListener('pointercancel', annule);
      el.removeEventListener('pointerleave', sortie);
      el.removeEventListener('wheel', molette);
      eteindre();
    };
  }, [gl, get, camera, etat, navigation, piece, regie, selecteur, invalidate]);

  // Mode de contrôle : `window.__studio` n'existe qu'avec `?debug=1`.
  useEffect(() => {
    if (!debug) return;
    const contexte = () => {
      const { width, height } = get().size;
      return {
        piece,
        selecteur,
        camera,
        largeur: width,
        hauteur: height,
        cadre: placeLibre(width, height, regie.visee.type === 'section'),
      };
    };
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
        Object.fromEntries(cles.map((k) => [k, pointCliquable(contexte(), k, rayon)])),
      zone: (cle: string) => zoneVisible(contexte(), cle),
      essaiClics: (rayon: number) => cles.map((k) => essaiClics(contexte(), k, rayon)),
      rayons: { souris: RAYON_SOURIS, doigt: RAYON_DOIGT },
      positionVue: () => positionCamera(regie.avancer(maintenant(), 1, 1).vue).toArray(),
      appels: () => {
        gl.info.autoReset = false;
        gl.info.reset();
        gl.render(scene, camera);
        const sans = { ...gl.info.render };
        gl.info.reset();
        gl.shadowMap.needsUpdate = true;
        gl.render(scene, camera);
        const avec = { ...gl.info.render };
        gl.info.autoReset = true;
        return {
          appels: sans.calls,
          triangles: sans.triangles,
          appelsAvecOmbres: avec.calls,
          trianglesAvecOmbres: avec.triangles,
        };
      },
    };
    (window as unknown as { __studio?: typeof studio }).__studio = studio;
    return () => {
      delete (window as unknown as { __studio?: typeof studio }).__studio;
    };
  }, [debug, get, piece, selecteur, camera, regie, etat, gl, scene]);

  return (
    <>
      <primitive object={racine} />
      <directionalLight
        ref={soleil}
        color={LUMIERE.jour.soleil}
        intensity={nuitInitiale ? LUMIERE.nuit.intensiteSoleil : LUMIERE.jour.intensiteSoleil}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-bias={-0.0004}
        shadow-normalBias={0.02}
      />
      <hemisphereLight
        name="studio_ambiance"
        args={[LUMIERE.jour.ciel, LUMIERE.jour.sol, LUMIERE.jour.intensiteAmbiance]}
      />
    </>
  );
}
