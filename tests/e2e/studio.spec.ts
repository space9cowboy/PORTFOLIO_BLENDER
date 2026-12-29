import { TEXTES } from '../../src/i18n';
import { DUREE_MOUVEMENT } from '../../src/scene/vues';
import { chaines } from '../textes';
import {
  attendreRepos,
  attendreSection,
  cliquerMenu,
  estTelephone,
  expect,
  observerMouvement,
  ouvrir,
  pointDe,
  retirerWebgl,
  SECTIONS,
  test,
  viser,
} from './outils';

const TITRES_FR: Record<string, string> = {
  about: 'À propos',
  skills: 'Compétences',
  experience: 'Expériences',
  projects: 'Projets',
  education: 'Formation',
  cv: 'CV',
  music: 'Musique',
  guitares: 'Guitare et basse',
  tennis: 'Tennis',
  basket: 'Basket',
  drawing: 'Dessin et 3D',
  contact: 'Contact',
};

// Un test par section : chaque test reste court, même sur un serveur d'intégration lent.
for (const cle of SECTIONS) {
  test(`la section ${cle} s’ouvre depuis le menu, et le bouton la referme`, async ({ page }) => {
    await ouvrir(page, '/fr/');
    await cliquerMenu(page, cle);
    await attendreSection(page, cle);
    const titre = page.locator('#titre-panneau');
    await expect(titre).toHaveText(TITRES_FR[cle] ?? '');
    await expect(titre).toBeFocused();
    const [premier] = chaines(TEXTES.fr.sections[cle].contenu);
    await expect(page.locator('.panneau')).toContainText(premier ?? 'contenu absent');
    // L'objet de la section est visible dans la place libre (hors panneau et en-tête).
    const zone = await page.evaluate((c) => window.__studio?.zone(c) ?? null, cle);
    expect(zone, `objet visible pour ${cle}`).not.toBeNull();
    expect(zone?.pixels ?? 0, cle).toBeGreaterThan(2000);
    await page.getByRole('button', { name: 'Retour à la pièce' }).click();
    await attendreSection(page, null);
    await expect(page.locator('.panneau')).toHaveCount(0);
    await expect(page).toHaveURL(/\/fr\/\?debug=1$/);
  });

  test(`la section ${cle} s’ouvre depuis la 3D`, async ({ page }) => {
    await ouvrir(page, '/fr/');
    const p = await pointDe(page, cle);
    await viser(page, p.x, p.y);
    await attendreSection(page, cle);
    await expect(page.locator('#titre-panneau')).toHaveText(TITRES_FR[cle] ?? '');
    await page.keyboard.press('Escape');
    await attendreSection(page, null);
  });
}

test('la lampe et le bouton Jour / Nuit basculent sur place', async ({ page }) => {
  await ouvrir(page, '/fr/');
  const lampe = await pointDe(page, 'lamp');
  await viser(page, lampe.x, lampe.y);
  await page.waitForFunction(() => window.__studio?.etat().nuit === true);
  expect(await page.evaluate(() => window.__studio?.etat().section)).toBeNull();
  const bouton = page.getByRole('button', { name: 'Passer en mode jour' });
  await expect(bouton).toBeVisible();
  await bouton.click();
  await page.waitForFunction(() => window.__studio?.etat().nuit === false);
  await expect(page.getByRole('button', { name: 'Passer en mode nuit' })).toBeVisible();
});

test('le titre du panneau a le focus sans cadre, un bouton atteint au clavier en a un', async ({
  page,
}) => {
  await ouvrir(page, '/fr/#contact');
  const titre = page.locator('#titre-panneau');
  await expect(titre).toBeFocused();
  // Le navigateur juge ce focus digne d'un cadre : c'est bien le style qui le retire.
  expect(await titre.evaluate((e) => e.matches(':focus-visible'))).toBe(true);
  await expect(titre).toHaveCSS('outline-style', 'none');

  const retour = page.getByRole('button', { name: 'Retour à la pièce' });
  await expect(retour).toHaveCSS('outline-style', 'none');
  await page.keyboard.press('Shift+Tab');
  await expect(retour).toBeFocused();
  await expect(retour).toHaveCSS('outline-style', 'solid');
  await expect(retour).toHaveCSS('outline-width', '3px');
  // Un lien du panneau aussi, après le titre.
  await page.keyboard.press('Tab');
  const lien = page.locator('.panneau a').first();
  await expect(lien).toBeFocused();
  await expect(lien).toHaveCSS('outline-style', 'solid');
});

