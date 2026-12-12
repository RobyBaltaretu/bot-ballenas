// ESTRATEGIAS (18/11/2026, estilo terminal): lista con minigráfico y barra de evidencia, ficha de cada estrategia
// (acierto, R:R, esperanza, operaciones, caída, curva de capital, caída bajo el agua y robustez por meses) y pestañas
// para cerebro, régimen, cartera y probador. Sin «ganadora» ni «rentable»: los estados son los del laboratorio.

import {cifraViva} from "../anim.js";
import {obtener} from "../api.js";
import {chip, errorCarga, h, listaDef, pestanasVista, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {bot, preferencias} from "../estado.js";
import {conSigno, fecha, hay, iso, num} from "../formato.js";
import {graficoLinea, svg} from "../grafico.js";
import {ayuda, info, titulo} from "../info.js";
import {regleta} from "../componentes.js";
import {explicacion} from "./explicaciones.js";
import {pestanaCarry} from "./carry.js";

const ETAPA = {investigacion: "en investigación", laboratorio: "superó el laboratorio", shadow: "observación", paper: "simulado",
  apta_revision: "apta para revisión", real_habilitado: "REAL habilitado"};
const VEREDICTO = {supera: ["Supera", "ok"], exploratorio: ["Exploratorio", "aviso"], no_supera: ["No supera", null], no_evaluable: ["Sin datos", null]};

function veredicto(e) {
  const [t, c] = VEREDICTO[e] || [e || "sin evaluar", null];
  return chip(t, c);
}

function partes(clave) {
  const [nombre, iv] = String(clave).split(/_(?=\d+[hm]$)/);
  return [nombre.replaceAll("_", " "), iv || ""];
}

/** Minigráfico de la curva de capital (R acumulado) para la lista. */
function mini(vals) {
  if (!vals || vals.length < 2) return h("span", {clase: "mini vacio-mini", title: "La curva aparece cuando el laboratorio la guarde para esta estrategia"}, "—");
  const W = 100, H = 28, min = Math.min(...vals, 0), max = Math.max(...vals, 0), r = max - min || 1;
  const d = vals.map((v, i) => `${i ? "L" : "M"}${(i / (vals.length - 1) * W).toFixed(1)} ${(H - (v - min) / r * H).toFixed(1)}`).join(" ");
  const lienzo = svg("svg", {viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", "aria-hidden": "true", class: "mini"});
  lienzo.append(svg("path", {d, class: vals[vals.length - 1] >= 0 ? "sube" : "baja", "vector-effect": "non-scaling-stroke"}));
  return lienzo;
}

const AYUDA_LISTA = ["Cada estrategia con el resultado del laboratorio fuera de muestra (datos que no usó para elegir sus parámetros).",
  "El MAPA pone cada una según su R medio (horizontal) y su estadístico t (vertical). La raya ámbar es el listón: por encima y a la derecha del cero estaría la zona que pasaría esa prueba.",
  "La REGLETA de cada fila dice lo mismo en una línea: el rombo es su t; la raya ámbar, el listón. Rojo = por debajo de cero.",
  "El minigráfico es su curva de capital fuera de muestra. Nada de esto es dinero ni una promesa: es lo que pasó en el laboratorio."];

// ---------------------------------------------------------------- mapa de evidencia (fase 3 del rediseño)
// Dispersión R medio × t de todas las estrategias, con el listón y la zona que «pasaría». El tamaño del punto es la muestra.
// Es un SVG con viewBox fijo (el texto no se deforma). Pulsar un punto abre su ficha; la lista de abajo es la alternativa
// accesible (los mismos datos, con enlaces).
function mapaEvidencia(est, liston) {
  const pts = est.filter((e) => hay(e.lab?.oos_t) && hay(e.lab?.oos_r));
  if (pts.length < 2) return null;
  // El viewBox se ajusta al ancho real de la vista: así 1 unidad ≈ 1 px y el texto se lee igual en el móvil que en el escritorio.
  const W = Math.round(Math.min(1100, Math.max(320, (document.querySelector("main")?.clientWidth || 720) - 56))), H = W < 520 ? 280 : 320;
  const m = {i: 46, d: 16, a: 16, b: 34};
  const xs = pts.map((e) => e.lab.oos_r), ys = pts.map((e) => e.lab.oos_t);
  const xMax = Math.max(0.1, ...xs.map(Math.abs)) * 1.18, yMin = Math.min(-1, ...ys) - 0.4, yMax = Math.max(liston + 0.6, ...ys) + 0.4;
  const X = (v) => m.i + (v + xMax) / (2 * xMax) * (W - m.i - m.d), Y = (v) => m.a + (yMax - v) / (yMax - yMin) * (H - m.a - m.b);
  const nMax = Math.max(...pts.map((e) => e.lab.oos_n || 1));
  const lienzo = svg("svg", {viewBox: `0 0 ${W} ${H}`, class: "mapa-svg", role: "img",
    "aria-label": `Mapa de evidencia: ${pts.length} estrategias. Ninguna por encima del listón de t ${num(liston, 2)}` +
      (pts.some((e) => e.lab.oos_t >= liston && e.lab.oos_r > 0) ? " salvo alguna: ver la lista." : ".")});
  lienzo.append(svg("rect", {x: X(0), y: Y(yMax), width: X(xMax) - X(0), height: Math.max(0, Y(liston) - Y(yMax)), class: "mapa-zona"}));
  const txt = (x, y, t, cls, anchor = "middle") => { const e = svg("text", {x, y, class: cls, "text-anchor": anchor}); e.textContent = t; return e; };
  lienzo.append(txt(X(xMax) - 6, Y(yMax) + 14, "pasaría", "mapa-zona-txt", "end"));
  for (let t = Math.ceil(yMin); t <= Math.floor(yMax); t += 1) {
    lienzo.append(svg("line", {x1: m.i, x2: W - m.d, y1: Y(t), y2: Y(t), class: t === 0 ? "mapa-eje" : "mapa-rejilla"}));
    lienzo.append(txt(m.i - 6, Y(t) + 4, `t ${t}`, "mapa-txt", "end"));
  }
  lienzo.append(svg("line", {x1: X(0), x2: X(0), y1: m.a, y2: H - m.b, class: "mapa-eje"}));
  lienzo.append(svg("line", {x1: m.i, x2: W - m.d, y1: Y(liston), y2: Y(liston), class: "mapa-liston"}));
  lienzo.append(txt(m.i + 4, Y(liston) - 6, `listón t ≥ ${num(liston, 2)}`, "mapa-liston-txt", "start"));
  lienzo.append(txt(X(-xMax * 0.92), H - 10, `← pierde (R medio)`, "mapa-txt", "start"), txt(X(xMax * 0.92), H - 10, `gana (R medio) →`, "mapa-txt", "end"));
  const puestas = [];                              // etiquetas ya colocadas: si dos chocan, la siguiente sube una línea
  pts.sort((a, b) => (b.lab.oos_n || 0) - (a.lab.oos_n || 0)).forEach((e) => {
    const r = 4 + 9 * Math.sqrt((e.lab.oos_n || 1) / nMax);
    const ex = X(e.lab.oos_r), largo = e.clave.length * 6.2;
    let ey = Y(e.lab.oos_t) - r - 4;
    while (puestas.some(([px, py, pl]) => Math.abs(py - ey) < 12 && Math.abs(px - ex) < (pl + largo) / 2 + 4)) ey -= 12;
    puestas.push([ex, ey, largo]);
    const g = svg("g", {class: `mapa-punto ${e.lab.oos_r >= 0 ? "sube" : "baja"}${e.activa ? "" : " apagada"}`, tabindex: "0", role: "link",
      "aria-label": `${e.clave}: t ${num(e.lab.oos_t, 2)}, ${conSigno(e.lab.oos_r, 3)} R en ${e.lab.oos_n} operaciones. Abrir ficha`});
    const tt = svg("title", {}); tt.textContent = `${e.clave} · t ${num(e.lab.oos_t, 2)} · ${conSigno(e.lab.oos_r, 3)} R · ${e.lab.oos_n} ops`;
    g.append(tt, svg("circle", {cx: X(e.lab.oos_r), cy: Y(e.lab.oos_t), r: r.toFixed(1)}),
      txt(ex, ey, e.clave.replace(/_/g, " "), "mapa-etq"));
    const abrir = () => { location.hash = `#/estrategia/${encodeURIComponent(e.clave)}`; };
    g.addEventListener("click", abrir);
    g.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); abrir(); } });
    lienzo.append(g);
  });
  return h("figure", {clase: "mapa-evidencia"}, lienzo,
    h("figcaption", {clase: "muy-tenue"}, "Tamaño del punto = operaciones fuera de muestra. Apagadas, con borde discontinuo. Pulsa un punto para abrir su ficha."));
}

