// Una cuenta COMPLETA (simplificación, 18/12/2026, pedido por Roberto): principal, agresiva y TMI se ven igual y por
// separado, cada una con su dinero, sus reglas y su prerregistro. Datos de GET /api/cuenta?id=… (cuentas_panel.py).
// Solo lee; los únicos comandos son los controles de la principal que ya existían (pausar, reanudar, cerrar todo).
//
// Orden de la página (lo que más importa, arriba): valor y estado · curva y caída · frenos · abiertas · historial ·
// estrategias con su prerregistro · por qué no entra · sombra · reglas.

import {SOLO_LECTURA, enviar, esperarResultado, obtener} from "../api.js";
import {chip, errorCarga, h, reemplazar, vacio} from "../dom.js";
import {barraR} from "../componentes.js";
import {estado} from "../estado.js";
import {conSigno, fechaMin, hace, hay, lado, num, pct, precio, textoES, usd} from "../formato.js";
import {graficoLinea, graficoVelas, svg} from "../grafico.js";
import {EXPLICACIONES} from "./explicaciones.js";

const CUENTAS = ["principal", "agresiva", "tmi"];
const PAGINA = 25;
const NOMBRE_REGLA = {ruptura_4h: "Ruptura 4 h", momentum_4h: "Momentum 4 h", ruptura_15m: "Ruptura 15 min",
  retroceso_15m: "Retroceso 15 min", giro_15m: "Giro 15 min", tmi_15m: "Mathematical Indicator"};
const SALIDAS = {"stop-loss": "stop", stop: "stop", objetivo: "objetivo", "take-profit": "objetivo", tiempo: "tiempo máximo",
  tiempo_max: "tiempo máximo", cierre_divergente: "cierre (el indicador canceló)", manual: "manual"};
const ESTADO_PRE = {acumulando: ["acumulando", null], confirmada: ["confirmada", "ok"], refutada: ["refutada", "mal"],
  invalidada: ["invalidada", "aviso"], incompleto: ["sin juzgar", "aviso"], cortacircuitos: ["cortacircuitos", "mal"]};

let raiz = null;
let cuentaId = "principal";
let ultima = null;
let mostradas = PAGINA;
let temporizador = null;
let mensajeControl = "";

const tono = (v) => (hay(v) ? (v > 0 ? "sube" : v < 0 ? "baja" : null) : null);
const nombreEstrategia = (k) => {
  if (!k) return "—";
  if (NOMBRE_REGLA[k]) return NOMBRE_REGLA[k];
  const s = String(k).replace(/_(\d+)([hm])$/, (_, n, u) => ` ${n} ${u === "h" ? "h" : "min"}`).replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
};
const explicacion = (k) => EXPLICACIONES[String(k || "").replace(/_(\d+[hm])$/, "")]?.resumen;

function cifra(etq, valor, {clase, sub} = {}) {
  return h("div", {clase: "dato"}, h("span", {clase: "etq"}, etq), h("span", {clase: ["v", "num", clase]}, valor),
    sub ? h("span", {clase: "sub"}, sub) : null);
}

// Datos de más de 10 min (panel.ANTIGUEDAD_MAX_DATOS): se dice, no se enseñan como si fueran de ahora.
const ANTIGUEDAD_MAX_DATOS = 600;
const viejos = (c) => !c.ts || Date.now() / 1000 - c.ts > ANTIGUEDAD_MAX_DATOS;

