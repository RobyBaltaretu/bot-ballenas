// OPERACIONES (rediseño 19/11/2026): tres pestañas en vez de una lista larga con filtros —
//   · «En vivo»: cada posición abierta como un carril (stop · entrada · objetivo) con el precio actual moviéndose entre ellos;
//   · «Historial»: las cerradas agrupadas por día, con una tira de pulso de resultados y una barra de R por operación;
//   · «Descartes»: lo que el bot propuso y no ejecutó, con su motivo.
// Datos: /api/operaciones (ledger) y la foto del bot (posiciones). Lo que el ledger no confirma se muestra como
// desconocido: nunca se deduce un cierre porque una orden desaparezca. Esta vista solo lee; ajustar stop/objetivo sigue
// en la ficha de cada operación (y lo valida el bot).

import {cifraViva} from "../anim.js";
import {SOLO_LECTURA, enviar, esperarResultado, obtener} from "../api.js";
import {chip, elegirPestana, errorCarga, h, listaDef, pestanaElegida, pestanasVista, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {selectorCuenta} from "../cuentas.js";
import {bot, estado, preferencias} from "../estado.js";
import {conSigno, corto, duracion, fecha, hace, hay, iso, lado, nombreDia, num, pct, precio, resultado, usd} from "../formato.js";
import {ticket} from "../componentes.js";
import {graficoLinea, graficoVelas} from "../grafico.js";
import {info, titulo} from "../info.js";

const ESTADOS = {senal: "señal", aprobada: "aprobada", rechazada: "rechazada", enviada: "orden enviada", abierta: "abierta",
  parcial: "parcial", completada: "completada", cerrando: "cerrando", cerrada: "cerrada", error: "error",
  desconocido: "desconocido", no_ejecutada: "no ejecutada", shadow: "Observada, sin orden", shadow_cerrada: "Observada, sin orden · cerrada (modelado)"};
const CLASE_ESTADO = {cerrada: null, abierta: "info", rechazada: null, error: "mal", desconocido: "aviso", cerrando: "aviso"};

const filtros = {estado: "", moneda: "", lado: "", estrategia: "", origen: "", q: "", solo_ejecutadas: "1", pagina: 1};

function parametros(extra = {}) {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries({...filtros, ...extra})) if (v !== "" && v !== null && v !== undefined) p.set(k, v);
  return p;
}

function estadoOp(e) {
  return chip(ESTADOS[e] || e || "—", CLASE_ESTADO[e] ?? null);
}

// ---------------------------------------------------------------- el carril de una posición abierta
/** Escala de precios: stop, entrada, objetivos y precio actual sobre una misma línea. Todo son datos de la posición. */
export function carril(p) {
  const niveles = [["stop", p.sl], ["entrada", p.entrada], ["obj1", p.tp1], ["obj", p.tpf]].filter(([, v]) => hay(v)).map(([k, v]) => [k, Number(v)]);
  const mark = hay(p.precio_mark) ? Number(p.precio_mark) : null;
  const todos = [...niveles.map((n) => n[1]), ...(mark !== null ? [mark] : [])];
  if (todos.length < 2) return h("div", {clase: "carril vacio"}, h("span", {clase: "muy-tenue"}, "Sin precios suficientes para dibujar el recorrido."));
  const min = Math.min(...todos), max = Math.max(...todos);
  const pad = (max - min) * 0.08 || max * 0.01;
  const lo = min - pad, hi = max + pad;
  const pos = (v) => `${Math.max(0, Math.min(100, (v - lo) / (hi - lo) * 100)).toFixed(2)}%`;
  const entrada = hay(p.entrada) ? Number(p.entrada) : null;
  const aFavor = mark !== null && entrada !== null ? (p.lado === "S" ? mark < entrada : mark > entrada) : null;
  const tramo = mark !== null && entrada !== null
    ? h("span", {clase: ["tramo", aFavor ? "gana" : "pierde"], estilo: {left: pos(Math.min(mark, entrada)), width: `${Math.abs((mark - entrada) / (hi - lo) * 100).toFixed(2)}%`}}) : null;
  const marcas = niveles.map(([k, v]) => h("span", {clase: ["marca", `m-${k}`], estilo: {left: pos(v)}, title: `${{stop: "Stop", entrada: "Entrada", obj1: "Objetivo 1", obj: "Objetivo"}[k]} ${precio(v)}`},
    h("i", {}), h("em", {}, `${{stop: "stop", entrada: "entrada", obj1: "obj. 1", obj: "obj."}[k]} ${precio(v)}`)));
  const ahora = mark !== null ? h("span", {clase: ["marca", "m-ahora", aFavor === null ? null : aFavor ? "gana" : "pierde"], estilo: {left: pos(mark)}, title: `Ahora ${precio(mark)}`},
    h("i", {}), h("em", {}, `ahora ${precio(mark)}`)) : null;
  return h("div", {clase: "carril", role: "img", "aria-label": `Recorrido de ${p.moneda}: stop ${precio(p.sl)}, entrada ${precio(p.entrada)}, ahora ${precio(p.precio_mark)}`},
    h("div", {clase: "carril-pista"}, tramo, marcas, ahora));
}

// ---------------------------------------------------------------- pestaña «En vivo»
// ---------------------------------------------------------------- consola de posiciones (fase 3 del rediseño)
// Sustituye a las tarjetas: cada posición es un CANAL de una mesa de mezclas con un fader vertical en R. Todos los canales
// comparten escala, así que de un vistazo se ve cuál va mejor y cuál está más cerca de su stop:
//   abajo el stop (−1 R), la raya de la entrada (0 R), los objetivos (rombos) y el mando = el precio de ahora.
// Arriba siempre es «a favor» (en un corto, que el precio baje). Tocar un canal muestra su hoja de datos completa debajo;
// desde ella se abre la operación (historia y ajustes, que valida el bot). Solo lee la foto del bot.
let canalElegido = null;

/** R de un precio en una posición: (avance a favor desde la entrada) / (distancia de la entrada al stop inicial). */
function rDe(p, v) {
  const e = Number(p.entrada), s = Number(hay(p.sl_inicial) ? p.sl_inicial : p.sl), lado = p.lado === "S" ? -1 : 1;
  if (!hay(v) || !hay(e) || !hay(s) || Math.abs(e - s) < 1e-12) return null;
  return lado * (Number(v) - e) / Math.abs(e - s);
}

function nivelesCanal(p) {
  return {
    ahora: rDe(p, p.precio_mark), stop: rDe(p, p.sl), tp1: hay(p.tp1) ? rDe(p, p.tp1) : null, tpf: hay(p.tpf) ? rDe(p, p.tpf) : null,
    rPnl: hay(p.pnl_no_realizado) && p.riesgo_usd > 0 ? p.pnl_no_realizado / p.riesgo_usd : null,
  };
}

function canal(p, esc, k, elegido, alElegir) {
  const n = nivelesCanal(p);
  const y = (r) => `${Math.max(0, Math.min(100, (esc.max - r) / (esc.max - esc.min) * 100)).toFixed(2)}%`;
  const dist = hay(p.distancia_stop_pct) ? p.distancia_stop_pct : null;
  const cerca = dist !== null && dist < 0.6;
  const r = hay(n.ahora) ? n.ahora : 0;
  const relleno = hay(n.ahora) ? h("span", {clase: ["fd-relleno", r >= 0 ? "sube" : "baja"],
    estilo: {top: y(Math.max(r, 0)), height: `${Math.abs(r) / (esc.max - esc.min) * 100}%`}}) : null;
  const marca = (rr, cls, txt) => (hay(rr) ? h("i", {clase: ["fd-marca", cls], estilo: {top: y(rr)}, title: txt}) : null);
  // F1-07: con estado de la estrategia, la abrió ese estado (el cerebro solo mide): no se rotula «explora».
  const explora = p.fuera_piloto ? "fuera del piloto" : p.cartera_funding ? "cartera"
    : !p.estado_estrategia && (p.exploracion_amplia || p.explorando) ? "explora" : null;
  return h("button", {type: "button", clase: ["canal", p.lado === "S" ? "corto" : "largo", cerca ? "cerca" : null,
    !p.stop_verificado ? "sin-stop" : null], "aria-pressed": String(elegido), estilo: {"--k": String(k)},
  "aria-label": `${p.moneda} ${lado(p.lado)}: ${hay(n.ahora) ? `${conSigno(n.ahora, 2)} R` : "sin precio"}, ${dist !== null ? `a ${pct(dist, 1)} del stop` : ""}. Ver sus datos`,
  onClick: () => alElegir(p.trade_id)},
  h("span", {clase: "cn-cab"}, h("b", {clase: ["num", hay(n.ahora) ? (r >= 0 ? "sube" : "baja") : null]}, hay(n.ahora) ? `${conSigno(n.ahora, 2)} R` : "—"),
    resultado(p.pnl_no_realizado)),
  h("span", {clase: "fader", "aria-hidden": "true"},
    h("span", {clase: "fd-pista"}),
    relleno,
    marca(n.stop, "stop", `Stop ${precio(p.sl)}`),
    marca(0, "entrada", `Entrada ${precio(p.entrada)}`),
    marca(n.tp1, ["obj", p.tp1_hecho ? "hecho" : null], `Objetivo 1 ${precio(p.tp1)}`),
    marca(n.tpf, "obj", `Objetivo ${precio(p.tpf)}`),
    hay(n.ahora) ? h("span", {clase: ["fd-mando", r >= 0 ? "sube" : "baja"], estilo: {top: y(Math.max(esc.min, Math.min(esc.max, r)))}}) : null),
  h("span", {clase: "cn-pie"},
    h("strong", {}, p.moneda),
    h("span", {clase: ["cn-lado", p.lado === "S" ? "corto" : "largo"]}, p.lado === "S" ? "▼ corto" : "▲ largo"),
    h("span", {clase: ["cn-stop", p.stop_verificado ? "ok" : "mal"]}, p.stop_verificado ? "● stop ✓" : "● stop ✕"),
    dist !== null ? h("span", {clase: cerca ? "aviso-txt" : "tenue"}, `${pct(dist, 1)} al stop`) : null,
    explora ? h("span", {clase: "cn-via"}, explora) : null));
}

function hojaPosicion(p) {
  const n = nivelesCanal(p);
  const via = (p.nivel_liga ? `liga (nivel ${p.nivel_liga})` : p.estado_estrategia ? `configuración (estado ${p.estado_estrategia})`
    : p.cartera_funding ? "cartera de funding" : p.exploracion_amplia ? "exploración amplia" : p.explorando ? "exploración" : p.via || "estrategia")
    + (p.fuera_piloto ? " · fuera de los mercados del piloto (contada aparte)" : "");
  const ahoraTs = p.precio_mark_ts ? hace(p.precio_mark_ts, estado.datos?.ahora) : null;
  const abierta = p.abierta_ts ? hace(iso(p.abierta_ts) ?? p.abierta_ts, estado.datos?.ahora) : null;
  return ticket(h("span", {}, h("strong", {}, p.moneda), ` · ${lado(p.lado)} · `, h("span", {clase: "tenue"}, p.estrategia || "—")), [
    ["Resultado abierto", [resultado(p.pnl_no_realizado), hay(n.rPnl) ? h("span", {clase: "tenue"}, ` · ${conSigno(n.rPnl, 2)} R`) : null]],
    ["Vía", via],
    ["Cantidad", `${num(p.tam, 4)} ${p.moneda || ""}`, hay(p.tam_inicial) && p.tam_inicial !== p.tam ? `de ${num(p.tam_inicial, 4)} al abrir` : null],
    ["Entrada", precio(hay(p.entrada_cuenta) && p.ampliacion ? p.entrada_cuenta : p.entrada)],
    ["Precio ahora (marca)", precio(p.precio_mark), ahoraTs && !/sin dato/.test(ahoraTs) ? `leído ${ahoraTs}` : null],
    ["Importe", usd(p.notional)],
    ["Apalancamiento", hay(p.apalancamiento) ? `${num(p.apalancamiento, 0)}×` : null],
    ["Margen", usd(p.margen)],
    ["Riesgo hasta el stop", usd(p.riesgo_usd)],
    ["Stop", [precio(p.sl), " ", p.stop_verificado ? chip("confirmado", "ok") : chip("sin confirmar", "mal")],
      hay(p.distancia_stop_pct) ? `a ${pct(p.distancia_stop_pct, 1)}${p.en_breakeven ? " · ya en la entrada o mejor" : ""}` : null],
    hay(p.tp1) ? ["Objetivo 1", `${precio(p.tp1)}${p.tp1_hecho ? " ✓ cobrado" : ""}`] : null,
    ["Objetivo final", hay(p.tpf) ? precio(p.tpf) : "sin objetivo (sale por stop o por tiempo)"],
    hay(p.liquidacion) ? ["Liquidación", precio(p.liquidacion), p.liquidacion_estimada ? "estimada" : null] : null,
    p.ampliacion ? ["Ampliada", `+${num(p.ampliacion.tam, 4)} a ${precio(p.ampliacion.precio)}`] : null,
    ["Abierta", abierta && !/sin dato/.test(abierta) ? abierta : null],
    p.motivo ? ["Por qué entró", h("span", {clase: "ticket-texto"}, p.motivo)] : null,
  ], {pie: h("a", {clase: "boton", href: `#/operacion/${encodeURIComponent(p.trade_id)}`}, "Ver su historia y ajustar →")});
}