function lista(est, liston, opera = {}) {
  if (!est.length) return vacio("El bot no ha informado de estrategias (¿está en marcha?).");
  return h("ol", {clase: "regletas"}, est.map((e) => {
    const [nombre, iv] = partes(e.clave);
    const l = e.lab || {};
    return h("li", {}, h("a", {clase: ["regleta-fila", e.activa ? null : "apagada"], href: `#/estrategia/${encodeURIComponent(e.clave)}`, "aria-label": `${e.clave}: ver ficha`},
      h("span", {clase: "rf-iv", "aria-hidden": "true"}, iv || "—"),
      h("span", {clase: "rf-nombre"}, h("strong", {}, nombre), e.activa ? null : h("small", {}, "apagada · sigue en sombra"),
        explicacion(e.clave) ? h("small", {clase: "resumen-estrategia"}, explicacion(e.clave).resumen) : null),
      h("span", {clase: "rf-regleta"}, regleta(l.oos_t, liston, {etiqueta: "t fuera de muestra"}),
        h("small", {}, hay(l.oos_t) ? `t ${num(l.oos_t, 2)} de ${num(liston, 2)}` : "sin muestra")),
      h("span", {clase: "rf-cifras num"}, h("b", {clase: hay(l.oos_r) ? (l.oos_r >= 0 ? "sube" : "baja") : null}, hay(l.oos_r) ? `${conSigno(l.oos_r, 3)} R` : "—"),
        h("small", {}, hay(l.oos_n) ? `${l.oos_n} ops${hay(l.holdout_r) ? ` · holdout ${conSigno(l.holdout_r, 2)}` : ""}` : "sin operaciones")),
      mini(l.mini),
      h("span", {clase: "rf-veredicto"}, veredicto(l.estado),
        hay(opera[e.clave]) ? h("small", {clase: ["rf-opera", opera[e.clave] ? "si" : null]}, opera[e.clave] ? "● opera" : "○ sombra") : null)));
  }));
}