// ---------------------------------------------------------------- cabecera de la cuenta
function cabecera(c) {
  const est = c.estado || {};
  const claseEst = {activa: "ok", pausa: "aviso", parada: "mal", sin_datos: "mal"}[est.codigo] || "aviso";
  return h("header", {clase: "cuenta-cab"},
    h("nav", {clase: "cuenta-cambio", "aria-label": "Otras cuentas"},
      CUENTAS.map((id) => h("a", {href: `#/cuenta/${id}`, clase: ["nav-cuenta", `c-${id}`], "aria-current": id === c.id ? "page" : null},
        h("span", {clase: "bandera", "aria-hidden": "true"}), {principal: "Principal", agresiva: "Agresiva", tmi: "TMI"}[id]))),
    h("div", {clase: "cuenta-titulo"},
      h("h1", {}, `Cuenta ${c.nombre.toLowerCase() === "tmi" ? "TMI" : c.nombre.toLowerCase()}`),
      chip(est.texto || "sin estado", claseEst, {titulo: est.motivo || undefined})),
    h("p", {clase: "cuenta-desc"}, c.descripcion, " Simulada: dinero ficticio con precios reales."),
    est.motivo ? h("p", {clase: "aviso"}, textoES(est.motivo)) : null,
    h("div", {clase: "cuenta-cifras"},
      h("div", {clase: "dato dato-principal"}, h("span", {clase: "etq"}, "Valor de la cuenta"),
        h("span", {clase: "v num"}, usd(c.valor)),
        h("span", {clase: ["sub", "num", tono(c.rend_usd)]}, `${conSigno(c.rend_usd, 2, " $")} (${conSigno(c.rend_pct, 2, " %")}) desde ${usd(c.inicial, 0)}`)),
      cifra("Hoy (UTC)", conSigno(c.hoy_usd, 2, " $"), {clase: tono(c.hoy_usd), sub: hay(c.hoy_pct) ? conSigno(c.hoy_pct, 2, " %") : null}),
      cifra("Caída desde el máximo", hay(c.caida_pct) ? `${num(c.caida_pct, 1)} %` : "—",
        {sub: hay(c.pico) ? `máximo ${usd(c.pico)}` : null}),
      cifra("Cerradas", num(c.stats?.n ?? 0, 0), {sub: hay(c.stats?.acierto_pct) ? `${num(c.stats.acierto_pct, 0)} % ganadoras` : "sin cierres"}),
      cifra("R medio", hay(c.stats?.r_media) ? conSigno(c.stats.r_media, 2, " R") : "—", {clase: tono(c.stats?.r_media),
        sub: hay(c.stats?.t) ? `t ${num(c.stats.t, 1)} · ${(c.stats.con_r ?? 0) < 30 ? "aún no concluyente" : "con muestra"}` : null})),
    viejos(c) ? h("p", {clase: "aviso obsoleto"}, `Sin datos recientes: la última foto de esta cuenta es de ${hace(c.ts)}. `
      + "Las cifras pueden no ser las de ahora.") : h("p", {clase: "muy-tenue"}, `Datos ${hace(c.ts)}`),
    (c.avisos || []).length ? h("ul", {clase: "avisos-cuenta"}, c.avisos.map((a) => h("li", {}, textoES(a)))) : null);
}

// ---------------------------------------------------------------- curva y caída
function caidas(curva) {
  let pico = -Infinity;
  return curva.map(([t, v]) => { pico = Math.max(pico, v); return [t, pico > 0 ? (v / pico - 1) * 100 : 0]; });
}