function consola(pos) {
  if (!pos.some((p) => p.trade_id === canalElegido)) canalElegido = pos[0]?.trade_id ?? null;
  const ns = pos.map(nivelesCanal);
  const valores = ns.flatMap((n) => [n.ahora, n.tp1, n.tpf]).filter(hay);
  const esc = {min: Math.min(-1.15, ...ns.map((n) => n.stop).filter(hay).map((s) => s - 0.15), ...valores.map((v) => v - 0.2)),
    max: Math.max(2, ...valores.map((v) => v + 0.3))};
  const marcasEscala = [];
  for (let r = Math.ceil(esc.min); r <= Math.floor(esc.max); r += 1) marcasEscala.push(r);
  const y = (r) => `${((esc.max - r) / (esc.max - esc.min) * 100).toFixed(2)}%`;
  const hoja = h("div", {clase: "consola-hoja", "aria-live": "polite"});
  const canales = h("div", {clase: "consola-canales"});
  function pintar() {
    reemplazar(canales, pos.map((p, k) => canal(p, esc, k, p.trade_id === canalElegido, (id) => { canalElegido = id; pintar(); })));
    const p = pos.find((x) => x.trade_id === canalElegido);
    reemplazar(hoja, p ? hojaPosicion(p) : null);
  }
  pintar();
  return h("div", {clase: "consola"},
    h("div", {clase: "consola-mesa"},
      h("div", {clase: "consola-escala", "aria-hidden": "true"},
        marcasEscala.map((r) => h("span", {clase: r === 0 ? "cero" : r === -1 ? "menos1" : null, estilo: {top: y(r)}}, r === 0 ? "0 R" : `${r > 0 ? "+" : "−"}${Math.abs(r)} R`))),
      canales),
    h("p", {clase: "consola-leyenda muy-tenue"}, "Escala común en R: −1 R es el stop inicial y 0 R la entrada. Arriba siempre es a favor. ",
      h("span", {clase: "ley ley-obj"}, "◆ objetivo"), " ", h("span", {clase: "ley ley-stop"}, "▬ stop actual"), " ", h("span", {clase: "ley ley-ent"}, "▬ entrada")),
    hoja);
}

function enVivo() {
  const b = bot();
  if (!estado.datos || estado.error || !Array.isArray(b.posiciones)) return vacio("No hay datos actuales fiables de posiciones disponibles.");
  const pos = b.posiciones || [];
  const total = pos.every((p) => hay(p.pnl_no_realizado)) ? pos.reduce((a, p) => a + p.pnl_no_realizado, 0) : null;
  const cab = h("div", {clase: "encabezado"}, h("h2", {}, "Abiertas ahora ", info("stop_verificado", "stop verificado")),
    h("span", {clase: "tenue"}, pos.length ? h("span", {}, `${pos.length} · resultado abierto `, resultado(total)) : "ninguna"));
  if (!pos.length) {
    return h("section", {clase: "seccion"}, cab, h("div", {clase: "reposo"},
      h("div", {clase: "reposo-onda", "aria-hidden": "true"}, h("i", {}), h("i", {}), h("i", {})),
      h("p", {}, "No hay posiciones abiertas."),
      h("div", {clase: "resumen-cuenta-acciones"}, h("a", {href: "#/operaciones/descartes"}, "Ver por qué no abrió"),
        h("a", {href: "#/operaciones/historial"}, "Ver últimos cierres"))));
  }
  return h("section", {clase: "seccion"}, cab,
    consola(pos),
    (b.shadow_abiertas || []).length ? h("p", {clase: "muy-tenue"}, `${b.shadow_abiertas.length} intención(es) en sombra abiertas (sin órdenes): se ven en Estrategias.`) : null);
}

// ---------------------------------------------------------------- pestaña «Historial» y «Descartes»
let raiz = null;
let vivaZona = null;
let ultimaCarga = null;

function control(etiqueta, campo, opciones, recargar) {
  const el = opciones
    ? h("select", {onChange: (e) => { filtros[campo] = e.target.value; filtros.pagina = 1; recargar(); }},
      h("option", {value: ""}, "todas"), opciones.map((o) => h("option", {value: o, selected: filtros[campo] === o || null},
        campo === "lado" ? (o === "L" ? "Largo" : o === "S" ? "Corto" : o) : ESTADOS[o] || o)))
    : h("input", {type: "search", valor: filtros[campo], placeholder: "texto…",
      onChange: (e) => { filtros[campo] = e.target.value.trim(); filtros.pagina = 1; recargar(); }});
  return h("label", {}, etiqueta, el);
}

// F5-01 (A3-U-014): el día es el día UTC (como «Hoy (UTC)» de Inicio y los límites diarios del bot).
const segundos = (ts) => iso(ts) ?? (Number.isFinite(Number(ts)) && Number(ts) > 0 ? Number(ts) : null);

/** Tira de pulso: una barra por operación cerrada (la más reciente a la derecha). Verde gana, rojo pierde, altura = |R|. */
function pulso(filas) {
  const cerradas = filas.filter((f) => f.estado === "cerrada" && hay(f.r_neto)).slice(0, 24).reverse();
  if (cerradas.length < 2) return null;
  const maxR = Math.max(1, ...cerradas.map((f) => Math.abs(f.r_neto)));
  return h("div", {clase: "pulso-ops", role: "img", "aria-label": `Resultado en R de las últimas ${cerradas.length} operaciones cerradas`},
    cerradas.map((f, k) => h("a", {clase: ["barrita", f.r_neto >= 0 ? "gana" : "pierde"], href: `#/operacion/${encodeURIComponent(f.trade_id)}`,
      title: `${f.moneda} ${lado(f.lado)} · ${conSigno(f.r_neto, 2)} R`, estilo: {height: `${Math.max(14, Math.sqrt(Math.abs(f.r_neto) / maxR) * 100)}%`, "--k": String(k)}})));
}

/** Barra divergente de R: a la derecha ganó, a la izquierda perdió (tope ±3 R). */
function barraR(r) {
  if (!hay(r)) return h("span", {clase: "barra-r vacia"});
  const w = Math.min(100, Math.abs(r) / 3 * 100) / 2;
  return h("span", {clase: "barra-r", title: `${conSigno(r, 2)} R`}, h("span", {clase: r >= 0 ? "gana" : "pierde", estilo: {width: `${w}%`}}));
}

function filaHistorial(f) {
  // F1-06 (A3-U-007): estado de la vista (una entrada completada sigue abierta; una «cerrada» sin fills no se ejecutó).
  const est = f.estado_vista || f.estado;
  const cerrada = est === "cerrada";
  // F1-06 (A3-U-008): el precio de la entrada ORIGINAL; si hubo ampliación, la media con ella va aparte y rotulada.
  const pxEntrada = hay(f.precio_entrada_original) ? f.precio_entrada_original : f.precio_medio_entrada;
  const media = f.ampliada && hay(f.precio_medio_entrada) && f.precio_medio_entrada !== pxEntrada
    ? ` (media con la ampliación ${precio(f.precio_medio_entrada)})` : "";
  const gana = cerrada && hay(f.pnl_neto) ? f.pnl_neto >= 0 : null;
  return h("li", {clase: ["hist", gana === null ? "neutra" : gana ? "gana" : "pierde"]},
    h("a", {clase: "fila", href: `#/operacion/${encodeURIComponent(f.trade_id)}`, "aria-label": `${f.moneda || "—"} ${lado(f.lado)}: ver la operación`},
      h("span", {clase: ["avatar", f.lado === "L" ? "largo" : f.lado === "S" ? "corto" : null], "aria-hidden": "true"}, String(f.moneda || "?").slice(0, 4)),
      h("div", {clase: "centro"},
        h("div", {clase: "titulo"}, `${f.moneda || "—"} · ${lado(f.lado)}`),
        h("div", {clase: "sub"}, h("span", {}, f.estrategia || "—"), h("span", {}, fecha(f.abierta_ts)), estadoOp(est),
          f.ampliada ? chip("ampliada", "info") : null),
        f.descarte ? h("div", {clase: "sub descarte-motivo"}, (f.descarte.grupo === "sombra" ? "en sombra por diseño: " : "descartada por: ")
          + (f.descarte.motivos || []).join(" · ")) : null,
        hay(f.tam) && hay(pxEntrada) ? h("div", {clase: "sub muy-tenue"},
          `${num(f.tam, 4)} ${f.moneda || ""} · entrada a ${precio(pxEntrada)}${media}`
          + (hay(f.notional_entrada) ? ` · ${usd(f.notional_entrada)}` : "")
          + (hay(f.apalancamiento) ? ` · ${num(f.apalancamiento, 0)}×` : "")
          + (hay(f.precio_medio_salida) ? ` · salida ${precio(f.precio_medio_salida)}` : "")) : null),
      cerrada ? barraR(f.r_neto) : null,
      h("div", {clase: "derecha"},
        h("div", {clase: "titulo"}, cerrada ? resultado(f.pnl_neto)
          : h("span", {clase: "tenue"}, hay(f.r_modelado) ? `modelado ${num(f.r_modelado)} R` : "—")),
        h("div", {clase: "sub"}, cerrada && hay(f.r_neto) ? h("span", {}, `${conSigno(f.r_neto, 2)} R`) : null))));
}

/** Agrupa por día UTC de CIERRE (las abiertas, por su apertura), del más reciente al más antiguo. F5-01 (A3-U-014). */
function porDias(filas) {
  const ahora = estado.datos?.ahora || Date.now() / 1000;
  const porClave = new Map();
  for (const f of filas) {
    const ts = segundos(f.cerrada_ts) ?? segundos(f.abierta_ts);
    const t = ts ? nombreDia(ts, ahora) : "Sin fecha";
    if (!porClave.has(t)) porClave.set(t, {t, ts: ts ?? -1, filas: []});
    const g = porClave.get(t);
    g.filas.push(f);
    g.ts = Math.max(g.ts, ts ?? -1);
  }
  const grupos = [...porClave.values()].sort((a, b) => b.ts - a.ts);
  return grupos.map((g, k) => {
    const cer = g.filas.filter((f) => f.estado === "cerrada" && hay(f.pnl_neto));
    const neto = cer.length ? cer.reduce((a, f) => a + f.pnl_neto, 0) : null;
    return h("section", {clase: "dia", estilo: {"--k": String(k)}},
      h("header", {}, h("h3", {}, g.t), h("span", {clase: "tenue"}, `${g.filas.length} ${g.filas.length === 1 ? "operación" : "operaciones"}`,
        neto !== null ? [" · ", resultado(neto)] : null)),
      h("ul", {clase: "lista dia-lista"}, g.filas.map(filaHistorial)));
  });
}

