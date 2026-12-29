import { type Mesh, type Object3D, Quaternion, Vector3 } from 'three';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  Animations,
  amorti,
  BALANCE_MAX,
  CORDES_MAX,
  DUREES,
  FICHE_AVANCE,
  formeCorde,
  hauteurRebond,
  PIVOT_ANGLE,
  VITESSE_DISQUE,
} from '../../src/scene/animations';
import { eclairerSousLesPages } from '../../src/scene/pages';
import { lirePiece, maillages, type Piece } from '../../src/scene/lecture';
import { chargerScene } from './piece';

let scene: Object3D;
let piece: Piece;
let animations: Animations;

beforeEach(async () => {
  scene = await chargerScene();
  piece = lirePiece(scene);
  animations = new Animations(scene, piece);
});

/** Objets d'un type, dans l'ordre où ils démarrent. */
const objets = (type: string) => animations.objets.filter((a) => a.type === type);
const seul = (type: string) => {
  const o = objets(type)[0];
  if (!o) throw new Error(`aucun objet ${type}`);
  return o;
};
/** Déplacement depuis le repos, dans le repère local de l'objet au repos. */
const deplacement = (a: Animations['objets'][number]) =>
  a.objet.position
    .clone()
    .sub(a.repos.position)
    .applyQuaternion(a.repos.quaternion.clone().invert());
/** Angle signé depuis le repos, en degrés, autour d'un axe local. */
const angle = (a: Animations['objets'][number], axe: 'x' | 'y' | 'z') => {
  const q = a.repos.quaternion.clone().invert().multiply(a.objet.quaternion);
  return (2 * Math.atan2(q[axe], q.w) * 180) / Math.PI;
};
const auRepos = (a: Animations['objets'][number]) => {
  expect(a.objet.position.distanceTo(a.repos.position)).toBeLessThan(1e-9);
  expect(a.objet.quaternion.angleTo(a.repos.quaternion)).toBeLessThan(1e-6);
};
const FIN = 100;

describe('lecture des objets animés', () => {
  it('trouve chaque type avec la vue de sa section, sans les bugs', () => {
    const parType = Object.fromEntries(
      [...new Set(animations.objets.map((a) => a.type))].map((t) => [
        t,
        [objets(t).length, seul(t).cle],
      ]),
    );
    expect(parType).toEqual({
      tiroir: [2, 'experience'],
      pivot: [1, 'cv'],
      page: [1, 'drawing'],
      ecriture: [1, 'about'],
      fiche: [2, 'projects'],
      livre: [4, 'education'],
      rotation: [1, 'music'],
      cordes: [1, 'guitares'],
      rebond: [1, 'basket'],
      balance: [1, 'tennis'],
    });
  });

  it('range les tiroirs de haut en bas, fiches et livres de gauche à droite vus de la caméra', () => {
    const [haut, bas] = objets('tiroir');
    expect(haut?.repos.position.y).toBeGreaterThan(bas?.repos.position.y ?? Infinity);
    const xs = objets('fiche').map((f) => f.repos.position.x);
    expect(xs).toEqual([...xs].sort((a, b) => a - b));
    const zs = objets('livre').map((l) => l.repos.position.z);
    expect(zs).toEqual([...zs].sort((a, b) => b - a));
  });
});

