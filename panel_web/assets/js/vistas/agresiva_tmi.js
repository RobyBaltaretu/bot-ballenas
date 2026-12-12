// THE MATHEMATICAL INDICATOR (tmi_15m) dentro de la cuenta agresiva (09/12/2026, pedido por Roberto). Réplica en Python del
// indicador de TradingView de roan-maverick (licencia MIT, commit 8a53719) con su propia cuenta ficticia (PAPER). Lo
// escribe agresiva/tmi/vivo.py en tmi_estado.json; aquí solo se lee (/api/agresiva → tmi). No decide nada del bot.

import {chip, h, listaDef, seccion, tabla, vacio} from "../dom.js";
import {conSigno, fecha, hay, num, precio, resultado, usd} from "../formato.js";
import {graficoVelas} from "../grafico.js";
import {titulo} from "../info.js";

const LADO = {1: ["Largo", "ok"], "-1": ["Corto", "mal"]};
const ESTADO_SENAL = {descartada: ["descartada", null], valida: ["orden puesta", "info"], rechazada_global: ["rechazada (límites)", "aviso"],
  no_ejecutada: ["no ejecutada", null], ejecutada: ["ejecutada", "ok"], ejecutada_divergente: ["ejecutada y cancelada", "mal"], duplicada: ["duplicada", null]};
const SALIDA = {stop: "stop", stop_entrada: "stop en la entrada", objetivo: "objetivo", cierre_indicador: "cierre del indicador",
  cierre_divergente: "cancelada por el indicador", quiebra: "quiebra"};
const DECISION = {TAKE: "ok", WAIT: null, SKIP: "aviso", MANAGE: "info"};
const fechaMs = (ms) => (hay(ms) ? fecha(ms / 1000) : "—");
const lado = (l) => { const [t, c] = LADO[String(l)] || ["—", null]; return chip(t, c, {punto: false}); };

function kpi(etq, valor, pie, clase) {
  return h("div", {clase: ["paso", clase]}, h("div", {clase: "etq"}, etq), h("div", {clase: "v"}, valor), h("div", {clase: "pie"}, pie || ""));
}

function cabecera(t) {
  const edad = Date.now() / 1000 - (t.ts || 0);
  const vivo = t.estado === "activo" && edad < 240;
  const ref = t.referencia || {};
  return [
    h("p", {}, vivo ? chip("En marcha (PAPER)", "ok") : chip(`${t.estado || "sin dato"}${t.motivo ? `: ${t.motivo}` : ""}`, "aviso"), " ",
      chip(`Cuenta ${t.cuenta?.estado || "?"}`, t.cuenta?.estado === "activa" ? "ok" : "aviso"), " ",
      chip(`Preset ${t.preset}`, Object.keys(t.diferencias_preset || {}).length ? "mal" : "info",
        {titulo: Object.keys(t.diferencias_preset || {}).length ? "Hay ajustes distintos del original" : "Las reglas son las del archivo original, sin cambios"}), " ",
      h("span", {clase: "muy-tenue"}, `última pasada ${fecha(t.ts)}`)),
    h("p", {clase: "muy-tenue"}, `Réplica de «${ref.archivo || "mathematical-indicator.pine"}» (${ref.repositorio || ""}, commit ${String(ref.commit || "").slice(0, 7)}, licencia ${ref.licencia || "MIT"}). `,
      "La paridad con TradingView NO está demostrada: falta comparar con datos exportados de TradingView."),
  ];
}

