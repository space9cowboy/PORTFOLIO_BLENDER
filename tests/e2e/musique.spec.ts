import type { Locator, Page } from '@playwright/test';
import { TEXTES } from '../../src/i18n';
import {
  attendreMusique,
  attendreSection,
  cliquerMenu,
  estTelephone,
  expect,
  ouvrir,
  pointDe,
  retirerWebgl,
  test,
  viser,
} from './outils';

const TITRES = ['Countryside', 'Oceanside', 'Rainy Forest', 'Cat caffe', 'Morning rain'];

/** État réel de l'élément audio de la page. */
const audio = (page: Page) =>
  page.locator('audio').evaluate((a: HTMLAudioElement) => ({
    pause: a.paused,
    temps: a.currentTime,
    fichier: a.currentSrc.replace(/^.*\/|-[^-]*\.mp3$/g, ''),
  }));

/** Noms des morceaux demandés au serveur, chacun une fois. */
function morceauxDemandes(page: Page): Set<string> {
  const noms = new Set<string>();
  page.on('request', (r) => {
    if (r.url().endsWith('.mp3')) noms.add(new URL(r.url()).pathname);
  });
  return noms;
}

const bouton = (page: Page, nom: string | RegExp) =>
  page.locator('.lecteur').getByRole('button', { name: nom, exact: true });
const titre = (page: Page) => page.locator('.lecteur h3');
const barre = (page: Page) => page.getByRole('slider', { name: 'Position dans le morceau' });
const boutonEntete = (page: Page) => page.locator('.bouton-musique');

/** Ouvre le site sans 3D : le lecteur n'en dépend pas, et ces tests restent courts. */
async function ouvrirSans3D(page: Page, chemin = '/fr/'): Promise<void> {
  await retirerWebgl(page);
  await page.goto(chemin);
  await expect(page.locator('.repli img')).toBeVisible();
}

async function lancerParMenu(page: Page): Promise<void> {
  await ouvrirSans3D(page);
  await cliquerMenu(page, 'music');
  await attendreMusique(page);
}

test('ouvrir Musique par le menu lance le premier morceau, seul fichier téléchargé', async ({
  page,
}) => {
  const demandes = morceauxDemandes(page);
  await ouvrir(page, '/fr/');
  await expect(page.locator('audio')).toHaveCount(1);
  await expect(page.locator('audio')).toHaveAttribute('preload', 'none');
  await expect(boutonEntete(page)).toHaveCount(0);
  expect([...demandes]).toEqual([]);
  await cliquerMenu(page, 'music');
  await attendreMusique(page);
  expect(await audio(page)).toMatchObject({ pause: false, fichier: 'countryside' });
  expect(await page.locator('audio').evaluate((a: HTMLAudioElement) => a.volume)).toBe(0.4);
  await expect(titre(page)).toHaveText('Countryside');
  await expect(bouton(page, 'Pause')).toBeVisible();
  expect(demandes.size).toBe(1);
});

test('ouvrir Musique par la 3D la lance ; le meuble la relance après une pause', async ({
  page,
}) => {
  await ouvrir(page, '/fr/');
  let p = await pointDe(page, 'music');
  await viser(page, p.x, p.y);
  await attendreSection(page, 'music');
  await attendreMusique(page);
  // Elle joue déjà : un clic sur le meuble ne change rien.
  p = await pointDe(page, 'music');
  await viser(page, p.x, p.y);
  expect((await audio(page)).pause).toBe(false);
  await bouton(page, 'Pause').click();
  expect((await audio(page)).pause).toBe(true);
  await viser(page, p.x, p.y);
  await attendreMusique(page);
  expect(await page.evaluate(() => window.__studio?.etat().section)).toBe('music');
});