describe('poses finales, puis retour au repos', () => {
  const ouvrirPuis = (cle: string, verifier: () => void) => {
    animations.ouvrir(cle, 0, false);
    animations.avancer(FIN);
    verifier();
    animations.fermer(FIN, false);
    expect(animations.avancer(2 * FIN)).toBe(false);
    for (const a of animations.objets.filter((o) => o.cle === cle)) auRepos(a);
  };

  it('tiroirs : leur course le long de +X, le second 0,15 s après le premier', () => {
    animations.ouvrir('experience', 0, false);
    animations.avancer(0.15);
    const [un, deux] = objets('tiroir');
    if (!un || !deux) throw new Error('deux tiroirs attendus');
    expect(deplacement(un).x).toBeGreaterThan(0);
    expect(deplacement(deux).x).toBe(0);
    animations.fermer(0.15, true);
    ouvrirPuis('experience', () => {
      for (const t of [un, deux]) {
        const d = deplacement(t);
        expect(d.x).toBeCloseTo(0.4, 6);
        expect(Math.hypot(d.y, d.z)).toBeLessThan(1e-9);
      }
    });
  });

  it('assise : 30° autour de la verticale, vers la caméra de la vue', () => {
    const a = seul('pivot');
    const camera = piece.vues.get('cv')?.position ?? new Vector3();
    const centre = a.objet.getWorldPosition(new Vector3());
    const versCamera = camera.clone().sub(centre).setY(0).normalize();
    // Le dossier, plus haut que l'assise, est à l'arrière : l'avant lui est opposé.
    const p = (a.objet.children[0] as Mesh).geometry.getAttribute('position');
    const dossier = new Vector3();
    for (let i = 0; i < p.count; i++) {
      if (p.getY(i) > 0.4) dossier.add(new Vector3().fromBufferAttribute(p, i));
    }
    const ecart = () => {
      a.objet.updateWorldMatrix(true, false);
      const avant = dossier.clone().negate().setY(0);
      return avant.transformDirection(a.objet.matrixWorld).angleTo(versCamera);
    };
    const repos = ecart();
    ouvrirPuis('cv', () => {
      expect(Math.abs(angle(a, 'y'))).toBeCloseTo(PIVOT_ANGLE, 4);
      expect(repos - ecart()).toBeCloseTo((PIVOT_ANGLE * Math.PI) / 180, 4);
    });
  });

  it('page : de 0 à +180° autour de X, en passant au-dessus du carnet', () => {
    animations.ouvrir('drawing', 0, false);
    animations.avancer(DUREES.page / 2);
    expect(angle(seul('page'), 'x')).toBeCloseTo(90, 4);
    animations.fermer(1, true);
    ouvrirPuis('drawing', () => expect(Math.abs(angle(seul('page'), 'x'))).toBeCloseTo(180, 4));
  });

  it('fiches : 0,15 m vers l’avant et droites, de gauche à droite', () => {
    animations.ouvrir('projects', 0, false);
    animations.avancer(0.15);
    const [gauche, droite] = objets('fiche');
    if (!gauche || !droite) throw new Error('deux fiches attendues');
    expect(deplacement(gauche).z).toBeGreaterThan(0);
    expect(deplacement(droite).z).toBe(0);
    animations.fermer(0.15, true);
    ouvrirPuis('projects', () => {
      for (const f of [gauche, droite]) {
        expect(deplacement(f).z).toBeCloseTo(FICHE_AVANCE, 6);
        expect(f.objet.quaternion.angleTo(new Quaternion())).toBeLessThan(1e-6);
      }
    });
  });

  it('livres : leur course le long de +X, à 0,12 s d’écart', () => {
    animations.ouvrir('education', 0, false);
    animations.avancer(0.3);
    const x = objets('livre').map((l) => deplacement(l).x);
    expect(x[0]).toBeGreaterThan(x[1] ?? 1);
    expect(x[1]).toBeGreaterThan(x[2] ?? 1);
    expect(x[2]).toBeGreaterThan(0);
    expect(x[3]).toBe(0);
    animations.fermer(0.3, true);
    ouvrirPuis('education', () => {
      for (const l of objets('livre')) expect(deplacement(l).x).toBeCloseTo(0.12, 6);
    });
  });
});

describe('écriture', () => {
  it('s’efface d’un coup, se retrace du premier au dernier triangle, reste entière', () => {
    const e = seul('ecriture');
    const total = e.repos.triangles;
    const plage = () => (e.objet as Mesh).geometry.drawRange;
    expect(total).toBe(990);
    animations.avancer(0);
    expect(plage().count).toBe(total * 3);
    animations.ouvrir('about', 0, false);
    animations.avancer(0);
    expect(plage()).toEqual({ start: 0, count: 0 });
    let avant = 0;
    for (let t = 0.1; t < DUREES.ecriture; t += 0.1) {
      animations.avancer(t);
      expect(plage().start).toBe(0);
      expect(plage().count % 3).toBe(0);
      expect(plage().count).toBeGreaterThanOrEqual(avant);
      avant = plage().count;
    }
    expect(avant).toBeLessThan(total * 3);
    expect(animations.avancer(DUREES.ecriture)).toBe(false);
    expect(plage().count).toBe(total * 3);
  });

  it('fermée en cours de tracé, finit de s’écrire sans revenir en arrière', () => {
    const plage = () => (seul('ecriture').objet as Mesh).geometry.drawRange.count;
    animations.ouvrir('about', 0, false);
    animations.avancer(1);
    const milieu = plage();
    animations.fermer(1, false);
    animations.avancer(1);
    expect(plage()).toBe(milieu);
    animations.avancer(FIN);
    expect(plage()).toBe(990 * 3);
  });
});

