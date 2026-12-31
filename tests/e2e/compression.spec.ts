import { expect, ouvrir, test } from './outils';

// La surveillance d'`outils.ts` fait échouer le test à la moindre erreur dans la console.
test('la pièce compressée se charge sans erreur, avec tous ses triangles', async ({ page }) => {
  const extensions: string[][] = [];
  page.on('response', async (r) => {
    if (!r.url().endsWith('.glb')) return;
    const octets = await r.body();
    const json = JSON.parse(octets.toString('utf8', 20, 20 + octets.readUInt32LE(12))) as {
      extensionsRequired?: string[];
    };
    extensions.push(json.extensionsRequired ?? []);
  });
  await ouvrir(page, '/fr/');
  await expect.poll(() => extensions).toEqual([['EXT_meshopt_compression']]);
  expect(await page.evaluate(() => window.__studio?.etat().chargement)).toBe('pret');
  const { appels, triangles } = await page.evaluate(
    () => window.__studio?.appels() ?? { appels: 0, triangles: 0 },
  );
  expect(appels).toBe(104);
  expect(triangles).toBe(62616);
});
