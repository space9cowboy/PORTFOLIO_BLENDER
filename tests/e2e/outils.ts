import { test as base, expect, type Page } from '@playwright/test';

export interface Pose {
  nom: string;
  type: string;
  position: number[];
  rotation: number[];
  triangles: number;
  deformation: number;
  repos: { position: number[]; rotation: number[]; triangles: number; course: number };
}

export interface BugVu {
  numero: number;
  visible: boolean;
  attrape: boolean;
  marche: boolean;
  position: number[];
  x: number;
  y: number;
}

/** Accès au mode de contrôle (`?debug=1`) depuis les tests. */
export interface Studio {
  etat(): { section: string | null; langue: string; nuit: boolean; chargement: string };
  mouvementFini(): boolean;
  points(rayon: number): Record<string, { x: number; y: number; pixels: number } | null>;
  /** Point cliquable d'une seule section. */
  point(cle: string, rayon: number): { x: number; y: number; pixels: number } | null;
  /** Mouvements en cours, hors caméra et bugs. */
  mouvements(): { nom: string; type: string; cle: string }[];
  poses(cle: string): Pose[];
  bugs(): BugVu[];
  essaiBug(numero: number, rayonDisque: number, rayon: number): number;
  /** Avancement du fondu de la vapeur, de 0 (absente) à 1. */
  vapeur(): number;
  /** Angle de chaque aiguille de l'horloge, en degrés à partir de midi. */
  aiguilles(): Record<string, number>;
  compteur(): { attrapes: number; total: number };
  /** Images rendues par le site depuis le chargement. */
  images(): number;
  essaiClics(rayon: number): {
    cle: string;
    zone: { x: number; y: number; pixels: number } | null;
    avec: number;
    sans: number;
    total: number;
  }[];
  reculs(): Record<string, number>;
  zone(cle: string): { x: number; y: number; pixels: number } | null;
  appels(): { appels: number; triangles: number };
  /** Mode de la carte de lumière affichée : `jour` ou `nuit`. */
  carte(): string;
  rayons: { souris: number; doigt: number };
}

declare global {
  interface Window {
    __studio?: Studio;
  }
}

export const SECTIONS = [
  'about',
  'skills',
  'experience',
  'projects',
  'education',
  'cv',
  'music',
  'guitares',
  'tennis',
  'basket',
  'drawing',
  'contact',
] as const;
export const PASSIONS = ['music', 'guitares', 'tennis', 'basket', 'drawing'];

/**
 * Surveille chaque page : aucune erreur dans la console, aucune requête vers un autre domaine.
 * Un test qui provoque une erreur exprès la déclare avec `surveillance.erreursAttendues = true`.
 */
