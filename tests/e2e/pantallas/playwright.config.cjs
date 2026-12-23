// N9.565: todas las pantallas con Playwright Test. En local y en Pruebas sirve `site/`; con URL=https://… mira la web publicada.
//   npx playwright test -c tests/e2e/pantallas                      (todo)
//   npx playwright test -c tests/e2e/pantallas --project=movil-en -g familia
const { defineConfig, devices } = require('playwright/test'), path = require('path');
const URL_WEB = (process.env.URL || 'http://localhost:8791/').replace(/\/*$/, '/'), RAIZ = path.join(__dirname, '../../..');
// Pixel 9a: 412 × 923 de pantalla, 412 × 762 lo que deja ver Chrome con su barra
const movil = { ...devices['Pixel 9'], viewport: { width: 412, height: 762 }, deviceScaleFactor: 1, colorScheme: 'dark' };
module.exports = defineConfig({
  testDir: __dirname, outputDir: path.join(RAIZ, 'test-results'), fullyParallel: true, forbidOnly: !!process.env.CI, retries: process.env.CI ? 1 : 0, workers: process.env.URL ? 1 : process.env.CI ? 2 : 4, maxFailures: process.env.URL ? 6 : 0, timeout: 60000,
  reporter: process.env.CI ? [['list'], ['github'], ['html', { open: 'never', outputFolder: path.join(RAIZ, 'playwright-report') }]] : [['line']],
  snapshotPathTemplate: '{testDir}/capturas/{projectName}/{arg}{ext}', expect: { toHaveScreenshot: { maxDiffPixels: 60, threshold: 0.1 } }, updateSnapshots: 'none',      // N9.602
  // las letras, dibujadas igual en cualquier máquina: sin esto GitHub y la sesión las suavizan distinto y ninguna captura coincide
  use: { launchOptions: { args: ['--font-render-hinting=none', '--disable-lcd-text'] }, baseURL: URL_WEB, serviceWorkers: 'block', screenshot: 'only-on-failure', trace: 'off' },
  webServer: process.env.URL ? undefined : { command: 'npx --yes http-server@14.1.1 site -p 8791 --silent', cwd: RAIZ, url: URL_WEB, reuseExistingServer: true },
  projects: [
    { name: 'movil-es', use: { ...movil, locale: 'es-ES' } },
    { name: 'movil-en', use: { ...movil, locale: 'en-GB' } },
    { name: 'movil-estrecho', use: { ...movil, viewport: { width: 360, height: 640 }, locale: 'es-ES', colorScheme: 'light' } },
    { name: 'escritorio', use: { ...devices['Desktop Chrome'], locale: 'es-ES' } },
    // N9.605: el motor del iPhone; las capturas (aspecto) y axe ya se miran con los otros cuatro
    { name: 'iphone', testIgnore: /aspecto|accesible/, use: { ...devices['iPhone 14'], locale: 'es-ES', launchOptions: {} } },
  ],
});
