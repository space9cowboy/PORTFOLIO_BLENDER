import type { Page } from '@playwright/test';
import {
  attendrePauseSansImage,
  attendreSection,
  cliquerMenu,
  expect,
  ouvrir,
  pointDe,
  test,
  viser,
} from './outils';

const vapeur = (page: Page) => page.evaluate(() => window.__studio?.vapeur());
const appels = (page: Page) => page.evaluate(() => window.__studio?.appels().appels ?? 0);
const pleine = (page: Page) => page.waitForFunction(() => window.__studio?.vapeur() === 1);

test('la vapeur monte du mug une fois la caméra arrivée, et coûte un appel de dessin', async ({
  page,
}) => {
  await ouvrir(page, '/fr/');
  expect(await vapeur(page)).toBe(0);
  const ensemble = await appels(page);
  const observateur = await page.evaluateHandle(() => {
    const bilan = { enRoute: false, fondu: false };
    const fin = new Promise<typeof bilan>((finir) => {
      const image = () => {
        const v = window.__studio?.vapeur() ?? 0;
        if (v > 0 && !window.__studio?.mouvementFini()) bilan.enRoute = true;
        if (v === 1) finir(bilan);
        else requestAnimationFrame(image);
      };
      requestAnimationFrame(image);
    });
    return { fin };
  });
  await cliquerMenu(page, 'contact');
  const bilan = await observateur.evaluate((o) => o.fin);
  expect(bilan.enRoute, 'pas de vapeur avant l’arrivée').toBe(false);
  const avec = await appels(page);

  // Le visiteur demande moins d'animations pendant sa visite, puis change d'avis.
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.waitForFunction(() => window.__studio?.vapeur() === 0);
  expect(avec - (await appels(page))).toBe(1);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await pleine(page);
  expect(await appels(page)).toBe(avec);
  expect(avec).toBeLessThan(100);

  await page.getByRole('button', { name: 'Retour à la pièce' }).click();
  await attendreSection(page, null);
  await page.waitForFunction(() => window.__studio?.vapeur() === 0);
  expect(await appels(page)).toBe(ensemble);
  await attendrePauseSansImage(page);
});

test('la vapeur seule : 30 images par seconde au plus', async ({ page }) => {
  // Petite fenêtre : même en rendu logiciel, plus de 30 images par seconde seraient possibles.
  await page.setViewportSize({ width: 320, height: 320 });
  await ouvrir(page, '/fr/#contact');
  await pleine(page);
  const { images, duree } = await page.evaluate(
    () =>
      new Promise<{ images: number; duree: number }>((finir) => {
        const lire = () => window.__studio?.images() ?? 0;
        const [i, t] = [lire(), performance.now()];
        setTimeout(() => finir({ images: lire() - i, duree: performance.now() - t }), 4000);
      }),
  );
  expect(images).toBeGreaterThan(3);
  expect((images / duree) * 1000).toBeLessThanOrEqual(30.5);
});

test('moins d’animations : pas de vapeur, aucune image en plus', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await ouvrir(page, '/fr/#contact');
  expect(await vapeur(page)).toBe(0);
  await attendrePauseSansImage(page);
  expect(await vapeur(page)).toBe(0);
});

test('avec la vapeur, un clic sur le mug ne change ni la section ni la vue', async ({ page }) => {
  await ouvrir(page, '/fr/#contact');
  await pleine(page);
  const vue = () => page.evaluate(() => window.__studio?.zone('contact'));
  const avant = await vue();
  const p = await pointDe(page, 'contact');
  await viser(page, p.x, p.y);
  expect(await page.evaluate(() => window.__studio?.etat().section)).toBe('contact');
  expect(await page.evaluate(() => window.__studio?.mouvementFini())).toBe(true);
  await expect(page).toHaveURL(/#contact$/);
  expect(await vue()).toEqual(avant);
  expect(await vapeur(page)).toBe(1);
});