test('Échap et Précédent ramènent à la pièce, le focus revient', async ({ page }) => {
  await ouvrir(page, '/fr/');
  await cliquerMenu(page, 'projects');
  await attendreSection(page, 'projects');
  await page.keyboard.press('Escape');
  await attendreSection(page, null);
  if (!estTelephone(page)) {
    await expect(page.locator('nav a[data-section="projects"]')).toBeFocused();
  }
  await cliquerMenu(page, 'education');
  await attendreSection(page, 'education');
  await expect(page).toHaveURL(/#formation$/);
  await page.goBack();
  await attendreSection(page, null);
  await expect(page.locator('.panneau')).toHaveCount(0);
  await page.goForward();
  await attendreSection(page, 'education');
});

test('une adresse directe ouvre la bonne vue ; une section inconnue donne la pièce', async ({
  page,
}) => {
  await ouvrir(page, '/fr/#competences');
  expect(await page.evaluate(() => window.__studio?.etat().section)).toBe('skills');
  await expect(page.locator('#titre-panneau')).toHaveText('Compétences');
  await ouvrir(page, '/en/#guitars');
  await expect(page.locator('#titre-panneau')).toHaveText('Guitar and bass');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await ouvrir(page, '/fr/#inconnue');
  expect(await page.evaluate(() => window.__studio?.etat().section)).toBeNull();
  await expect(page).toHaveURL(/\/fr\/\?debug=1$/);
});

test('changer de langue garde la section ouverte sans recharger la 3D', async ({ page }) => {
  let pieces = 0;
  page.on('request', (r) => {
    if (r.url().endsWith('.glb')) pieces++;
  });
  await ouvrir(page, '/fr/#competences');
  await page.locator('canvas').evaluate((c) => c.setAttribute('data-temoin', '1'));
  await page.getByRole('link', { name: 'English' }).click();
  await expect(page).toHaveURL(/\/en\/\?debug=1#skills$/);
  await expect(page.locator('#titre-panneau')).toHaveText('Skills');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page).toHaveTitle('Loïc Rabearivony · The Studio');
  await expect(page.locator('canvas[data-temoin="1"]')).toHaveCount(1);
  expect(await page.evaluate(() => window.__studio?.etat().section)).toBe('skills');
  await page.getByRole('link', { name: 'Français' }).click();
  await expect(page.locator('#titre-panneau')).toHaveText('Compétences');
  expect(pieces).toBe(1);
});

test('le mouvement dure, sauf si le visiteur demande moins d’animations', async ({ page }) => {
  await ouvrir(page, '/fr/');
  // Le mouvement se mesure en temps réel : sur une machine lente, il peut finir en une seule
  // image. Il est donc observé dans la page, dès le clic, et non après coup depuis le test.
  const observateur = await observerMouvement(page, 'about');
  await cliquerMenu(page, 'about');
  const mouvement = await observateur.evaluate((o) => o.repos);
  expect(mouvement.commence).toBe(true);
  expect(mouvement.duree).toBeGreaterThanOrEqual(DUREE_MOUVEMENT * 1000 - 1);

  await page.emulateMedia({ reducedMotion: 'reduce' });
  await cliquerMenu(page, 'contact');
  await page.waitForFunction(() => window.__studio?.etat().section === 'contact');
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => r(null))));
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => r(null))));
  expect(await page.evaluate(() => window.__studio?.mouvementFini())).toBe(true);
});

test('sans WebGL : une image de la pièce, le même menu et les mêmes panneaux', async ({ page }) => {
  await retirerWebgl(page);
  const pieces: string[] = [];
  page.on('request', (r) => {
    if (r.url().endsWith('.glb')) pieces.push(r.url());
  });
  await page.goto('/fr/');
  await expect(page.locator('.repli img')).toBeVisible();
  await expect(page.locator('canvas')).toHaveCount(0);
  await cliquerMenu(page, 'cv');
  await expect(page.locator('#titre-panneau')).toHaveText('CV');
  await page.getByRole('button', { name: 'Retour à la pièce' }).click();
  await expect(page.locator('.panneau')).toHaveCount(0);
  expect(pieces).toEqual([]);
});

test('échec du .glb : un message et un bouton pour réessayer', async ({ page, surveillance }) => {
  surveillance.erreursAttendues = true;
  await page.route('**/*.glb', (r) => r.abort());
  await page.goto('/fr/?debug=1');
  await expect(page.getByRole('alert')).toContainText('La pièce n’a pas pu être chargée.');
  await page.unroute('**/*.glb');
  await page.getByRole('button', { name: 'Réessayer' }).click();
  await attendreRepos(page);
  await expect(page.locator('canvas')).toHaveCount(1);
});

test('/ envoie vers la langue du navigateur', async ({ browser, baseURL }) => {
  for (const [locale, attendu] of [
    ['fr-FR', '/fr/'],
    ['en-US', '/en/'],
    ['de-DE', '/fr/'],
  ] as const) {
    const ctx = await browser.newContext({ locale, baseURL: baseURL ?? '' });
    const p = await ctx.newPage();
    await p.goto('/');
    await expect(p).toHaveURL(new RegExp(`${attendu}$`));
    await expect(p.locator('html')).toHaveAttribute('lang', attendu.slice(1, 3));
    await ctx.close();
  }
});

test('les pages ont leur langue, leur titre et leur description, sans noindex', async ({
  page,
}) => {
  await page.goto('/en/');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page).toHaveTitle('Loïc Rabearivony · The Studio');
  await expect(page.locator('meta[name="robots"]')).toHaveCount(0);
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /3D portfolio/);
  await page.goto('/fr/');
  await expect(page).toHaveTitle('Loïc Rabearivony · Le Studio');
  await expect(page.locator('meta[name="robots"]')).toHaveCount(0);
});

test('l’en-tête tient sur une ligne à 360 px', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await ouvrir(page, '/fr/');
  const entete = await page.locator('.entete').boundingBox();
  expect(entete?.height).toBe(56);
  for (const s of ['.entete-nom', '.bouton-menu', '.bouton-jour-nuit', '.langues']) {
    const b = await page.locator(s).boundingBox();
    expect(b, s).toBeTruthy();
    if (!b) continue;
    expect(b.y, s).toBeGreaterThanOrEqual(0);
    expect(b.y + b.height, s).toBeLessThanOrEqual(56);
    expect(b.x + b.width, s).toBeLessThanOrEqual(360);
  }
});