function kpis(t) {
  const cu = t.cuenta || {}, r = t.resumen || {}, ri = t.resumen_indicador || {}, k = cu.contadores || {}, ka = t.contadores_analista || {};
  return h("section", {clase: "embudo kpis"},
    kpi("Valor de la cuenta", usd(cu.equity_usd), `empezó con ${usd(cu.inicial_usd)} · caída máx. ${num(cu.caida_max_pct, 1)} %`),
    kpi("Ejecutable (capa B)", hay(r.r_media) ? `${conSigno(r.r_media, 3)} R` : "—", `${num(r.n || 0, 0)} cerradas · acierto ${hay(r.acierto_pct) ? `${num(r.acierto_pct, 1)} %` : "—"}`),
    kpi("Indicador (capa A, teórica)", hay(ri.r_media) ? `${conSigno(ri.r_media, 3)} R` : "—", `${num(ri.n || 0, 0)} con R del indicador (sin costes; ` +
      "mira dentro de la vela: no es ejecutable)"),
    kpi("Señales", num((k.validas || 0) + (k.descartadas || 0), 0),
      `${num(k.ejecutadas || 0, 0)} ejecutadas · ${num(k.no_ejecutadas || 0, 0)} no · ${num(k.divergentes || 0, 0)} divergentes · ${num(k.rechazadas_global || 0, 0)} por límites`),
    kpi("Analista", num(ka.divergencias_analista || 0, 0), `divergencias (no cambian nada) · ${num(ka.analista_no_disponible || 0, 0)} fallos`));
}

function graficos(t) {
  const filas = Object.entries(t.graficos || {}).map(([coin, g]) => ({coin, ...g}));
  return seccion(titulo("Gráficos (una moneda cada uno)", "Qué es cada gráfico",
    "Cada moneda del universo tiene su propio indicador, como un gráfico de 15 min en TradingView.",
    "Sesgo (STORY): vela diaria de ayer y última de 4 h. Modo: BREAKOUT o PULLBACK. «Registro» es el historial del propio gráfico, sin comisiones: es contexto, no prueba."),
  tabla([
    {t: "Moneda", v: (g) => h("strong", {}, g.coin)},
    {t: "Estado", v: (g) => chip(g.estado === "OPEN" ? "en operación" : g.estado === "ORDER_WORKING" ? "orden puesta" : "sin nada", g.estado === "FLAT" ? null : "info", {punto: false})},
    {t: "Sesgo", v: (g) => chip(g.sesgo, g.sesgo === "BUY" ? "ok" : g.sesgo === "SELL" ? "mal" : null, {punto: false, titulo: g.porque})},
    {t: "Modo", v: (g) => g.modo},
    {t: "Último descarte", v: (g) => g.ultimo_descarte || "—"},
    {t: "Registro del gráfico", v: (g) => `${g.registro?.operaciones ?? 0} ops · ${conSigno(g.registro?.neto_r, 2)} R`, der: true},
    {t: "Última vela", v: (g) => fechaMs(g.ultima_vela)},
  ], filas, {vacioTexto: "Preparando los gráficos (uno por pasada, con unos 50 días de velas de 15 min)."}));
}

function graficoPos(p) {
  const velas = (p.velas || []).filter((v) => v.every(Number.isFinite));
  if (velas.length < 2) return h("div", {clase: "grafico-vacio"}, "Sin velas todavía.");
  const niveles = [{v: p.stop, clase: "stop", texto: `${p.be ? "Stop (en la entrada)" : "Stop"} ${precio(p.stop)}`},
    {v: p.entrada, clase: "entrada", texto: `Entrada ${precio(p.entrada)}`}];
  if (hay(p.r1)) niveles.push({v: p.r1, clase: p.parcial ? "objetivo tocado" : "objetivo", texto: `1R ${precio(p.r1)}`});
  if (hay(p.tgt)) niveles.push({v: p.tgt, clase: "objetivo", texto: `Objetivo ${precio(p.tgt)}`});
  if (hay(p.preLvl)) niveles.push({v: p.preLvl, clase: "objetivo", texto: `Nivel previo ${precio(p.preLvl)}`});
  if (hay(p.marca)) niveles.push({v: p.marca, clase: "ahora", texto: `Ahora ${precio(p.marca)}`});
  const leyenda = h("div", {clase: "agr-grafico-leyenda", "aria-live": "off"}, "Velas de 15 min cerradas");
  const {caja, fuera} = graficoVelas(velas, {seg: 900000, niveles, marcas: [], entrada_t: p.t_entrada, leyenda, formato: precio,
    etiqueta: `Velas de ${p.coin} con los niveles del indicador`});
  return h("div", {clase: "agr-grafico"}, leyenda, caja,
    fuera.length ? h("p", {clase: "muy-tenue"}, `Fuera del gráfico: ${fuera.map((n) => n.texto).join(" · ")}`) : null);
}