// ---------------------------------------------------------------- qué se opera ahora (fase 4 del rediseño)
// Dos columnas: lo que puede ABRIR posiciones ahora mismo y lo que solo se mide en sombra, con el motivo de cada una y
// qué persigue. Lo calcula el panel con las mismas reglas que el bot (panel.estrategias_operativas); solo informa.
function operativas(op) {
  if (!op || !(op.filas || []).length) return null;
  const fila = (f) => {
    const [nombre, iv] = partes(f.clave);
    const x = explicacion(f.clave);
    return h("li", {clase: ["op-fila", f.opera ? "opera" : "sombra"]},
      h("a", {href: `#/estrategia/${encodeURIComponent(f.clave)}`, "aria-label": `${f.clave}: ${f.opera ? "opera ahora" : "solo en sombra"}. Ver ficha`},
        h("span", {clase: "op-led", "aria-hidden": "true"}),
        h("span", {clase: "op-cuerpo"},
          h("span", {clase: "op-titulo"}, h("strong", {}, nombre), h("small", {}, iv), h("em", {}, f.opera ? "OPERA" : "SOMBRA")),
          x ? h("span", {clase: "op-persigue"}, x.persigue) : null,
          h("small", {clase: "op-motivo"}, f.motivo))));
  };
  const si = op.filas.filter((f) => f.opera), no = op.filas.filter((f) => !f.opera);
  return seccion(titulo("Qué se opera ahora", "Qué se opera ahora",
    `Modo ${op.modo}. «Opera» = puede abrir posiciones en la cuenta ${op.modo === "real" ? "real" : "simulada"} ahora mismo; «sombra» = sus señales se siguen sin dinero para medirlas.`,
    "Se calcula con las mismas reglas que usa el bot: estrategias archivadas, módulos solo de observación, apagadas, su estado y el nivel que les dio la liga.",
    op.mercados ? (op.fuera_del_piloto === "marcado"
      ? `Mercados del piloto: ${op.mercados.join(", ")}. Fuera de ellos también abre en simulado, marcado «fuera del piloto» y contado aparte (no cuenta para la promoción).`
      : `En simulado solo abre en: ${op.mercados.join(", ")}. En el resto del universo la señal se sigue en sombra.`) : "Puede abrir en todo el universo.",
    op.regimen_btc ? `Además, solo entra a favor de la tendencia de BTC (filtro de régimen activo)${(op.regimen_excluidas || []).length ? `, salvo ${op.regimen_excluidas.join(", ")}` : ""}. ` +
      `Ese filtro es ${op.regimen_validacion?.texto || "de criterio"}.` : ""),
  h("div", {clase: "op-columnas"},
    h("div", {clase: "op-col opera"}, h("h3", {}, `Operan ahora · ${si.length}`),
      si.length ? h("ul", {}, si.map(fila)) : h("p", {clase: "vacio"}, "Ninguna estrategia puede abrir posiciones ahora mismo: todas están en sombra.")),
    h("div", {clase: "op-col sombra"}, h("h3", {}, `Solo en sombra · ${no.length}`),
      h("ul", {}, no.filter((f) => !/^archivada/.test(f.motivo)).map(fila)),
      no.some((f) => /^archivada/.test(f.motivo)) ? h("details", {clase: "plegable op-archivadas"},
        h("summary", {}, `Archivadas · ${no.filter((f) => /^archivada/.test(f.motivo)).length} (no superaron el laboratorio; siguen en sombra)`),
        h("div", {clase: "cuerpo"}, h("ul", {}, no.filter((f) => /^archivada/.test(f.motivo)).map(fila)))) : null)),
  op.mercados ? h("p", {clase: "muy-tenue"}, `Mercados donde puede abrir en simulado: ${op.mercados.join(" · ")}.`) : null,
  h("p", {clase: "muy-tenue"}, "Aparte, con su propia cuenta ficticia: la cuenta agresiva y el carry (accesos de arriba y pestaña «Carry»)."));
}

function cerebro(b) {
  const c = b.cerebro || {};
  const filas = Object.entries(c.modelos || {});
  // F1-07 (A3-U-002): texto alineado con ESTADO_ACTUAL.md (ADR-001, 30/11/2026).
  return seccion(titulo("Cerebro", "Qué es el cerebro", "Un modelo que opina sobre cada propuesta. Desde el 30/11 solo mide: no abre, no veta ni cambia tamaños.",
    "Lo que abre lo decide el estado de cada estrategia (configuración o nivel de la liga; en real, la promoción). Su opinión se guarda en cada operación («el cerebro habría dicho…») para comparar lo que habría aceptado con lo que habría rechazado."),
  filas.length ? tabla([
    {t: "Velas", v: ([iv]) => iv}, {t: "Veredicto", v: ([, m]) => veredicto(m.estado_laboratorio)},
    {t: "Entrenado con", v: ([, m]) => hay(m.n) ? `${m.n} casos` : "—", der: true},
    {t: "Hasta", v: ([, m]) => fecha(m.entrenado_hasta)},
    // F3-01: regla de retirada del laboratorio (sin intervención manual) y si el modelo se entrenó sin el holdout.
    {t: "Juicio", v: ([, m]) => juicioCerebro(m)},
  ], filas) : vacio(c.error || "Sin modelo del cerebro."),
  ...filas.map(([iv, m]) => cerebroPorEstrategia(iv, m)));
}

