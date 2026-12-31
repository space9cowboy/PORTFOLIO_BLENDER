import type { Page } from '@playwright/test';
import {
  attendreSection,
  type BugVu,
  cliquerMenu,
  estTelephone,
  expect,
  ouvrir,
  rayonDe,
  test,
  viser,
} from './outils';

const bugsVus = (page: Page) => page.evaluate(() => window.__studio?.bugs() ?? []);

async function bug(page: Page, numero: number): Promise<BugVu> {
  const b = (await bugsVus(page)).find((x) => x.numero === numero);
  if (!b) throw new Error(`bug ${numero} absent`);
  return b;
}

/** Attrape un bug d'un clic en son centre, et vérifie que rien d'autre ne change. */
async function attraper(page: Page, numero: number, attendu: string): Promise<void> {
  const camera = () => page.evaluate(() => [window.__studio?.etat().section, location.hash]);
  const avant = await camera();
  const b = await bug(page, numero);
  expect(b.visible, `bug ${numero} visible`).toBe(true);
  await viser(page, b.x, b.y);
  await expect(page.locator('.compteur-total')).toHaveText(attendu);
  expect(await camera()).toEqual(avant);
  expect(await page.evaluate(() => window.__studio?.mouvementFini())).toBe(true);
  expect(await bug(page, numero)).toMatchObject({ attrape: true, visible: false });
}

test('les cinq bugs s’attrapent, le compteur va de 0 à 5 et le message s’affiche', async ({
  page,
}) => {
  // À la souris, un bug sort de sa zone (10 px) en 3 s de marche : sur une machine lente, le
  // clic arriverait trop tard. Il reste donc immobile. Au doigt (20 px), il peut marcher.
  if (!estTelephone(page)) await page.emulateMedia({ reducedMotion: 'reduce' });
  await ouvrir(page, '/fr/');
  await expect(page.locator('.compteur')).toHaveAttribute('aria-live', 'polite');
  await expect(page.locator('.compteur-total')).toHaveCount(0);
  expect(await page.evaluate(() => window.__studio?.compteur())).toEqual({ attrapes: 0, total: 5 });
  const visibles = (await bugsVus(page)).filter((b) => b.visible).map((b) => b.numero);
  expect(visibles.sort()).toEqual([1, 2, 3]);
  await attraper(page, 1, 'Bugs corrigés : 1/5');
  await attraper(page, 2, 'Bugs corrigés : 2/5');
  await attraper(page, 3, 'Bugs corrigés : 3/5');
  await cliquerMenu(page, 'skills');
  await attendreSection(page, 'skills');
  await attraper(page, 4, 'Bugs corrigés : 4/5');
  await expect(page.locator('.compteur-message')).toHaveCount(0);
  await cliquerMenu(page, 'music');
  await attendreSection(page, 'music');
  await attraper(page, 5, 'Bugs corrigés : 5/5');
  await expect(page.locator('.compteur-message')).toHaveText(
    'Tous les bugs sont corrigés. Bien vu !',
  );
  // Le compteur ne passe ni sur le panneau ni sous lui.
  const compteur = await page.locator('.compteur').boundingBox();
  const panneau = await page.locator('.panneau').boundingBox();
  if (!compteur || !panneau) throw new Error('compteur et panneau attendus');
  const separes = estTelephone(page)
    ? compteur.y + compteur.height <= panneau.y
    : compteur.x + compteur.width <= panneau.x;
  expect(separes).toBe(true);
  await page.getByRole('link', { name: 'English' }).click();
  await expect(page.locator('.compteur-total')).toHaveText('Bugs fixed: 5/5');
  await expect(page.locator('.compteur-message')).toHaveCount(0); // il est passager
  expect(await page.evaluate(() => window.__studio?.compteur())).toEqual({ attrapes: 5, total: 5 });
});

test('la zone d’un bug est entière ; à 30 px, le meuble qui le porte répond', async ({ page }) => {
  await ouvrir(page, '/fr/');
  const [disque, rayon] = [estTelephone(page) ? 16 : 8, rayonDe(page)];
  for (const numero of [1, 2, 3]) {
    const part = await page.evaluate(
      ([n, d, r]) => window.__studio?.essaiBug(n ?? 0, d ?? 0, r ?? 0),
      [numero, disque, rayon],
    );
    expect(part, `bug ${numero}`).toBe(1);
  }
  const b = await bug(page, 3);
  await viser(page, b.x, b.y + 30);
  await attendreSection(page, 'education');
  expect(await page.evaluate(() => window.__studio?.compteur().attrapes)).toBe(0);
});

test('le survol d’un bug montre une main, sans étiquette', async ({ page }) => {
  test.skip(estTelephone(page), 'pas de survol au doigt');
  // Bugs immobiles : sur une machine lente, celui-ci quitterait le point relevé avant la souris.
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await ouvrir(page, '/fr/');
  const b = await bug(page, 3);
  expect(b).toMatchObject({ visible: true, marche: false });
  await page.mouse.move(b.x, b.y);
  await expect(page.locator('canvas')).toHaveCSS('cursor', 'pointer');
  await expect(page.locator('.etiquette')).toHaveCount(0);
  await page.mouse.move(b.x, b.y + 60);
  await expect(page.locator('.etiquette')).toHaveText('Formation');
});

test('une image par seconde pendant une pause des bugs, 30 au plus quand ils marchent', async ({
  page,
}) => {
  await ouvrir(page, '/fr/');
  // Relevé dans la page : [instant, images rendues, un bug marche]. Les suites d'épisodes
  // ont toujours une pause commune de plus de 3 s avant 13 s, puis une marche.
  const releve = await page.evaluate(
    () =>
      new Promise<[number, number, boolean][]>((finir) => {
        const s = window.__studio;
        const lignes: [number, number, boolean][] = [];
        const debut = performance.now();
        const minuterie = setInterval(() => {
          const t = performance.now();
          lignes.push([t, s?.images() ?? 0, s?.bugs().some((b) => b.marche) ?? false]);
          if (t - debut > 19_000) {
            clearInterval(minuterie);
            finir(lignes);
          }
        }, 100);
      }),
  );
  /** Images par seconde sur la plus longue suite de relevés où les bugs marchent, ou non. */
  const plusLongue = (marche: boolean) => {
    let meilleure = { duree: 0, images: 0 };
    let debut = 0;
    releve.forEach(([t, images, m], i) => {
      if (m !== marche) debut = i + 1;
      const [t0, images0] = releve[debut] ?? [t, images];
      if (t - t0 > meilleure.duree) meilleure = { duree: t - t0, images: images - images0 };
    });
    return meilleure;
  };
  const pause = plusLongue(false);
  expect(pause.duree).toBeGreaterThan(3000);
  // Celles de l'horloge : une par seconde pleine.
  expect(pause.images).toBeLessThanOrEqual(Math.floor(pause.duree / 1000) + 1);
  const marche = plusLongue(true);
  expect(marche.duree).toBeGreaterThan(3000);
  expect(marche.images).toBeGreaterThan(5);
  expect((marche.images / marche.duree) * 1000).toBeLessThanOrEqual(30.5);
});
