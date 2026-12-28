import type { Page } from '@playwright/test';
import { TEXTES } from '../../src/i18n';
import type { Langue } from '../../src/i18n/types';
import { chaines } from '../textes';
import {
  attendreSection,
  cliquerMenu,
  estTelephone,
  expect,
  ouvrir,
  pointDe,
  retirerWebgl,
  SECTIONS,
  test,
} from './outils';

const SITE = 'https://loicrabearivony.vercel.app';
const CV = {
  fr: '/cv/Loic-Rabearivony-CV-FR.pdf',
  en: '/cv/Loic-Rabearivony-CV-EN.pdf',
} as const;

/** Ouvre chaque section par le menu, et vérifie que chacun de ses textes est affiché. */
async function verifierSections(page: Page, langue: Langue): Promise<void> {
  const panneau = page.locator('.panneau');
  for (const cle of SECTIONS) {
    const section = TEXTES[langue].sections[cle];
    await cliquerMenu(page, cle);
    await expect(page.locator('#titre-panneau')).toHaveText(section.titre);
    await expect(page.locator('#titre-panneau')).toBeFocused();
    for (const texte of chaines(section.contenu)) await expect(panneau).toContainText(texte);
  }
}

/** Défilement du panneau : position, et reste à parcourir. */
function defilement(page: Page): Promise<{ haut: number; reste: number }> {
  return page.locator('.panneau').evaluate((p) => ({
    haut: p.scrollTop,
    reste: p.scrollHeight - p.clientHeight - p.scrollTop,
  }));
}

/**
 * Appuie sur une touche jusqu'à la position voulue. Avec le rendu logiciel des tests, très lent
 * quand plusieurs navigateurs tournent, Chromium reçoit parfois la touche sans faire défiler
 * (mesuré en P03 : jusqu'à 8 %, et 0 sur 232 avec une carte graphique). D'où un nouvel appui.
 */
async function toucheJusqua(
  page: Page,
  touche: string,
  arrive: (d: { haut: number; reste: number }) => boolean,
): Promise<void> {
  await expect(async () => {
    await page.keyboard.press(touche);
    await expect.poll(async () => arrive(await defilement(page)), { timeout: 2_000 }).toBe(true);
  }).toPass({ timeout: 15_000 });
}

/**
 * Répète un geste jusqu'à ce que `verifier` passe. Comme les touches, un geste peut se perdre
 * avec le rendu logiciel. De plus, une touche peut agir plusieurs secondes après son appui
 * (mesuré en P03b : jusqu'à 5,7 s) : un appui en trop de `toucheJusqua` peut alors remonter le
 * panneau. Les vérifications sont donc dans la boucle, et non après elle.
 */
async function gesteJusqua(
  geste: () => Promise<unknown>,
  verifier: () => Promise<void>,
): Promise<void> {
  await expect(async () => {
    await geste();
    await verifier();
  }).toPass({ timeout: 30_000, intervals: [100] });
}

for (const langue of ['fr', 'en'] as const) {
  test(`chaque section affiche son contenu (${langue})`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await ouvrir(page, `/${langue}/`);
    await verifierSections(page, langue);
  });

  test(`sans WebGL, les panneaux et les CV restent accessibles (${langue})`, async ({ page }) => {
    await retirerWebgl(page);
    await page.goto(`/${langue}/`);
    await expect(page.locator('.repli img')).toBeVisible();
    await verifierSections(page, langue);
    await cliquerMenu(page, 'cv');
    const telechargement = page.waitForEvent('download');
    await page.locator('.panneau a').first().click();
    expect((await telechargement).suggestedFilename()).toBe(CV[langue].slice(4));
  });

  test(`les CV se téléchargent, celui de la langue en premier (${langue})`, async ({ page }) => {
    await retirerWebgl(page);
    await page.goto(`/${langue}/#${TEXTES[langue].sections.cv.ancre}`);
    const liens = page.locator('.panneau a');
    await expect(liens).toHaveText(
      langue === 'fr'
        ? ['Télécharger le CV (français)', 'Télécharger le CV (anglais)']
        : ['Download the CV (English)', 'Download the CV (French)'],
    );
    const ordre = langue === 'fr' ? [CV.fr, CV.en] : [CV.en, CV.fr];
    for (const [i, chemin] of ordre.entries()) {
      await expect(liens.nth(i)).toHaveAttribute('href', chemin);
      const reponse = await page.request.get(chemin);
      expect(reponse.status()).toBe(200);
      expect(reponse.headers()['content-type']).toBe('application/pdf');
      expect((await reponse.body()).subarray(0, 5).toString()).toBe('%PDF-');
    }
  });

  test(`les liens de contact ont les bonnes adresses (${langue})`, async ({ page }) => {
    await retirerWebgl(page);
    await page.goto(`/${langue}/#contact`);
    const panneau = page.locator('.panneau');
    await expect(panneau.locator('a')).toHaveCount(3);
    const courriel = panneau.locator('a[href="mailto:rabetsanta@gmail.com"]');
    await expect(courriel).toHaveText('rabetsanta@gmail.com');
    await expect(courriel).not.toHaveAttribute('target');
    for (const href of [
      'https://www.linkedin.com/in/loic-rabearivony/',
      'https://github.com/space9cowboy',
    ]) {
      const lien = panneau.locator(`a[href="${href}"]`);
      await expect(lien).toBeVisible();
      await expect(lien).toHaveAttribute('target', '_blank');
      await expect(lien).toHaveAttribute('rel', 'noopener noreferrer');
    }
  });
}

