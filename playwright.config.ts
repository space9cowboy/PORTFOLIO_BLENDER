import { defineConfig, devices } from '@playwright/test';

const PORT = 4173;

// Le site construit est servi par `vite preview`. WebGL est rendu par logiciel (SwiftShader) :
// les images par seconde mesurées ici ne sont pas représentatives et ne sont pas testées.
export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 120_000,
  expect: { timeout: 20_000 },
  fullyParallel: true,
  workers: 2,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: 'retain-on-failure',
    locale: 'fr-FR',
    launchOptions: {
      args: [
        '--use-angle=swiftshader',
        '--enable-unsafe-swiftshader',
        '--ignore-gpu-blocklist',
        // Musique lue sans carte son, comme sur la CI : une vraie sortie peut tarder à s'ouvrir.
        '--disable-audio-output',
      ],
    },
  },
  projects: [
    {
      name: 'ordinateur',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
    },
    {
      name: 'telephone',
      use: {
        ...devices['Pixel 7'],
        viewport: { width: 390, height: 844 },
        deviceScaleFactor: 2,
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
  webServer: {
    command: `npm run build && npm run preview -- --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}/fr/`,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
});