test('ni l’adresse, ni l’historique, ni la langue, ni les onglets ne lancent la musique', async ({
  page,
}) => {
  const demandes = morceauxDemandes(page);
  await ouvrirSans3D(page, '/fr/#musique');
  const panneau = page.locator('#titre-panneau');
  const silence = async (attendu: string) => {
    await expect(panneau).toHaveText(attendu);
    expect(await audio(page)).toMatchObject({ pause: true, fichier: '' });
    await expect(boutonEntete(page)).toHaveCount(0);
  };
  await silence('Musique');
  await cliquerMenu(page, 'contact');
  await silence('Contact');
  await page.goBack();
  await silence('Musique');
  await page.goBack();
  await page.goForward();
  await silence('Musique');
  const onglets = page.getByRole('navigation', { name: 'Musique et instruments' });
  await onglets.getByRole('link', { name: 'Guitare et basse' }).click();
  await silence('Guitare et basse');
  await onglets.getByRole('link', { name: 'Musique' }).click();
  await silence('Musique');
  await page.getByRole('link', { name: 'English' }).click();
  await silence('Music');
  expect([...demandes]).toEqual([]);
});

test('si le navigateur refuse le son, le lecteur reste prêt, sans message', async ({ page }) => {
  await page.addInitScript(() => {
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      HTMLMediaElement.prototype.play = play;
      return Promise.reject(new DOMException('refusé', 'NotAllowedError'));
    };
  });
  await ouvrirSans3D(page);
  await cliquerMenu(page, 'music');
  await expect(bouton(page, 'Lecture')).toBeVisible();
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(boutonEntete(page)).toHaveCount(0);
  await bouton(page, 'Lecture').click();
  await attendreMusique(page);
});

test('refusée au lever du doigt, la musique part à la fin du même geste sur la 3D', async ({
  page,
}) => {
  // Safari peut ne pas compter `pointerup` comme un geste, mais `touchend` et `click`, si.
  await page.addInitScript(() => {
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      return window.event?.type === 'pointerup'
        ? Promise.reject(new DOMException('refusé', 'NotAllowedError'))
        : play.call(this);
    };
  });
  await ouvrir(page, '/fr/');
  const p = await pointDe(page, 'music');
  await viser(page, p.x, p.y);
  await attendreSection(page, 'music');
  await attendreMusique(page);
});

test('pause, reprise au même endroit, déplacement au clavier et stop', async ({ page }) => {
  await lancerParMenu(page);
  await barre(page).focus();
  await page.keyboard.press('End');
  await page.keyboard.press('Home');
  // Plusieurs pas : la musique avance pendant ce temps, d'où des bornes larges.
  for (let i = 0; i < 5; i++) await page.keyboard.press('PageUp');
  await expect.poll(async () => (await audio(page)).temps).toBeGreaterThan(30);
  await bouton(page, 'Pause').click();
  const { temps } = await audio(page);
  await expect(bouton(page, 'Lecture')).toBeVisible();
  const [min, s] = [Math.floor(temps / 60), String(Math.floor(temps % 60)).padStart(2, '0')];
  await expect(barre(page)).toHaveAttribute('aria-valuetext', `${min} min ${s} sur 1 min 32`);
  await expect(page.locator('.temps-ecoule')).toHaveText(`${min}:${s}`);

  // En pause, une flèche déplace d'une seconde.
  await barre(page).focus();
  await page.keyboard.press('ArrowRight');
  expect((await audio(page)).temps).toBe(Math.floor(temps) + 1);
  await bouton(page, 'Lecture').click();
  await attendreMusique(page);
  expect((await audio(page)).temps).toBeGreaterThan(Math.floor(temps));

  await bouton(page, 'Stop').click();
  expect(await audio(page)).toMatchObject({ pause: true, temps: 0 });
  await expect(page.locator('.temps-ecoule')).toHaveText('0:00');
  await expect(bouton(page, 'Lecture')).toBeVisible();
});

test('la barre ne saute pas pendant qu’on la déplace', async ({ page }) => {
  await lancerParMenu(page);
  const b = await barre(page).boundingBox();
  if (!b) throw new Error('barre absente');
  const y = b.y + b.height / 2;
  await page.mouse.move(b.x + 10, y);
  await page.mouse.down();
  await page.mouse.move(b.x + b.width * 0.5, y, { steps: 4 });
  const tenue = await barre(page).inputValue();
  expect(Number(tenue)).toBeGreaterThan(35);
  await attendreMusique(page); // la musique avance, la barre non
  expect((await audio(page)).temps).toBeLessThan(Number(tenue));
  expect(await barre(page).inputValue()).toBe(tenue);
  await page.mouse.up();
  await expect.poll(async () => (await audio(page)).temps).toBeGreaterThanOrEqual(Number(tenue));
  // Puis elle suit de nouveau la musique.
  await expect.poll(() => barre(page).inputValue()).not.toBe(tenue);
});