describe('disque', () => {
  /** Vrai si le disque change d'angle entre deux instants. */
  const tourne = (t: number) => {
    animations.avancer(t);
    const avant = angle(seul('rotation'), 'y');
    const bouge = animations.avancer(t + 0.1);
    return bouge && Math.abs(angle(seul('rotation'), 'y') - avant) > 1;
  };

  it('tourne à 200° par seconde dans le sens des aiguilles d’une montre, puis s’arrête en 1 s', () => {
    animations.definirMusique(true, 0, false);
    animations.ouvrir('music', 0, false);
    const d = seul('rotation');
    animations.avancer(10);
    const a = angle(d, 'y');
    expect(animations.avancer(10.1)).toBe(true);
    // Vu de dessus, le sens des aiguilles est négatif autour de Y.
    const ecart = ((angle(d, 'y') - a + 540) % 360) - 180;
    expect(ecart).toBeCloseTo(-VITESSE_DISQUE * 0.1, 3);
    animations.fermer(10.1, false);
    expect(animations.avancer(11)).toBe(true);
    expect(animations.avancer(11.11)).toBe(false);
    const arret = angle(d, 'y');
    animations.avancer(20);
    expect(angle(d, 'y')).toBeCloseTo(arret, 6);
  });

  it('reste à l’arrêt tant que la musique ne joue pas, et la suit dans sa vue', () => {
    animations.ouvrir('music', 0, false);
    expect(tourne(5)).toBe(false);
    animations.definirMusique(true, 6, false);
    expect(tourne(7)).toBe(true);
    animations.definirMusique(false, 8, false);
    expect(animations.avancer(8.5)).toBe(true); // il ralentit
    expect(animations.avancer(8 + DUREES.rotation)).toBe(false);
  });

  it('hors de sa vue, la musique ne le fait pas tourner', () => {
    animations.definirMusique(true, 0, false);
    expect(tourne(1)).toBe(false);
    animations.ouvrir('guitares', 2, false);
    expect(tourne(10)).toBe(false);
    animations.ouvrir('music', 11, false);
    expect(tourne(12)).toBe(true);
  });

  it('la même nouvelle deux fois ne le relance pas', () => {
    animations.definirMusique(true, 0, false);
    animations.ouvrir('music', 0, false);
    animations.avancer(5);
    const { mouvement } = seul('rotation');
    animations.definirMusique(true, 5, false);
    expect(seul('rotation').mouvement).toBe(mouvement);
  });

  it('moins d’animations : immobile, musique ou non', () => {
    animations.definirMusique(true, 0, true);
    animations.ouvrir('music', 0, true);
    expect(tourne(1)).toBe(false);
    animations.definirMusique(false, 2, true);
    animations.definirMusique(true, 3, true);
    expect(tourne(4)).toBe(false);
  });
});