// F1-05 (A3-U-022): los descartes de estrategias operables (rechazos de verdad) van aparte de los de las que solo se
// miden en sombra (apagadas, archivadas, observación): mezclados, los segundos tapaban a los primeros.
let grupoDescarte = "operable";
// F1-06 (A3-U-001): el Historial cuenta por defecto desde la última puesta a cero, como el saldo y el resto de vistas.
let ambito = "puesta";

function motivosLinea(motivos) {
  return (motivos || []).slice(0, 4).map(([m, n]) => `${m} (${n})`).join(", ");
}

/** Arriba de Descartes: cuántas propuestas operables se rechazaron y por qué (24 h y 7 días) y el selector. */
function cabeceraDescartes(recargar) {
  const pq = estado.datos?.por_que_no;
  const v24 = pq?.ventanas?.["24h"] || {};
  const v7 = pq?.ventanas?.["7d"] || {};
  const linea = (etq, v) => h("p", {}, h("strong", {}, `${etq}: `),
    `${v.rechazadas_operables ?? 0} propuesta(s) operable(s) rechazada(s)`,
    (v.motivos || []).length ? ` por ${motivosLinea(v.motivos)}` : "", ` · ${v.sombra ?? 0} en sombra por diseño.`);
  const boton = (g, texto) => h("button", {type: "button", clase: grupoDescarte === g ? "activo" : null, "aria-pressed": String(grupoDescarte === g),
    onClick: () => { grupoDescarte = g; filtros.pagina = 1; recargar(); }}, texto);
  return h("div", {clase: "cabecera-descartes"},
    pq ? [linea("Últimas 24 h", v24), linea("Últimos 7 días", v7)] : null,
    h("div", {clase: "acciones", role: "group", "aria-label": "Qué descartes ver"},
      boton("operable", "Estrategias que operan"), boton("sombra", "Solo en sombra"), boton("", "Todos")));
}

/** Ámbito de las cifras, escrito junto a ellas (F1-06): desde cuándo, y lo que no se suma. */
function ambitoTexto(r) {
  const partes = [r.desde ? `desde la puesta a cero (${fecha(r.desde)})` : "todo el registro"];
  if (r.desconocidas) partes.push(`${r.desconocidas} sin resultado`);
  if (r.no_ejecutadas) partes.push(`${r.no_ejecutadas} sin ejecutar, aparte`);
  if (r.hipoteticas) partes.push(`${r.hipoteticas} con resultado estimado, aparte`);
  return partes.join(" · ");
}

function selectorAmbito(r, recargar) {
  const boton = (a, texto) => h("button", {type: "button", "aria-pressed": String(ambito === a),
    onClick: () => { ambito = a; filtros.pagina = 1; recargar(); }}, texto);
  return h("div", {clase: "acciones selector-ambito", role: "group", "aria-label": "Desde cuándo contar"},
    boton("puesta", "Desde la puesta a cero"), boton("todo", "Todo el registro"));
}

function listaHistorial(modo, periodo = null) {
  const zona = h("div", {});
  const filtrosZona = h("div", {});
  const origen = bot().modo;
  const base = {origen: origen || "", ...(modo === "descartes" ? {estado: "rechazada", solo_ejecutadas: ""}
    : periodo === "24h" ? {estado: "cerrada", cerrada_desde: Math.floor(Date.now() / 1000 - 86400)} : {})};
  let sobreEscribir = base;
  async function cargar() {
    sobreEscribir = modo === "descartes" ? {...base, descarte: grupoDescarte}
      : modo === "historial" && ambito === "puesta" ? {...base, ambito: "puesta"} : base;
    reemplazar(zona, h("p", {clase: "cargando"}, "Cargando operaciones…"));
    let d;
    try {
      d = await obtener(`/api/operaciones?${parametros({por_pagina: modo === "descartes" ? 15 : 20, ...sobreEscribir})}`);
    } catch (e) {
      reemplazar(zona, errorCarga(`No se pudieron leer las operaciones: ${e.message}`));
      return;
    }
    ultimaCarga = d;
    const r = d.resumen || {};
    const csv = `/api/operaciones?${parametros({formato: "csv", pagina: "", ...sobreEscribir})}`;
    const cols = [
      {t: "Apertura", v: (f) => fecha(f.abierta_ts)}, {t: "Moneda", v: (f) => h("strong", {}, f.moneda || "—")}, {t: "Lado", v: (f) => lado(f.lado)},
      {t: "Estrategia", v: (f) => f.estrategia || "—"}, {t: "Estado", v: (f) => estadoOp(f.estado_vista || f.estado)},
      {t: "Resultado neto", v: (f) => (f.estado_vista || f.estado) === "cerrada" ? resultado(f.pnl_neto) : h("span", {clase: "tenue"}, hay(f.r_modelado) ? `modelado ${num(f.r_modelado)} R` : "—"), der: true},
      {t: "R neto", v: (f) => hay(f.r_neto) ? num(f.r_neto) : "—", der: true},
    ];
    if (modo === "descartes") cols.push({t: "Motivo", v: (f) => (f.descarte?.motivos || []).join(" · ") || "—"});
    if (preferencias.experto) cols.push({t: "Origen", v: (f) => f.origen || "—"}, {t: "Comisiones", v: (f) => usd(f.comisiones, 4), der: true},
      {t: "ID", v: (f) => h("span", {clase: "mono"}, corto(f.trade_id, 8))});
    const ganadoras = hay(r.ganadoras_pct) ? r.ganadoras_pct : null;
    reemplazar(zona,
      modo === "historial" ? h("p", {clase: "tenue"}, periodo === "24h" ? "Cierres de esta cuenta · últimas 24 h. " : "Historial completo de esta cuenta. ",
        periodo === "24h" ? h("a", {href: "#/operaciones/historial"}, "Ver todos los periodos") : null) : null,
      modo === "historial" ? h("div", {clase: "kpis-ops"},
        kpi("Cerradas", cifraViva("ops.cerradas", r.cerradas ?? 0, (n) => String(Math.round(n))), ambitoTexto(r)),
        kpi("Resultado neto", resultado(r.pnl_neto), "tras comisiones y funding", info("pnl_neto", "resultado neto")),
        kpi("R neto medio", hay(r.r_neto_medio) ? conSigno(r.r_neto_medio, 3) : "—", "por operación", info("r", "R")),
        h("div", {clase: "kpi anillo-kpi"}, anilloGanadoras(ganadoras), h("div", {}, h("span", {clase: "etq"}, "Ganadoras"),
          h("span", {clase: "tenue"}, ganadoras === null ? "sin cerradas" : "de las cerradas")))) : null,
      modo === "historial" ? selectorAmbito(r, cargar) : null,
      modo === "historial" ? pulso(d.filas) : null,
      (d.problemas_ledger || []).length ? h("p", {clase: "aviso"}, `El registro tiene ${d.problemas_ledger.length} línea(s) que no se pudieron leer.`) : null,
      modo === "descartes" ? cabeceraDescartes(cargar) : null,
      modo === "descartes" ? h("p", {clase: "muy-tenue"}, "Propuestas que el bot rechazó, con su motivo (el detalle está en su ficha). No son operaciones ejecutadas.") : null,
      preferencias.experto ? tabla(cols, d.filas, {alPulsar: (f) => { location.hash = `#/operacion/${encodeURIComponent(f.trade_id)}`; }, vacioTexto: "No hay operaciones con estos filtros."})
        : (d.filas || []).length ? h("div", {clase: "dias"}, porDias(d.filas)) : vacio(modo === "descartes" ? "No hay descartes con estos filtros." : "No hay operaciones con estos filtros."),
      h("div", {clase: "paginacion"},
        h("a", {clase: "boton", href: csv, download: ""}, "Exportar CSV"),
        h("button", {type: "button", disabled: d.pagina <= 1 || null, onClick: () => { filtros.pagina--; cargar(); }}, "← Anterior"),
        h("span", {clase: "tenue"}, `Página ${d.pagina} de ${d.paginas} · ${d.total} en total`),
        h("button", {type: "button", disabled: d.pagina >= d.paginas || null, onClick: () => { filtros.pagina++; cargar(); }}, "Siguiente →")));
    if (!filtrosZona.firstChild) pintarFiltros(filtrosZona, d.valores || {}, cargar, modo);
  }
  cargar();
  return h("div", {}, filtrosZona, zona);
}

function kpi(etiqueta, valor, pie, ayuda) {
  return h("div", {clase: "kpi"}, h("span", {clase: "etq"}, etiqueta, ayuda ? [" ", ayuda] : null), h("b", {}, valor), pie ? h("span", {clase: "tenue"}, pie) : null);
}

function anilloGanadoras(p) {
  const NS = "http://www.w3.org/2000/svg";
  const sv = document.createElementNS(NS, "svg");
  sv.setAttribute("viewBox", "0 0 44 44");
  sv.setAttribute("class", "anillo mini-anillo");
  sv.setAttribute("aria-hidden", "true");
  const c = (cl, extra = {}) => {
    const e = document.createElementNS(NS, "circle");
    e.setAttribute("cx", "22"); e.setAttribute("cy", "22"); e.setAttribute("r", "17"); e.setAttribute("class", cl);
    for (const [k, v] of Object.entries(extra)) e.setAttribute(k, v);
    return e;
  };
  const largo = 2 * Math.PI * 17;
  sv.append(c("pista"), c("relleno", {"stroke-dasharray": `${((p ?? 0) / 100 * largo).toFixed(1)} ${largo.toFixed(1)}`, transform: "rotate(-90 22 22)"}));
  const t = document.createElementNS(NS, "text");
  t.setAttribute("x", "22"); t.setAttribute("y", "26"); t.setAttribute("text-anchor", "middle"); t.setAttribute("class", "anillo-num");
  t.textContent = p === null ? "—" : `${Math.round(p)}%`;
  sv.append(t);
  return sv;
}

function pintarFiltros(zona, valores, recargar, modo) {
  const solo = modo === "historial" ? h("label", {clase: "acciones"}, h("input", {type: "checkbox", marcado: filtros.solo_ejecutadas === "1",
    onChange: (e) => { filtros.solo_ejecutadas = e.target.checked ? "1" : ""; filtros.pagina = 1; recargar(); }}), "Ocultar señales y descartes") : null;
  const activos = ["estado", "moneda", "lado", "estrategia", "origen", "q"].filter((k) => filtros[k]).length;
  reemplazar(zona, h("details", {clase: "plegable", open: activos || null},
    h("summary", {}, activos ? `Filtros (${activos} activos)` : "Filtros"), h("div", {clase: "filtros cuerpo"},
      modo === "historial" ? control("Estado", "estado", Object.keys(ESTADOS), recargar) : null,
      control("Moneda", "moneda", valores.moneda || [], recargar), control("Lado", "lado", ["L", "S"], recargar),
      control("Estrategia", "estrategia", valores.estrategia || [], recargar),
      preferencias.experto ? control("Origen", "origen", valores.origen || [], recargar) : null,
      control("Buscar", "q", null, recargar), solo)));
}

export const vista = {
  async entrar(el, arg) {
    raiz = el;
    if (["vivo", "historial", "descartes"].includes(arg)) elegirPestana("operaciones", arg);
    if (arg === "historial-24h") elegirPestana("operaciones", "historial-24h");
    const b = bot();
    const n = (b.posiciones || []).length;
    vivaZona = h("div", {});
    subtitulo = h("span", {});
    pintarSubtitulo();
    reemplazar(el, h("div", {clase: "titulo-vista"}, h("div", {}, h("h1", {}, "Operaciones"),
      selectorCuenta("principal", "operaciones"), h("p", {}, subtitulo, " ", info("pnl_neto", "resultado neto")))),
    pestanasVista("operaciones", [
      ["vivo", "Abiertas", () => { reemplazar(vivaZona, enVivo()); return vivaZona; }],
      ["historial", "Historial", () => listaHistorial("historial")],
      ["historial-24h", "Últimas 24 h", () => listaHistorial("historial", "24h")],
      ["descartes", "Descartes", () => listaHistorial("descartes")],
      ["diagnostico", "Diagnóstico", () => pestanasVista("operaciones-diagnostico", [
        ["vias", "Por vía", () => pestanaVias()],
        ["ampliaciones", "Ampliaciones", () => pestanaAmpliaciones()],
        ["proceso", "Proceso", () => pestanaProceso()],
        ["piloto", "Piloto real · separado", () => pestanaPiloto()],
      ], "Herramientas de diagnóstico")],
    ], "Operaciones"));
  },
  /** La foto del bot cambia cada 10 s: se repinta solo «En vivo» (sin tocar el historial ni los filtros). */
  actualizar() {
    pintarSubtitulo();
    if (vivaZona?.isConnected) reemplazar(vivaZona, enVivo());
  },
  salir() { raiz = null; vivaZona = null; subtitulo = null; },
};