test('un geste annulé sur la barre ne change rien : elle suit de nouveau la musique', async ({
  page,
}) => {
  await lancerParMenu(page);
  const b = await barre(page).boundingBox();
  if (!b) throw new Error('barre absente');
  const cdp = await page.context().newCDPSession(page);
  const point = { x: b.x + b.width * 0.5, y: b.y + b.height / 2 };
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [point] });
  await expect.poll(async () => Number(await barre(page).inputValue())).toBeGreaterThan(35);
  // Le navigateur reprend le geste, par exemple pour un appel : `pointercancel`, sans `pointerup`.
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchCancel', touchPoints: [] });
  await expect.poll(async () => Number(await barre(page).inputValue())).toBeLessThan(35);
  expect((await audio(page)).temps).toBeLessThan(35);
  const reprise = await barre(page).inputValue();
  await expect.poll(() => barre(page).inputValue()).not.toBe(reprise);
});

test('la liste lance un morceau et marque celui en cours ; les durées sont justes', async ({
  page,
}) => {
  await ouvrirSans3D(page, '/fr/#musique');
  const liste = page.getByRole('list', { name: 'Morceaux' }).getByRole('button');
  await expect(liste).toHaveCount(TITRES.length);
  for (const i of [3, 1, 2, 4, 0]) {
    const ligne = liste.nth(i);
    await ligne.click();
    await attendreMusique(page);
    await expect(titre(page)).toHaveText(TITRES[i] ?? '');
    await expect(page.locator('.morceaux [aria-current="true"]')).toHaveCount(1);
    await expect(ligne).toHaveAttribute('aria-current', 'true');
    await expect(ligne.locator('svg')).toHaveCount(1); // marqué par une forme, pas la couleur
    await expect(ligne).toHaveCSS('font-weight', '600');
    const duree = await page.locator('audio').evaluate((a: HTMLAudioElement) => a.duration);
    const [min, s] = [Math.floor(duree / 60), String(Math.floor(duree % 60)).padStart(2, '0')];
    await expect(ligne.locator('.morceau-duree')).toHaveText(`${min}:${s}`);
  }
});

test('la fin d’un morceau lance le suivant, et le dernier ramène au premier', async ({ page }) => {
  await lancerParMenu(page);
  const finir = async () => {
    await barre(page).focus();
    await page.keyboard.press('End');
  };
  await finir();
  await expect(titre(page)).toHaveText('Oceanside');
  await attendreMusique(page);
  expect(await audio(page)).toMatchObject({ pause: false, fichier: 'oceanside' });
  await page.getByRole('button', { name: /^Morning rain/ }).click();
  await attendreMusique(page);
  await finir();
  await expect(titre(page)).toHaveText('Countryside');
  await attendreMusique(page);
  expect(await audio(page)).toMatchObject({ pause: false, fichier: 'countryside' });
});

test('Précédent et Suivant : en lecture ils enchaînent, en pause ils attendent', async ({
  page,
}) => {
  await lancerParMenu(page);
  await bouton(page, 'Morceau suivant').click();
  await attendreMusique(page);
  expect((await audio(page)).fichier).toBe('oceanside');
  await bouton(page, 'Pause').click();
  const demandes = morceauxDemandes(page);
  await bouton(page, 'Morceau précédent').click();
  await bouton(page, 'Morceau précédent').click();
  await expect(titre(page)).toHaveText('Morning rain');
  await expect(page.locator('.temps-ecoule')).toHaveText('0:00');
  expect((await audio(page)).pause).toBe(true);
  expect([...demandes]).toEqual([]);
  await bouton(page, 'Lecture').click();
  await attendreMusique(page);
  expect((await audio(page)).fichier).toBe('morning-rain');
});