const JUICIO = {vigente: ["vigente", "ok"], archivado: ["archivado", "aviso"], no_evaluable: ["sin datos para juzgarlo", null]};

function juicioCerebro(m) {
  const j = m.juicio;
  if (!j) return h("span", {clase: "muy-tenue"}, "modelo anterior al rediseño");
  const [txt, clase] = JUICIO[j.estado] || [j.estado || "—", null];
  return h("span", {}, chip(txt, clase), " ", h("span", {clase: "tenue"}, j.motivo || ""),
    m.holdout_excluido ? h("span", {clase: "muy-tenue"}, " · entrenado sin el holdout") : null);
}

function cerebroPorEstrategia(iv, m) {
  const filas = Object.entries(m.juicio?.por_estrategia || {});
  if (!filas.length) return null;
  const ESTADO = {aporta: ["aporta", "ok"], no_aporta: ["no aporta", "aviso"], no_evaluable: ["pocos días", null]};
  return h("details", {clase: "plegable"}, h("summary", {}, `Cerebro de ${iv}, estrategia por estrategia`),
    h("div", {clase: "cuerpo"},
      h("p", {clase: "muy-tenue"}, "Mejora = R medio de lo que elige el cerebro menos R medio de todas las propuestas de esa estrategia, fuera de muestra. El intervalo (90 %) se calcula por días: «aporta» solo si su límite inferior es mayor que 0 con 30 días o más."),
      tabla([
        {t: "Estrategia", v: ([k]) => h("strong", {}, k)},
        {t: "Lectura", v: ([, f]) => { const [t, c] = ESTADO[f.estado] || [f.estado || "—", null]; return chip(t, c); }},
        {t: "Mejora", v: ([, f]) => (hay(f.mejora_r) ? `${num(f.mejora_r, 3)} R` : "—"), der: true},
        {t: "Intervalo 90 %", v: ([, f]) => (hay(f.ic_inferior) ? `${num(f.ic_inferior, 3)} a ${num(f.ic_superior, 3)}` : "—"), der: true},
        {t: "Días", v: ([, f]) => num(f.dias || 0, 0), der: true},
      ], filas)));
}

function regimenBtc(b) {
  const r = b.regimen_btc || {};
  if (!r.activo) return seccion("Tendencia de BTC", vacio("Filtro apagado: se opera en los dos sentidos."));
  const [texto, clase, permite] = r.alcista === true ? ["Alcista", "ok", "solo entran largos"]
    : r.alcista === false ? ["Bajista", "aviso", "solo entran cortos"] : ["Aún sin calcular", null, "se calcula al cerrar la próxima vela de 4 h"];
  return seccion(titulo("Tendencia de BTC", "Filtro de tendencia de BTC",
    `Compara el cierre de BTC (velas de 4 h) con su media de ${r.media ?? 200} velas. Las estrategias solo entran a favor de esa tendencia.`,
    "La cartera de funding no pasa por este filtro: lleva largos y cortos a la vez."),
  h("p", {clase: "cifra-media"}, chip(texto, clase), " ", h("span", {clase: "tenue"}, permite)));
}

function carteraFunding(b) {
  const c = b.cartera_funding || {};
  if (c.archivada) return seccion("Cartera de funding", vacio("Archivada (P01-T04): ya no rebalancea ni abre patas. " +
    "Su estudio fue negativo; su historia sigue en el registro."));
  if (!c.activa) return seccion("Cartera de funding", vacio("Módulo apagado."));
  const ahora = new Date();
  const dias = (8 - ahora.getUTCDay()) % 7 || 7;
  const proximo = new Date(Date.UTC(ahora.getUTCFullYear(), ahora.getUTCMonth(), ahora.getUTCDate() + dias));
  const abiertas = (b.posiciones || []).filter((p) => p.cartera_funding);
  const patas = [...(c.largos || []).map((x) => ({...x, lado: "largo"})), ...(c.cortos || []).map((x) => ({...x, lado: "corto"}))];
  return seccion(titulo("Cartera de funding", "Cartera de funding",
    "Cada lunes a las 00:00 UTC: largo en las monedas con el funding más bajo y corto en las de funding más alto.",
    "Abre las dos patas o ninguna, con los límites de riesgo de siempre. Dinero ficticio; no está validada como rentable."),
  listaDef([
    ["Próximo rebalanceo", fecha(proximo.getTime() / 1000)],
    ["Patas abiertas", String(abiertas.length)],
    ...(c.caben ? [["Cabían nuevas", `${c.caben.L} largas · ${c.caben.S} cortas`]] : []),
  ]),
  patas.length ? tabla([
    {t: "Moneda", v: (x) => h("strong", {}, x.moneda)}, {t: "Lado", v: (x) => x.lado},
    {t: "Funding 7 d (%/h)", v: (x) => num(x.funding, 4), der: true},
    {t: "Abierta", v: (x) => abiertas.some((p) => p.moneda === x.moneda) ? "sí" : "no"},
  ], patas) : vacio("Aún no ha habido ninguna selección semanal."));
}