test('un contenu long défile jusqu’à sa dernière ligne, sans bouger la pièce', async ({ page }) => {
  // Sur un écran d'ordinateur haut, tout tient : une fenêtre basse oblige à défiler.
  if (!estTelephone(page)) await page.setViewportSize({ width: 1280, height: 560 });
  await ouvrir(page, '/fr/');
  const ensemble = await pointDe(page, 'about');
  await cliquerMenu(page, 'experience');
  await attendreSection(page, 'experience');
  await page.waitForFunction(() => window.__studio?.mouvements().length === 0);
  const vue = () => page.evaluate(() => window.__studio?.zone('experience'));
  const avant = await vue();

  const panneau = page.locator('.panneau');
  const derniere = panneau.locator('li').last();
  const retour = page.getByRole('button', { name: 'Retour à la pièce' });
  await expect(derniere).not.toBeInViewport({ ratio: 1 });
  const cadre = await panneau.boundingBox();
  if (!cadre) throw new Error('panneau sans cadre');
  const x = cadre.x + cadre.width / 2;
  const y = cadre.y + cadre.height / 2;

  // Au clavier, dès l'ouverture : le focus est sur le titre.
  await toucheJusqua(page, 'End', (d) => d.reste <= 1);
  await expect(derniere).toBeInViewport({ ratio: 1 });
  await expect(retour).toBeInViewport({ ratio: 1 });
  await toucheJusqua(page, 'Home', (d) => d.haut === 0);

  // Au doigt sur téléphone, à la molette sur ordinateur, au-delà de la fin du texte.
  const cdp = await page.context().newCDPSession(page);
  // Un vrai glissement, appui par appui : sous Linux (la CI), `Input.synthesizeScrollGesture`
  // ne fait rien défiler.
  const doigt = async () => {
    const toucher = (type: 'touchStart' | 'touchMove' | 'touchEnd', haut?: number) =>
      cdp.send('Input.dispatchTouchEvent', {
        type,
        touchPoints: haut === undefined ? [] : [{ x, y: haut }],
      });
    await toucher('touchStart', y + 100);
    for (let i = 1; i <= 10; i++) await toucher('touchMove', y + 100 - i * 20);
    await toucher('touchEnd');
  };
  const molette = async () => {
    for (let i = 0; i < 12; i++) await page.mouse.wheel(0, 200);
  };
  if (!estTelephone(page)) await page.mouse.move(x, y);
  await gesteJusqua(estTelephone(page) ? doigt : molette, async () => {
    await expect
      .poll(async () => (await defilement(page)).reste, { timeout: 1_000 })
      .toBeLessThanOrEqual(1);
    await expect(derniere).toBeInViewport({ ratio: 1, timeout: 1_000 });
    await expect(retour).toBeInViewport({ ratio: 1, timeout: 1_000 });
  });
  expect(await vue()).toEqual(avant);

  // Une autre section repart du haut.
  await cliquerMenu(page, 'projects');
  await attendreSection(page, 'projects');
  expect((await defilement(page)).haut).toBe(0);
  await expect(page.locator('#titre-panneau')).toBeInViewport({ ratio: 1 });

  // La pièce n'a ni tourné ni zoomé.
  await retour.click();
  await attendreSection(page, null);
  const apres = await pointDe(page, 'about');
  expect(Math.hypot(apres.x - ensemble.x, apres.y - ensemble.y)).toBeLessThan(2);
});

test('les pages se trouvent et se partagent : hreflang, Open Graph, sans noindex', async ({
  page,
}) => {
  await retirerWebgl(page);
  await page.goto('/fr/');
  for (const chemin of ['/', '/fr/', '/en/']) {
    // Le HTML tel que le lit un moteur de recherche, sans lancer ses scripts.
    const tete = await page.evaluate(async (c) => {
      const html = await (await fetch(c)).text();
      const doc = new DOMParser().parseFromString(html, 'text/html');
      const og = [...doc.querySelectorAll('meta[property^="og:"]')];
      return {
        noindex: /noindex/i.test(html),
        titre: doc.title,
        description: doc.querySelector('meta[name="description"]')?.getAttribute('content'),
        alternatives: Object.fromEntries(
          [...doc.querySelectorAll('link[rel="alternate"][hreflang]')].map((l) => [
            l.getAttribute('hreflang'),
            l.getAttribute('href'),
          ]),
        ),
        og: Object.fromEntries(
          og.map((m) => [m.getAttribute('property'), m.getAttribute('content')]),
        ),
      };
    }, chemin);
    expect(tete.noindex, chemin).toBe(false);
    expect(tete.alternatives, chemin).toEqual({
      fr: `${SITE}/fr/`,
      en: `${SITE}/en/`,
      'x-default': `${SITE}/`,
    });
    expect(tete.og, chemin).toMatchObject({
      'og:title': tete.titre,
      'og:description': tete.description,
      'og:url': SITE + chemin,
      'og:image': `${SITE}/partage.jpg`,
      'og:image:width': '1200',
      'og:image:height': '630',
    });
  }
  const image = await page.request.get('/partage.jpg');
  expect(image.headers()['content-type']).toBe('image/jpeg');
  const taille = await page.evaluate(async () => {
    const i = new Image();
    i.src = '/partage.jpg';
    await i.decode();
    return [i.naturalWidth, i.naturalHeight];
  });
  expect(taille).toEqual([1200, 630]);
});