export const test = base.extend<{ surveillance: { erreursAttendues: boolean } }>({
  surveillance: [
    async ({ page, baseURL }, use) => {
      const etat = { erreursAttendues: false };
      const erreurs: string[] = [];
      const exterieures: string[] = [];
      const origine = new URL(baseURL ?? 'http://localhost').origin;
      page.on('console', (m) => {
        if (m.type() === 'error') erreurs.push(m.text());
      });
      page.on('pageerror', (e) => erreurs.push(e.message));
      page.on('request', (r) => {
        const u = r.url();
        if (/^(data|blob):/.test(u)) return;
        if (new URL(u).origin !== origine) exterieures.push(u);
      });
      await use(etat);
      expect(exterieures, 'requêtes vers un autre domaine').toEqual([]);
      if (!etat.erreursAttendues) expect(erreurs, 'erreurs dans la console').toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

export function estTelephone(page: Page): boolean {
  return (page.viewportSize()?.width ?? 1000) < 768;
}

/** Attend que la pièce soit chargée et que la caméra ait fini son mouvement. */
export async function attendreRepos(page: Page): Promise<void> {
  await page.waitForFunction(() => window.__studio?.mouvementFini() === true, null, {
    timeout: 60_000,
  });
}

/**
 * À installer avant un clic du menu : observe, dans la page, le mouvement vers une section.
 * `repos` donne, une fois la caméra arrêtée, si le mouvement a commencé (`mouvementFini()`
 * faux au moins une fois) et le temps écoulé depuis le clic, en millisecondes.
 */
export function observerMouvement(page: Page, cle: string) {
  return page.evaluateHandle((c) => {
    let clic = 0;
    let commence = false;
    const surSection = () => window.__studio?.etat().section === c;
    const noter = () => {
      if (surSection() && window.__studio?.mouvementFini() === false) commence = true;
    };
    const surLien = (e: Event) =>
      e.target instanceof Element && e.target.closest(`.menu a[data-section="${c}"]`) !== null;
    // Avant le site, l'heure du clic ; après lui, un premier relevé, avant toute image.
    addEventListener('click', (e) => surLien(e) && (clic = performance.now()), true);
    addEventListener('click', (e) => surLien(e) && noter());
    const repos = new Promise<{ commence: boolean; duree: number }>((finir) => {
      const image = () => {
        noter();
        if (clic > 0 && surSection() && window.__studio?.mouvementFini()) {
          finir({ commence, duree: performance.now() - clic });
        } else requestAnimationFrame(image);
      };
      requestAnimationFrame(image);
    });
    return { repos };
  }, cle);
}

export async function attendreSection(page: Page, cle: string | null): Promise<void> {
  await page.waitForFunction((c) => window.__studio?.etat().section === c, cle);
  await attendreRepos(page);
}

export async function ouvrir(page: Page, chemin: string): Promise<void> {
  const separateur = chemin.includes('#') ? chemin.indexOf('#') : chemin.length;
  await page.goto(chemin.slice(0, separateur) + '?debug=1' + chemin.slice(separateur));
  await attendreRepos(page);
}

/** Clique sur un lien du menu, en ouvrant d'abord le menu ou le groupe des passions. */
export async function cliquerMenu(page: Page, cle: string): Promise<void> {
  const menu = page.getByRole('button', { name: /^(Menu)$/ });
  if (await menu.isVisible()) await menu.click();
  else if (PASSIONS.includes(cle)) {
    await page.locator('.groupe-titre').click();
  }
  await page.locator(`.menu a[data-section="${cle}"]`).click();
}

/** Tolérance d'un clic, selon qu'il vient d'une souris ou d'un doigt. */
export function rayonDe(page: Page): number {
  return estTelephone(page) ? 14 : 6;
}

/** Point où un clic ouvre la section dans la vue en cours. */
export async function pointDe(page: Page, cle: string): Promise<{ x: number; y: number }> {
  const p = await page.evaluate(({ c, r }) => window.__studio?.point(c, r) ?? null, {
    c: cle,
    r: rayonDe(page),
  });
  if (!p) throw new Error(`aucun point cliquable pour ${cle}`);
  return p;
}

/** Clique (ou touche) un point de l'écran. */
export async function viser(page: Page, x: number, y: number): Promise<void> {
  if (estTelephone(page)) await page.touchscreen.tap(x, y);
  else await page.mouse.click(x, y);
}

/** À appeler avant d'ouvrir la page : le navigateur n'a plus WebGL. */
export async function retirerWebgl(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const getContext = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (
      this: HTMLCanvasElement,
      type: string,
      ...args: unknown[]
    ) {
      if (/webgl/.test(type)) return null;
      return (getContext as (...a: unknown[]) => unknown).call(this, type, ...args);
    } as typeof HTMLCanvasElement.prototype.getContext;
  });
}

/**
 * Attend deux secondes de suite, pendant une pause des bugs, sans autre image que celle de
 * l'horloge à chaque seconde : la preuve que plus rien d'autre ne bouge. Les bugs ont une pause
 * commune de plus de 3 s avant 13 s.
 */
export async function attendrePause(page: Page): Promise<void> {
  await page.evaluate(
    () =>
      new Promise<void>((finir) => {
        const s = window.__studio;
        let images = -1;
        let seconde = -1;
        let debut = 0;
        const minuterie = setInterval(() => {
          const i = s?.images() ?? 0;
          const angle = s?.aiguilles().secondes ?? 0;
          // Une image de trop : ni l'horloge ni une pause ne l'expliquent.
          const enTrop = i - images > (angle !== seconde ? 1 : 0);
          images = i;
          seconde = angle;
          if (enTrop || s?.bugs().some((b) => b.marche)) {
            debut = performance.now();
          } else if (performance.now() - debut > 2000) {
            clearInterval(minuterie);
            finir();
          }
        }, 50);
      }),
  );
}

/** Attend que la musique joue vraiment : l'élément n'est plus en pause et son temps avance. */
export async function attendreMusique(page: Page): Promise<void> {
  await page.waitForFunction(() => {
    const a = document.querySelector('audio');
    if (!a || a.paused) return false;
    const avant = Number(a.dataset.temoin ?? a.currentTime);
    a.dataset.temoin = String(a.currentTime);
    return a.currentTime > avant;
  });
  await page.locator('audio').evaluate((a) => delete a.dataset.temoin);
}
