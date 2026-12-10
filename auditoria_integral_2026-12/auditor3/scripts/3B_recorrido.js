// Auditoría 3B: recorrido de TODAS las vistas y pestañas del panel con Playwright (Chromium).
// Uso: node 3B_recorrido.js <base> <dir_capturas> <perfil: escritorio|movil> <escala 1|2> <salida.json> [rutas,separadas]
// - Aborta TODA petición que no sea GET (también en local): el recorrido nunca envía comandos ni cambia nada.
// - No pulsa botones de comandos: solo pestañas de vista (role=tab) y navegación por hash.
// - Recoge errores de consola, errores de página, peticiones fallidas o con estado >= 400, textos de cada vista y
//   comprobaciones básicas de accesibilidad (nombre accesible, contraste aproximado, tamaño de objetivo táctil).
const {chromium, devices} = require("/opt/node-tools/node_modules/playwright");
const fs = require("fs");
const path = require("path");

const [, , base, dirCap, perfil = "escritorio", escalaTxt = "1", salida, soloRutas] = process.argv;
const escala = Number(escalaTxt) || 1;
fs.mkdirSync(dirCap, {recursive: true});

// Rutas visibles en el menú y en «Más» (app.js → VISTAS); operacion/estrategia se rellenan con un ejemplo.
let RUTAS = ["inicio", "operaciones", "actividad", "estrategias", "estrategia/ruptura_4h", "estrategia/fuerza_4h", "ballenas",
  "aprendizaje", "sistema", "configuracion", "mas", "objetivo", "agresiva", "liga", "noticias"];
if (soloRutas) RUTAS = soloRutas.split(",");

const resultado = {base, perfil, escala, inicio: new Date().toISOString(), vistas: [], consola: [], errores_pagina: [],
  peticiones_fallidas: [], respuestas_error: [], abortadas_no_get: [], peticiones: {}};

function contexto(browser, extra = {}) {
  const opts = perfil === "movil"
    ? {...devices["iPhone 13"], deviceScaleFactor: escala, locale: "es-ES", timezoneId: "Europe/Madrid", ...extra}
    : {viewport: {width: 1440, height: 900}, deviceScaleFactor: escala, locale: "es-ES", timezoneId: "Europe/Madrid", ...extra};
  delete opts.defaultBrowserType;
  return browser.newContext(opts);
}