function bajoAgua(curva) {
  const serie = caidas(curva);
  const W = 1000, H = 60;
  const t0 = serie[0][0], t1 = serie[serie.length - 1][0] || t0 + 1;
  const min = Math.min(-1, ...serie.map((p) => p[1]));
  const x = (t) => ((t - t0) / ((t1 - t0) || 1)) * W;
  const y = (v) => (v / min) * H;
  const d = serie.map(([t, v], i) => `${i ? "L" : "M"}${x(t).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
  const lienzo = svg("svg", {viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", role: "img",
    "aria-label": `Caída desde el máximo a lo largo del tiempo; la peor, ${num(-min, 1)} %`});
  lienzo.append(svg("path", {d: `${d} L${W} 0 L0 0 Z`, class: "agua"}));
  return h("div", {clase: "bajo-agua"}, lienzo,
    h("span", {clase: "bajo-agua-etq"}, `Caída desde el máximo · peor ${num(-min, 1)} %`));
}

function curva(c) {
  const puntos = (c.curva || []).filter((p) => p.every(Number.isFinite));
  if (puntos.length < 2) return h("section", {clase: "bloque", id: "curva"}, h("h2", {}, "Evolución"), vacio("Aún no hay curva de valor."));
  const cifraNodo = h("span", {clase: "num"}, usd(c.valor));
  const linea = h("span", {clase: "tenue"}, `del ${fechaMin(puntos[0][0])} a ahora`);
  const g = graficoLinea(puntos, {cifra: cifraNodo, linea, valor: (v) => usd(v), rangoMin: Math.max(2, (c.inicial || 0) * 0.02),
    niveles: hay(c.inicial) ? [{v: c.inicial, clase: "inicial", texto: `inicial ${usd(c.inicial, 0)}`}] : [],
    pie: (v0, vi, t) => h("span", {clase: tono(vi - v0)}, `${conSigno(vi - v0, 2, " $")} · ${fechaMin(t)}`),
    etiqueta: `Valor de la cuenta ${c.nombre}`});
  return h("section", {clase: "bloque", id: "curva"},
    h("div", {clase: "bloque-cab"}, h("h2", {}, "Evolución"), h("p", {clase: "lectura"}, cifraNodo, " ", linea)),
    g, bajoAgua(puntos));
}

// ---------------------------------------------------------------- frenos
function freno(f) {
  const tieneLimite = hay(f.limite) && f.limite !== 0;
  const uso = tieneLimite && hay(f.valor) ? Math.min(1, Math.max(0, f.valor / f.limite)) : 0;
  const u = f.unidad === "%" ? " %" : "";
  const valor = hay(f.valor) ? `${num(Math.abs(f.valor) < 0.005 ? 0 : f.valor, f.unidad === "%" ? 1 : 0)}${u}` : "—";
  const limite = tieneLimite ? `${num(f.limite, f.unidad === "%" ? 0 : 0)}${u}` : "sin límite";
  return h("li", {clase: ["freno", f.estado]},
    h("div", {clase: "freno-cab"}, h("span", {}, f.nombre), h("span", {clase: "num"}, `${valor} de ${limite}`)),
    h("div", {clase: "freno-barra", role: "meter", "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(Math.round(uso * 100)),
      "aria-label": `${f.nombre}: ${valor} de ${limite}`}, h("span", {estilo: {"--uso": String(uso)}})),
    f.explicacion ? h("p", {clase: "muy-tenue"}, f.explicacion) : null);
}

function frenos(c) {
  return h("section", {clase: "bloque", id: "frenos"}, h("h2", {}, "Frenos"),
    h("p", {clase: "tenue"}, "Cuánto falta para que la cuenta deje de abrir operaciones. Se llenan hacia su límite."),
    h("ul", {clase: "frenos"}, (c.frenos || []).map(freno)));
}

// ---------------------------------------------------------------- posiciones abiertas
function carril(p) {
  const pts = [p.stop, p.entrada, p.objetivo, p.precio].filter(Number.isFinite);
  if (pts.length < 2 || !hay(p.stop) || !hay(p.entrada)) return null;
  const min = Math.min(...pts), max = Math.max(...pts);
  const pos = (v) => `${((v - min) / ((max - min) || 1)) * 100}%`;
  const marca = (v, clase, texto) => hay(v) ? h("span", {clase: ["c-marca", clase], estilo: {"--x": pos(v)}, title: texto},
    h("span", {clase: "c-texto"}, texto)) : null;
  return h("div", {clase: ["carril-pos", p.lado === "S" ? "corto" : "largo"], role: "img",
    "aria-label": `Stop ${precio(p.stop)}, entrada ${precio(p.entrada)}${hay(p.objetivo) ? `, objetivo ${precio(p.objetivo)}` : ""}${hay(p.precio) ? `, ahora ${precio(p.precio)}` : ""}`},
  h("span", {clase: "c-linea"}),
  marca(p.stop, "stop", `stop ${precio(p.stop)}`), marca(p.entrada, "entrada", `entrada ${precio(p.entrada)}`),
  marca(p.objetivo, "objetivo", `objetivo ${precio(p.objetivo)}`), marca(p.precio, "ahora", `ahora ${precio(p.precio)}`));
}

function velasPos(p) {
  const velas = (p.velas || []).filter((v) => Array.isArray(v) && v.every(Number.isFinite));
  if (velas.length < 2) return null;
  const niveles = [{v: p.stop, clase: "stop", texto: `Stop ${precio(p.stop)}`}, {v: p.entrada, clase: "entrada", texto: `Entrada ${precio(p.entrada)}`}];
  if (hay(p.objetivo)) niveles.push({v: p.objetivo, clase: "objetivo", texto: `Objetivo ${precio(p.objetivo)}`});
  if (hay(p.liquidacion)) niveles.push({v: p.liquidacion, clase: "liq", texto: `Liquidación ${precio(p.liquidacion)}`});
  const leyenda = h("div", {clase: "agr-grafico-leyenda", "aria-live": "off"}, `Velas de ${p.velas_seg >= 900000 ? "15 min" : "1 min"}`);
  const {caja} = graficoVelas(velas, {seg: p.velas_seg || 900000, niveles: niveles.filter((n) => hay(n.v)), marcas: [],
    entrada_t: p.desde ? p.desde * 1000 : null, leyenda, formato: precio, etiqueta: `Velas de ${p.moneda} con sus niveles`});
  return h("div", {clase: "agr-grafico"}, leyenda, caja);
}

function abierta(p) {
  const titulo = [h("strong", {}, p.moneda), " ", chip(lado(p.lado), p.lado === "S" ? "mal" : "ok", {punto: false}),
    " ", h("span", {clase: "tenue"}, nombreEstrategia(p.estrategia))];
  const datos = [
    ["Resultado", hay(p.pnl_usd) ? h("span", {clase: ["num", tono(p.pnl_usd)]}, `${conSigno(p.pnl_usd, 2, " $")}${hay(p.r) ? ` (${conSigno(p.r, 2, " R")})` : ""}`) : "—"],
    ["Abierta", p.desde ? hace(p.desde) : "—"],
    hay(p.riesgo_usd) ? ["Riesgo hasta el stop", usd(p.riesgo_usd)] : hay(p.riesgo_pct) ? ["Riesgo hasta el stop", pct(p.riesgo_pct, 1)] : null,
    hay(p.apalancamiento) ? ["Apalancamiento", `${num(p.apalancamiento, 0)}×`] : null,
    hay(p.objetivos_tocados) ? ["Objetivos tocados", num(p.objetivos_tocados, 0)] : null,
    p.stop_verificado === false ? ["Stop", h("strong", {clase: "baja"}, "sin confirmar")] : null,
    p.en_breakeven ? ["Stop", "en la entrada (ya no puede perder)"] : null,
  ].filter(Boolean);
  const cuerpo = [h("header", {clase: "pos-cab"}, titulo), carril(p), velasPos(p),
    h("dl", {clase: "pos-datos"}, datos.map(([k, v]) => [h("dt", {}, k), h("dd", {}, v)]))];
  return p.href ? h("a", {clase: "posicion", href: p.href}, cuerpo) : h("article", {clase: "posicion"}, cuerpo);
}

function abiertas(c) {
  const lista = c.abiertas || [];
  return h("section", {clase: "bloque", id: "abiertas"},
    h("div", {clase: "bloque-cab"}, h("h2", {}, "Posiciones abiertas"), h("span", {clase: "contador num"}, String(lista.length))),
    lista.length ? h("div", {clase: "posiciones"}, lista.map(abierta)) : vacio("Ninguna abierta ahora."));
}

// ---------------------------------------------------------------- historial
function historial(c) {
  const todas = c.cerradas || [];
  const filas = todas.slice(0, mostradas);
  const fila = (o) => {
    const celdas = [
      h("td", {clase: "num tenue"}, fechaMin(o.hasta)),
      h("td", {}, h("strong", {}, o.moneda || "—"), " ", h("span", {clase: "tenue"}, lado(o.lado))),
      h("td", {clase: "tenue"}, nombreEstrategia(o.estrategia)),
      h("td", {clase: "tenue salida", title: textoES(o.salida) || null}, SALIDAS[o.salida] || textoES(o.salida) || "—"),
      h("td", {clase: "barra-celda"}, barraR(o.r)),
      h("td", {clase: ["num", "der", tono(o.r)]}, hay(o.r) ? conSigno(o.r, 2, " R") : "—"),
      h("td", {clase: ["num", "der", tono(o.pnl_usd)]}, hay(o.pnl_usd) ? conSigno(o.pnl_usd, 2, " $") : "—"),
    ];
    return o.href ? h("tr", {clase: "pulsable", tabindex: "0", onClick: () => { location.hash = o.href; },
      onKeydown: (e) => { if (e.key === "Enter") location.hash = o.href; }}, celdas) : h("tr", {}, celdas);
  };
  const s = c.stats || {};
  return h("section", {clase: "bloque", id: "historial"},
    h("div", {clase: "bloque-cab"}, h("h2", {}, "Historial"),
      h("span", {clase: "tenue num"}, `${num(s.n ?? 0, 0)} cerradas · ${conSigno(s.pnl_usd, 2, " $")} · ${conSigno(s.r_total, 2, " R")}`)),
    todas.length ? h("div", {clase: "tabla-scroll"}, h("table", {clase: "historial"},
      h("thead", {}, h("tr", {}, ["Cierre (UTC)", "Moneda", "Estrategia", "Salida", "", "R", "Resultado"].map((t, i) =>
        h("th", {scope: "col", clase: i >= 5 ? "der" : null}, t)))),
      h("tbody", {}, filas.map(fila)))) : vacio("Sin operaciones cerradas todavía."),
    todas.length > mostradas ? h("button", {type: "button", clase: "mas-filas", onClick: () => { mostradas += PAGINA; pintar(); }},
      todas.length - mostradas > PAGINA ? `Ver ${PAGINA} más (quedan ${todas.length - mostradas})` : `Ver las ${todas.length - mostradas} restantes`) : null,
    c.id === "principal" ? h("p", {}, h("a", {href: "#/operaciones/historial"}, "Historial con filtros, descartes y exportación")) : null);
}

// ---------------------------------------------------------------- estrategias y prerregistro
function prerregistro(p) {
  if (!p) return h("p", {clase: "muy-tenue"}, "Sin prerregistro.");
  const [texto, clase] = ESTADO_PRE[p.estado] || [p.estado || "—", "aviso"];
  const n = p.n ?? 0, m = p.muestra || 0;
  return h("div", {clase: "prerregistro"},
    h("div", {clase: "pre-cab"}, h("span", {}, "Prerregistro"), chip(texto, clase)),
    m ? h("div", {clase: "pre-barra", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(m), "aria-valuenow": String(n),
      "aria-label": `${n} de ${m} operaciones`}, h("span", {estilo: {"--uso": String(Math.min(1, n / m))}})) : null,
    h("p", {clase: "muy-tenue num"}, `${num(n, 0)} de ${num(m, 0)} operaciones${p.min_dias ? ` y ${p.min_dias} días (lleva ${p.dias ?? 0})` : ""}`),
    p.motivo ? h("p", {clase: "muy-tenue"}, textoES(String(p.motivo).replace(/^\d+\/\d+ operaciones:\s*/, ""))) : null);
}

function estrategia(e) {
  const s = e.stats || {};
  return h("article", {clase: ["estrategia", e.opera ? null : "apagada"]},
    h("header", {}, h("h3", {}, e.nombre, " ", h("span", {clase: "tenue"}, e.version || "")),
      chip(e.opera ? `opera · ${hay(e.riesgo_pct) ? `${num(e.riesgo_pct, 1)} %` : "—"} por operación` : "no opera", e.opera ? "ok" : null, {punto: false})),
    explicacion(e.clave) ? h("p", {clase: "tenue"}, explicacion(e.clave)) : null,
    h("dl", {clase: "est-datos"},
      h("dt", {}, "Cerradas"), h("dd", {clase: "num"}, num(s.n ?? 0, 0)),
      h("dt", {}, "Ganadoras"), h("dd", {clase: "num"}, hay(s.acierto_pct) ? `${num(s.acierto_pct, 0)} %` : "—"),
      h("dt", {}, "R medio"), h("dd", {clase: ["num", tono(s.r_media)]}, hay(s.r_media) ? conSigno(s.r_media, 2) : "—"),
      h("dt", {}, "Resultado"), h("dd", {clase: ["num", tono(s.pnl_usd)]}, hay(s.pnl_usd) ? conSigno(s.pnl_usd, 2, " $") : "—")),
    e.referencia ? h("p", {clase: "muy-tenue"}, `Frente a ${e.referencia.texto.toLowerCase()}: ${hay(e.referencia.uplift)
      ? `${conSigno(e.referencia.uplift, 3, " R")} por señal en ${num(e.referencia.n, 0)}` : "sin datos aún"}.`) : null,
    prerregistro(e.prerregistro),
    h("p", {clase: "muy-tenue"}, "Las cifras de arriba son toda la historia de la cuenta; el prerregistro solo cuenta desde su fecha y no se juzga hasta llegar a la muestra."));
}

function estrategias(c) {
  return h("section", {clase: "bloque", id: "estrategias"}, h("h2", {}, "Estrategias"),
    (c.estrategias || []).length ? h("div", {clase: "estrategias"}, c.estrategias.map(estrategia)) : vacio("Ninguna estrategia opera en esta cuenta."));
}

// ---------------------------------------------------------------- por qué no entra
function descartes(c) {
  const lista = c.descartes || [];
  const max = Math.max(1, ...lista.map(([, n]) => n));
  const extra = c.id === "principal" && hay(c.propuestas_7d)
    ? h("p", {clase: "tenue num"}, `En 7 días: ${num(c.propuestas_7d, 0)} propuestas de estrategias que operan y ${num(c.entradas_7d ?? 0, 0)} entradas.`
      + (c.ultima_entrada ? ` Última entrada ${hace(c.ultima_entrada)}.` : "")) : null;
  return h("section", {clase: "bloque", id: "descartes"}, h("h2", {}, "Por qué no entra"),
    h("p", {clase: "tenue"}, "Señales que la cuenta descartó en los últimos 7 días, por motivo. «regla N» remite a la lista de reglas de abajo."),
    extra,
    lista.length ? h("ul", {clase: "barras-motivo"}, lista.map(([m, n]) => h("li", {},
      h("span", {clase: "m"}, textoES(m)), h("span", {clase: "b", "aria-hidden": "true"}, h("span", {estilo: {"--uso": String(n / max)}})),
      h("span", {clase: "n num"}, num(n, 0))))) : vacio("Sin descartes en 7 días."));
}

// ---------------------------------------------------------------- sombra
function sombra(c) {
  const s = c.sombra;
  if (!s) return null;
  const partes = [h("p", {clase: "tenue"}, s.texto)];
  if (s.grupos) {
    partes.push(h("div", {clase: "tabla-scroll"}, h("table", {},
      h("thead", {}, h("tr", {}, ["", "Señales", "Ganadoras", "R medio", "t"].map((t, i) => h("th", {scope: "col", clase: i ? "der" : null}, t)))),
      h("tbody", {}, s.grupos.map(([nombre, g]) => h("tr", {},
        h("th", {scope: "row"}, nombre), h("td", {clase: "num der"}, num(g.n ?? 0, 0)),
        h("td", {clase: "num der"}, hay(g.acierto_pct) ? `${num(g.acierto_pct, 0)} %` : "—"),
        h("td", {clase: ["num", "der", tono(g.r_media)]}, hay(g.r_media) ? conSigno(g.r_media, 3) : "—"),
        h("td", {clase: "num der"}, hay(g.t) ? num(g.t, 1) : "—")))))));
  }
  if (s.motivos?.length) {
    partes.push(h("ul", {clase: "lista-simple"}, s.motivos.map(([m, n]) => h("li", {}, textoES(m), " ", h("span", {clase: "num tenue"}, num(n, 0))))));
  }
  if (s.cerradas?.length) {
    partes.push(h("details", {clase: "plegable", "data-clave": "sombra-cerradas"}, h("summary", {}, `Últimas ${s.cerradas.length} señales medidas`),
      h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, s.cerradas.map((x) => h("li", {},
        h("span", {clase: "num tenue"}, fechaMin(x.hasta)), " ", h("strong", {}, x.moneda), ` ${lado(x.lado)} `,
        h("span", {clase: ["num", tono(x.r)]}, hay(x.r) ? conSigno(x.r, 2, " R") : "—"), " ",
        h("span", {clase: "tenue"}, x.opera ? "la versión actual la opera" : `la quita: ${textoES(x.filtro || "filtro")}`)))))));
  }
  if (s.senales?.length) {
    partes.push(h("details", {clase: "plegable", "data-clave": "sombra-senales"}, h("summary", {}, `Últimas ${s.senales.length} señales del indicador`),
      h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, s.senales.map((x) => h("li", {},
        h("span", {clase: "num tenue"}, fechaMin(x.hasta)), " ", h("strong", {}, x.moneda), ` ${lado(x.lado)} · ${x.estado || ""}`,
        x.motivo ? h("span", {clase: "tenue"}, ` · ${x.motivo}`) : null))))));
  }
  return h("section", {clase: "bloque sombra", id: "sombra"}, h("h2", {}, "En sombra"), partes);
}

// ---------------------------------------------------------------- reglas y controles
function reglas(c) {
  return h("section", {clase: "bloque", id: "reglas"}, h("h2", {}, "Reglas de esta cuenta"),
    c.id === "principal" ? h("p", {clase: "tenue"}, "Cada rechazo dice qué regla lo frenó (regla 0: la de la propia estrategia).") : null,
    h(c.id === "principal" ? "ol" : "ul", {clase: "reglas"}, (c.reglas || []).map((r) => { const x = r.replace(/^\d+\.\s*/, ""); return h("li", {}, x.charAt(0).toUpperCase() + x.slice(1)); })));
}

function controles(d) {
  const b = d?.bot || {};
  const pausado = (b.bloqueos || []).includes("pausa manual");
  const mensaje = h("p", {clase: "muy-tenue", "aria-live": "polite"}, mensajeControl);
  async function mandar(cuerpo, boton) {
    boton.disabled = true;
    mensajeControl = "Enviado al bot; esperando su confirmación…";
    mensaje.textContent = mensajeControl;
    const r = await enviar("/api/comando", cuerpo);
    if (!r.ok) mensajeControl = `No se pudo: ${r.error || "error"}`;
    else {
      const res = await esperarResultado(r.id);
      mensajeControl = res.pendiente ? res.mensaje : `${res.ok ? "Hecho" : "El bot respondió"}: ${res.mensaje || ""}`;
    }
    mensaje.textContent = mensajeControl;
    boton.disabled = false;
  }
  const pos = (b.posiciones || []).map((p) => p.moneda).sort();
  const marcas = pos.map((m) => h("label", {clase: "acciones"}, h("input", {type: "checkbox", value: m}), m));
  const confirmacion = h("input", {type: "text", autocomplete: "off", "aria-label": "Escribe CERRAR-BOT para confirmar", placeholder: "CERRAR-BOT"});
  const cerrar = h("button", {type: "button", clase: "peligro-btn", disabled: SOLO_LECTURA || b.modo === "shadow" || !pos.length || null,
    onClick: (e) => {
      const alcance = marcas.map((l) => l.querySelector("input")).filter((i) => i.checked).map((i) => i.value).sort();
      if (alcance.length !== pos.length) { mensaje.textContent = "Marca TODAS las posiciones del bot: el cierre de emergencia afecta a todas."; return; }
      if (confirmacion.value.trim() !== "CERRAR-BOT") { mensaje.textContent = "Escribe exactamente CERRAR-BOT para confirmar."; return; }
      mandar({cmd: "/cerrarbot", confirmacion: "CERRAR-BOT", alcance}, e.currentTarget);
    }}, "Cerrar todas las posiciones");
  return h("section", {clase: "bloque", id: "controles"}, h("h2", {}, "Controles"),
    h("p", {clase: "tenue"}, pausado ? "En pausa: no abre nada nuevo; las abiertas siguen con su stop." : "Activa: abre operaciones si se cumplen las reglas."),
    h("div", {clase: "acciones"},
      h("button", {type: "button", disabled: SOLO_LECTURA || pausado || null, onClick: (e) => mandar({cmd: "/pausa"}, e.currentTarget)}, "Pausar entradas nuevas"),
      h("button", {type: "button", disabled: SOLO_LECTURA || !pausado || null, onClick: (e) => mandar({cmd: "/reanudar"}, e.currentTarget)}, "Reanudar entradas")),
    SOLO_LECTURA ? h("p", {clase: "muy-tenue"}, "Panel en solo lectura desde fuera de este equipo.") : null,
    h("details", {clase: "plegable peligro", "data-clave": "emergencia"}, h("summary", {}, "Emergencia: cerrar todas las posiciones"),
      h("div", {clase: "cuerpo"},
        pos.length ? h("fieldset", {}, h("legend", {}, "Alcance (marca todas)"), marcas) : vacio("No hay posiciones del bot abiertas."),
        h("div", {clase: "acciones"}, confirmacion, cerrar))),
    mensaje);
}

// ---------------------------------------------------------------- página
const SECCIONES = [["curva", "Evolución"], ["frenos", "Frenos"], ["abiertas", "Abiertas"], ["historial", "Historial"],
  ["estrategias", "Estrategias"], ["descartes", "Por qué no entra"], ["sombra", "En sombra"], ["reglas", "Reglas"]];

function indice(c) {
  return h("nav", {clase: "indice", "aria-label": "Partes de la página"},
    SECCIONES.filter(([id]) => id !== "sombra" || c.sombra).map(([id, t]) => h("a", {href: `#/cuenta/${c.id}/${id}`,
      onClick: (e) => { e.preventDefault(); document.getElementById(id)?.scrollIntoView({behavior: "smooth", block: "start"}); }}, t)),
    c.id === "principal" ? h("a", {href: "#/cuenta/principal/controles",
      onClick: (e) => { e.preventDefault(); document.getElementById("controles")?.scrollIntoView({behavior: "smooth"}); }}, "Controles") : null);
}