let subtitulo = null;
function pintarSubtitulo() {
  if (!subtitulo) return;
  const n = (bot().posiciones || []).length;
  subtitulo.textContent = !estado.datos || estado.error || !Array.isArray(bot().posiciones) ? "Posiciones no disponibles."
    : n ? `${n} posiciones abiertas.` : "0 posiciones abiertas.";
}

// ---------------------------------------------------------------- detalle
const ESTADO_ORDEN = {
  enviada: ["Orden enviada (sin respuesta aún)", null], abierta: ["Orden aceptada (en el libro)", "ok"],
  parcial: ["Orden con fill parcial", "aviso"], completada: ["Orden completada (fill completo)", "ok"],
  cancelada: ["Orden cancelada (confirmado)", null], rechazada: ["Orden rechazada", "mal"],
  disparada: ["Trigger activado (orden hija a mercado)", "aviso"], desconocida: ["Estado de la orden DESCONOCIDO", "aviso"],
  no_confirmada: ["El exchange no conoce la orden", "aviso"], cancelacion_solicitada: ["Cancelación pedida (sin confirmar)", null],
};
const ROL = {entrada: "entrada", stop: "stop", stop_sobrante: "stop sobrante", tp1: "primer objetivo", tpf: "objetivo final",
  cierre: "cierre", tp: "objetivo", salida: "salida", huerfana: "orden huérfana"};

function lineaEvento(ev) {
  const t = ev.tipo;
  const rol = ROL[ev.rol] || ev.rol;
  let titulo, clase = null, partes = [];
  if (t === "senal") { titulo = "Señal detectada"; partes = [ev.motivo, ev.precio ? `precio ${precio(ev.precio)}` : null]; }
  else if (t === "decision") {
    titulo = ev.aprobada ? "Decisión: APROBADA" : "Decisión: rechazada"; clase = ev.aprobada ? "ok" : null;
    // F1-07: con estado de la estrategia (desde ADR-001), el cerebro solo midió: se dice así.
    const midio = Boolean(ev.plan?.estado_estrategia);
    partes = [(ev.motivos || []).join(" · ") || null, ev.plan?.estado_estrategia ? `estado ${ev.plan.estado_estrategia}` : null,
      ev.cerebro?.prediccion != null ? `cerebro${midio ? " (solo mide)" : ""} ${num(ev.cerebro.prediccion, 3)} R esperados` : null,
      !midio && ev.cerebro?.exploracion ? "exploración (simulado)" : null,
      ev.plan?.riesgo_usd != null ? `riesgo previsto ${usd(ev.plan.riesgo_usd)}` : null];
  } else if (t === "orden_enviada") { titulo = `Orden de ${rol} enviada`; partes = [`tamaño ${num(ev.sz, 4)}`, ev.px ? `límite ${precio(ev.px)}` : null, ev.trigger ? `trigger ${precio(ev.trigger)}` : null, ev.reduce_only ? "reduce-only" : null]; }
  else if (t === "orden_estado") { const [txt, c] = ESTADO_ORDEN[ev.estado] || [`Orden: ${ev.estado}`, null]; titulo = `${txt} · ${rol || ""}`; clase = c; partes = [ev.ejecutado != null ? `ejecutado ${num(ev.ejecutado, 4)}` : null, ev.detalle]; }
  else if (t === "fill") { titulo = `Fill de ${rol || "orden"}`; clase = "ok"; partes = [`${num(ev.sz, 4)} a ${precio(ev.px)}`, ev.comision != null ? `comisión ${usd(ev.comision, 4)}` : null, ev.estimado ? "ESTIMADO" : null, ev.atribucion ? `atribución: ${ev.atribucion}` : null]; }
  else if (t === "proteccion") { titulo = `Protección (${ev.clase || ""}): ${ev.accion || ""}`; clase = ["fallo", "ausente_o_incorrecto", "no_verificado", "incoherente"].includes(ev.accion) ? "mal" : ev.accion === "verificado" ? "ok" : null; partes = [ev.trigger ? `trigger ${precio(ev.trigger)}` : null, ev.px ? `precio ${precio(ev.px)}` : null, ev.motivo]; }
  else if (t === "trailing") { titulo = "Stop movido"; partes = [`${precio(ev.de)} → ${precio(ev.a)}`, ev.motivo]; }
  else if (t === "funding") { titulo = "Funding"; partes = [usd(ev.usd, 4)]; }
  else if (t === "riesgo_post_fill") { titulo = "Riesgo con lo ejecutado"; partes = [`plan ${usd(ev.plan_usd)} → real ${usd(ev.real_usd)}`]; }
  else if (t === "salida_solicitada") { titulo = "El bot pide cerrar"; partes = [ev.causa]; clase = "aviso"; }
  else if (t === "cierre") { titulo = "Posición cerrada"; clase = ev.pnl_neto == null ? "aviso" : ev.pnl_neto >= 0 ? "ok" : "mal"; partes = [ev.causa, ev.pnl_neto == null ? "resultado DESCONOCIDO" : `neto ${usd(ev.pnl_neto)}`, ev.datos_fills && ev.datos_fills !== "reales" ? `fills ${ev.datos_fills}` : null]; }
  else if (t === "alerta" || t === "error") { titulo = t === "error" ? "Error" : "Alerta"; clase = t === "error" || ev.severidad === "error" ? "mal" : "aviso"; partes = [ev.mensaje]; }
  else if (t === "shadow_intencion") { titulo = "Intención shadow (sin órdenes)"; partes = [ev.motivo]; }
  else if (t === "shadow_resultado") { titulo = "Resultado shadow MODELADO"; partes = [ev.r_modelado != null ? `${num(ev.r_modelado)} R` : null]; }
  else { titulo = t; partes = [ev.accion, ev.mensaje]; }
  const cuando = iso(ev.ts);
  const hx = ev.ts_exchange ? ` · exchange ${fecha(ev.ts_exchange / (ev.ts_exchange > 1e11 ? 1000 : 1))}` : "";
  return h("li", {clase}, h("div", {}, h("strong", {}, titulo)),
    partes.filter(Boolean).length ? h("div", {clase: "tenue"}, partes.filter(Boolean).join(" · ")) : null,
    h("div", {clase: "cuando"}, `${fecha(cuando)}${hx}`),
    preferencias.experto && (ev.cloid || ev.oid) ? h("div", {clase: "muy-tenue mono"}, `cloid ${corto(ev.cloid, 14)} · oid ${ev.oid ?? "—"}`) : null);
}

/** Pagos de funding seguidos -> una sola línea con el número de pagos y el total (el detalle sigue en «técnico»). */
function agruparFunding(eventos) {
  const out = [];
  for (const ev of eventos) {
    const prev = out[out.length - 1];
    if (ev.tipo === "funding" && prev?.tipo === "funding_grupo") {
      prev.n++;
      prev.usd += Number(ev.usd) || 0;
    } else if (ev.tipo === "funding") {
      out.push({tipo: "funding_grupo", ts: ev.ts, n: 1, usd: Number(ev.usd) || 0});
    } else out.push(ev);
  }
  return out.map((ev) => ev.tipo === "funding_grupo"
    ? h("li", {}, h("div", {}, h("strong", {}, `Funding atribuido: ${ev.n} pago${ev.n > 1 ? "s" : ""}`)),
      h("div", {clase: "tenue"}, `total ${usd(ev.usd, 4)} (positivo = cobrado)`), h("div", {clase: "cuando"}, `registrado ${fecha(iso(ev.ts))}`))
    : lineaEvento(ev));
}

// ---------------------------------------------------------------- gráfico de precio de la moneda
// Velas de 1 h / 4 h ya cerradas que el bot archiva (sin peticiones al exchange) más el último precio de marca.
const PERIODOS_PRECIO = {
  "Operación": null, "1D": ["1h", 86400, "en 24 h"], "1S": ["1h", 7 * 86400, "en 7 días"], "1M": ["4h", 30 * 86400, "en 30 días"],
};
const SEG_IV = {"1h": 3600, "4h": 14400};

function ventanaOperacion(op, ahora) {
  const t0 = iso(op.abierta_ts) ?? ahora;
  const t1 = iso(op.cerrada_ts) ?? ahora;
  const desde = t0 - Math.max(12 * 3600, (t1 - t0) * 0.3);
  return [t1 - desde > 12 * 86400 ? "4h" : "1h", desde, t1 + (op.cerrada_ts ? 6 * 3600 : 0)];
}

function puntosPrecio(d, hasta) {
  const seg = SEG_IV[d.iv];
  const puntos = d.velas.map(([t, , , , c]) => [Math.min(t + seg, hasta), c]);
  const m = d.marca;
  if (m && hay(m.px) && hay(m.ts) && m.ts <= hasta + 60 && (!puntos.length || m.ts > puntos[puntos.length - 1][0])) puntos.push([m.ts, Number(m.px)]);
  return puntos;
}

function piePrecio(v0, vi, t, texto) {
  const rel = v0 ? (vi - v0) / v0 * 100 : null;
  return [h("span", {clase: ["num", vi > v0 ? "sube" : vi < v0 ? "baja" : null]}, `${vi > v0 ? "▲ " : vi < v0 ? "▼ " : ""}${conSigno(rel, 2, " %")}`),
    h("span", {clase: "tenue"}, texto ?? fecha(t))];
}