function posiciones(t) {
  const ords = t.ordenes || [], abs = t.abiertas || [];
  return [
    seccion("Órdenes stop puestas", tabla([
      {t: "Moneda", v: (o) => h("strong", {}, o.coin)}, {t: "Lado", v: (o) => lado(o.lado)},
      {t: "Disparo", v: (o) => precio(o.trig), der: true}, {t: "Stop", v: (o) => precio(o.stop), der: true},
      {t: "Tamaño", v: (o) => num(o.sz, 6), der: true}, {t: "Riesgo", v: (o) => usd(o.riesgo_usd), der: true},
      {t: "Apal.", v: (o) => `${o.apal}×`, der: true}, {t: "Puesta", v: (o) => fechaMs(o.colocada_ms)},
    ], ords, {vacioTexto: "Ninguna orden puesta."})),
    seccion("Posiciones abiertas", abs.length ? abs.map((p) => h("article", {clase: "agr-pos"},
      h("header", {clase: "agr-pos-cab"}, h("strong", {}, p.coin), lado(p.lado), chip(`${p.apal}×`, null, {punto: false}),
        p.be ? chip("stop en la entrada", "ok") : null, p.parcial ? chip("parcial cobrado", "ok") : null),
      graficoPos(p),
      listaDef([["Entrada", `${precio(p.entrada)} (disparo ${precio(p.disparo)})`], ["Stop", `${precio(p.stop)} (inicial ${precio(p.stop0)})`],
        ["1R / objetivo", `${precio(p.r1)} / ${precio(p.tgt)}`], ["Tamaño", `${num(p.sz, 6)} de ${num(p.sz0, 6)}`],
        ["Riesgo", usd(p.riesgo_usd)], ["Resultado abierto", hay(p.r_abierta) ? `${conSigno(p.r_abierta, 2)} R` : "—"],
        ["Ya realizado", resultado(p.pnl_usd, 3, " $")], ["Funding", resultado(p.funding_usd, 4, " $")],
        ["Entrada a las", fechaMs(p.t_entrada)]]))) : vacio("Ninguna posición abierta.")),
  ];
}

function cerradas(t) {
  return seccion(titulo("Cerradas", "Capa B frente a capa A",
    "R (B): lo que dio la cuenta con comisiones, deslizamiento, funding y órdenes reales (sin llenados hacia atrás).",
    "R (A): lo que dice el propio indicador, sin costes. Es TEÓRICA: decide al cierre de la vela si la mecha llegó antes que la rotura, cosa que una orden real no puede saber al llenarse. La única medida de rentabilidad es la B. Si la orden se llenó pero el indicador canceló la entrada (rotura sin mecha previa), la fila sale como divergente."),
  tabla([
    {t: "Moneda", v: (f) => h("strong", {}, f.coin)}, {t: "Lado", v: (f) => lado(f.lado)},
    {t: "Entrada", v: (f) => fechaMs(f.t_entrada)}, {t: "Salida", v: (f) => SALIDA[f.salida] || f.salida},
    {t: "R (B)", v: (f) => conSigno(f.r, 2), der: true}, {t: "R (A)", v: (f) => (hay(f.r_indicador) ? conSigno(f.r_indicador, 2) : "—"), der: true},
    {t: "Neto", v: (f) => resultado(f.pnl_usd, 3, " $"), der: true}, {t: "Comisiones", v: (f) => usd(f.comisiones_usd), der: true},
    {t: "", v: (f) => (f.divergente ? chip("divergente", "mal", {titulo: f.motivo_indicador || ""}) : null)},
  ], t.cerradas || [], {vacioTexto: "Aún no se ha cerrado ninguna."}));
}

