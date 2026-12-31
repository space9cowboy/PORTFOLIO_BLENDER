import type { Page } from '@playwright/test';
import { expect, ouvrir, test } from './outils';

/** Noms des fichiers demandés, avec leur poids une fois décodés. */
function suivre(page: Page): { nom: string; poids: Promise<number> }[] {
  const fichiers: { nom: string; poids: Promise<number> }[] = [];
  page.on('response', (r) => {
    if (/^(data|blob):/.test(r.url())) return;
    const nom = new URL(r.url()).pathname;
    fichiers.push({ nom, poids: r.body().then((b) => b.length) });
  });
  return fichiers;
}

const nombre = (fichiers: { nom: string }[], motif: RegExp) =>
  fichiers.filter((f) => motif.test(f.nom)).length;

const nuitTelechargee = (page: Page) =>
  page.waitForFunction(() =>
    performance
      .getEntriesByType('resource')
      .some((e) => /\/nuit-[^/]+\.webp$/.test(e.name) && e.duration > 0),
  );

test('la carte de nuit arrive après l’affichage de la pièce, en 5 Mo au plus avant elle', async ({
  page,
}) => {
  const fichiers = suivre(page);
  await ouvrir(page, '/fr/');
  await nuitTelechargee(page);
  expect(nombre(fichiers, /\/jour-[^/]+\.webp$/)).toBe(1);
  expect(nombre(fichiers, /\/nuit-[^/]+\.webp$/)).toBe(1);
  expect(nombre(fichiers, /\.glb$/)).toBe(1);

  const [affichee, demandee] = await page.evaluate(() => [
    performance.getEntriesByName('piece-affichee')[0]?.startTime ?? Infinity,
    performance.getEntriesByType('resource').find((e) => /\/nuit-[^/]+\.webp$/.test(e.name))
      ?.startTime ?? -1,
  ]);
  expect(demandee).toBeGreaterThanOrEqual(affichee ?? Infinity);

  let premier = 0;
  for (const f of fichiers) if (!/\/nuit-/.test(f.nom)) premier += await f.poids;
  expect(premier).toBeGreaterThan(1_000_000);
  expect(premier).toBeLessThanOrEqual(5_000_000);
});

test('jour et nuit changent la carte sans rien recharger, en 105 appels au plus', async ({
  page,
}) => {
  const fichiers = suivre(page);
  await ouvrir(page, '/fr/');
  const carte = () => page.evaluate(() => window.__studio?.carte());
  const appels = () => page.evaluate(() => window.__studio?.appels().appels ?? Infinity);
  expect(await carte()).toBe('jour');
  expect(await appels()).toBeLessThanOrEqual(105);

  await page.getByRole('button', { name: 'Passer en mode nuit' }).click();
  await expect.poll(carte).toBe('nuit');
  expect(await appels()).toBeLessThanOrEqual(105);
  await page.getByRole('button', { name: 'Passer en mode jour' }).click();
  await expect.poll(carte).toBe('jour');
  await page.getByRole('button', { name: 'Passer en mode nuit' }).click();
  await expect.poll(carte).toBe('nuit');

  expect(nombre(fichiers, /\.glb$/)).toBe(1);
  expect(nombre(fichiers, /\/jour-[^/]+\.webp$/)).toBe(1);
  expect(nombre(fichiers, /\/nuit-[^/]+\.webp$/)).toBe(1);
});

test('demander la nuit avant sa carte attend la carte, puis bascule', async ({ page }) => {
  let liberer = () => {};
  const attente = new Promise<void>((r) => (liberer = r));
  await page.route('**/nuit-*.webp', async (r) => {
    await attente;
    await r.continue();
  });
  await ouvrir(page, '/fr/');
  const bouton = page.locator('.bouton-jour-nuit');
  await bouton.click();
  await expect(bouton).toHaveAttribute('aria-busy', 'true');
  expect(await page.evaluate(() => window.__studio?.etat().nuit)).toBe(false);
  expect(await page.evaluate(() => window.__studio?.carte())).toBe('jour');
  liberer();
  await expect.poll(() => page.evaluate(() => window.__studio?.carte())).toBe('nuit');
  expect(await page.evaluate(() => window.__studio?.etat().nuit)).toBe(true);
});