function graficoPrecio(op) {
  let periodo = "Operación";
  const zona = h("div", {}, h("p", {clase: "cargando"}, "Cargando precio…"));
  const caja = h("section", {clase: "seccion portada", "aria-label": `Precio de ${op.moneda}`}, zona);

  async function pintar() {
    const ahora = Date.now() / 1000;
    const [iv, desde, hasta] = periodo === "Operación" ? ventanaOperacion(op, ahora)
      : [PERIODOS_PRECIO[periodo][0], ahora - PERIODOS_PRECIO[periodo][1], ahora];
    let d;
    try {
      d = await obtener(`/api/velas?${new URLSearchParams({moneda: op.moneda, iv, desde: Math.floor(desde), hasta: Math.ceil(hasta)})}`);
    } catch (e) {
      reemplazar(zona, errorCarga(`No se pudo leer el precio: ${e.message}`));
      return;
    }
    const abierta = !op.cerrada_ts;
    const puntos = puntosPrecio(d, abierta ? Infinity : hasta);
    const entrada = Number(op.precio_medio_entrada), salida = Number(op.precio_medio_salida);
    const ultimo = puntos.length ? puntos[puntos.length - 1] : null;
    const actual = abierta ? ultimo?.[1] : (hay(op.precio_medio_salida) ? salida : ultimo?.[1]);
    const cifra = h("div", {clase: "cifra"}, hay(actual) ? `${precio(actual)} $` : "—");
    // Frente a la entrada, en el sentido de la posición: en un corto, que el precio baje es a favor.
    let frente = null;
    if (hay(actual) && Number.isFinite(entrada) && entrada > 0) {
      const mov = (actual - entrada) / entrada * 100;
      const aFavor = op.lado === "S" ? mov < 0 : mov > 0;
      frente = `${conSigno(mov, 2, " %")} desde la entrada (${Math.abs(mov) < 0.005 ? "igual" : aFavor ? "a favor" : "en contra"} del ${lado(op.lado)})`;
    }
    const linea = h("div", {clase: "variacion", "aria-live": "off"},
      puntos.length >= 2 ? piePrecio(puntos[0][1], puntos[puntos.length - 1][1], null, periodo === "Operación" ? "desde poco antes de abrir" : PERIODOS_PRECIO[periodo][2])
        : h("span", {clase: "tenue"}, "—"));
    const niveles = [];
    if (Number.isFinite(entrada) && entrada > 0) niveles.push({v: entrada, clase: "entrada", texto: `Entrada ${precio(entrada)}`});
    if (abierta && hay(op.stop_actual)) niveles.push({v: Number(op.stop_actual), clase: "stop", texto: `Stop ${precio(op.stop_actual)}`});
    if (abierta) {
      const objs = objetivosVivos((bot().posiciones || []).find((p) => p.trade_id === op.trade_id));
      if (objs.length) objs.forEach((o) => niveles.push({v: o.v, clase: "objetivo", texto: `${o.nombre} ${precio(o.v)}`}));
      else if (hay(op.tp_inicial)) niveles.push({v: Number(op.tp_inicial), clase: "objetivo", texto: `Objetivo ${precio(op.tp_inicial)}`});
    }
    const marcas = [];
    if (Number.isFinite(entrada) && iso(op.abierta_ts)) marcas.push({t: iso(op.abierta_ts), v: entrada, clase: "entrada", texto: `Entrada ${precio(entrada)}`});
    if (!abierta && Number.isFinite(salida) && iso(op.cerrada_ts)) marcas.push({t: iso(op.cerrada_ts), v: salida, clase: "salida", texto: `Salida ${precio(salida)}`});
    const periodos = h("div", {clase: "periodos", role: "group", "aria-label": "Periodo del gráfico de precio"},
      Object.keys(PERIODOS_PRECIO).map((p) => h("button", {type: "button", "aria-pressed": String(p === periodo),
        onClick: () => { periodo = p; pintar(); }}, p)));
    const m = d.marca;
    // Fase 2 del rediseño: VELAS (apertura, máximo, mínimo y cierre) con cursor en cruz y ficha OHLC; si no hay al menos
    // dos velas, la línea de siempre. Las velas llegan en segundos; graficoVelas trabaja en milisegundos.
    const segIv = SEG_IV[d.iv] || 3600;
    const velas = (d.velas || []).filter((v) => Array.isArray(v) && v.length >= 5).map(([t, o, hh, l, c]) => [t * 1000, +o, +hh, +l, +c]);
    if (abierta && m && hay(m.px)) niveles.push({v: Number(m.px), clase: "ahora", texto: `Ahora ${precio(m.px)}`});
    let dibujo;
    if (velas.length >= 2) {
      const {caja, fuera} = graficoVelas(velas, {seg: segIv * 1000, niveles, formato: precio, leyenda: linea,
        marcas: marcas.map((x) => ({...x, t: x.t * 1000})), entrada_t: iso(op.abierta_ts) ? iso(op.abierta_ts) * 1000 : null,
        etiqueta: `Velas de ${op.moneda} (${d.iv})`});
      dibujo = [caja, fuera.length ? h("p", {clase: "muy-tenue"}, `Fuera de la escala: ${fuera.map((n) => n.texto).join(" · ")}.`) : null];
    } else if (puntos.length >= 2) {
      dibujo = graficoLinea(puntos, {cifra, linea, valor: (v) => `${precio(v)} $`, pie: (v0, vi, t) => piePrecio(v0, vi, t),
        etiqueta: `Precio de ${op.moneda} de ${precio(puntos[0][1])} a ${precio(ultimo[1])}`, niveles, marcas});
    } else {
      dibujo = h("div", {clase: "grafico-vacio"}, `Aún no hay velas archivadas de ${op.moneda} para este periodo (el bot las guarda al cerrar cada vela).`);
    }
    reemplazar(zona,
      h("div", {clase: "etiqueta"}, `Precio de ${op.moneda}`),
      cifra, linea, dibujo, periodos,
      frente ? h("p", {}, frente) : null,
      h("p", {clase: "muy-tenue"}, `Velas de ${d.iv} ya cerradas${abierta && m?.ts ? ` + precio de marca de ${fecha(m.ts)}` : ""}. `
        + (velas.length >= 2 ? "Pasa el dedo o el ratón para ver apertura, máximo, mínimo y cierre de cada vela."
          : "La línea es el cierre de cada vela: los máximos y mínimos dentro de ella no se ven.")));
  }
  pintar();
  return caja;
}

// Objetivos que tiene ahora una posición: si hay primer objetivo pendiente (salida parcial) y final, se listan los dos.
function objetivosVivos(p) {
  if (!p) return [];
  const r = [];
  if (hay(p.tp1)) r.push({nombre: p.tp1_hecho ? "Objetivo 1 (parcial, cumplido)" : "Objetivo 1 (parcial)", v: Number(p.tp1)});
  if (hay(p.tpf)) r.push({nombre: r.length ? "Objetivo 2 (final)" : "Objetivo", v: Number(p.tpf)});
  return r;
}

// ---------------------------------------------------------------- ajustar el stop y el objetivo de ESTA operación
// Cada operación abierta tiene los suyos. Solo simulado y solo desde este equipo; el bot lo vuelve a validar (el stop no
// puede quedar más lejos que el inicial ni al otro lado del precio; el objetivo, del lado de la ganancia) y lo confirma él.
function ajusteOperacion(op) {
  const viva = (lista) => (lista || []).find((p) => p.trade_id === op.trade_id);
  const p0 = viva(bot().posiciones);
  if (!p0) return null;                                  // cerrada, o el bot aún no ha escrito su foto
  const sinAjuste = SOLO_LECTURA || bot().modo !== "simulado" || null;
  const campo = (nombre, valor) => h("input", {type: "number", step: "any", min: "0", inputmode: "decimal", autocomplete: "off",
    "aria-label": nombre, placeholder: nombre, valor: hay(valor) ? valor : ""});
  const inStop = campo("Stop", p0.sl);
  const inTp = campo("Objetivo (TP)", p0.tpf);
  const resumen = h("div", {});
  const mensaje = h("p", {clase: "muy-tenue", "aria-live": "polite"});
  function pintarResumen(p) {
    reemplazar(resumen, listaDef([
      [`${lado(p.lado)} desde`, `${precio(p.entrada)} · ahora ${precio(p.precio_mark)}`],
      ["Stop actual", `${precio(p.sl)}  (el inicial era ${precio(p.sl_inicial)}: no puede quedar más lejos)`],
      ...objetivosVivos(p).map((o) => [o.nombre, precio(o.v)]),
      ...(objetivosVivos(p).length ? [] : [["Objetivo actual", "ninguno"]]),
    ]));
  }
  pintarResumen(p0);
  async function mandar(cuerpo, boton) {
    boton.disabled = true;
    mensaje.textContent = "Enviado al bot; esperando su confirmación…";
    const r = await enviar("/api/comando", cuerpo);
    if (!r.ok) {
      mensaje.textContent = `No se pudo: ${r.error || "error"}`;
    } else {
      const res = await esperarResultado(r.id);
      mensaje.textContent = res.pendiente ? res.mensaje : `${res.ok ? "Hecho" : "El bot respondió"}: ${res.mensaje || ""}`;
    }
    boton.disabled = false;
    try {
      const p = viva((await obtener("/api/datos")).bot?.posiciones);
      if (p) pintarResumen(p);
    } catch (e) { /* se queda lo anterior */ }
  }
  const pedir = (cmd, entrada) => (e) => {
    const texto = entrada ? entrada.value.trim() : "";
    if (entrada && !texto) { mensaje.textContent = "Escribe el precio."; return; }
    mandar({cmd, moneda: op.moneda, precio: texto ? Number(texto) : null}, e.currentTarget);
  };
  return seccion("Ajustar esta operación",
    h("p", {clase: "tenue"}, "Solo en simulado. Aplica a esta operación y a ninguna otra. El bot lo comprueba y confirma."),
    resumen,
    h("div", {clase: "acciones"}, inStop, h("button", {type: "button", disabled: sinAjuste, onClick: pedir("/stopmanual", inStop)}, "Mover stop")),
    h("div", {clase: "acciones"}, inTp, h("button", {type: "button", disabled: sinAjuste, onClick: pedir("/tpmanual", inTp)}, "Poner objetivo"),
      h("button", {type: "button", disabled: sinAjuste, onClick: pedir("/tpmanual", null)}, "Quitar objetivo")),
    bot().modo !== "simulado" ? h("p", {clase: "aviso"}, "Los ajustes manuales solo existen en modo simulado.") : null,
    SOLO_LECTURA ? h("p", {clase: "muy-tenue"}, "Panel en solo lectura desde fuera de este equipo.") : null,
    mensaje);
}

// ---------------------------------------------------------------- qué cabe esperar de esta operación
// Idea de la «Time Machine» de day-trader-skill, pero con lo que ya mide el laboratorio (años de velas, costes, fuera de
// muestra) en vez de 60 días remuestreados. Describe el pasado de la ESTRATEGIA; no predice esta operación.
const LECTURA = {
  a_favor: ["Inclina a favor", "ok", "El intervalo del R medio queda por encima de 0."],
  en_contra: ["Inclina en contra", "mal", "El intervalo del R medio queda por debajo de 0."],
  azar: ["Moneda al aire", "aviso", "El intervalo del R medio incluye el 0: el laboratorio no distingue esta estrategia del azar."],
  muestra_pequena: ["Muestra pequeña", "aviso", "Menos de 30 operaciones fuera de muestra: no se puede leer nada."],
  sin_datos: ["Sin datos", null, "El laboratorio no tiene operaciones fuera de muestra de esta estrategia."],
};
const NOMBRE_SALIDA = {stop: "Stop inicial", protegido: "Stop movido (sin pérdidas o dinámico)", objetivo: "Objetivo final",
  tiempo: "Tiempo máximo", otra: "Otra salida"};

function rango(ic, sufijo = "") {
  return ic && hay(ic.inferior) ? `${conSigno(ic.inferior, 2)}${sufijo} a ${conSigno(ic.superior, 2)}${sufijo}` : "—";
}

function fichaEsperable(op) {
  const caja = seccion("Qué cabe esperar (según el laboratorio)", h("p", {clase: "cargando"}, "Cargando…"));
  if (!op.estrategia) return null;
  (async () => {
    let d;
    try {
      d = await obtener(`/api/estrategia?clave=${encodeURIComponent(op.estrategia)}`);
    } catch (e) {
      caja.replaceChildren(h("h2", {}, "Qué cabe esperar (según el laboratorio)"),
        vacio(e.estado === 404 ? "El laboratorio no tiene datos de esta estrategia." : `No se pudo leer: ${e.message}`));
      return;
    }
    const lab = d.laboratorio || {};
    const p = lab.probabilidades;
    const oos = lab.fuera_de_muestra || lab.validacion || {};
    // Hasta el primer laboratorio con la ficha (22/11/2026) se usa lo que ya hay: n, % de ganadoras y R medio.
    const n = p?.n ?? oos.n;
    let lectura = p?.lectura;
    const icR = p?.r_ic || lab.veredicto?.ic_bootstrap;
    if (!lectura) lectura = !n ? "sin_datos" : n < 30 || !icR ? "muestra_pequena"
      : icR.inferior > 0 ? "a_favor" : icR.superior < 0 ? "en_contra" : "azar";
    const [texto, clase, explica] = LECTURA[lectura] || LECTURA.sin_datos;
    const vivo = [d.aprendizaje?.real, d.aprendizaje?.sombra].filter((x) => x && x.n);
    const nVivo = vivo.reduce((s, x) => s + x.n, 0);
    const mediaVivo = nVivo ? vivo.reduce((s, x) => s + x.media * x.n, 0) / nVivo : null;
    const hijos = [
      h("p", {}, chip(texto, clase), ` ${explica}`),
      listaDef([
        ["Operaciones fuera de muestra", hay(n) ? String(n) : null],
        ["Ganadoras", hay(p?.ganadoras_pct ?? oos.ganan_pct)
          ? `${num(p?.ganadoras_pct ?? oos.ganan_pct, 1)} %${p?.ganadoras_ic ? ` (95 %: ${num(p.ganadoras_ic.inferior, 1)}–${num(p.ganadoras_ic.superior, 1)} %)` : ""}` : null],
        ["R medio por operación", hay(p?.r_medio ?? oos.r_medio)
          ? `${conSigno(p?.r_medio ?? oos.r_medio, 3)} R (intervalo ${p?.r_ic ? "95" : "90"} %: ${rango(icR, " R")})` : null],
        ["En vivo (simulado y sombra)", nVivo ? `${nVivo} operaciones, ${conSigno(mediaVivo, 3)} R de media` : "aún sin operaciones cerradas"],
      ]),
    ];
    if (p?.salidas) {
      hijos.push(tabla([
        {t: "Cómo terminaron", v: (x) => NOMBRE_SALIDA[x[0]] || x[0]},
        {t: "Veces", v: (x) => `${x[1].n} (${num(x[1].pct, 1)} %)`, der: true},
        {t: "R medio", v: (x) => hay(x[1].r_medio) ? conSigno(x[1].r_medio, 2) : "—", der: true},
      ], Object.entries(p.salidas).filter(([, v]) => v.n)));
    } else {
      hijos.push(h("p", {clase: "muy-tenue"}, "El reparto por tipo de salida (stop, objetivo, tiempo) aparece tras el próximo laboratorio semanal."));
    }
    hijos.push(h("p", {clase: "muy-tenue"}, "Describe el pasado de la estrategia, con costes y sin elegir a posteriori. "
      + "No es una predicción de esta operación."));
    caja.replaceChildren(h("h2", {}, "Qué cabe esperar (según el laboratorio)"), ...hijos);
  })();
  return caja;
}