test('la musique continue ailleurs ; le bouton de l’en-tête la coupe et la relance', async ({
  page,
}) => {
  await lancerParMenu(page);
  await cliquerMenu(page, 'skills');
  await expect(page.locator('#titre-panneau')).toHaveText('Compétences');
  await attendreMusique(page);
  await page.getByRole('button', { name: 'Mettre la musique en pause' }).click();
  const { pause, temps } = await audio(page);
  expect(pause).toBe(true);
  await page.getByRole('button', { name: 'Relancer la musique' }).click();
  await attendreMusique(page);
  expect((await audio(page)).temps).toBeGreaterThanOrEqual(temps);

  // Une pause voulue reste une pause à travers les onglets ; Stop retire le bouton.
  await page.getByRole('button', { name: 'Mettre la musique en pause' }).click();
  await cliquerMenu(page, 'guitares');
  await page.locator('.onglets').getByRole('link', { name: 'Musique' }).click();
  await expect(bouton(page, 'Lecture')).toBeVisible();
  expect((await audio(page)).pause).toBe(true);
  await bouton(page, 'Stop').click();
  await expect(boutonEntete(page)).toHaveCount(0);
});

test('échec du téléchargement : un message, puis Lecture réessaie', async ({
  page,
  surveillance,
}) => {
  surveillance.erreursAttendues = true;
  await page.route('**/*.mp3', (r) => r.abort());
  await ouvrirSans3D(page);
  await cliquerMenu(page, 'music');
  const message = page.locator('.panneau').getByRole('alert');
  await expect(message).toHaveText(TEXTES.fr.musique.erreur);
  await expect(bouton(page, 'Lecture')).toBeVisible();
  await expect(boutonEntete(page)).toHaveCount(0);
  await page.unroute('**/*.mp3');
  await bouton(page, 'Lecture').click();
  await attendreMusique(page);
  await expect(message).toHaveCount(0);
});

