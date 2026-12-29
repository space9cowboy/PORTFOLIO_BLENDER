import type { Page } from '@playwright/test';
import {
  attendreMusique,
  attendrePauseSansImage,
  attendreSection,
  cliquerMenu,
  expect,
  ouvrir,
  type Pose,
  pointDe,
  test,
  viser,
} from './outils';

/** Sections dont un objet bouge, et ce qu'il devient : une pose tenue, ou un retour seul. */
const TENUES = ['experience', 'cv', 'drawing', 'projects', 'education'];
const PASSAGERES = ['guitares', 'tennis', 'basket'];

const ecart = (a: number[], b: number[]) => Math.hypot(...a.map((v, i) => v - (b[i] ?? 0)));
/** Angle entre deux rotations (quaternions), en degrés. */
const angle = (a: number[], b: number[]) =>
  (2 * Math.acos(Math.min(1, Math.abs(a.reduce((s, v, i) => s + v * (b[i] ?? 0), 0)))) * 180) /
  Math.PI;

function verifierRepos(p: Pose): void {
  expect(ecart(p.position, p.repos.position), p.nom).toBeLessThan(1e-6);
  expect(angle(p.rotation, p.repos.rotation), p.nom).toBeLessThan(0.01);
  expect(p.triangles, p.nom).toBe(p.repos.triangles);
  expect(p.deformation, p.nom).toBe(0);
}

/** Pose finale attendue d'après la règle de chaque type (assets-3d/CONVENTIONS.md). */
function verifierFinale(p: Pose): void {
  const avance = ecart(p.position, p.repos.position);
  const tour = angle(p.rotation, p.repos.rotation);
  if (p.type === 'tiroir' || p.type === 'livre') {
    expect(p.repos.course).toBeGreaterThan(0);
    expect((p.position[0] ?? 0) - (p.repos.position[0] ?? 0)).toBeCloseTo(p.repos.course, 5);
    expect(avance).toBeCloseTo(p.repos.course, 5);
    expect(tour).toBeLessThan(0.01);
  } else if (p.type === 'pivot') {
    expect(tour).toBeCloseTo(30, 2);
    expect(p.rotation[1]).toBeGreaterThan(0); // vers la caméra de la vue
  } else if (p.type === 'page') expect(tour).toBeCloseTo(180, 2);
  else if (p.type === 'fiche') {
    expect((p.position[2] ?? 0) - (p.repos.position[2] ?? 0)).toBeCloseTo(0.15, 5);
    expect(angle(p.rotation, [0, 0, 0, 1])).toBeLessThan(0.01);
  } else verifierRepos(p);
}

/**
 * À installer avant un clic : relève à chaque image, dans la page, les poses des objets
 * d'une section. `fin` arrive quand la caméra et ces objets se sont arrêtés (le disque, qui
 * ne s'arrête pas, est suivi une demi-seconde).
 */
function observerPoses(page: Page, cle: string) {
  return page.evaluateHandle((c) => {
    const s = window.__studio;
    if (!s) throw new Error('mode de contrôle absent');
    const depart = JSON.stringify(s.poses(c));
    const bilan = { avantArrivee: false, intermediaires: 0, bouge: false };
    let gestes = 0;
    addEventListener('pointerup', () => gestes++, true);
    let arrivee = 0;
    const fin = new Promise<typeof bilan & { poses: ReturnType<typeof s.poses> }>((finir) => {
      const image = () => {
        const poses = s.poses(c);
        const surPlace = s.etat().section === c && s.mouvementFini();
        const enCours = s.mouvements().filter((m) => m.cle === c);
        if (JSON.stringify(poses) !== depart) {
          bilan.bouge = true;
          if (!surPlace) bilan.avantArrivee = true;
          if (enCours.length > 0) bilan.intermediaires++;
        }
        if (surPlace && gestes > 0) arrivee ||= performance.now();
        const suivi = performance.now() - arrivee > 500;
        const arret = enCours.every((m) => m.type === 'rotation');
        if (arrivee > 0 && suivi && arret) finir({ ...bilan, poses });
        else requestAnimationFrame(image);
      };
      requestAnimationFrame(image);
    });
    return { fin };
  }, cle);
}

/** Attend l'arrêt de tous les objets et rend leurs poses. */
async function posesAuRepos(page: Page, cle: string): Promise<Pose[]> {
  await page.waitForFunction(() => window.__studio?.mouvements().length === 0);
  return page.evaluate((c) => window.__studio?.poses(c) ?? [], cle);
}

for (const cle of [...TENUES, 'about', ...PASSAGERES]) {
  test(`les objets de ${cle} bougent à l’ouverture, puis reviennent au repos`, async ({ page }) => {
    await ouvrir(page, '/fr/');
    const observateur = await observerPoses(page, cle);
    await cliquerMenu(page, cle);
    const bilan = await observateur.evaluate((o) => o.fin);
    expect(bilan.poses.length).toBeGreaterThan(0);
    expect(bilan.bouge, 'un objet bouge').toBe(true);
    expect(bilan.avantArrivee, 'rien ne bouge avant l’arrivée de la caméra').toBe(false);
    for (const p of bilan.poses) verifierFinale(p);
    await page.getByRole('button', { name: 'Retour à la pièce' }).click();
    await attendreSection(page, null);
    for (const p of await posesAuRepos(page, cle)) verifierRepos(p);
  });
}