// ---------------------------------------------------------------- la operación en números
const apal = (v) => (hay(v) ? `${num(v, Number(v) % 1 ? 1 : 0)}×` : "—");

/** Un dato con su etiqueta (y nota opcional debajo). */
function dato(etiqueta, valor, nota) {
  return h("div", {clase: "op-dato"}, h("span", {clase: "etq"}, etiqueta), h("b", {}, valor), nota ? h("span", {clase: "muy-tenue"}, nota) : null);
}

/** Cantidad, precios, importe, apalancamiento, margen, riesgo, stop, objetivo, liquidación, costes y duración.
 *  Datos: registro (fills y plan aprobado) y, si sigue abierta, la foto de la cuenta. Lo que no hay sale «—». */
function numerosOperacion(op, p) {
  const plan = op.decision?.plan || {};
  const moneda = op.moneda || "";
  const tam = hay(p?.tam) ? p.tam : op.tam_entrada;
  const pe = Number(op.precio_medio_entrada);
  const importe = hay(op.precio_medio_entrada) && hay(op.tam_entrada) ? pe * Number(op.tam_entrada) : null;
  const ap = hay(p?.apalancamiento) ? p.apalancamiento : plan.apalancamiento;
  const margen = hay(p?.margen) ? p.margen : (hay(importe) && hay(ap) && ap > 0 ? importe / ap : null);
  const amp = op.ampliacion || p?.ampliacion || null;
  const fa = op.fills_ampliacion || [];
  const tamAmp = amp?.tam ?? (fa.length ? fa.reduce((a, f) => a + Number(f.sz || 0), 0) : null);
  const corta = op.lado === "S";
  const ahora = estado.datos?.ahora || Date.now() / 1000;
  const ini = iso(op.abierta_ts) ?? op.abierta_ts, fin = iso(op.cerrada_ts) ?? op.cerrada_ts;
  const decide = NOMBRE_VIA[op.via] || "—";
  const cer = op.decision?.cerebro || {};
  const prediccion = hay(cer.prediccion) ? `${conSigno(cer.prediccion, 2)} R esperados`
    : cer.abstencion ? "se abstuvo" : "sin predicción";
  // F1-07: si decidió el estado de la estrategia, el cerebro solo midió: su opinión va como «habría dicho…».
  const soloMide = ["configuracion", "liga", "promocion"].includes(op.via);
  const estadoE = op.decision?.plan?.estado_estrategia;
  const datos = [
    dato("Cantidad", hay(tam) ? `${num(tam, 4)} ${moneda}` : "—",
      hay(tamAmp) && tamAmp > 0 ? `${num(Number(op.tam_entrada || tam) - tamAmp, 4)} al abrir + ${num(tamAmp, 4)} ampliadas` : (corta ? "vendidas en corto" : "compradas")),
    dato("Precio de la señal", precio(op.precio_referencia), "cuando la estrategia avisó"),
    dato("Precio de entrada", precio(op.precio_medio_entrada),
      hay(op.deslizamiento_entrada_pct) ? `medio ejecutado · ${num(Math.abs(op.deslizamiento_entrada_pct), 3)} % ${op.deslizamiento_entrada_pct > 0 ? "peor" : "mejor"} que la señal` : "medio ejecutado"),
    dato(corta ? "Importe vendido" : "Importe comprado", usd(importe), "cantidad × precio de entrada"),
    dato("Apalancamiento", apal(ap), hay(margen) ? `margen ${usd(margen)}${hay(p?.margen) ? "" : " (estimado)"}` : null),
    dato("Riesgo al abrir", usd(op.riesgo_inicial_usd ?? plan.riesgo_usd), hay(plan.sl_pct) ? `stop a ${pct(plan.sl_pct, 2)} de la entrada` : "lo que se pierde si salta el stop"),
    dato("Stop", `${precio(op.stop_inicial)}${hay(op.stop_actual) && op.stop_actual !== op.stop_inicial ? ` → ${precio(op.stop_actual)}` : ""}`, "inicial → actual"),
    dato("Objetivo", precio(hay(p?.tpf) ? p.tpf : op.tp_inicial), hay(p?.tp1) ? `objetivo 1 en ${precio(p.tp1)}${p.tp1_hecho ? " (cobrado)" : ""}` : null),
  ];
  if (p) {
    datos.push(dato("Valor ahora", usd(p.notional), `precio ${precio(p.precio_mark)}`),
      dato("Resultado abierto", resultado(p.pnl_no_realizado)),
      dato("Liquidación", precio(p.liquidacion), p.liquidacion_estimada ? "estimada (simulado)" : "según el exchange"));
  } else {
    datos.push(dato("Precio de salida", precio(op.precio_medio_salida), op.causa_salida || null));
  }
  datos.push(dato("Comisiones", usd(op.comisiones, 4)), dato("Funding", usd(op.funding_total, 4), "positivo = cobrado"),
    dato("Duración", hay(ini) ? duracion((hay(fin) ? fin : ahora) - ini) : "—", fin ? "abierta → cerrada" : "abierta desde hace"),
    dato("Quién decidió", decide, soloMide && estadoE ? `estado ${estadoE}` : null),
    soloMide ? dato("El cerebro habría dicho", op.cerebro_habria || "—", `solo mide · ${prediccion}`)
      : dato("Predicción del cerebro", prediccion, cer.hash_modelo ? `modelo ${String(cer.hash_modelo).slice(0, 8)}` : null));
  if (amp) {
    datos.push(dato("Ampliación", `+${num(amp.tam, 4)} a ${precio(amp.precio)}`,
      hay(amp.pnl_ampliacion) ? `aportó ${conSigno(amp.pnl_ampliacion, 2, " $")} · sin ella ${conSigno(amp.pnl_sin_ampliacion, 2, " $")} (estimado)`
        : "con el stop ya en la entrada"));
  }
  return seccion("La operación en números", h("div", {clase: "op-numeros"}, datos));
}

// ---------------------------------------------------------------- resultado por vía de decisión
// F1-07 (A3-U-002): desde ADR-001 (30/11/2026) abre el ESTADO de la estrategia; el cerebro solo mide. Las vías del
// cerebro quedan para las operaciones anteriores (mismos nombres que ledger.VIAS).
const NOMBRE_VIA = {
  configuracion: "configuración (estrategia en validación simulada)", liga: "liga (nivel simulado ganado por evidencia)",
  promocion: "promoción a real (aprobada por Roberto)",
  cerebro: "cerebro (modelo aprobado)", cerebro_exploracion: "cerebro en exploración",
  exploracion_amplia: "exploración amplia (riesgo reducido)", cartera_funding: "cartera de funding",
  memoria: "sin cerebro (memoria)", fuera_piloto: "fuera de los mercados del piloto (experimento aparte)",
};

function pestanaVias() {
  const zona = h("div", {}, h("p", {clase: "cargando"}, "Cargando resultado por vía…"));
  (async () => {
    let d;
    try { d = await obtener("/api/vias"); } catch (e) { reemplazar(zona, errorCarga(e.message)); return; }
    const t = d.total || {};
    const cols = [
      {t: "Vía / estrategia", v: (x) => x.sub ? h("span", {clase: "tenue"}, `· ${x.estrategia}`) : h("strong", {}, x.nombre)},
      {t: "Cerradas", v: (x) => String(x.n ?? 0) + (x.desconocidas ? ` (${x.desconocidas} sin resultado)` : ""), der: true},
      {t: "Neto", v: (x) => resultado(x.pnl), der: true},
      {t: "R medio", v: (x) => hay(x.r_medio) ? conSigno(x.r_medio, 2) : "—", der: true},
      {t: "t", v: (x) => hay(x.t) ? num(x.t, 2) : "—", der: true},
      {t: "Ganan", v: (x) => hay(x.ganan_pct) ? `${num(x.ganan_pct, 0)} %` : "—", der: true},
    ];
    const filas = [];
    for (const v of d.vias || []) {
      filas.push(v);
      for (const e of v.estrategias || []) filas.push({...e, sub: true});
    }
    reemplazar(zona,
      h("div", {clase: "encabezado"}, h("h2", {}, "Resultado por vía de decisión")),
      h("p", {clase: "muy-tenue"},
        "Desde el 30/11 lo que abre lo decide el estado de cada estrategia: la configuración (las que Roberto puso en "
        + "validación simulada) o un nivel simulado de la liga; el cerebro, la memoria y la exploración solo miden. Las "
        + "operaciones anteriores conservan su vía de entonces (cerebro aprobado o en exploración, exploración amplia, "
        + "cartera de funding, memoria). Son evidencias distintas: no se suman para "
        + `juzgar si algo funciona. ${d.desde ? `Desde la puesta a cero del ${fecha(d.desde)}. ` : ""}`
        + "Con menos de 30 cerradas por grupo nada es concluyente; t mide si el R medio se aleja de 0 (≥ 2 empieza a contar)."),
      h("div", {clase: "kpis-ops"},
        kpi("Cerradas", String(t.n ?? 0), t.desconocidas ? `${t.desconocidas} sin resultado conocido` : null),
        kpi("Neto total", resultado(t.pnl), hay(t.r_medio) ? `${conSigno(t.r_medio, 2)} R de media` : null),
        kpi("t del total", hay(t.t) ? num(t.t, 2) : "—", "todas las vías juntas")),
      seccion("Por vía y estrategia", tabla(cols, filas, {vacioTexto: "Aún no hay operaciones cerradas."})));
  })();
  return zona;
}

// ---------------------------------------------------------------- réplica del piloto real (29/11/2026, solo mide)
const NOMBRES_NIVEL = {
  universo: "1 · Solo sus mercados",
  con_limites: "2 · + límites del real",
  reglas_real: "3 · + vías y promociones del real",
};
const NIVELES_PILOTO = ["universo", "con_limites", "reglas_real"];
const NOMBRES_DESCARTE = {sin_hueco: "sin hueco (máx. posiciones)", riesgo_abierto: "riesgo abierto lleno",
  perdida_diaria: "freno por pérdida del día", perdida_semanal: "freno por pérdida de la semana",
  caida_maxima: "freno por caída desde el máximo", max_operaciones_dia: "máximo de operaciones del día",
  pausa_racha: "pausa tras pérdidas seguidas", mismo_lado: "máximo en la misma dirección",
  exposicion: "exposición máxima (mercado, bruta o neta)", tamano: "no cabe con el tamaño del real (stop o margen)",
  sin_stop: "sin datos del stop", piloto_parado: "piloto ya parado por pérdida máxima"};