describe('cordes, raquette et ballon', () => {
  it('amorti : part de 0, ne dépasse jamais 1, faiblit, finit à 0', () => {
    let pires = [0, 0];
    for (let i = 0; i <= 1000; i++) {
      const v = Math.abs(amorti(i / 1000, 3));
      pires =
        i < 500 ? [Math.max(pires[0] ?? 0, v), 0] : [pires[0] ?? 0, Math.max(pires[1] ?? 0, v)];
    }
    expect(amorti(0, 3)).toBe(0);
    expect(amorti(1, 3)).toBe(0);
    expect(pires[0]).toBeGreaterThan(0.98);
    expect(pires[0]).toBeLessThanOrEqual(1);
    expect(pires[1]).toBeLessThan(0.6);
  });

  it('cordes : 1,5 mm au plus au milieu, rien aux bouts, seule la géométrie bouge', () => {
    const c = seul('cordes');
    const mesh = c.objet as Mesh;
    const materiau = mesh.material;
    const pos = () => mesh.geometry.getAttribute('position');
    const depart = Array.from({ length: pos().count }, (_, i) =>
      new Vector3().fromBufferAttribute(pos(), i),
    );
    const demi = Math.max(...depart.map((p) => Math.abs(p.y)));
    expect(formeCorde(0)).toBe(1);
    expect(formeCorde(1)).toBe(0);
    expect(formeCorde(-1)).toBe(0);
    animations.ouvrir('guitares', 0, false);
    let pire = 0;
    for (let t = 0; t <= DUREES.cordes; t += 0.004) {
      animations.avancer(t);
      depart.forEach((p, i) => {
        const dx = Math.abs(pos().getX(i) - p.x);
        pire = Math.max(pire, dx);
        if (Math.abs(p.y) > demi - 1e-4) expect(dx).toBeLessThan(1e-6);
        expect(pos().getY(i)).toBe(p.y);
        expect(pos().getZ(i)).toBe(p.z);
      });
      auRepos(c);
    }
    expect(pire).toBeGreaterThan(CORDES_MAX * 0.9);
    expect(pire).toBeLessThanOrEqual(0.0015 + 1e-7);
    expect(animations.avancer(DUREES.cordes)).toBe(false);
    depart.forEach((p, i) => expect(pos().getX(i)).toBe(p.x));
    expect(mesh.material).toBe(materiau);
  });

  it('raquette : 8° au plus de chaque côté autour de Z, puis revient', () => {
    animations.ouvrir('tennis', 0, false);
    const a: number[] = [];
    for (let t = 0; t < DUREES.balance; t += 0.01) {
      animations.avancer(t);
      a.push(angle(seul('balance'), 'z'));
    }
    expect(Math.max(...a)).toBeGreaterThan(BALANCE_MAX * 0.95);
    expect(Math.min(...a)).toBeLessThan(-BALANCE_MAX * 0.5);
    for (const v of a) expect(Math.abs(v)).toBeLessThanOrEqual(8 + 1e-6);
    expect(animations.avancer(DUREES.balance)).toBe(false);
    auRepos(seul('balance'));
  });

  it('ballon : un rebond à sa course, deux plus petits, jamais sous le sol', () => {
    const h = Array.from({ length: 1601 }, (_, i) => hauteurRebond(i / 1600));
    const sommets = h.filter((v, i) => v > (h[i - 1] ?? 1) && v >= (h[i + 1] ?? 1));
    expect(sommets).toHaveLength(3);
    expect(sommets[0]).toBeCloseTo(1, 4);
    expect(sommets[1]).toBeLessThan(sommets[0] ?? 0);
    expect(sommets[2]).toBeLessThan(sommets[1] ?? 0);
    expect(Math.min(...h)).toBeGreaterThanOrEqual(0);
    animations.ouvrir('basket', 0, false);
    let haut = 0;
    for (let t = 0; t < DUREES.rebond; t += 0.005) {
      animations.avancer(t);
      haut = Math.max(haut, deplacement(seul('rebond')).y);
    }
    expect(haut).toBeCloseTo(0.45, 3);
    expect(animations.avancer(DUREES.rebond)).toBe(false);
    auRepos(seul('rebond'));
  });

  it('un clic rejoue le mouvement, mais seulement quand la section est ouverte', () => {
    animations.rejouer('basket', 0, false);
    expect(animations.avancer(0.2)).toBe(false);
    animations.ouvrir('basket', 0, false);
    animations.avancer(FIN);
    animations.rejouer('basket', FIN, false);
    expect(animations.avancer(FIN + 0.3)).toBe(true);
    expect(deplacement(seul('rebond')).y).toBeGreaterThan(0.1);
    animations.ouvrir('experience', 2 * FIN, true);
    animations.rejouer('experience', 2 * FIN, false);
    expect(animations.avancer(2 * FIN + 0.1)).toBe(false); // un tiroir ne se rejoue pas
  });
});

