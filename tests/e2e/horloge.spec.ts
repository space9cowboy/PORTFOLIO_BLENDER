import type { Page } from '@playwright/test';
import { expect, ouvrir, test } from './outils';

// Un visiteur loin d'ici : l'horloge donne son heure à lui.
test.use({ timezoneId: 'America/New_York' });

const lire = (page: Page) => page.evaluate(() => window.__studio?.aiguilles() ?? {});

/** Images rendues pendant `duree` ms, et secondes lues sur la trotteuse. */
const relever = (page: Page, duree: number) =>
  page.evaluate(
    (d) =>
      new Promise<{ images: number; lues: number[] }>((finir) => {
        const s = window.__studio;
        const depart = s?.images() ?? 0;
        const lues = new Set<number>();
        const minuterie = setInterval(
          () => lues.add(Math.round((s?.aiguilles().secondes ?? 0) / 6)),
          40,
        );
        setTimeout(() => {
          clearInterval(minuterie);
          finir({ images: (s?.images() ?? 0) - depart, lues: [...lues] });
        }, d);
      }),
    duree,
  );

for (const [instant, angles] of [
  ['2026-06-15T14:08:20Z', { heures: 304.1667, minutes: 50, secondes: 120 }],
  ['2026-12-30T21:40:55Z', { heures: 140.4583, minutes: 245.5, secondes: 330 }],
] as const) {
  test(`à une heure figée (${instant}), l’horloge donne l’heure du visiteur`, async ({ page }) => {
    await page.clock.setFixedTime(new Date(instant));
    await ouvrir(page, '/fr/');
    // Avant la première image de la pièce, les aiguilles sont encore au repos du .glb : l'angle
    // est relu jusqu'à cette image.
    for (const [nom, angle] of Object.entries(angles)) {
      await expect.poll(async () => (await lire(page))[nom], nom).toBeCloseTo(angle, 2);
    }
  });
}

test('l’aiguille des secondes avance d’une seconde à la fois', async ({ page }) => {
  await page.clock.install({ time: new Date('2026-06-15T14:08:00Z') });
  await ouvrir(page, '/fr/');
  await page.clock.pauseAt(new Date('2026-06-15T14:20:10.500Z'));
  await page.clock.runFor(100);
  await expect.poll(async () => (await lire(page)).secondes).toBeCloseTo(60, 2);
  await page.clock.runFor(300); // 10,9 s : pas encore
  expect((await lire(page)).secondes).toBeCloseTo(60, 2);
  await page.clock.runFor(200);
  await expect.poll(async () => (await lire(page)).secondes).toBeCloseTo(66, 2);
  await page.clock.runFor(4000);
  await expect.poll(async () => (await lire(page)).secondes).toBeCloseTo(90, 2);
});

test('moins d’animations : l’horloge avance, une image par seconde ; aucune, onglet caché', async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await ouvrir(page, '/fr/');
  await page.waitForTimeout(1500); // la carte de nuit et les premières images sont passées
  const visible = await relever(page, 5000);
  expect(visible.images).toBeGreaterThanOrEqual(3);
  expect(visible.images).toBeLessThanOrEqual(6);
  expect(visible.lues.length).toBeGreaterThanOrEqual(4);

  const cacher = (cache: boolean) =>
    page.evaluate((c) => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => c });
      document.dispatchEvent(new Event('visibilitychange'));
    }, cache);
  await cacher(true);
  await page.waitForTimeout(200);
  expect((await relever(page, 3000)).images).toBe(0);

  await cacher(false);
  await expect
    .poll(() =>
      page.evaluate(() => {
        const ecart =
          new Date().getSeconds() - Math.round((window.__studio?.aiguilles().secondes ?? 0) / 6);
        return ecart === 0 || ecart === 1;
      }),
    )
    .toBe(true);
});
