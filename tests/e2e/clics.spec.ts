import { writeFileSync } from 'node:fs';
import { estTelephone, expect, ouvrir, test } from './outils';

/**
 * Critère 5 : pour chaque section, 36 points répartis autour du centre d'une zone visible
 * de l'objet, en vue d'ensemble, avec et sans tolérance. Le tableau est écrit dans
 * test-results pour le rapport. Seuil sur le mug (section `contact`).
 */
test('les clics atteignent les objets, même les petits', async ({ page }, info) => {
  await ouvrir(page, '/fr/');
  const telephone = estTelephone(page);
  const rayon = telephone ? 14 : 6;
  const essais = await page.evaluate((r) => window.__studio?.essaiClics(r) ?? [], rayon);
  writeFileSync(
    info.outputPath(`clics-${info.project.name}.json`),
    JSON.stringify({ rayon, essais }, null, 2),
  );
  writeFileSync(
    `test-results/clics-${info.project.name}.json`,
    JSON.stringify({ rayon, essais }, null, 2),
  );
  expect(essais).toHaveLength(13);
  const mug = essais.find((e) => e.cle === 'contact');
  expect(mug?.zone).toBeTruthy();
  const seuil = telephone ? 0.6 : 0.95;
  expect((mug?.avec ?? 0) / 36).toBeGreaterThanOrEqual(seuil);
});