describe('interruptions', () => {
  it('fermer, rouvrir ou rejouer repart de la pose en cours, sans saut', () => {
    animations.definirMusique(true, 0, false); // sans elle, le disque ne bougerait pas
    for (const [cle, type, t] of [
      ['experience', 'tiroir', 0.3],
      ['cv', 'pivot', 0.4],
      ['drawing', 'page', 0.5],
      ['projects', 'fiche', 0.4],
      ['education', 'livre', 0.25],
      ['guitares', 'cordes', 0.03],
      ['tennis', 'balance', 0.2],
      ['basket', 'rebond', 0.35],
      ['music', 'rotation', 3],
    ] as const) {
      const a = seul(type);
      const pose = () => {
        a.objet.updateMatrix();
        const g = type === 'cordes' ? (a.objet as Mesh).geometry.getAttribute('position') : null;
        const x = g ? Array.from({ length: g.count }, (_, i) => g.getX(i)) : [];
        return [...a.objet.matrix.elements, ...x];
      };
      const saut = (geste: () => void, quand: number) => {
        animations.avancer(quand);
        const avant = pose();
        geste();
        animations.avancer(quand);
        pose().forEach((v, i) => expect(Math.abs(v - (avant[i] ?? 0)), type).toBeLessThan(1e-6));
        return avant;
      };
      animations.ouvrir(cle, 0, false);
      const repos = a.repos.position.clone();
      saut(() => animations.rejouer(cle, t, false), t);
      saut(() => animations.fermer(t + 0.1, false), t + 0.1);
      saut(() => animations.ouvrir(cle, t + 0.2, false), t + 0.2);
      animations.fermer(50, true);
      animations.avancer(50);
      expect(a.objet.position.distanceTo(repos)).toBeLessThan(1e-9);
    }
  });

  it('ouvrir une autre section ramène la première au repos', () => {
    animations.ouvrir('cv', 0, false);
    animations.avancer(FIN);
    animations.ouvrir('tennis', FIN, false);
    animations.avancer(2 * FIN);
    auRepos(seul('pivot'));
  });
});

describe('moins d’animations', () => {
  it('passe droit à la pose finale ou au repos ; disque, cordes, raquette, ballon ne bougent pas', () => {
    for (const cle of piece.vues.keys()) {
      animations.ouvrir(cle, 0, true);
      expect(animations.avancer(0), cle).toBe(false);
      animations.rejouer(cle, 0, true);
      expect(animations.avancer(0.1), cle).toBe(false);
      for (const a of animations.objets.filter((o) => o.cle === cle)) {
        if (['rotation', 'cordes', 'balance', 'rebond', 'ecriture'].includes(a.type)) auRepos(a);
        else {
          const bouge =
            a.objet.position.distanceTo(a.repos.position) +
            a.objet.quaternion.angleTo(a.repos.quaternion);
          expect(bouge, a.type).toBeGreaterThan(0.1);
        }
        if (a.type === 'ecriture') {
          expect((a.objet as Mesh).geometry.drawRange.count).toBe(a.repos.triangles * 3);
        }
      }
      animations.fermer(1, true);
      expect(animations.avancer(1), cle).toBe(false);
      for (const a of animations.objets) auRepos(a);
    }
  });
});