function probador(b) {
  const p = b.probador || {};
  const filas = Object.entries(p.estrategias || {});
  const res = (x) => x && x.n ? `${x.n} · ${conSigno(x.r_medio, 2)} R` : "—";
  const c = p.cerebro || {};
  return seccion(titulo("Resultados en vivo", "Resultados en vivo (simulado)",
    "«Operadas»: las que el bot abrió en simulado. «Exploración»: abiertas con riesgo reducido para aprender. «Sombra»: propuestas que no se abrieron pero se siguen en papel.",
    "Dinero ficticio. Con menos de 30 operaciones por grupo nada es concluyente."),
  filas.length ? [tabla([{t: "Estrategia", v: ([k]) => k},
    {t: "Operadas", v: ([, v]) => res(v.operadas), der: true},
    {t: "Exploración", v: ([, v]) => res(v.exploracion), der: true},
    {t: "Sombra", v: ([, v]) => res(v.sombra), der: true}], filas),
  h("p", {clase: "muy-tenue"}, `Cerebro: aceptadas ${res(c.aceptadas)} · rechazadas ${res(c.rechazadas)} · desde ${fecha(p.desde)}`)]
    : vacio("Aún no hay resultados en vivo."));
}

function preregistro(pr) {
  const filas = Object.entries(pr || {});
  return seccion(titulo("Hipótesis prerregistradas", "Hipótesis prerregistradas",
    `${filas.length ? `${filas.length} hipótesis fijadas` : "Hipótesis fijadas"} de antemano (preregistro.py) que se juzgan solo con datos nuevos y una sola vez, al llegar a 30 operaciones en 20 días distintos.`,
    "Así el listón baja a t ≥ ~2 sin hacer trampas. Hasta llegar, el resultado no se mira."),
  filas.length ? h("ul", {clase: "lista"}, filas.map(([k, p]) => h("li", {}, h("div", {clase: "fila"},
    h("div", {clase: "centro"}, h("div", {clase: "titulo"}, k.replaceAll("_", " ")),
      h("div", {clase: "sub"}, p.estado === "acumulando" ? `${p.progreso?.operaciones ?? 0} de 30 operaciones · ${p.progreso?.dias ?? 0} de 20 días` : (p.motivo || "")),
      // F2-09 (A1-Q-013): ventaja mínima detectable y fe de erratas de la salida, junto al estado.
      p.ventaja_minima_detectable_r != null ? h("div", {clase: "sub muy-tenue"}, p.nota_potencia || `Solo detecta ventajas ≥ ${num(p.ventaja_minima_detectable_r, 2)} R`) : null,
      p.fe_de_erratas ? h("div", {clase: "sub muy-tenue"}, `Fe de erratas: la salida real es «${p.fe_de_erratas.salida_real}» (el texto del prerregistro decía otra; no cambia la hipótesis).`) : null),
    h("div", {clase: "derecha"}, chip(p.estado, p.estado === "confirmada" ? "ok" : p.estado === "rechazada" ? "mal" : null))))))
    : vacio("Aparecen cuando el laboratorio guarde su estado."));
}

let raiz = null;
let firmaPintada = null;
let labCache = null;

/** Tubería de idea a dinero real (F5-01, A3-U-009: sale de la portada y viene aquí, con las variantes y el listón).
 *  «Operan en simulado» cuenta las estrategias que PUEDEN abrir (las reglas del bot), no las activas en la config. */
function embudo(b, operativas) {
  const inv = b.investigacion || {};
  const est = b.estrategias || [];
  const filasOp = operativas?.filas;
  const operan = Array.isArray(filasOp) ? filasOp.filter((f) => f.opera).length : null;
  const pasos = [
    ["Ideas", inv.probadas_total, "probadas por la noche"],
    ["Variantes", inv.variantes_totales, `listón t ≥ ${num(inv.t_requerido, 2)}`],
    ["Aspirantes", (inv.aspirantes || []).length, "seguidas en vivo"],
    ["Superan el lab", b.motor?.validadas ?? 0, "con evidencia"],
    ["Operan en simulado", operan, `de ${est.length} estrategias`, "destacado"],
    ["En real", est.filter((e) => e.etapa === "real_habilitado").length, "solo con tu aprobación"],
  ];
  const max = Math.max(1, ...pasos.map((p) => Number(p[1]) || 0));
  const ancho = (v) => `${Math.max(3, Math.log10((Number(v) || 0) + 1) / Math.log10(max + 1) * 100)}%`;
  return h("section", {clase: "embudo", "aria-label": "Tubería: de idea a dinero real"},
    pasos.map(([etq, v, pie, clase]) => h("div", {clase: ["paso", clase]},
      h("div", {clase: "etq"}, etq),
      h("div", {clase: ["v", clase === "destacado" ? "vivo" : null]}, hay(v) ? cifraViva(`embudo.${etq}`, v, (n) => num(n, 0)) : "—"),
      h("div", {clase: "barra-paso"}, h("span", {estilo: {width: ancho(v)}})),
      h("div", {clase: "pie"}, pie))));
}