function senales(t) {
  return seccion(titulo("Señales", "Estados de una señal",
    "descartada: el indicador vio la preparación pero una de sus reglas la quitó (tamaño de la vela, zona, techo diario…).",
    "orden puesta: la orden stop está en el libro simulado. rechazada (límites): no pasó los controles globales de la agresiva (abiertas, margen, frenos, mínimo de 10 $).",
    "no ejecutada: el indicador entró o canceló y la orden real no se llenó. ejecutada y cancelada: se llenó, pero el indicador la anuló (se cierra a mercado)."),
  tabla([
    {t: "Hora", v: (s) => fechaMs(s.t)}, {t: "Moneda", v: (s) => h("strong", {}, s.coin)}, {t: "Lado", v: (s) => lado(s.lado)},
    {t: "Estado", v: (s) => { const [x, c] = ESTADO_SENAL[s.estado] || [s.estado, null]; return chip(x, c, {punto: false}); }},
    {t: "Motivo", v: (s) => s.motivo || "—"},
  ], t.senales || [], {vacioTexto: "Sin señales todavía."}));
}

function analista(t) {
  const filas = t.analista || [];
  return [
    seccion(titulo("Analista (explica, no decide)", "Qué hace el analista",
      "Lee cada paquete con las reglas del prompt original (STORY · ZONE · STRAT) y dice TAKE, WAIT, SKIP o MANAGE en español.",
      "Es código determinista, no una IA (en este proyecto solo las noticias usan IA). Nunca cambia ni bloquea una señal: si no está de acuerdo con una orden del indicador, se anota como divergencia y la orden sigue."),
    tabla([
      {t: "Hora", v: (a) => fechaMs(a.t)}, {t: "Moneda", v: (a) => h("strong", {}, a.coin)}, {t: "Evento", v: (a) => a.evento},
      {t: "Decisión", v: (a) => chip(a.decision, DECISION[a.decision], {punto: false})},
      {t: "Explicación", v: (a) => a.resumen},
      {t: "", v: (a) => (a.divergencia ? chip("divergencia", "aviso", {titulo: a.divergencia.motivo || ""}) : null)},
    ], filas, {vacioTexto: "Sin paquetes todavía."})),
    seccion("Últimos paquetes del indicador", (t.paquetes || []).length ? (t.paquetes || []).map((p) =>
      h("details", {clase: "plegable"}, h("summary", {}, `${fechaMs(p.t)} · ${p.coin} · ${p.evento}`),
        h("pre", {clase: "cuerpo"}, JSON.stringify(p.paquete, null, 1)))) : vacio("Sin paquetes todavía.")),
  ];
}

function filaStats(nombre, s) {
  return {nombre, ...s};
}