test('l’affichage suit l’élément audio, même coupé par le système ou page cachée', async ({
  page,
}) => {
  await lancerParMenu(page);
  await page.locator('audio').evaluate((a: HTMLAudioElement) => a.pause());
  await expect(bouton(page, 'Lecture')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Relancer la musique' })).toBeVisible();

  const montrer = (etat: 'hidden' | 'visible') =>
    page.evaluate((e) => {
      Object.defineProperty(document, 'visibilityState', { value: e, configurable: true });
      document.dispatchEvent(new Event('visibilitychange'));
    }, etat);
  // En pause avant d'être cachée : elle le reste au retour.
  await montrer('hidden');
  await montrer('visible');
  expect((await audio(page)).pause).toBe(true);
  await bouton(page, 'Lecture').click();
  await attendreMusique(page);
  await montrer('hidden');
  expect((await audio(page)).pause).toBe(true);
  await montrer('visible');
  await attendreMusique(page);
});

test('les onglets changent de vue, d’adresse et de titre ; Précédent revient', async ({ page }) => {
  await ouvrir(page, '/fr/#musique');
  const onglets = page.getByRole('navigation', { name: 'Musique et instruments' });
  const musique = onglets.getByRole('link', { name: 'Musique' });
  const guitares = onglets.getByRole('link', { name: 'Guitare et basse' });
  await expect(musique).toHaveAttribute('aria-current', 'page');
  await expect(guitares).not.toHaveAttribute('aria-current');
  await expect(guitares).toHaveAttribute('href', '/fr/#guitares');
  await guitares.click();
  await attendreSection(page, 'guitares');
  await expect(page).toHaveURL(/#guitares$/);
  await expect(page.locator('#titre-panneau')).toHaveText('Guitare et basse');
  await expect(page.locator('#titre-panneau')).toBeFocused();
  await expect(guitares).toHaveAttribute('aria-current', 'page');
  await expect(musique).not.toHaveAttribute('aria-current');
  await page.goBack();
  await attendreSection(page, 'music');
  await expect(musique).toHaveAttribute('aria-current', 'page');
  // Aucun onglet ailleurs.
  await cliquerMenu(page, 'tennis');
  await expect(page.locator('#titre-panneau')).toHaveText('Tennis');
  await expect(onglets).toHaveCount(0);
});

test('un clic avec modificateur sur un onglet reste un lien', async ({ page, context }) => {
  test.skip(estTelephone(page), 'pas de touche au doigt');
  await ouvrirSans3D(page, '/fr/#musique');
  const nouvelle = context.waitForEvent('page');
  await page
    .locator('.onglets')
    .getByRole('link', { name: 'Guitare et basse' })
    .click({ modifiers: ['ControlOrMeta'] });
  await expect(await nouvelle).toHaveURL(/\/fr\/#guitares$/);
  await expect(page.locator('#titre-panneau')).toHaveText('Musique');
});

test('le lecteur s’utilise au clavier, avec des zones tactiles de 44 px', async ({ page }) => {
  await ouvrirSans3D(page, '/fr/#musique');
  await expect(page.locator('#titre-panneau')).toBeFocused();
  const suite: string[] = [];
  const attendus = 2 + 4 + 1 + TITRES.length + 1;
  for (let i = 0; i < attendus; i++) {
    await page.keyboard.press('Tab');
    const actif: Locator = page.locator('.panneau :focus');
    suite.push(
      await actif.evaluate((e) => (e.getAttribute('aria-label') ?? e.textContent ?? '').trim()),
    );
    const b = await actif.boundingBox();
    expect(b?.height, suite.at(-1)).toBeGreaterThanOrEqual(44);
    expect(b?.width, suite.at(-1)).toBeGreaterThanOrEqual(44);
  }
  expect(suite).toEqual([
    'Musique',
    'Guitare et basse',
    'Morceau précédent',
    'Lecture',
    'Stop',
    'Morceau suivant',
    'Position dans le morceau',
    'Countryside1:32',
    'Oceanside1:42',
    'Rainy Forest1:39',
    'Cat caffe2:12',
    'Morning rain1:04',
    'Page des morceaux',
  ]);
  // Entrée sur un morceau de la liste, Espace sur Pause.
  await page.locator('.morceaux button').nth(2).focus();
  await page.keyboard.press('Enter');
  await attendreMusique(page);
  await bouton(page, 'Pause').focus();
  await page.keyboard.press('Space');
  await expect(bouton(page, 'Lecture')).toBeFocused();
  expect((await audio(page)).pause).toBe(true);
});

test('titre, commandes et barre se voient sans défiler, le crédit mène à la page', async ({
  page,
}) => {
  await lancerParMenu(page);
  for (const visible of [
    titre(page),
    ...['Morceau précédent', 'Pause', 'Stop', 'Morceau suivant'].map((n) => bouton(page, n)),
    barre(page),
    page.locator('.temps-ecoule'),
  ]) {
    await expect(visible).toBeInViewport({ ratio: 1 });
  }
  const credit = page.locator('.credit');
  await expect(credit).toContainText('Musique de TAD, licence CC0.');
  await expect(credit.getByRole('link')).toHaveAttribute(
    'href',
    'https://opengameart.org/content/lofi-compilation',
  );
});

for (const langue of ['fr', 'en'] as const) {
  test(`l’en-tête tient sur une ligne à 360 px avec le bouton de musique (${langue})`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await retirerWebgl(page);
    await page.goto(`/${langue}/`);
    await cliquerMenu(page, 'music');
    await expect(boutonEntete(page)).toBeVisible();
    let droite = 0;
    for (const s of [
      '.entete-nom',
      '.bouton-menu',
      '.bouton-musique',
      '.bouton-jour-nuit',
      '.langues',
    ]) {
      const b = await page.locator(s).boundingBox();
      if (!b) throw new Error(`${s} absent`);
      expect(b.x, `${s} ne recouvre pas son voisin`).toBeGreaterThanOrEqual(droite);
      expect(b.y, s).toBeGreaterThanOrEqual(0);
      expect(b.y + b.height, s).toBeLessThanOrEqual(56);
      droite = b.x + b.width;
    }
    expect(droite, 'la marge de droite reste').toBeLessThanOrEqual(350);
    // Le nom n'est pas coupé.
    const nom = page.locator('.entete-nom');
    expect(await nom.evaluate((e) => e.scrollWidth <= e.clientWidth)).toBe(true);
  });
}