let zonaControles = null;

function pintar() {
  const c = ultima;
  if (!raiz || !c) return;
  zonaControles = c.id === "principal" ? h("div", {clase: "zona-controles"}, controles(estado.datos)) : null;
  reemplazar(raiz, h("div", {clase: ["pagina-cuenta", `c-${c.id}`]},
    cabecera(c), indice(c),
    h("div", {clase: "rejilla-cuenta"}, curva(c), frenos(c)),
    abiertas(c), historial(c), estrategias(c), descartes(c), sombra(c), reglas(c), zonaControles));
}

async function cargar(el, irA) {
  try {
    const c = await obtener(`/api/cuenta?id=${encodeURIComponent(cuentaId)}`);
    if (raiz !== el) return;
    ultima = c;
    pintar();
    if (irA) requestAnimationFrame(() => document.getElementById(irA)?.scrollIntoView({block: "start"}));
  } catch (e) {
    if (raiz === el && !ultima) reemplazar(el, errorCarga(`No se pudo leer la cuenta: ${e.message}`));
  }
}

export const vista = {
  entrar(el, arg) {
    const [id, irA] = String(arg || "").split("/");
    raiz = el;
    cuentaId = CUENTAS.includes(id) ? id : "principal";
    ultima = null;
    mostradas = PAGINA;
    reemplazar(el, h("p", {clase: "cargando"}, "Cargando la cuenta…"));
    clearInterval(temporizador);
    temporizador = setInterval(() => { if (!document.hidden && !escribiendoAqui()) cargar(el); }, 15000);
    return cargar(el, irA);
  },
  actualizar() {
    // Los controles dependen del estado del bot (pausa, posiciones): se repintan solo ellos y no mientras se escribe.
    if (zonaControles?.isConnected && !escribiendoAqui()) reemplazar(zonaControles, controles(estado.datos));
  },
  salir() { raiz = null; zonaControles = null; clearInterval(temporizador); temporizador = null; },
};

function escribiendoAqui() {
  const a = document.activeElement;
  return !!(a && raiz?.contains(a) && (a.tagName === "INPUT" || a.tagName === "TEXTAREA"));
}