function historia(t) {
  const x = t.historia;
  if (!x) return [seccion("Prueba con historia", vacio("Aún no se ha pasado. Se lanza con: python -m agresiva.tmi.historia (ver el informe)."))];
  const A = x.capa_a?.total || {}, B = x.capa_b?.total_r || {}, C = x.capa_c;
  const cols = [{t: "", v: (f) => h("strong", {}, f.nombre)}, {t: "Operaciones", v: (f) => num(f.n || 0, 0), der: true},
    {t: "R medio", v: (f) => conSigno(f.r_media, 3), der: true}, {t: "IC 95 %", v: (f) => (f.ic95 ? `${conSigno(f.ic95[0], 3)} … ${conSigno(f.ic95[1], 3)}` : "—"), der: true},
    {t: "t", v: (f) => num(f.t, 2), der: true}, {t: "Acierto", v: (f) => (hay(f.acierto_pct) ? `${num(f.acierto_pct, 1)} %` : "—"), der: true}];
  const sens = Object.entries(x.sensibilidad_b || {}).map(([k, v]) => filaStats(`B · ${k.replace(/_/g, " ")}`, v.total_r || {}));
  return [
    seccion(titulo("Prueba con historia", "Qué es",
      `Velas de 15 min de Binance (${x.desde} a ${x.hasta || "hoy"}), ${x.monedas} monedas; cada día las 20 de más volumen de los 7 días anteriores. Preset ORIGINAL, sin optimizar nada.`,
      "A: el indicador tal cual, sin costes; es teórica porque mira dentro de la vela al cerrarla. B: lo que se habría podido ejecutar (comisiones, deslizamiento, funding, mínimos, sin llenados hacia atrás); es la única medida de rentabilidad.",
      "Sensibilidad: B con la orden solo tras una mecha cerrada y con deslizamiento de 0,01 %. Informa; no elige nada."),
    tabla(cols, [filaStats("A · teórica (mira dentro de la vela)", A), filaStats("B · ejecutable", B), ...sens]),
    h("p", {clase: "muy-tenue"}, `B: ${resultado(x.capa_b?.pnl_usd, 2, " $")} con ${usd(x.capa_b?.inicial_usd)} iniciales · ${num(x.capa_b?.quiebras || 0, 0)} quiebras · ` +
      `caída máx. dentro de una etapa ${hay(x.capa_b?.caida_max_pct) ? `${num(x.capa_b.caida_max_pct, 1)} %` : "—"} · comisiones ${usd(x.capa_b?.comisiones_usd)}`)),
    C ? seccion(titulo("Combinada con la agresiva (C)", "Qué es",
      `Las dos cuentas, cada una con su dinero y sus reglas, del ${C.desde} al ${C.hasta}. Se suman los resultados día a día.`, C.nota || ""),
    listaDef([["Agresiva", `${resultado(C.agresiva?.pnl_usd, 2, " $")} · ${num(C.agresiva?.operaciones, 0)} ops · ${num(C.agresiva?.quiebras, 0)} quiebras`],
      ["Indicador", `${resultado(C.tmi?.pnl_usd, 2, " $")} · ${num(C.tmi?.operaciones, 0)} ops`],
      ["Las dos juntas", `${resultado(C.combinada?.pnl_usd, 2, " $")} sobre ${usd(C.combinada?.inicial_usd)} · caída máx. ${usd(C.combinada?.caida_max?.[0])}`],
      ["Correlación diaria", num(C.correlacion_diaria, 3)], ["Días en que pierden las dos", num(C.dias_los_dos_pierden, 0)]])) : null,
  ];
}

function reglas(t) {
  const cb = t.config_ejecucion || {};
  return seccion("Reglas", listaDef([
    ["Estrategia", `${t.nombre} (${t.id}) · esquema ${t.schema}`],
    ["Reglas del indicador", "preset ORIGINAL del archivo .pine, sin cambios (sesiones Asia, Londres y apertura NYSE; 2 operaciones por sesión; 240 min máx.)"],
    ["Riesgo por operación", `${num(cb.riesgo_pct, 2)} % (el único número de riesgo del repositorio original)`],
    ["Apalancamiento", `hasta ${cb.apalancamiento}×, y menos si la liquidación quedara antes que el stop`],
    ["Orden de entrada", cb.politica_orden === "tras_mecha" ? "solo tras una vela cerrada con mecha" : "al armar la preparación, como dice el paquete"],
    ["Límites globales (de la agresiva)", `${cb.max_abiertas} órdenes/posiciones · margen ${cb.margen_total_max_pct} % · mínimo ${usd(cb.min_orden_usd)} · freno diario ${cb.freno_diario_pct} % · pausa al perder ${cb.freno_caida_pct} % · quiebra bajo ${cb.quiebra_pct} %`],
    ["Modo", "PAPER (simulado). No hay código de órdenes reales y no puede pasar a real."],
    ["Apagar", "agresiva_config.json → \"tmi\": {\"activo\": false}"],
  ]));
}

/** Pestaña de la vista de la agresiva. */
export function seccionTMI(t) {
  if (!t) return seccion("The Mathematical Indicator", vacio("Aún no hay datos: el motor de la agresiva lo arranca en su siguiente pasada (o está apagado en agresiva_config.json)."));
  return [h("div", {clase: "agr-tmi"}, ...cabecera(t), kpis(t)), graficos(t), ...posiciones(t), cerradas(t), senales(t), ...analista(t),
    ...historia(t), reglas(t)];
}
