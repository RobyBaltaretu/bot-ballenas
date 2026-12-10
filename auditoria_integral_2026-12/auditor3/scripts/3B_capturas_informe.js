// Auditoría 3B: capturas a escala 2 para el informe (solo GET; aborta cualquier otra petición).
// Uso: node 3B_capturas_informe.js <base> <dir_salida> <prefijo> <escritorio|movil>
// Cada entrada: [nombre, ruta, pestaña (texto que empieza por… o null), alto máximo en px CSS]
const { chromium, devices } = require('/opt/node-tools/node_modules/playwright');
const path = require('path');

const [base, dir, prefijo, perfil] = process.argv.slice(2);
const LISTA = {
  escritorio: [
    ['inicio_resumen', 'inicio', 'Resumen', 1100],
    ['inicio_cuenta', 'inicio', 'Cuenta', 1100],
    ['operaciones_historial', 'operaciones', 'Historial', 1300],
    ['operaciones_por_via', 'operaciones', 'Por vía', 1100],
    ['operaciones_descartes', 'operaciones', 'Descartes', 900],
    ['estrategias_que_se_opera', 'estrategias', 'Qué se opera', 1100],
    ['taller', 'sistema', 'Taller', 1300],
    ['inteligencia_resumen', 'noticias', 'Resumen', 1300],
    ['noticias_evaluacion', 'noticias', 'Evaluación', 1300],
    ['agresiva_resumen', 'agresiva', 'Resumen', 1200],
  ],
  movil: [
    ['movil_inicio_resumen', 'inicio', 'Resumen', 1400],
    ['movil_inicio_cuenta', 'inicio', 'Cuenta', 1400],
    ['movil_sistema_componentes', 'sistema', 'Componentes', 1400],
    ['movil_agresiva_cerradas', 'agresiva', 'Cerradas', 1400],
  ],
}[perfil];

(async () => {
  const nav = await chromium.launch();
  const opc = perfil === 'movil'
    ? { ...devices['iPhone 13'], deviceScaleFactor: 2 }
    : { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 };
  delete opc.defaultBrowserType;
  const ctx = await nav.newContext({ ...opc, timezoneId: 'Europe/Madrid', locale: 'es-ES' });
  await ctx.route('**/*', (r) => (r.request().method() === 'GET' ? r.continue() : r.abort()));
  const page = await ctx.newPage();
  for (const [nombre, ruta, pest, alto] of LISTA) {
    try {
      await page.goto(base + '/#/' + ruta, { waitUntil: 'domcontentloaded' });
      await page.waitForTimeout(3500);
      if (pest) {
        const t = page.locator('main [role=tablist]').first().locator('[role=tab]', { hasText: pest }).first();
        if (await t.count()) { await t.click(); await page.waitForTimeout(2500); }
      }
      const total = await page.evaluate(() => document.documentElement.scrollHeight);
      const ancho = page.viewportSize().width;
      const file = path.join(dir, `${prefijo}_${nombre}.png`);
      await page.screenshot({ path: file, fullPage: true, clip: { x: 0, y: 0, width: ancho, height: Math.min(total, alto) } });
      console.log('ok', file);
    } catch (e) {
      console.log('fallo', nombre, String(e).slice(0, 200));
    }
  }
  await nav.close();
})();