// --------------------------------------------------------------- comprobaciones dentro de la página
function auditarDom() {
  const parse = (c) => {
    const m = String(c).match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1};
  };
  const lum = ({r, g, b}) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const fondoBody = parse(getComputedStyle(document.body).backgroundColor) || {r: 5, g: 7, b: 11, a: 1};
  const fondoDe = (el) => {
    const capas = [];
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const c = parse(getComputedStyle(e).backgroundColor);
      if (c && c.a > 0) { capas.push(c); if (c.a >= 1) break; }
    }
    let b = fondoBody.a >= 1 ? fondoBody : {r: 5, g: 7, b: 11};
    for (let i = capas.length - 1; i >= 0; i--) {
      const l = capas[i];
      b = {r: l.r * l.a + b.r * (1 - l.a), g: l.g * l.a + b.g * (1 - l.a), b: l.b * l.a + b.b * (1 - l.a)};
    }
    return b;
  };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return false;
    const cs = getComputedStyle(el);
    return cs.visibility !== "hidden" && cs.display !== "none" && Number(cs.opacity) > 0.05;
  };
  const opacidad = (el) => { let o = 1; for (let e = el; e; e = e.parentElement) o *= Number(getComputedStyle(e).opacity); return o; };
  // contraste aproximado: texto directo de cada elemento visible (sin degradados ni imágenes de fondo)
  const fallos = new Map();
  let revisados = 0;
  for (const el of document.querySelectorAll("body *")) {
    if (["SCRIPT", "STYLE", "SVG", "PATH", "svg", "path", "g", "text", "title"].includes(el.tagName)) continue;
    const texto = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join(" ").trim();
    if (!texto || !visible(el)) continue;
    if (el.closest("[aria-hidden=true]")) continue;
    const cs = getComputedStyle(el);
    const c = parse(cs.color);
    if (!c) continue;
    const bg = fondoDe(el);
    const a = c.a * opacidad(el);
    const fg = {r: c.r * a + bg.r * (1 - a), g: c.g * a + bg.g * (1 - a), b: c.b * a + bg.b * (1 - a)};
    const L1 = lum(fg), L2 = lum(bg);
    const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const px = parseFloat(cs.fontSize), negrita = Number(cs.fontWeight) >= 700;
    const grande = px >= 24 || (px >= 18.66 && negrita);
    const minimo = grande ? 3 : 4.5;
    revisados++;
    if (ratio < minimo) {
      const k = `${cs.color}|${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)}|${px}`;
      const f = fallos.get(k) || {color: cs.color, fondo: `rgb(${Math.round(bg.r)}, ${Math.round(bg.g)}, ${Math.round(bg.b)})`,
        ratio: Math.round(ratio * 100) / 100, minimo, px, n: 0, ejemplos: [], clases: new Set()};
      f.n++;
      if (f.ejemplos.length < 3) f.ejemplos.push(texto.slice(0, 60));
      f.clases.add(`${el.tagName.toLowerCase()}.${String(el.className || "").split(" ").slice(0, 2).join(".")}`);
      fallos.set(k, f);
    }
  }
  // nombre accesible de los controles
  const nombre = (el) => {
    const l = el.getAttribute("aria-label");
    if (l && l.trim()) return l.trim();
    const lb = el.getAttribute("aria-labelledby");
    if (lb) { const t = lb.split(/\s+/).map((id) => document.getElementById(id)?.textContent || "").join(" ").trim(); if (t) return t; }
    if (el.id) { const lab = document.querySelector(`label[for="${CSS.escape(el.id)}"]`); if (lab && lab.textContent.trim()) return lab.textContent.trim(); }
    const padre = el.closest("label");
    if (padre && padre.textContent.trim()) return padre.textContent.trim();
    const t = (el.innerText || el.textContent || "").trim();
    if (t) return t;
    if (el.getAttribute("title")) return el.getAttribute("title");
    const img = el.querySelector("img[alt]");
    if (img && img.alt.trim()) return img.alt.trim();
    return "";
  };
  const sinNombre = [];
  const pequenos = [];
  for (const el of document.querySelectorAll("button, a[href], [role=tab], [role=link], [role=button], input, select, textarea, summary")) {
    if (!visible(el)) continue;
    if (!nombre(el)) sinNombre.push(`${el.tagName.toLowerCase()}.${String(el.className || "").split(" ")[0]} ${el.outerHTML.slice(0, 120)}`);
    const r = el.getBoundingClientRect();
    const enTexto = el.tagName === "A" && el.closest("p, li") && (el.closest("p, li").textContent.trim().length > (el.textContent || "").length + 10);
    if ((r.width < 24 || r.height < 24) && !enTexto) pequenos.push(`${el.tagName.toLowerCase()}.${String(el.className || "").split(" ")[0]} ${Math.round(r.width)}×${Math.round(r.height)} «${nombre(el).slice(0, 40)}»`);
  }
  const main = document.querySelector("main");
  return {
    titulo: document.title,
    lang: document.documentElement.lang,
    h1: [...document.querySelectorAll("main h1")].map((x) => x.textContent.trim()),
    pestanas: [...document.querySelectorAll("main [role=tab]")].map((x) => x.textContent.trim()),
    texto_main: (main?.innerText || "").slice(0, 20000),
    texto_cabecera: (document.querySelector("header")?.innerText || "").slice(0, 2000),
    texto_franja: (document.querySelector(".franja")?.innerText || "").slice(0, 1000),
    nodos_dom: document.querySelectorAll("*").length,
    ancho_doc: document.documentElement.scrollWidth,
    ancho_vista: window.innerWidth,
    alto_doc: document.documentElement.scrollHeight,
    contraste_revisados: revisados,
    contraste_fallos: [...fallos.values()].map((f) => ({...f, clases: [...f.clases].slice(0, 4)})).sort((a, b) => b.n - a.n).slice(0, 40),
    sin_nombre: sinNombre.slice(0, 30),
    objetivos_pequenos: pequenos.slice(0, 40),
    n_objetivos_pequenos: pequenos.length,
    animaciones_activas: document.getAnimations ? document.getAnimations().filter((a) => a.playState === "running").length : null,
  };
}