async function pintar() {
  const b = bot();
  let errLab = null;
  try {
    labCache = await obtener("/api/laboratorio");
  } catch (e) { errLab = e.message; }
  const lab = labCache || {filas: []};
  if (!raiz) return;
  const porClave = Object.fromEntries((lab.filas || []).map((f) => [f.clave, f]));
  const est = (b.estrategias || []).map((e) => ({...e, lab: porClave[e.clave]}))
    .sort((a, c) => (c.activa - a.activa) || ((c.lab?.oos_r ?? -9) - (a.lab?.oos_r ?? -9)));
  const liston = b.investigacion?.t_requerido || 4;
  reemplazar(raiz,
    h("div", {clase: "titulo-vista"}, h("div", {}, h("h1", {}, "Estrategias"),
      h("p", {}, `Laboratorio del ${fecha(iso(lab.generado))} `, info("etapa", "etapas")))),
    // Fase 3: accesos compactos (antes, dos tarjetas grandes). Siguen aquí porque en el móvil son el camino a estas vistas.
    h("nav", {clase: "atajos", "aria-label": "Experimentos"},
      h("a", {clase: "atajo atajo-agresiva", href: "#/agresiva"}, h("strong", {}, "Cuenta agresiva →"), h("small", {}, "experimento aparte: su cuenta, su sombra y su historia")),
      h("a", {clase: "atajo", href: "#/liga"}, h("strong", {}, "Liga de estrategias →"), h("small", {}, "la escalera de puertas: qué le falta a cada una"))),
    embudo(b, lab.operativas),
    pestanasVista("estrategias", [
      ["opera", "Qué se opera", () => operativas(lab.operativas) || vacio("El bot aún no ha informado de sus estrategias.")],
      ["lista", "Laboratorio", () => seccion(titulo("Qué dice el laboratorio", "Cómo leer esta lista", ...AYUDA_LISTA),
        errLab ? errorCarga(`No se pudo leer el laboratorio: ${errLab}`) : null, mapaEvidencia(est, liston),
        lista(est, liston, Object.fromEntries(((lab.operativas || {}).filas || []).map((f) => [f.clave, f.opera]))))],
      ["vivo", "En vivo", () => [probador(b), preregistro(lab.preregistro)]],
      ["cerebro", "Cerebro y tendencia", () => [cerebro(b), regimenBtc(b)]],
      ["carry", "Carry (2 patas)", () => pestanaCarry()],
      ["cartera", "Cartera de funding", () => carteraFunding(b)],
    ], "Secciones de estrategias"));
}

// ---------------------------------------------------------------- ficha de una estrategia
function kpi(etq, valor, pie, ayudaTxt) {
  return h("div", {clase: "paso"}, h("div", {clase: "etq"}, etq, ayudaTxt ? [" ", ayuda(etq, ayudaTxt)] : null),
    h("div", {clase: "v"}, valor), h("div", {clase: "pie"}, pie || ""));
}

function bajoElAgua(puntos) {
  const W = 1000, H = 60;
  const ts = puntos.map((p) => p[0]), dd = puntos.map((p) => p[2]);
  const t0 = ts[0], t1 = ts[ts.length - 1] === t0 ? t0 + 1 : ts[ts.length - 1];
  const min = Math.min(...dd, -0.001);
  const d = puntos.map(([t, , v], i) => `${i ? "L" : "M"}${((t - t0) / (t1 - t0) * W).toFixed(1)} ${(v / min * H).toFixed(1)}`).join(" ");
  const lienzo = svg("svg", {viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", role: "img",
    "aria-label": `Caída desde el máximo; la peor, ${num(-min, 1)} R`});
  lienzo.append(svg("path", {d: `M0 0 ${d.slice(1)} L${W} 0 Z`, class: "agua"}));
  return h("div", {clase: "bajo-agua"}, lienzo);
}

function meses(m) {
  const filas = Object.entries(m || {}).sort();
  if (!filas.length) return null;
  const tope = Math.max(...filas.map(([, x]) => Math.abs(x.r)), 0.001);
  return h("div", {clase: "meses", role: "list"}, filas.map(([mes, x]) => h("div", {
    role: "listitem", clase: ["mes", x.r > 0 ? "sube" : x.r < 0 ? "baja" : null], title: `${mes}: ${conSigno(x.r, 2)} R en ${x.n} operaciones`,
    estilo: {"--k": String(Math.abs(x.r) / tope)}},
    h("span", {}, mes.slice(2).replace("-", "/")), h("span", {clase: "mes-r"}, `${conSigno(x.r, 1)} R`))));
}

/** Tarjeta «Qué es»: qué hace, cómo funciona y qué persigue la estrategia, en tres líneas. */
function queEs(clave) {
  const x = explicacion(clave);
  if (!x) return null;
  const bloque = (n, etq, txt) => h("div", {clase: "explica-bloque", estilo: {"--k": String(n)}},
    h("div", {clase: "explica-etq"}, etq), h("p", {}, txt));
  return h("section", {clase: "explica", "aria-label": "Qué es esta estrategia"},
    h("p", {clase: "explica-resumen"}, x.resumen),
    h("div", {clase: "explica-rejilla"}, bloque(0, "Qué hace", x.hace), bloque(1, "Cómo funciona", x.como), bloque(2, "Qué persigue", x.persigue)));
}