const NOMBRES_LIMITE = {margen: "margen", severo: "stop severo", limite: "stop a precio límite"};

function pestanaPiloto() {
  const zona = h("div", {}, h("p", {clase: "cargando"}, "Cargando la réplica del piloto real…"));
  (async () => {
    let d;
    try { d = await obtener("/api/piloto"); } catch (e) { reemplazar(zona, errorCarga(e.message)); return; }
    if (d.error) { reemplazar(zona, errorCarga(d.error)); return; }
    const lim = d.limites || {};
    const st = d.simulado_total || {};
    const fila = (clave) => ({...(d[clave] || {}), nombre: NOMBRES_NIVEL[clave]});
    const cols = [
      {t: "Nivel", v: (x) => h("strong", {}, x.nombre)},
      {t: "Cerradas", v: (x) => String(x.cerradas ?? 0) + (x.abiertas ? ` (+${x.abiertas} abiertas)` : ""), der: true},
      {t: "R medio", v: (x) => hay(x.r_medio) ? conSigno(x.r_medio, 2) : "—", der: true},
      {t: "R total", v: (x) => hay(x.r_total) ? conSigno(x.r_total, 2) : "—", der: true},
      {t: "Ganan", v: (x) => hay(x.ganan_pct) ? `${num(x.ganan_pct, 0)} %` : "—", der: true},
      {t: "Resultado", v: (x) => resultado(x.pnl_usd), der: true},
    ];
    const descartes = [];
    for (const clave of ["con_limites", "reglas_real"]) {
      for (const [k, n] of Object.entries((d[clave] || {}).descartadas || {})) {
        if (n) descartes.push({nivel: NOMBRES_NIVEL[clave], motivo: NOMBRES_DESCARTE[k] || k, n});
      }
    }
    const rr = d.reglas_real || {};
    const ops = (d.universo || {}).operaciones || [];
    const cl = d.con_limites || {};
    const enPiloto = new Map((cl.operaciones || []).map((o) => [o.trade_id, o]));
    reemplazar(zona,
      h("div", {clase: "encabezado"}, h("h2", {}, "Réplica del piloto real"), chip("solo mide", null)),
      h("p", {clase: "muy-tenue"},
        `De lo que ha operado el simulado, lo que habría podido abrir el piloto real: mercados ${(lim.mercados || []).join(", ") || "—"}, `
        + `riesgo ${num(lim.riesgo_pct, 1)} % por operación y ${num(lim.riesgo_abierto_pct, 1)} % abierto, `
        + `${lim.max_posiciones ?? "—"} posiciones, apalancamiento ${lim.apalancamiento_max ?? "—"}× con margen máximo del `
        + `${num(lim.margen_max_por_operacion_pct, 0)} % por operación, frenos del día −${num(lim.perdida_diaria_pct, 1)} %, `
        + `de la semana −${num(lim.perdida_semanal_pct, 1)} % y de caída desde el máximo ${num(lim.caida_max_pct, 1)} %, `
        + `${lim.max_operaciones_dia ?? "—"} operaciones al día y parada a −${usd(lim.perdida_max_usd)}. `
        + `En los niveles 2 y 3 cada operación tiene el tamaño que le daría el real sobre un capital de ${usd(lim.capital_usd)}. `
        + `${d.desde ? `Desde la puesta a cero del ${fecha(d.desde)}. ` : ""}${d.nota || ""}`),
      h("div", {clase: "kpis-ops"},
        kpi("Simulado entero", String(st.cerradas ?? 0), hay(st.r_medio) ? `${conSigno(st.r_medio, 2)} R de media · ${usd(st.pnl_usd)}` : null),
        kpi("En los mercados del piloto", String((d.universo || {}).cerradas ?? 0),
          st.cerradas ? `${num(100 * ((d.universo || {}).cerradas || 0) / st.cerradas, 0)} % de las cerradas` : null),
        kpi("Con las reglas del real", String(rr.cerradas ?? 0),
          (d.promovidas || []).length ? `promovidas: ${d.promovidas.join(", ")}` : "ninguna estrategia promovida a real")),
      seccion("Por nivel", tabla(cols, NIVELES_PILOTO.map(fila))),
      seccion("Fuera de los mercados del piloto", tabla(cols, [{...(d.fuera_universo || {}), nombre: "resto del universo"}])),
      descartes.length ? seccion("Lo que los límites del real habrían dejado fuera", tabla([
        {t: "Nivel", v: (x) => x.nivel}, {t: "Motivo", v: (x) => x.motivo}, {t: "Operaciones", v: (x) => String(x.n), der: true},
      ], descartes)) : null,
      h("p", {clase: "muy-tenue"},
        `Nivel 3: ${rr.fuera_por_via ?? 0} operaciones entraron por vías que no existen en real (exploración, cartera de funding o liga) `
        + `y ${rr.fuera_por_promocion ?? 0} eran de estrategias sin promoción a real.`
        + (cl.cerradas_por_parada ? ` Nivel 2: ${cl.cerradas_por_parada} seguían abiertas al llegar a la pérdida máxima y se dan por cerradas en ese momento (resultado desconocido).` : "")),
      // F2-07 (A1-Q-009): escenario de salto fijo, solo medido (el real no tiene este control).
      cl.salto_fijo ? seccion(titulo("Si el precio saltara un 20 %", "Escenario de desplome fijo",
        "El control de desplome del bot supone que cada stop llena a su precio límite (como mucho un 10 % peor que el disparo). Aquí se mide un salto mayor: un " + `${num(cl.salto_fijo.salto_pct, 0)} %` + " en contra de todas las posiciones del mismo lado a la vez.",
        "Solo mide: ni el simulado ni el real tienen hoy este control. Decide Roberto."),
      listaDef([
        ["Peor pérdida en ese escenario", `${num(cl.salto_fijo.peor_perdida_pct, 1)} % de la cuenta`],
        ["Límite de desplome del bot", hay(cl.salto_fijo.limite_pct) ? `${num(cl.salto_fijo.limite_pct, 0)} %` : "—"],
        ["Aperturas que lo habrían pasado", String(cl.salto_fijo.aperturas_por_encima ?? 0)],
      ])) : null,
      (d.no_replica || []).length ? seccion("Lo que esta réplica no reproduce",
        h("ul", {}, ...(d.no_replica || []).map((t) => h("li", {clase: "muy-tenue"}, t)))) : null,
      seccion("Operaciones en los mercados del piloto", tabla([
        {t: "Apertura", v: (x) => fecha(x.abierta_ts)},
        {t: "Moneda", v: (x) => h("a", {href: `#/operacion/${encodeURIComponent(x.trade_id)}`}, h("strong", {}, x.moneda || "—"))},
        {t: "Lado", v: (x) => lado(x.lado)}, {t: "Estrategia", v: (x) => x.estrategia || "—"},
        {t: "Vía", v: (x) => x.via || "—"},
        {t: "R", v: (x) => hay(x.r_neto) ? conSigno(x.r_neto, 2) : (x.estado === "cerrada" ? "—" : "abierta"), der: true},
        {t: "En el piloto", v: (x) => {
          const p = enPiloto.get(x.trade_id);
          if (!p) return "no habría entrado";
          const riesgo = hay(p.riesgo_pct) ? `${num(p.riesgo_pct, 2)} % de riesgo` : "—";
          return p.limitado_por ? `${riesgo} (recortada por ${NOMBRES_LIMITE[p.limitado_por] || p.limitado_por})` : riesgo;
        }},
        {t: "Resultado piloto", v: (x) => { const p = enPiloto.get(x.trade_id); return p ? resultado(p.pnl_piloto) : "—"; }, der: true},
      ], ops, {vacioTexto: "El simulado aún no ha operado en estos mercados."})));
  })();
  return zona;
}

// ---------------------------------------------------------------- ampliar ganadoras (prueba en simulado)
function pestanaAmpliaciones() {
  const zona = h("div", {}, h("p", {clase: "cargando"}, "Cargando ampliaciones…"));
  (async () => {
    let d;
    try { d = await obtener("/api/ampliaciones"); } catch (e) { reemplazar(zona, errorCarga(e.message)); return; }
    const cfg = d.config || {};
    const explica = h("p", {clase: "muy-tenue"},
      `Prueba en simulado: cuando una operación ya tiene el stop en la entrada (la parte original ya no puede perder), el bot `
      + `le añade una vez el ${num((cfg.fraccion ?? 0.5) * 100, 0)} % de su tamaño inicial, arriesgando como mucho lo que arriesgó al abrir. `
      + `Al cerrar se calcula qué aportó esa parte. Con menos de 30 cerradas nada es concluyente.`);
    const diff = hay(d.pnl_con) && hay(d.pnl_sin) ? d.pnl_con - d.pnl_sin : null;
    reemplazar(zona,
      h("div", {clase: "encabezado"}, h("h2", {}, "Ampliar ganadoras"),
        d.activa ? chip("activa en simulado", "ok") : chip("apagada", null)),
      explica,
      h("div", {clase: "kpis-ops"},
        kpi("Ampliadas y cerradas", String(d.n ?? 0), `${d.ayudo ?? 0} en las que ayudó`),
        kpi("Resultado CON ampliar", resultado(d.pnl_con), hay(d.r_con_medio) ? `${conSigno(d.r_con_medio, 2)} R de media` : null),
        kpi("Resultado SIN ampliar", resultado(d.pnl_sin), hay(d.r_sin_medio) ? `${conSigno(d.r_sin_medio, 2)} R de media` : "estimado"),
        kpi("Diferencia", resultado(diff), diff === null ? "sin datos todavía" : diff >= 0 ? "ampliar va ganando" : "ampliar va perdiendo")),
      (d.abiertas || []).length ? seccion("Ampliadas y aún abiertas", tabla([
        {t: "Moneda", v: (x) => h("a", {href: `#/operacion/${encodeURIComponent(x.trade_id)}`}, h("strong", {}, x.moneda || "—"))},
        {t: "Lado", v: (x) => lado(x.lado)}, {t: "Estrategia", v: (x) => x.estrategia || "—"},
        {t: "Añadido", v: (x) => `+${num(x.tam, 4)} a ${precio(x.precio)}`, der: true},
        {t: "Riesgo añadido", v: (x) => usd(x.riesgo_usd), der: true},
      ], d.abiertas)) : null,
      seccion("Cerradas", tabla([
        {t: "Cierre", v: (x) => fecha(x.cerrada_ts)},
        {t: "Moneda", v: (x) => h("a", {href: `#/operacion/${encodeURIComponent(x.trade_id)}`}, h("strong", {}, x.moneda || "—"))},
        {t: "Estrategia", v: (x) => x.estrategia || "—"},
        {t: "Con ampliar", v: (x) => resultado(x.pnl_con), der: true},
        {t: "Sin ampliar", v: (x) => resultado(x.pnl_sin), der: true},
        {t: "Aportó", v: (x) => resultado(x.pnl_ampliacion), der: true},
        {t: "R con / sin", v: (x) => `${conSigno(x.r_con, 2)} / ${conSigno(x.r_sin, 2)}`, der: true},
      ], d.cerradas, {vacioTexto: "Aún no se ha cerrado ninguna operación ampliada."})));
  })();
  return zona;
}

// ---------------------------------------------------------------- nota de proceso (cómo se hizo, no cuánto ganó)
const NIVEL_PROCESO = {fallo: ["fallo", "mal"], aviso: ["a vigilar", "aviso"], info: ["bien", "ok"]};
const TIPO_NOTA = {A: "ok", B: "ok", C: "aviso", D: "mal"};