async function esperar(page, ms) { await page.waitForTimeout(ms); }

(async () => {
  const browser = await chromium.launch({executablePath: undefined});
  const ctx = await contexto(browser);
  const page = await ctx.newPage();
  await ctx.route("**/*", (r) => {
    const req = r.request();
    if (req.method() !== "GET") { resultado.abortadas_no_get.push(`${req.method()} ${req.url()}`); return r.abort(); }
    return r.continue();
  });
  let vistaActual = "(carga)";
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) resultado.consola.push({vista: vistaActual, tipo: m.type(), texto: m.text().slice(0, 300)}); });
  page.on("pageerror", (e) => resultado.errores_pagina.push({vista: vistaActual, texto: String(e).slice(0, 300)}));
  page.on("requestfailed", (r) => {
    const f = r.failure()?.errorText || "";
    if (/ERR_ABORTED/.test(f) && /\/api\/feed\/stream/.test(r.url())) return;       // SSE cortado al cambiar de vista
    resultado.peticiones_fallidas.push({vista: vistaActual, url: r.url().replace(base, ""), metodo: r.method(), error: f});
  });
  page.on("request", (r) => {
    const u = r.url().replace(base, "").replace(/\?.*$/, "");
    resultado.peticiones[u] = (resultado.peticiones[u] || 0) + 1;
  });
  page.on("response", (r) => { if (r.status() >= 400) resultado.respuestas_error.push({vista: vistaActual, url: r.url().replace(base, ""), estado: r.status()}); });

  const t0 = Date.now();
  await page.goto(`${base}/#/inicio`, {waitUntil: "domcontentloaded"});
  await esperar(page, 3500);
  const nav = await page.evaluate(() => {
    const n = performance.getEntriesByType("navigation")[0];
    return n ? {dom_listo_ms: Math.round(n.domContentLoadedEventEnd), carga_ms: Math.round(n.loadEventEnd), bytes: n.transferSize} : null;
  });
  resultado.navegacion = {...nav, primera_vista_ms: Date.now() - t0};

  for (const ruta of RUTAS) {
    vistaActual = ruta;
    const v = {ruta, capturas: [], pestanas: []};
    const ti = Date.now();
    try {
    await page.goto(`${base}/#/${ruta}`, {waitUntil: "domcontentloaded"});
    await esperar(page, 2800);
    v.ms_hasta_captura = Date.now() - ti;
    const nombre = ruta.replace(/[^a-z0-9_]+/gi, "_");
    const f0 = path.join(dirCap, `${perfil}_${nombre}.png`);
    await page.screenshot({path: f0, fullPage: true});
    v.capturas.push(path.basename(f0));
    v.dom = await page.evaluate(auditarDom);
    const barra = page.locator("main [role=tablist]").first();
    const nTabs = (await barra.count()) ? await barra.locator("[role=tab]").count() : 0;
    for (let k = 0; k < nTabs; k++) {
      let titulo = `#${k}`;
      try {
        let ok = false;
        for (let intento = 0; intento < 3 && !ok; intento++) {
          try {
            const b = page.locator("main [role=tablist]").first().locator("[role=tab]").nth(k);
            titulo = (await b.innerText({timeout: 3000})).trim();
            await b.click({timeout: 4000});
            ok = true;
          } catch (e) { await esperar(page, 500); }
        }
        vistaActual = `${ruta} › ${titulo}`;
        await esperar(page, 1800);
        const f = path.join(dirCap, `${perfil}_${nombre}__${k}_${titulo.replace(/[^a-z0-9áéíóúñ]+/gi, "_").slice(0, 30)}.png`);
        await page.screenshot({path: f, fullPage: true});
        const dom = await page.evaluate(auditarDom);
        v.pestanas.push({titulo, captura: path.basename(f), dom, clic_ok: ok});
      } catch (e) { v.pestanas.push({titulo, error: String(e).slice(0, 200)}); }
    }
    } catch (e) { v.error = String(e).slice(0, 300); }
    resultado.vistas.push(v);
  }

  // Foco con teclado en Inicio: ¿se ve el foco en los primeros 40 elementos?
  vistaActual = "foco";
  await page.goto(`${base}/#/inicio`, {waitUntil: "domcontentloaded"});
  await esperar(page, 2500);
  const foco = [];
  await page.keyboard.press("Tab");
  for (let i = 0; i < 40; i++) {
    const info = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return null;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return {el: `${el.tagName.toLowerCase()}.${String(el.className || "").split(" ")[0]}`, texto: (el.innerText || el.getAttribute("aria-label") || "").trim().slice(0, 40),
        contorno: cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0, sombra: cs.boxShadow !== "none", visible: r.width > 0 && r.height > 0 && r.bottom > 0};
    });
    if (info) foco.push(info);
    await page.keyboard.press("Tab");
  }
  resultado.foco = foco;

  // Sondeo en reposo: peticiones por minuto en Inicio
  vistaActual = "reposo";
  const antes = {...resultado.peticiones};
  await page.goto(`${base}/#/inicio`, {waitUntil: "domcontentloaded"});
  const tR = Date.now();
  await esperar(page, 60000);
  const despues = resultado.peticiones;
  resultado.reposo_60s = {ms: Date.now() - tR, por_ruta: Object.fromEntries(Object.keys(despues).map((k) => [k, despues[k] - (antes[k] || 0)]).filter(([, n]) => n > 0))};
  resultado.memoria = await page.evaluate(() => (performance.memory ? {usado_mb: Math.round(performance.memory.usedJSHeapSize / 1e6)} : null));
  await ctx.close();

  // Reducir movimiento: ¿quedan animaciones en marcha?
  const ctxR = await contexto(browser, {reducedMotion: "reduce"});
  await ctxR.route("**/*", (r) => (r.request().method() === "GET" ? r.continue() : r.abort()));
  const pr = await ctxR.newPage();
  const rm = {};
  for (const ruta of ["inicio", "agresiva", "actividad"]) {
    await pr.goto(`${base}/#/${ruta}`, {waitUntil: "domcontentloaded"});
    await esperar(pr, 2500);
    rm[ruta] = await pr.evaluate(() => ({
      animaciones_activas: document.getAnimations().filter((a) => a.playState === "running").map((a) => (a.animationName || a.constructor.name)).slice(0, 10),
      cinta_animacion: getComputedStyle(document.querySelector(".rodillo") || document.body).animationName,
    }));
  }
  resultado.reducir_movimiento = rm;
  await ctxR.close();
  // Comparación: sin reducir movimiento
  const ctxN = await contexto(browser);
  await ctxN.route("**/*", (r) => (r.request().method() === "GET" ? r.continue() : r.abort()));
  const pn = await ctxN.newPage();
  await pn.goto(`${base}/#/inicio`, {waitUntil: "domcontentloaded"});
  await esperar(pn, 2500);
  resultado.sin_reducir = await pn.evaluate(() => ({animaciones_activas: document.getAnimations().filter((a) => a.playState === "running").map((a) => a.animationName || a.constructor.name).slice(0, 10)}));
  await ctxN.close();

  await browser.close();
  resultado.fin = new Date().toISOString();
  fs.writeFileSync(salida, JSON.stringify(resultado, null, 1));
  console.log(`vistas ${resultado.vistas.length}, consola ${resultado.consola.length}, errores ${resultado.errores_pagina.length}, ` +
    `fallidas ${resultado.peticiones_fallidas.length}, >=400 ${resultado.respuestas_error.length}, no-GET abortadas ${resultado.abortadas_no_get.length}`);
})().catch((e) => { console.error(e); process.exit(1); });