export const detalle = {
  async entrar(el, clave) {
    reemplazar(el, h("p", {clase: "cargando"}, "Cargando estrategia…"));
    let d;
    try {
      d = await obtener(`/api/estrategia?clave=${encodeURIComponent(clave)}`);
    } catch (e) {
      reemplazar(el, h("p", {}, h("a", {href: "#/estrategias"}, "← Estrategias")), errorCarga(e.estado === 404 ? "Estrategia sin datos." : e.message));
      return;
    }
    const lab = d.laboratorio || {};
    const oos = lab.fuera_de_muestra || lab.validacion || {};
    const cur = lab.curva || {};
    const ver = lab.veredicto || {};
    const [nombre, iv] = partes(clave);
    // R:R medio de ganadoras frente a perdedoras; antes de tener la curva se deduce del factor de beneficio y el acierto.
    const p = (cur.acierto_pct ?? oos.ganan_pct) / 100;
    const rr = cur.rr ?? (hay(oos.factor_beneficio) && p > 0 && p < 1 ? oos.factor_beneficio * (1 - p) / p : null);
    const viv = (bot().probador?.estrategias || {})[clave] || {};
    const fallos = (ver.comprobaciones || []).filter((c) => !c.cumple);
    const cifra = h("div", {clase: "cifra cifra-media"}, hay(cur.r_total) ? `${conSigno(cur.r_total, 1)} R` : "—");
    const linea = h("div", {clase: "variacion"}, h("span", {clase: "tenue"}, "acumulado fuera de muestra"));
    reemplazar(el,
      h("p", {}, h("a", {href: "#/estrategias"}, "← Estrategias")),
      h("div", {clase: "titulo-vista"}, h("div", {},
        h("h1", {}, `${nombre} `, h("span", {clase: "tenue"}, iv)),
        h("p", {}, veredicto(lab.estado_evaluacion), " ", chip(ETAPA[d.estado?.etapa] || d.estado?.etapa || "—", null),
          " ", chip(d.estado?.activa === false ? "apagada" : "propone", d.estado?.activa === false ? null : "info")))),
      queEs(clave),
      h("section", {clase: "embudo kpis", "aria-label": "Métricas fuera de muestra"},
        kpi("Acierto", hay(cur.acierto_pct ?? oos.ganan_pct) ? `${num(cur.acierto_pct ?? oos.ganan_pct, 1)} %` : "—", "operaciones ganadoras",
          "Porcentaje de operaciones que acabaron en ganancia (con costes), fuera de muestra."),
        kpi("Riesgo : beneficio", hay(rr) ? `1 : ${num(rr, 2)}` : "—", "ganancia media / pérdida media",
          "Cuánto gana de media una ganadora frente a lo que pierde una perdedora. Con 1 : 2, una ganadora compensa dos perdedoras."),
        kpi("Esperanza", hay(cur.esperanza_r ?? oos.r_medio) ? `${conSigno(cur.esperanza_r ?? oos.r_medio, 3)} R` : "—", "por operación",
          "Resultado medio por operación en R (R = lo que se pierde si salta el stop). Positiva = gana de media."),
        kpi("Operaciones", num(cur.n ?? oos.n, 0), "fuera de muestra"),
        kpi("Caída máx.", hay(cur.caida_max_r ?? oos.caida_max_r) ? `${num(cur.caida_max_r ?? oos.caida_max_r, 1)} R` : "—", "peor racha",
          "La mayor caída desde un máximo de la curva, en R. Mide lo dura que fue la peor racha.")),
      seccion(titulo("Curva de capital", "Curva de capital", "R acumulado de las operaciones fuera de muestra, en orden de cierre.",
        "Debajo, la caída desde el máximo («bajo el agua»): cuánto se perdía en cada momento respecto al mejor punto anterior."),
      (cur.puntos || []).length >= 2 ? [cifra, linea, graficoLinea(cur.puntos.map((x) => [x[0], x[1]]), {cifra, linea,
        valor: (v) => `${conSigno(v, 1)} R`, pie: (v0, vi, t) => [h("span", {clase: "tenue"}, fecha(t))],
        etiqueta: `Curva de capital de ${clave}`}), bajoElAgua(cur.puntos)]
        : h("div", {clase: "grafico-vacio"}, "La curva aparece cuando el laboratorio la guarde para esta estrategia.")),
      seccion(titulo("Robustez por meses", "Robustez por meses", "Cada casilla es un mes: verde si ganó, rojo si perdió; más intenso cuanto mayor fue el resultado.",
        "Una estrategia robusta gana en la mayoría de meses, no solo en uno o dos."),
      cur.meses ? [h("p", {clase: "tenue"}, `${cur.meses_positivos} de ${cur.meses_total} meses en positivo`), meses(cur.meses)]
        : h("p", {clase: "vacio"}, "Aparece cuando el laboratorio guarde los meses de esta estrategia.")),
      comoSeOpera(lab.poblacion_produccion, oos),
      ritmoYEstudios(lab, oos),
      seccion("En vivo (simulado)", listaDef([
        ["Operadas", viv.operadas?.n ? `${viv.operadas.n} · ${conSigno(viv.operadas.r_medio, 2)} R de media` : "ninguna"],
        ["En sombra", viv.sombra?.n ? `${viv.sombra.n} · ${conSigno(viv.sombra.r_medio, 2)} R de media` : "ninguna"],
      ])),
      fallos.length ? h("details", {clase: "plegable"}, h("summary", {}, `Por qué no supera (${fallos.length} ${fallos.length === 1 ? "regla" : "reglas"})`),
        h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, fallos.map((c) => h("li", {}, c.regla))))) : null,
      preferencias.experto ? h("details", {clase: "plegable"}, h("summary", {}, "Datos completos (técnico)"),
        h("div", {clase: "cuerpo"}, h("pre", {clase: "json"}, JSON.stringify(d, null, 1)))) : null);
  },
};

/** F2-01 (A1-Q-002): la población que se opera (filtros de entrada, mercados del piloto y 3 huecos). Es la que exige la
 * promoción; la de arriba es la regla sin filtros. */