/** Ficha: nota de proceso de la operación (revision_proceso.py). Separada del resultado a propósito. */
function fichaProceso(pr) {
  if (!pr) return null;
  const m = pr.medidas || {};
  return seccion("Cómo se hizo (nota de proceso)",
    h("p", {}, chip(`nota ${pr.nota} · ${pr.puntos}/100`, TIPO_NOTA[pr.nota] || null),
      pr.provisional ? " provisional: sigue abierta" : (pr.cuadrante ? ` ${pr.cuadrante}` : "")),
    h("p", {clase: "muy-tenue"}, "Mide la ejecución, no si ganó: stop puesto y verificado, deslizamientos, riesgo real, costes e incidencias. "
      + "Una operación perdedora con buen proceso no es un error del bot."),
    h("div", {clase: "op-numeros"},
      dato("Sin stop tras entrar", hay(m.segundos_sin_stop) ? `${num(m.segundos_sin_stop, 1)} s` : "—"),
      dato("Deslizamiento de entrada", hay(m.deslizamiento_entrada_pb) ? `${num(m.deslizamiento_entrada_pb, 1)} pb` : "—", `entrada ${m.entrada || "—"} · positivo = peor`),
      dato("Deslizamiento del stop", hay(m.deslizamiento_stop_pb) ? `${num(m.deslizamiento_stop_pb, 1)} pb` : "—", "frente a su precio de activación"),
      dato("Riesgo real / plan", hay(m.riesgo_real_sobre_plan) ? `${num(m.riesgo_real_sobre_plan * 100, 0)} %` : "—"),
      dato("Costes en R", hay(m.costes_r) ? conSigno(m.costes_r, 3) : "—", "comisiones − funding")),
    h("ul", {clase: "atencion"}, (pr.comprobaciones || []).map((c) =>
      h("li", {}, chip((NIVEL_PROCESO[c.nivel] || [c.nivel])[0], (NIVEL_PROCESO[c.nivel] || [])[1] || null), " ", c.texto))));
}

/** Ficha: lo que opinó el escéptico al abrirse (no decide nada). */
function fichaEsceptico(e) {
  const ia = e?.ia;
  if (!ia || ia.estado !== "ok") return null;
  const tipo = {a_favor: "ok", en_contra: "mal"}[ia.veredicto] || null;
  return seccion("Qué dijo el escéptico al abrir",
    h("p", {}, chip(ia.veredicto.replace("_", " "), tipo), ia.confianza ? ` confianza ${ia.confianza} · ` : " ", ia.objecion || ""),
    h("p", {clase: "muy-tenue"}, "Opinión de una IA con los datos del momento de entrar. No decide nada: se mide en Objetivo → Escéptico."));
}

/** Pestaña: resumen de la nota de proceso de las cerradas (total y últimos 7 días). */
function pestanaProceso() {
  const zona = h("div", {}, h("p", {clase: "cargando"}, "Cargando nota de proceso…"));
  (async () => {
    let d;
    try { d = await obtener("/api/proceso"); } catch (e) { reemplazar(zona, errorCarga(e.message)); return; }
    const bloque = (titulo, r) => {
      const pn = r.por_nota || {};
      const cal = r.calibracion_entrada || {};
      return [seccion(titulo,
        h("div", {clase: "kpis-ops"},
          kpi("Revisadas", String(r.n ?? 0), `A ${pn.A ?? 0} · B ${pn.B ?? 0} · C ${pn.C ?? 0} · D ${pn.D ?? 0}`),
          kpi("Deslizamiento de entrada", hay(r.deslizamiento_entrada_pb_medio) ? `${num(r.deslizamiento_entrada_pb_medio, 1)} pb` : "—",
            ["creadora", "tomadora"].filter((k) => cal[k]).map((k) => `${k} ${num(cal[k].deslizamiento_medio_pb, 1)} pb (${cal[k].n})`).join(" · ") || "positivo = peor"),
          kpi("Deslizamiento del stop", hay(r.deslizamiento_stop_pb_medio) ? `${num(r.deslizamiento_stop_pb_medio, 1)} pb` : "—", "media en salidas por stop"),
          kpi("Costes", hay(r.costes_r_medio) ? `${conSigno(r.costes_r_medio, 3)} R` : "—", hay(r.segundos_sin_stop_mediana) ? `stop puesto en ${num(r.segundos_sin_stop_mediana, 1)} s (mediana)` : null)),
        Object.keys(r.cuadrantes || {}).length ? listaDef(Object.entries(r.cuadrantes).map(([k, v]) => [k, String(v)])) : null,
        Object.keys(r.problemas || {}).length ? listaDef(Object.entries(r.problemas).map(([k, v]) => [k.replaceAll("_", " "), `${v} vez/veces`])) : null)];
    };
    const peores = (d.total || {}).peores || [];
    reemplazar(zona,
      h("div", {clase: "encabezado"}, h("h2", {}, "Nota de proceso")),
      h("p", {clase: "muy-tenue"}, "Puntúa CÓMO se hizo cada operación, no si ganó (idea del revisor de HyperGrok). "
        + "Lo calcula código con el registro: stop puesto y verificado, deslizamientos, riesgo real frente al plan, costes e incidencias. "
        + "Sirve para encontrar fallos de ejecución y para calibrar la simulación. No decide nada. "
        + (d.desde ? `Desde la puesta a cero del ${fecha(d.desde)}. ` : "") + ((d.total || {}).nota_aviso || "")),
      bloque("Últimos 7 días", d.semana || {}), bloque("Total", d.total || {}),
      seccion("Las de peor proceso", tabla([
        {t: "Moneda", v: (x) => h("a", {href: `#/operacion/${encodeURIComponent(x.trade_id)}`}, h("strong", {}, x.moneda || "—"))},
        {t: "Estrategia", v: (x) => x.estrategia || "—"},
        {t: "Nota", v: (x) => chip(`${x.nota} · ${x.puntos}`, TIPO_NOTA[x.nota] || null)},
        {t: "Resultado", v: (x) => resultado(x.pnl_neto), der: true},
        {t: "Qué falló", v: (x) => (x.problemas || []).join(" · ")},
      ], peores, {vacioTexto: "Ninguna operación con fallos de proceso."})));
  })();
  return zona;
}

export const detalle = {
  async entrar(el, id) {
    const volver = `#/operaciones/${pestanaElegida("operaciones") || "historial"}`;
    reemplazar(el, h("p", {clase: "cargando"}, "Cargando operación…"));
    let op;
    try {
      op = await obtener(`/api/operacion?id=${encodeURIComponent(id)}`);
    } catch (e) {
      reemplazar(el, h("p", {}, h("a", {href: volver}, "← Operaciones")), errorCarga(e.estado === 404 ? "Operación no encontrada." : e.message));
      return;
    }
    const cerrada = op.estado === "cerrada";
    const avisos = [];
    if (cerrada && op.pnl_neto == null) avisos.push("Resultado DESCONOCIDO: el registro no permite atribuir con certeza todos los fills.");
    if (op.comisiones_estimadas) avisos.push("Parte de las comisiones son estimadas, no leídas del exchange.");
    if (op.eventos_repetidos) avisos.push(`${op.eventos_repetidos} evento(s) repetido(s) en el registro (contados una sola vez).`);
    if (op.estado === "desconocido") avisos.push("Estado DESCONOCIDO: la conciliación aún no lo ha resuelto.");
    const ordenes = Object.values(op.ordenes || {});
    reemplazar(el,
      h("p", {}, h("a", {href: volver}, "← Operaciones")),
      h("div", {clase: "titulo-vista"}, h("div", {}, h("h1", {}, `${op.moneda || "—"} · ${lado(op.lado)}`),
        h("p", {}, estadoOp(op.estado), ` ${op.estrategia || ""} · origen ${op.origen || "—"}`))),
      avisos.map((a) => h("p", {clase: "aviso"}, a)),
      h("div", {clase: "rejilla"},
        h("div", {clase: "tarjeta"}, h("div", {clase: "etiqueta"}, "Resultado neto ", info("pnl_neto", "resultado neto")), h("div", {clase: "valor"}, cerrada ? resultado(op.pnl_neto) : h("span", {clase: "tenue"}, "sigue abierta"))),
        h("div", {clase: "tarjeta"}, h("div", {clase: "etiqueta"}, "R neto ", info("r", "R")), h("div", {clase: "valor"}, hay(op.r_neto) ? num(op.r_neto) : "—")),
        h("div", {clase: "tarjeta"}, h("div", {clase: "etiqueta"}, "Comisiones"), h("div", {clase: "valor"}, usd(op.comisiones, 4))),
        h("div", {clase: "tarjeta"}, h("div", {clase: "etiqueta"}, "Funding ", info("funding", "funding")), h("div", {clase: "valor"}, usd(op.funding_total, 4)))),
      (() => {                                                // si sigue abierta: su recorrido, igual que en «En vivo»
        const p = (bot().posiciones || []).find((x) => x.trade_id === op.trade_id);
        return [p ? h("section", {clase: "seccion"}, h("div", {clase: "viva-detalle"}, carril(p))) : null,
          numerosOperacion(op, p || null), fichaProceso(op.proceso), fichaEsceptico(op.esceptico)];
      })(),
      pestanasVista("operacion", [
        ["precio", cerrada ? "Precio" : "Precio y ajuste", () => [
          op.moneda && (hay(op.precio_medio_entrada) || op.abierta_ts) ? graficoPrecio(op) : vacio("Sin datos de precio."),
          !cerrada ? ajusteOperacion(op) : null]],
        ["esperar", "Qué cabe esperar", () => fichaEsperable(op) || vacio("Operación sin estrategia.")],
        ["detalle", "Datos", () => [seccion("Datos de la operación", listaDef([
        ["Motivo de la señal", op.motivo || "—"],
        ["Decisión", op.decision ? (op.decision.aprobada ? "aprobada" : `rechazada: ${(op.decision.motivos || []).join(" · ")}`) : "—"],
        ["Entrada media", precio(op.precio_medio_entrada)], ["Salida media", precio(op.precio_medio_salida)],
        ["Stop inicial / actual", `${precio(op.stop_inicial)} / ${precio(op.stop_actual)}`],
        ["Riesgo inicial", usd(op.riesgo_inicial_usd)], ["Deslizamiento de entrada", hay(op.deslizamiento_entrada_pct) ? `${num(op.deslizamiento_entrada_pct, 3)} %` : "—"],
        ["Causa de salida", op.causa_salida || "—"], ["Apertura", fecha(iso(op.abierta_ts) ?? op.abierta_ts)], ["Cierre", fecha(iso(op.cerrada_ts) ?? op.cerrada_ts)],
        ["Identificador", h("span", {clase: "mono"}, op.trade_id)],
      ])),
        (op.alertas || []).length ? seccion("Alertas de esta operación", h("ul", {clase: "atencion"}, op.alertas.map((a) => h("li", {clase: "aviso"}, a.mensaje || JSON.stringify(a))))) : null]],
        ["historia", "Historia y órdenes", () => [
      seccion("Qué ha pasado, en orden", (op.eventos || []).length ? h("ol", {clase: "cronologia"}, agruparFunding(op.eventos)) : vacio("Sin eventos.")),
      seccion("Órdenes", tabla([
        {t: "Rol", v: (o) => ROL[o.rol] || o.rol || "—"},
        {t: "Estado", v: (o) => (ESTADO_ORDEN[o.estado] || [o.estado || "—"])[0]},
        {t: "Tamaño", v: (o) => h("span", {clase: "mono"}, num(o.sz, 4)), der: true},
        {t: "Precio / trigger", v: (o) => h("span", {clase: "mono"}, `${precio(o.px)}${o.trigger ? ` / ${precio(o.trigger)}` : ""}`), der: true},
        {t: "cloid / oid", v: (o) => h("span", {clase: "mono"}, `${corto(o.cloid, 10)} / ${o.oid ?? "—"}`)},
      ], ordenes, {vacioTexto: "Sin órdenes (señal o descarte)."}))]],
      ], "Secciones de la operación"),
      preferencias.experto ? h("details", {clase: "plegable"}, h("summary", {}, "Datos completos (técnico)"),
        h("div", {clase: "cuerpo"}, h("pre", {clase: "json"}, JSON.stringify(op, null, 1)))) : null);
  },
};