/** Vitesse du disque, en degrés par seconde. */
function vitesseDisque(page: Page): Promise<number> {
  // Mesurée dans la page, sur 0,6 s environ (moins d'un demi-tour). Si une image tarde trop, le
  // disque a pu faire plus d'un tour, invisible dans son angle : la mesure repart.
  return page.evaluate(
    () =>
      new Promise<number>((finir) => {
        const lire = () => {
          const r = window.__studio?.poses('music')[0]?.rotation ?? [0, 0, 0, 1];
          return (2 * Math.atan2(r[1] ?? 0, r[3] ?? 1) * 180) / Math.PI;
        };
        let depart: { t: number; a: number } | null = null;
        let images = window.__studio?.images() ?? 0;
        const image = () => {
          const i = window.__studio?.images() ?? 0;
          if (i !== images) {
            images = i;
            const t = performance.now() / 1000;
            if (!depart || t - depart.t > 1.4) depart = { t, a: lire() };
            if (t - depart.t > 0.6) {
              const tour = (((lire() - depart.a) % 360) + 360) % 360;
              return finir((tour - 360) / (t - depart.t));
            }
          }
          requestAnimationFrame(image);
        };
        requestAnimationFrame(image);
      }),
  );
}

test('le disque tourne quand la musique joue dans sa vue, et s’arrête en pause', async ({
  page,
}) => {
  await ouvrir(page, '/fr/#musique');
  // Section ouverte sans musique : le disque ne bouge pas.
  const [repos] = await posesAuRepos(page, 'music');
  const lecteur = page.locator('.lecteur');
  await lecteur.getByRole('button', { name: 'Lecture' }).click();
  await attendreMusique(page);
  await page.waitForTimeout(600); // mise en route : 0,5 s
  const vitesse = await vitesseDisque(page);
  expect(vitesse).toBeLessThan(-150);
  expect(vitesse).toBeGreaterThan(-250);

  await lecteur.getByRole('button', { name: 'Pause' }).click();
  const [arrete] = await posesAuRepos(page, 'music');
  expect(arrete?.rotation).not.toEqual(repos?.rotation);
  await attendrePauseSansImage(page);
  expect((await posesAuRepos(page, 'music'))[0]?.rotation).toEqual(arrete?.rotation);

  // La musique reprend, puis continue hors de la vue : le disque, lui, s'arrête.
  await lecteur.getByRole('button', { name: 'Lecture' }).click();
  await page.waitForFunction(() => window.__studio?.mouvements().some((m) => m.cle === 'music'));
  await page.keyboard.press('Escape');
  await attendreSection(page, null);
  await posesAuRepos(page, 'music');
  expect(await page.locator('audio').evaluate((a: HTMLAudioElement) => a.paused)).toBe(false);
  await attendrePauseSansImage(page);
});

for (const cle of PASSAGERES) {
  test(`un clic sur ${cle}, déjà ouverte, rejoue le mouvement`, async ({ page }) => {
    await ouvrir(page, `/fr/#${cle}`);
    await posesAuRepos(page, cle);
    const p = await pointDe(page, cle);
    const observateur = await observerPoses(page, cle);
    await viser(page, p.x, p.y);
    const bilan = await observateur.evaluate((o) => o.fin);
    expect(bilan.bouge).toBe(true);
    expect(await page.evaluate(() => window.__studio?.etat().section)).toBe(cle);
    for (const pose of bilan.poses) verifierRepos(pose);
  });
}

test('changer de section en plein mouvement ramène les premiers objets au repos', async ({
  page,
}) => {
  await ouvrir(page, '/fr/#experiences');
  await cliquerMenu(page, 'education');
  await attendreSection(page, 'education');
  for (const p of await posesAuRepos(page, 'education')) verifierFinale(p);
  for (const p of await posesAuRepos(page, 'experience')) verifierRepos(p);
  await page.goBack();
  await attendreSection(page, 'experience');
  for (const p of await posesAuRepos(page, 'experience')) verifierFinale(p);
});

test('moins d’animations : poses finales sans images intermédiaires, bugs immobiles', async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await ouvrir(page, '/fr/');
  const bugs = () => page.evaluate(() => window.__studio?.bugs().map((b) => b.position));
  const depart = await bugs();
  for (const cle of [...TENUES, 'about', ...PASSAGERES, 'music']) {
    const observateur = await observerPoses(page, cle);
    await cliquerMenu(page, cle);
    const bilan = await observateur.evaluate((o) => o.fin);
    expect(bilan.intermediaires, cle).toBe(0);
    expect(bilan.bouge, cle).toBe(TENUES.includes(cle));
    for (const p of bilan.poses) verifierFinale(p);
    await page.getByRole('button', { name: 'Retour à la pièce' }).click();
    await attendreSection(page, null);
    for (const p of await posesAuRepos(page, cle)) verifierRepos(p);
  }
  // Plus de 10 s ont passé dans la vie des bugs : sans cette préférence, ils auraient marché.
  await page.waitForFunction(() => performance.now() > 12_000);
  expect(await bugs()).toEqual(depart);
});