function comoSeOpera(pp, oos) {
  const tituloSec = titulo("Cómo se opera", "Cómo se opera", "La misma estrategia y los mismos parámetros, pero solo con las " +
    "operaciones que el bot podría abrir: régimen de BTC, funding en contra, volatilidad extrema, los mercados del piloto y " +
    "su cartera de 3 huecos.", "Es la población que se juzga para promocionar. Lo de arriba es la regla sin filtros.");
  if (!pp) return seccion(tituloSec, h("p", {clase: "vacio"}, "Aparece tras el próximo laboratorio."));
  if (pp.error) return seccion(tituloSec, h("p", {clase: "vacio"}, `No se pudo calcular en el último laboratorio: ${pp.error}`));
  const fm = pp.fuera_de_muestra || {};
  const ic = pp.ic_dias || {};
  const orden = pp.orden_en_la_vela || {};
  const descartes = Object.entries(pp.descartes_filtros || {}).map(([k, v]) => `${k}: ${v}`).join(" · ");
  return seccion(tituloSec,
    h("p", {}, veredicto(pp.estado), " ", h("span", {clase: "tenue"}, (pp.veredicto || {}).motivo || "")),
    listaDef([
      ["Operaciones", `${num(pp.n, 0)} en ${num(pp.dias, 0)} días (sin filtros: ${num(oos.n, 0)})`],
      ["R medio", hay(fm.r_medio) ? `${conSigno(fm.r_medio, 3)} R` : "—"],
      ["IC90 por días", hay(ic.inferior) ? `${conSigno(ic.inferior, 3)} a ${conSigno(ic.superior, 3)} R` +
        (ic.concluyente ? "" : " (no concluyente: menos de 30 días)") : "—"],
      ["Orden dentro de la vela", hay(orden.r_medio_min) ? `con ${orden.semillas_probadas} órdenes al azar, R medio entre ` +
        `${conSigno(orden.r_medio_min, 3)} y ${conSigno(orden.r_medio_max, 3)}` : "—"],
      ["Descartes de los filtros", descartes || "ninguno"],
    ]),
    h("details", {clase: "plegable"}, h("summary", {}, "Lo que esta simulación no reproduce"),
      h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, (pp.no_reproduce || []).map((x) => h("li", {}, x))))));
}

/** F2-04: ritmo esperado (operaciones al mes del laboratorio, fuera de muestra) y estudios que solo informan: fases del
 * rebalanceo de fuerza y, para las salidas con sin pérdidas antes del TP1 (ruptura), el sin pérdidas en el TP1. */
function ritmoYEstudios(lab, oos) {
  const pp = lab.poblacion_produccion || {};
  const ppm = (pp.fuera_de_muestra || {}).ops_mes;
  const anual = (x) => hay(x) ? `unas ${num(x * 12, 0)} al año (${num(x, 1)} al mes)` : "—";
  const filas = [
    ["Ritmo esperado, regla sin filtros", anual(oos.ops_mes)],
    ["Ritmo esperado, como se opera", anual(ppm)],
  ];
  const f = lab.estudio_fases;
  if (f && !f.error && f.rango_r_medio) {
    const esc = f.escalonada || {};
    const ic = esc.ic_dias || {};
    filas.push(["Según la fase del rebalanceo", `R medio entre ${conSigno(f.rango_r_medio[0], 3)} y ` +
      `${conSigno(f.rango_r_medio[1], 3)} en ${f.fases} fases (desfase de ${num(f.desfase_velas, 0)} velas)`]);
    filas.push(["Las fases juntas (escalonada)", hay(esc.r_medio) ? `${conSigno(esc.r_medio, 3)} R en ${num(esc.n, 0)} ` +
      `operaciones` + (hay(ic.inferior) ? ` · IC90 por días ${conSigno(ic.inferior, 3)} a ${conSigno(ic.superior, 3)} R` : "")
      : "—"]);
  }
  const be = (lab.estudio_salidas || {}).breakeven_en_tp1;
  if (be) {
    filas.push([`Sin pérdidas a ${num(be.breakeven_variante_r, 1)} R en vez de ${num(be.breakeven_actual_r, 1)} R`,
      `${conSigno(be.r_variante, 3)} R frente a ${conSigno(be.r_actual, 3)} R (diferencia ${conSigno(be.diferencia_media, 3)} R ` +
      `en ${num(be.n, 0)} entradas)`]);
  }
  return seccion(titulo("Ritmo y estudios", "Ritmo y estudios", "Cuántas operaciones cabe esperar según el laboratorio " +
    "(fuera de muestra) y estudios que solo informan.", "Las fases del rebalanceo y el sin pérdidas en el TP1 se miden con " +
    "las mismas entradas; ninguno cambia lo que opera el bot."), listaDef(filas));
}

export const vista = {
  async entrar(el) { raiz = el; reemplazar(el, h("p", {clase: "cargando"}, "Cargando…")); await pintar(); },
  // Se repinta cuando llegan los datos del bot o cambian cartera o régimen (no en cada refresco).
  actualizar() {
    const b = bot() || {};
    const firma = JSON.stringify([Object.keys(b).length > 0, b.cartera_funding, b.regimen_btc]);
    if (raiz && firma !== firmaPintada) { firmaPintada = firma; pintar(); }
  },
  salir() { raiz = null; firmaPintada = null; },
};