describe('lumière sous la page', () => {
  /** Sommets d'un objet et de ses maillages propres : place, sens de la face, carte de lumière. */
  const sommets = (o: Object3D, sauf?: Object3D) =>
    maillages(o)
      .filter((m) => m !== sauf && m.parent !== sauf)
      .flatMap((m) => {
        const [p, n, uv] = ['position', 'normal', 'uv1'].map((a) => m.geometry.getAttribute(a));
        if (!p || !n || !uv) throw new Error('attributs attendus');
        return Array.from({ length: p.count }, (_, i) => ({
          x: p.getX(i),
          y: p.getY(i),
          z: p.getZ(i),
          ny: n.getY(i),
          u: uv.getX(i),
          v: uv.getY(i),
        }));
      });

  it('le dos de la page et la page découverte lisent le dessus de la page, à côté de son dessin', () => {
    const page = seul('page').objet;
    const carnet = page.parent;
    if (!carnet) throw new Error('carnet attendu');
    const gauche = () => sommets(carnet, page).filter((s) => s.z > 0.001);
    const gaucheAvant = gauche();
    // Les coins de la feuille : le dessin posé dessus a sa propre place dans la carte.
    const dessus = sommets(page).filter((s) => s.ny > 0.9 && Math.abs(s.x) > 0.0939);
    expect(dessus).toHaveLength(4);
    const [u0, u1] = [Math.min(...dessus.map((s) => s.u)), Math.max(...dessus.map((s) => s.u))];
    const [v0, v1] = [Math.min(...dessus.map((s) => s.v)), Math.max(...dessus.map((s) => s.v))];
    const horsCarte = (l: ReturnType<typeof sommets>) =>
      l.filter((s) => s.u < u0 - 1e-5 || s.u > u1 + 1e-5 || s.v < v0 - 1e-5 || s.v > v1 + 1e-5);
    const dos = () => sommets(page).filter((s) => s.ny < -0.9);
    const dessous = () =>
      sommets(carnet, page).filter((s) => s.z < -0.001 && s.y > 0.01 && s.ny > 0.9);
    expect(dos().length).toBeGreaterThan(0);
    expect(dessous().length).toBeGreaterThan(0);
    expect(horsCarte(dos()).length).toBeGreaterThan(0);

    eclairerSousLesPages(scene);
    expect(horsCarte(dos())).toEqual([]);
    expect(horsCarte(dessous())).toEqual([]);
    expect(gauche()).toEqual(gaucheAvant);
    // Les coins de la feuille donnent la place d'un point du dessus dans la carte.
    const coin = (x: number, z: number) => {
      const c = dessus.find((s) => s.x * x > 0 && Math.abs(s.z - z) < 1e-5);
      if (!c) throw new Error('coin attendu');
      return c;
    };
    const [z0, z1] = [Math.min(...dessus.map((s) => s.z)), Math.max(...dessus.map((s) => s.z))];
    const [gaucheBas, droiteBas, gaucheHaut] = [coin(-1, z0), coin(1, z0), coin(-1, z1)];
    /** Abscisse (m) du point du dessus que lit un sommet. */
    const lu = (s: { u: number; v: number }) => {
      const [du, dv] = [droiteBas.u - gaucheBas.u, droiteBas.v - gaucheBas.v];
      const t = ((s.u - gaucheBas.u) * du + (s.v - gaucheBas.v) * dv) / (du * du + dv * dv);
      return gaucheBas.x + t * (droiteBas.x - gaucheBas.x);
    };
    // Le dessin du dessus est peint en sombre dans la carte : aucune face découverte ne le
    // lit, même en partie, et il reste plus d'un texel entre lui et la bande lue.
    const dessin = sommets(page).filter((s) => s.ny > 0.9 && s.y > (dessus[0]?.y ?? 0) + 1e-4);
    expect(dessin.length).toBeGreaterThan(0);
    const texel =
      (droiteBas.x - gaucheBas.x) /
      (2048 * Math.hypot(droiteBas.u - gaucheBas.u, droiteBas.v - gaucheBas.v));
    const decouvertes = [...dos(), ...dessous()].map(lu);
    const apres = Math.min(...decouvertes) - Math.max(...dessin.map((s) => s.x));
    const avant = Math.min(...dessin.map((s) => s.x)) - Math.max(...decouvertes);
    expect(Math.max(apres, avant)).toBeGreaterThan(1.5 * texel);
    // De la reliure au bord, la lumière garde son dégradé.
    const [du, dv] = [gaucheHaut.u - gaucheBas.u, gaucheHaut.v - gaucheBas.v];
    for (const s of dos()) {
      const t = ((s.u - gaucheBas.u) * du + (s.v - gaucheBas.v) * dv) / (du * du + dv * dv);
      expect(z0 + t * (z1 - z0)).toBeCloseTo(s.z, 4);
    }
  });
});
