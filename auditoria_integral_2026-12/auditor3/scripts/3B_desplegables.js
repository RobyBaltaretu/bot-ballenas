// Auditoría 3B: ¿el repintado automático pliega los <details> abiertos? (hallazgo A3-U-018)
// Uso: node 3B_desplegables.js <base> <salida.json>. Solo GET: aborta cualquier otra petición.
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const fs = require('fs');

const base = process.argv[2];
const salida = process.argv[3];
const RUTAS = [['agresiva', 40000], ['liga', 70000], ['estrategias', 40000], ['inicio', 40000]];

(async () => {
  const nav = await chromium.launch();
  const ctx = await nav.newContext({ viewport: { width: 1440, height: 900 } });
  await ctx.route('**/*', (r) => (r.request().method() === 'GET' ? r.continue() : r.abort()));
  const page = await ctx.newPage();
  const res = [];
  for (const [ruta, espera] of RUTAS) {
    await page.goto(base + '/#/' + ruta, { waitUntil: 'domcontentloaded' });
    await page.waitForTimeout(3500);
    const n = await page.evaluate(() => {
      const ds = [...document.querySelectorAll('main details')].filter((d) => d.offsetParent !== null);
      ds.forEach((d, i) => { d.open = true; d.dataset.audit = String(i); });
      return ds.map((d) => (d.querySelector('summary') || d).textContent.trim().slice(0, 60));
    });
    await page.waitForTimeout(espera);
    const despues = await page.evaluate(() => {
      const ds = [...document.querySelectorAll('main details')].filter((d) => d.offsetParent !== null);
      return {
        total: ds.length,
        abiertos: ds.filter((d) => d.open).length,
        marcados_que_siguen: ds.filter((d) => d.dataset.audit !== undefined).length,
      };
    });
    res.push({ ruta, espera_ms: espera, abiertos_antes: n.length, resumenes: n.slice(0, 8), despues });
    console.log(ruta, n.length, JSON.stringify(despues));
  }
  fs.writeFileSync(salida, JSON.stringify({ base, fecha: new Date().toISOString(), res }, null, 1));
  await nav.close();
})();
