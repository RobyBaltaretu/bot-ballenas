// CUENTA AGRESIVA (25/11/2026, pedida por Roberto): experimento APARTE de las ballenas. Señales propias de 15 min al estilo
// de los canales de señales (stop corto, cinco objetivos, apalancamiento alto) en una cuenta simulada propia, con una
// gemela de tamaño normal que recibe las mismas señales. Lo escribe el motor agresiva/motor.py (proceso aparte) en
// agresiva_estado.json; aquí solo se lee (/api/agresiva). No se mezcla con nada del bot: ni operaciones, ni ledger, ni
// estrategias. Dinero ficticio con precios reales; no existe camino a real.

import {obtener} from "../api.js";
import {chip, elegirPestana, errorCarga, h, listaDef, pestanasVista, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {selectorCuenta} from "../cuentas.js";
import {conSigno, fecha, hay, num, precio, resultado, usd} from "../formato.js";
import {barraR, barrasDiv, columnas, manometro, marcador, pips, ticket} from "../componentes.js";
import {graficoLinea, graficoVelas} from "../grafico.js";
import {titulo} from "../info.js";

let raiz = null, datos = null, cargado = 0;
const intervalo = new Map();          // señal -> "1m" | "15m" (solo en memoria)
const SEG = {"1m": 60000, "15m": 900000};

const LADO = {1: ["Largo", "ok"], "-1": ["Corto", "mal"]};
const SALIDA = {stop: "stop", stop_entrada: "stop en la entrada", liquidacion: "LIQUIDADA", tiempo: "por tiempo", quiebra: "cierre por quiebra",
  reinicio: "cierre por reinicio", objetivo_1: "objetivo 1", objetivo_2: "objetivo 2", objetivo_3: "objetivo 3", objetivo_4: "objetivo 4",
  objetivo_5: "todos los objetivos"};
const ESTADO_CUENTA = {activa: ["Agresiva activa", "ok"], pausa: ["Agresiva en pausa", "aviso"], quebrada: ["Agresiva QUEBRADA", "mal"]};

const nombreRegla = (r) => datos?.nombres_reglas?.[r] || String(r || "?").replace(/_/g, " ");
const pct = (v, d = 1) => (hay(v) ? `${num(v, d)} %` : "—");
const fechaMs = (ms) => (hay(ms) ? fecha(ms / 1000) : "—");

function kpi(etq, valor, pie, clase) {
  return h("div", {clase: ["paso", clase]}, h("div", {clase: "etq"}, etq), h("div", {clase: "v"}, valor), h("div", {clase: "pie"}, pie || ""));
}

function salida(p) {
  if (!p) return "—";
  const t = SALIDA[p.salida] || p.salida || "abierta";
  return p.salida === "liquidacion" ? h("strong", {clase: "agr-liq-txt"}, t) : t;
}

// ---------------------------------------------------------------- cabecera
function cabecera(d) {
  const edad = Date.now() / 1000 - (d.ts || 0);
  const vivo = d.estado === "activo" && edad < 4 * (d.intervalo_s || 60);
  const motor = d.estado === "activo"
    ? (vivo ? chip("Motor en marcha", "ok") : chip(`Motor parado desde ${fecha(d.ts)}`, "aviso", {titulo: "Se arranca con INICIAR.bat o python -m agresiva.motor"}))
    : chip(`Motor ${d.estado}: ${d.motivo || ""}`, "aviso");
  const [txt, cls] = ESTADO_CUENTA[d.agresiva?.estado] || ["Agresiva: sin dato", "aviso"];
  return h("div", {clase: "agr-cabecera"},
    h("h1", {}, "Cuenta agresiva"),
    h("p", {clase: "agr-aviso"}, "Experimento aparte de las ballenas: señales propias de 15 min con apalancamiento alto. Dinero ficticio con precios reales de Hyperliquid. No puede pasar a real."),
    h("p", {}, motor, " ", chip(txt, cls, {titulo: d.agresiva?.motivo_pausa || ""}), " ",
      chip(`Etapa ${d.etapa?.n ?? 1}`, null, {titulo: "Cada vez que la cuenta quiebra y se reinicia empieza una etapa nueva"}),
      (d.reinicios || []).length ? chip(`${d.reinicios.length} reinicio${d.reinicios.length > 1 ? "s" : ""}`, "aviso") : null, " ",
      h("span", {clase: "muy-tenue"}, `última pasada ${fecha(d.ts)}`)));
}

function kpis(d) {
  // Fase 4 (decisión de Roberto del 02/12/2026, A-03): la agresiva se compara con su REGLA BASE SIN FILTROS (ruptura de
  // 15 min en los dos lados y con cualquier stop, seguida sin dinero), señal a señal y solo con la versión vigente. La
  // gemela ya no es la comparación: queda como control del apalancamiento, plegada en «Resumen».
  const a = d.agresiva || {}, t = d.resumen?.total || {}, c = d.criterios || {}, ref = d.referencia || {};
  const ab = (d.abiertas || []).length;
  const u = ref.uplift || {};
  const centro = ref.n
    ? [h("span", {}, "Diferencia por señal (filtros − regla base)"), h("b", {clase: ["num", u.r_media >= 0 ? "sube" : "baja"]}, `${u.r_media >= 0 ? "▲ " : "▼ "}${conSigno(u.r_media, 3)} R`),
      ref.ic90 ? h("span", {}, `IC90 ${conSigno(ref.ic90[0], 3)} a ${conSigno(ref.ic90[1], 3)}`) : null,
      h("span", {}, `${ref.n} señales · ${ref.operadas} operadas`)]
    : [h("span", {}, d.sombra?.motor_mide_referencias ? "Aún no hay señales cerradas de la versión vigente." : "La comparación empieza cuando el motor mida la regla base (reinicio de la agresiva).")];
  return [
    h("div", {clase: "agr-saldo"},
      h("div", {}, h("span", {}, `Cuenta agresiva · riesgo ${c.riesgo_pct ?? 5} % · hasta ${c.apalancamiento ?? 20}×`),
        h("b", {clase: "num"}, usd(a.equity_usd)), h("small", {}, resultado(a.rendimiento_usd, 2, " $"), ` (${conSigno(a.rendimiento_pct, 1, " %")}) desde ${usd(a.inicial_usd, 0)}`))),
    marcador(
      {nombre: `Versión actual (v${d.cambios_reglas?.length ? d.cambios_reglas[d.cambios_reglas.length - 1].version : "?"}) · con filtros`,
        cifra: ref.politica?.n ? `${conSigno(ref.politica.r_media, 3)} R` : "—",
        pie: ref.politica?.n ? `por señal · solo opera las que pasan sus filtros` : "sin señales medidas todavía"},
      {nombre: "Referencia · regla base sin filtros", cifra: ref.base?.n ? `${conSigno(ref.base.r_media, 3)} R` : "—",
        pie: ref.base?.n ? `por señal · ruptura de 15 min, largos y cortos, cualquier stop · acierto ${pct(ref.base.acierto_pct)}` : "largos y cortos, cualquier stop, sin dinero"},
      centro),
    h("div", {clase: "agr-tira", role: "list", "aria-label": "Datos de la cuenta agresiva"},
      [["Abiertas", `${ab} / ${c.max_abiertas ?? 3}`, `margen en uso ${usd(a.margen_usado_usd)}`],
        ["Cerradas", num(t.agresiva?.n || 0, 0), t.agresiva?.n ? `acierto ${pct(t.agresiva.acierto_pct)}` : "sin cierres"],
        ["R medio (cuenta)", t.agresiva?.n ? conSigno(t.agresiva.r_media, 3) : "—", "todas las versiones, con costes"],
        ["Peor caída", pct(a.caida_max_pct), `pico ${usd(a.pico_usd)}`],
        ["Quiebra", `< ${usd(a.quiebra_usd)}`, `${num(c.quiebra_pct ?? 10, 0)} % del inicial`],
        ["Señales", num(d.contadores?.senales || 0, 0), `${num(d.contadores?.sin_hueco || 0, 0)} sin hueco`]]
        .map(([k, v, pie]) => h("div", {role: "listitem"}, h("span", {}, k), h("b", {clase: "num"}, v), h("small", {}, pie))))];
}

// ---------------------------------------------------------------- resumen
function curva(d, indice, etiqueta) {
  const puntos = (d.curva || []).map((p) => [p[0], p[indice]]).filter((p) => hay(p[1]));
  if (puntos.length < 2) return vacio("La curva aparece cuando haya al menos dos lecturas (una cada 15 min).");
  const cifra = h("div", {clase: "cifra"}, usd(puntos[puntos.length - 1][1]));
  const linea = h("div", {clase: "variacion"}, "");
  return h("div", {clase: "agr-curva"}, h("div", {clase: "agr-curva-etq"}, etiqueta), cifra, linea,
    graficoLinea(puntos, {cifra, linea, valor: usd, pie: (v0, vi, t) => [resultado(vi - v0, 2, " $"), ` · ${fecha(t)}`],
      etiqueta: `${etiqueta}: de ${usd(puntos[0][1])} a ${usd(puntos[puntos.length - 1][1])}`}));
}

function frenos(d) {
  // Fase 3: cada freno es un MANÓMETRO (cuánto se ha comido de su límite); ámbar desde el 70 %, rojo al llegar.
  const a = d.agresiva || {}, c = d.criterios || {};
  const ini = a.inicial_usd || 0, eq = a.equity_usd || 0;
  const perdidaEtapa = ini ? Math.max(0, (1 - eq / ini) * 100) : 0;
  const perdidaDia = a.equity_dia_usd ? Math.max(0, (1 - eq / a.equity_dia_usd) * 100) : 0;
  return seccion(titulo("Frenos", "Frenos de la cuenta agresiva",
    `Pausa de ${c.pausa_freno_h ?? 24} h si pierde el ${c.freno_caida_pct ?? 50} % desde el inicio de la etapa (una vez por etapa).`,
    `Sin entradas hasta las 00:00 UTC si pierde el ${c.freno_diario_pct ?? 15} % en el día.`,
    `Quebrada si baja del ${c.quiebra_pct ?? 10} % del saldo inicial: se cierra todo y se para. Volver a empezar solo a mano, y cada reinicio queda contado.`,
    "Una pausa solo impide entradas nuevas: lo abierto sigue con sus stops y objetivos. La gemela no tiene frenos: sigue midiendo las señales."),
  h("div", {clase: "manometros"},
    manometro({valor: perdidaEtapa, limite: c.freno_caida_pct || 50, etq: "Pérdida de la etapa", pie: `pausa de ${c.pausa_freno_h ?? 24} h al llegar`}),
    manometro({valor: perdidaDia, limite: c.freno_diario_pct || 15, etq: "Pérdida de hoy", pie: "sin entradas hasta las 00:00 UTC"}),
    manometro({valor: perdidaEtapa, limite: 100 - (c.quiebra_pct || 10), etq: "Camino a la quiebra", pie: `quiebra por debajo de ${usd(a.quiebra_usd)}`, aviso: 0.6})),
  eq > ini ? h("p", {clase: "muy-tenue"}, `Ahora gana desde el inicio de la etapa (${usd(eq)} frente a ${usd(ini, 0)}): los frenos de etapa están a cero.`) : null,
  a.estado === "quebrada" ? h("p", {clase: "agr-quebrada"}, "La cuenta agresiva ha quebrado. Para empezar otra etapa hay que pedirlo (python -m agresiva.motor --reiniciar). El historial se conserva.") : null,
  a.estado === "pausa" ? h("p", {clase: "agr-pausa"}, `${a.motivo_pausa} · hasta ${fecha(a.pausa_hasta)}`) : null);
}

function comparativa(d) {
  const t = d.resumen?.total || {}, a = t.agresiva || {}, g = t.gemela || {};
  if (!g.n) return seccion("Agresiva frente a gemela", vacio("Sin operaciones cerradas todavía. Con menos de 30 por regla nada es concluyente; lo serio empieza hacia las 100."));
  const fila = (k, va, vg) => h("tr", {}, h("th", {scope: "row"}, k), h("td", {clase: "der"}, va), h("td", {clase: "der"}, vg));
  return seccion(titulo("Agresiva frente a gemela", "Por qué hay una gemela",
    `Cada señal se opera dos veces con la misma entrada, stop y objetivos: en la cuenta agresiva (riesgo del ${d.criterios?.riesgo_pct ?? 5} % hasta el stop y apalancamiento alto) y en la gemela (riesgo normal del bot, ${d.criterios?.gemela_riesgo_pct ?? 2} % hasta el stop). Cada una se abre aunque la otra no pueda.`,
    "Si la gemela gana y la agresiva pierde, lo que hunde es el apalancamiento (liquidaciones, comisiones). Si las dos pierden, las señales no valen."),
  h("div", {clase: "tabla-envoltura"}, h("table", {clase: "resp agr-comp"},
    h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {clase: "der"}, "Agresiva"), h("th", {clase: "der"}, "Gemela"))),
    h("tbody", {},
      fila("Operaciones", num(a.n || 0, 0), num(g.n, 0)),
      fila("Resultado", resultado(a.pnl_usd, 2, " $"), resultado(g.pnl_usd, 2, " $")),
      fila("Riesgo medio por operación (% de la cuenta)", pct(a.riesgo_pct_media, 2), pct(g.riesgo_pct_media, 2)),
      fila("Media por operación (% de la cuenta)", conSigno(a.pct_cuenta_media, 2, " %"), conSigno(g.pct_cuenta_media, 2, " %")),
      fila("R medio", num(a.r_media, 3), num(g.r_media, 3)),
      fila("Acierto", pct(a.acierto_pct), pct(g.acierto_pct)),
      fila("Llegan al objetivo 1", num(a.con_objetivo_1 || 0, 0), num(g.con_objetivo_1 || 0, 0)),
      fila("Stops / stops en la entrada", `${a.stops || 0} / ${a.stops_en_entrada || 0}`, `${g.stops || 0} / ${g.stops_en_entrada || 0}`),
      fila("Liquidaciones", h("strong", {clase: a.liquidaciones ? "agr-liq-txt" : null}, num(a.liquidaciones || 0, 0)), num(g.liquidaciones || 0, 0)),
      fila("Comisiones", usd(a.comisiones_usd), usd(g.comisiones_usd)),
      fila("Funding", resultado(a.funding_usd, 2, " $"), resultado(g.funding_usd, 2, " $"))))),
  (g.n || 0) < 30 ? h("p", {clase: "muy-tenue"}, `Solo ${g.n} cerradas: nada de esto es concluyente todavía.`) : null);
}

// ---------------------------------------------------------------- abiertas
function escalera(s, p) {
  const niveles = [["liq", p.liq, "Liquidación"], ["stop", p.stop, p.toc ? "Stop (en la entrada)" : "Stop"], ["entrada", p.entrada, "Entrada"],
    ...p.objetivos.map((o, k) => [k < p.toc ? "obj tocado" : "obj", o, `Objetivo ${k + 1}`])].filter((n) => hay(n[1]));
  const marca = s.marca;
  const vs = niveles.map((n) => n[1]).concat(hay(marca) ? [marca] : []);
  let min = Math.min(...vs), max = Math.max(...vs);
  if (max - min < 1e-12) { max += 1; min -= 1; }
  const x = (v) => ((v - min) / (max - min)) * 100;
  return h("div", {clase: "agr-escalera", role: "img", "aria-label": `Niveles de ${s.coin}: ${niveles.map((n) => `${n[2]} ${precio(n[1])}`).join(", ")}`},
    h("div", {clase: "agr-pista"}),
    niveles.map(([cls, v, txt]) => h("div", {clase: ["agr-nivel", cls], estilo: {left: `${x(v)}%`}, title: `${txt}: ${precio(v)}`},
      h("span", {clase: "agr-nivel-etq"}, cls.startsWith("obj") ? txt.replace("Objetivo ", "O") : txt))),
    hay(marca) ? h("div", {clase: "agr-marca", estilo: {left: `${x(marca)}%`}, title: `Precio ahora: ${precio(marca)}`}, h("span", {}, precio(marca))) : null);
}

// Gráfico de velas en vivo de una señal abierta: velas de 1 min (6 h) o de 15 min (30 h) que lee el motor de Hyperliquid,
// incluida la que se está formando, con liquidación, stop, entrada, objetivos y precio de ahora, y los eventos marcados.
function graficoSenal(s) {
  const ref = s.agresiva || s.gemela;
  const zona = h("div", {});
  const caja = h("div", {clase: "agr-grafico"}, zona);
  function pintarGrafico() {
    const iv = intervalo.get(s.id) || "1m";
    const velas = (s.velas?.[iv] || []).filter((v) => v.every(Number.isFinite));
    const leyenda = h("div", {clase: "agr-grafico-leyenda", "aria-live": "off"},
      velas.length ? `Velas de ${iv === "1m" ? "1 min" : "15 min"} · la última se está formando · pasa el dedo para ver cada vela` : "");
    const botones = h("div", {clase: "periodos", role: "group", "aria-label": `Velas de ${s.coin}`},
      [["1m", "1 min"], ["15m", "15 min"]].map(([k, t]) => h("button", {type: "button", "aria-pressed": String(k === iv),
        onClick: () => { intervalo.set(s.id, k); pintarGrafico(); }}, t)));
    if (velas.length < 2 || !ref) {
      reemplazar(zona, h("div", {clase: "agr-grafico-cab"}, h("strong", {}, `Velas de ${s.coin}`), botones),
        h("div", {clase: "grafico-vacio"}, "El motor aún no ha leído las velas de esta señal (llegan en la siguiente pasada, cada minuto)."));
      return;
    }
    const niveles = [];
    if (s.agresiva && hay(s.agresiva.liq)) niveles.push({v: s.agresiva.liq, clase: "liq", texto: `Liquidación ${precio(s.agresiva.liq)}`});
    niveles.push({v: ref.stop, clase: "stop", texto: `${ref.toc ? "Stop (en la entrada)" : "Stop"} ${precio(ref.stop)}`});
    niveles.push({v: ref.entrada, clase: "entrada", texto: `Entrada ${precio(ref.entrada)}`});
    ref.objetivos.forEach((o, k) => niveles.push({v: o, clase: k < ref.toc ? "objetivo tocado" : "objetivo", texto: `O${k + 1} ${precio(o)}`}));
    if (hay(s.marca)) niveles.push({v: s.marca, clase: "ahora", texto: `Ahora ${precio(s.marca)}`});
    const vistos = new Set();
    const marcas = [{t: s.abierta_ms, v: ref.entrada, clase: "entrada", texto: `Entrada ${precio(ref.entrada)}`}];
    for (const e of s.eventos || []) {
      const clave = `${e.tipo}-${e.t}`;
      if (vistos.has(clave)) continue;
      vistos.add(clave);
      marcas.push({t: e.t + SEG["1m"] / 2, v: e.px, clase: e.tipo.startsWith("objetivo") ? "objetivo" : "stop",
        texto: `${SALIDA[e.tipo] || e.tipo} · ${precio(e.px)} (${e.pierna})`});
    }
    const {caja: g, fuera} = graficoVelas(velas, {seg: SEG[iv], niveles, marcas, entrada_t: s.abierta_ms, leyenda, formato: precio,
      etiqueta: `Velas de ${s.coin} con sus niveles`});
    reemplazar(zona, h("div", {clase: "agr-grafico-cab"}, h("strong", {}, `Velas de ${s.coin}`), botones), leyenda, g,
      fuera.length ? h("p", {clase: "muy-tenue"}, `Fuera del gráfico por lejanos: ${fuera.map((n) => n.texto).join(" · ")}`) : null);
  }
  pintarGrafico();
  return caja;
}

function pierna(nombre, p, extra) {
  if (!p) return h("div", {clase: "agr-pierna vacia"}, h("div", {clase: "agr-pierna-etq"}, nombre), h("p", {clase: "tenue"}, extra || "no se abrió"));
  return h("div", {clase: ["agr-pierna", p.liq_antes_que_stop ? "peligro" : null]},
    h("div", {clase: "agr-pierna-etq"}, nombre, " ", chip(`${p.apal}×`, p.apal >= 10 ? "mal" : "info", {punto: false})),
    h("div", {clase: "agr-pierna-v"}, resultado(p.neto_usd, 2, " $"), h("span", {clase: "tenue"}, hay(p.r_actual) ? ` · ${num(p.r_actual, 2)} R` : "")),
    listaDef([
      ["Entrada", precio(p.entrada)], ["Tamaño", `${num(p.sz, 6)} de ${num(p.sz0, 6)}`],
      ["Riesgo hasta el stop", hay(p.riesgo_pct) ? [`${pct(p.riesgo_pct, 2)} de la cuenta`, p.recortada ? h("span", {clase: "tenue"}, " · recortado: el margen no cabía") : ""] : "—"],
      ["Margen aislado", `${usd(p.margen_usd)} (al abrir ${usd(p.margen0)})`],
      ["Stop", `${precio(p.stop)} · a ${pct(p.dist_stop_pct, 2)}`],
      ["Liquidación", hay(p.liq) ? [`${precio(p.liq)} · a ${pct(p.dist_liq_pct, 2)}`, p.liq_antes_que_stop ? h("strong", {clase: "agr-liq-txt"}, " · ANTES que el stop") : ""] : "—"],
      ["Objetivos tocados", `${p.toc} de ${p.objetivos.length}`],
      ["Ya realizado", resultado(p.pnl_realizado_usd, 3, " $")], ["Sin realizar", resultado(p.upnl_usd, 3, " $")],
      ["Funding (en el margen)", resultado(p.funding_usd, 4, " $")],
    ]));
}

function abierta(s) {
  const [ladoTxt, ladoCls] = LADO[String(s.lado)] || ["?", null];
  const ref = s.agresiva || s.gemela;
  return h("article", {clase: "agr-pos"},
    h("header", {clase: "agr-pos-cab"}, h("strong", {}, s.coin), chip(ladoTxt, ladoCls, {punto: false}), chip(nombreRegla(s.regla), "info", {punto: false}),
      chip(`${num(s.horas, 1)} h`, null), chip(`stop ${pct(s.stop_pct, 2)}`, null, {titulo: "Distancia del stop al abrir"}),
      chip(`máx. ${s.apal_max_mercado}× en esta moneda`, null)),
    graficoSenal(s),
    ref ? escalera(s, ref) : null,
    h("div", {clase: "agr-piernas"}, pierna("Agresiva", s.agresiva, s.sin_agresiva), pierna("Gemela", s.gemela, s.sin_gemela)));
}

function abiertas(d) {
  const lis = d.abiertas || [];
  return seccion(titulo("Señales abiertas", "Cómo leer una señal abierta",
    "La línea muestra los niveles de la señal: liquidación (rojo), stop, entrada, el precio de ahora (marcador) y los cinco objetivos.",
    "En cada objetivo se cierra un 20 % (redondeado a lo que admite la moneda; si no llega a 10 $ se junta con el siguiente); al tocar el primero el stop pasa a la entrada.",
    "Si la liquidación queda antes que el stop, se avisa: llegar ahí cierra todo a mercado y se pierde casi todo el margen (Hyperliquid devuelve lo que sobre; si el precio salta, nada).",
    "Stop y liquidación se miran como en Hyperliquid, con el precio de marca: tienen que tocarlos la vela de Hyperliquid y la de Binance del mismo minuto. Una mecha solo de Hyperliquid no los salta."),
  lis.length ? lis.map(abierta) : vacio(`Ninguna abierta. Se miran ${(d.universo || []).length || "las"} monedas con más volumen al cerrar cada vela de 15 min.`));
}

// ---------------------------------------------------------------- cerradas
// Fase 3: cada cierre es una TIRA desplegable (no una tabla de 12 columnas): arriba lo esencial (moneda, lado, regla,
// salida, objetivos tocados y resultado de las dos piernas) y, al abrirla, la hoja completa de cada pierna.
const duracionMs = (a, b) => {
  if (!hay(a) || !hay(b)) return "—";
  const m = (b - a) / 60000;
  return m < 90 ? `${num(m, 0)} min` : m < 48 * 60 ? `${num(m / 60, 1)} h` : `${num(m / 1440, 1)} d`;
};

function hojaPierna(nombre, p, motivo, x) {
  if (!p) return ticket(nombre, [["Estado", h("span", {clase: "tenue"}, motivo || "no se abrió")]], {clase: "agr-hoja"});
  return ticket(h("span", {}, h("strong", {}, nombre), " ", chip(`${p.apal}×`, p.apal >= 10 ? "mal" : "info", {punto: false})), [
    ["Resultado", resultado(p.pnl_usd, 2, " $"), hay(p.r) ? `${conSigno(p.r, 2)} R` : null],
    ["% de la cuenta", hay(p.pct_cuenta) ? conSigno(p.pct_cuenta, 2, " %") : null],
    ["Riesgo hasta el stop", hay(p.riesgo_pct) ? pct(p.riesgo_pct, 2) : null],
    ["Entrada → salida", `${precio(p.entrada)} → ${precio(p.salida_px)}`],
    ["Cómo salió", salida(p)],
    ["Objetivos tocados", [pips(p.objetivos_tocados, 5, "objetivos: "), ` ${p.objetivos_tocados ?? 0} de 5`]],
    ["Margen aislado", usd(p.margen_usd)],
    ["Liquidación", hay(p.liq) ? precio(p.liq) : null],
    ["Comisiones", usd(p.comisiones_usd)],
    ["Funding", resultado(p.funding_usd, 4, " $")],
    ["Duración", duracionMs(x.abierta_ms, p.cerrada_ms ?? x.cerrada_ms)],
  ], {clase: "agr-hoja"});
}

function tiraCerrada(x) {
  const a = x.agresiva, g = x.gemela, ref = a || g || {};
  const [ladoTxt] = LADO[String(x.lado)] || ["?"];
  const r = a?.r;
  return h("details", {"data-clave": `op-${x.id ?? `${x.coin}-${x.abierta_ms}`}`, clase: ["agr-tira-op", (a?.pnl_usd ?? g?.pnl_usd ?? 0) >= 0 ? "gana" : "pierde"]},
    h("summary", {},
      h("span", {clase: ["agr-op-lado", x.lado === 1 ? "largo" : "corto"], "aria-hidden": "true"}, x.lado === 1 ? "▲" : "▼"),
      h("span", {clase: "agr-op-id"}, h("strong", {}, x.coin), h("small", {}, `${ladoTxt} · ${nombreRegla(x.regla)} · ${fechaMs(x.abierta_ms)}`)),
      h("span", {clase: "agr-op-salida"}, h("small", {}, salida(ref)), pips(ref.objetivos_tocados, 5, "objetivos tocados: ")),
      h("span", {clase: "agr-op-r"}, barraR(r), h("small", {clase: "num"}, hay(r) ? `${conSigno(r, 2)} R` : "—")),
      h("span", {clase: "agr-op-pnl"}, a ? resultado(a.pnl_usd, 2, " $") : h("span", {clase: "tenue"}, "sin agresiva"),
        h("small", {}, a ? `${conSigno(a.pct_cuenta, 2, " %")} de la cuenta` : ""))),
    h("div", {clase: "agr-tira-cuerpo"},
      h("p", {clase: "muy-tenue"}, `Señal a ${precio(x.precio_senal)} · stop a ${pct(x.stop_pct, 2)} · máx. ${x.apal_max_mercado ?? "—"}× en esta moneda · etapa ${x.etapa ?? 1}`),
      h("div", {clase: "agr-hojas"}, hojaPierna("Agresiva", a, x.sin_agresiva, x), hojaPierna("Gemela (control)", g, x.sin_gemela, x))));
}

function cerradas(d) {
  const lis = d.cerradas || [];
  const ultimas = lis.slice(0, 30).reverse();
  return [
    seccion(titulo("Últimos 30 cierres", "Cómo leer las columnas", "Cada pilar es un cierre de la cuenta agresiva, en R (resultado / lo que arriesgaba hasta el stop), del más antiguo al más reciente.",
      "Un pilar vacío es una señal que la cuenta no abrió (solo la abrió la gemela)."),
    ultimas.length ? columnas(ultimas.map((x) => ({etq: x.coin, v: x.agresiva?.r ?? null, titulo: `${x.coin} ${fechaMs(x.abierta_ms)}: ${conSigno(x.agresiva?.r, 2)} R`})),
      {formato: (v) => conSigno(v, 1), etiqueta: "R de los últimos cierres", clase: "agr-columnas"}) : vacio("Aún no se ha cerrado ninguna señal.")),
    seccion(titulo("Cerradas", "Operaciones cerradas", "Cada tira es una señal: arriba, la salida, los objetivos tocados, la R y el resultado de las dos piernas.",
      "Ábrela para ver la hoja completa de cada pierna: entrada y salida, riesgo, margen, liquidación, comisiones, funding y duración.",
      "«% cuenta» es lo que ganó o perdió esa pierna respecto a lo que valía su cuenta al abrir."),
    lis.length ? h("div", {clase: "agr-tiras"}, lis.map(tiraCerrada)) : vacio("Aún no se ha cerrado ninguna señal."),
    lis.length >= 100 ? h("p", {clase: "muy-tenue"}, "Se muestran las 100 más recientes; el registro completo está en registro/agresiva.jsonl.") : null)];
}

// ---------------------------------------------------------------- por regla
function filaRegla(nombre, r) {
  const a = r.agresiva || {}, g = r.gemela || {};
  return {nombre, n: g.n || 0, g, a};
}

function porRegla(d) {
  const filas = Object.values(d.resumen?.por_regla || {}).map((r) => filaRegla(r.nombre, r));
  const barras = barrasDiv(filas.map((x) => ({etq: x.nombre, sub: `${x.n} cerradas${x.n && x.n < 30 ? " · pocos casos" : ""}`,
    v: x.a.n ? x.a.r_media : null, nota: x.a.n ? `acierto ${pct(x.a.acierto_pct)} · ${x.a.n} en la cuenta` : null})), {formato: (v) => `${conSigno(v, 3)} R`, etiqueta: "R medio por regla (cuenta agresiva)"});
  return seccion(titulo("Por regla de entrada", "Cada regla, por separado",
    "Ruptura con volumen: cierre por encima del máximo (o debajo del mínimo) de las 20 velas previas con volumen alto y la media de 50 a favor. Desde las reglas v5 (01/12) es la única que opera, solo en largo y con stop ≥ 2 %.",
    "Retroceso a la media: en tendencia, la vela baja hasta la media de 20 y cierra por encima (al revés en cortos). Archivada en la v5: se detecta y se anota, no opera.",
    "Las cifras de reglas retiradas (como el giro tras exceso, fuera desde la v4) son de su historia.",
    "Con menos de 30 cerradas por regla no es concluyente; lo serio empieza hacia las 100."),
  barras,
  tabla([
    {t: "Regla", v: (x) => h("strong", {}, x.nombre)},
    {t: "Cerradas", v: (x) => num(x.n, 0), der: true},
    {t: "Acierto", v: (x) => (x.n ? pct(x.g.acierto_pct) : "—"), der: true},
    {t: "R medio (gemela)", v: (x) => (x.n ? conSigno(x.g.r_media, 3) : "—"), der: true},
    {t: "Gemela $", v: (x) => (x.n ? resultado(x.g.pnl_usd, 2, " $") : "—"), der: true},
    {t: "Agresiva $", v: (x) => (x.a.n ? resultado(x.a.pnl_usd, 2, " $") : "—"), der: true},
    {t: "Liquidaciones", v: (x) => num(x.a.liquidaciones || 0, 0), der: true},
    {t: "Veredicto", v: (x) => (x.n < 30 ? chip("pocos casos", "aviso") : x.g.r_media > 0 ? chip("positiva", "ok") : chip("negativa", "mal"))},
  ], filas, {vacioTexto: "Sin reglas activas."}));
}

// ---------------------------------------------------------------- sombra (fase 3 del rediseño)
// Lo que la agresiva mide SIN operar: las piernas de REFERENCIA (A-03, decisión de Roberto del 02/12/2026). Por cada señal
// de la regla base (ruptura de 15 min, en los dos lados y con cualquier stop) se abre una pierna ficticia de 1 000 $ a 1×
// y se sigue con las mismas salidas; su resultado en R dice si los filtros de la versión actual quitan lo que pierde.
// Las señales descartadas (regla archivada, lado excluido, stop corto, sin hueco) se cuentan; las que no son de la regla
// base NO tienen resultado: no se siguen.
const FILTRO = {"lado excluido": "lado excluido (cortos)", "stop corto": "stop demasiado corto", "regla apagada": "regla apagada"};

/** F2-06 (A1-G-107): la señal que se opera frente a dos controles que solo miden (lado contrario y moneda al azar, mismo
 * stop y salidas, 1×). Emparejado por señal, con el IC90 de la diferencia por días. */
function controlesSenal(c) {
  const tit = titulo("¿Aporta la señal?", "Controles de la señal",
    "Por cada señal que la versión actual opera se abren, sin dinero, dos piernas de control con el mismo stop y las mismas salidas: el lado contrario en la misma moneda y el mismo lado en otra moneda elegida al azar.",
    "Si la señal no les gana con claridad, no aporta ni dirección ni elección de moneda. Con menos de 30 días distintos no es concluyente.");
  if (!c || !c.senal?.n) return seccion(tit, vacio("Aún no hay controles cerrados: empiezan a medirse con la versión 6 de la cuenta."));
  const fila = (etq, x, dif) => {
    const ic = (dif || {}).ic_dias;
    return [etq, x?.n ? `${conSigno(x.r_media, 3)} R en ${num(x.n, 0)}` : "—",
      dif?.n ? `${conSigno(dif.r_media, 3)} R` + (ic ? ` (IC90 ${conSigno(ic.inferior, 3)} a ${conSigno(ic.superior, 3)}` +
        `${ic.concluyente ? "" : ", no concluyente"})` : "") : "—"];
  };
  return seccion(tit, tabla([{t: "", v: (f) => h("strong", {}, f[0])}, {t: "R medio", v: (f) => f[1], der: true},
    {t: "La señal le saca", v: (f) => f[2], der: true}],
  [fila("La señal (lo que se opera)", c.senal, null), fila("Lado contrario", c.contrario, c.senal_menos_contrario),
    fila("Moneda al azar", c.azar, c.senal_menos_azar)]));
}

function sombra(d) {
  const s = d.sombra || {};
  const g = s.grupos || {};
  const filas = [
    {etq: "Lo que opera", sub: `pasa los filtros · ${g.pasa?.n || 0} cierres`, v: g.pasa?.n ? g.pasa.r_media : null,
      nota: g.pasa?.n ? `acierto ${pct(g.pasa.acierto_pct)}${hay(g.pasa.t) ? ` · t ${num(g.pasa.t, 1)}` : ""}` : null},
    {etq: "Lo que quitan los filtros", sub: `${g.filtradas?.n || 0} cierres`, v: g.filtradas?.n ? g.filtradas.r_media : null,
      nota: g.filtradas?.n ? `acierto ${pct(g.filtradas.acierto_pct)}${hay(g.filtradas.t) ? ` · t ${num(g.filtradas.t, 1)}` : ""}` : null},
    ...Object.entries(s.por_filtro || {}).map(([k, x]) => ({etq: `· ${FILTRO[k] || k}`, sub: `${x.n} cierres`, v: x.r_media,
      nota: `acierto ${pct(x.acierto_pct)}`})),
  ];
  const lados = Object.entries(s.por_lado || {}).map(([l, x]) => ({etq: l === "1" ? "Largos" : "Cortos", sub: `${x.n || 0} cierres`, v: x.n ? x.r_media : null}));
  const nuevo = !s.motor_mide_referencias;
  return [
    seccion(titulo("Qué se mide en sombra", "Sombra de la cuenta agresiva",
      "Cada señal de la regla base (ruptura de 15 min) se sigue SIN dinero: una pierna ficticia de 1 000 $ a 1× con el mismo stop, los mismos objetivos y el mismo cierre a 48 h.",
      "Se sigue en los dos lados y con cualquier stop, aunque los filtros de la versión actual la quiten. Así se ve si los filtros aciertan.",
      "Las señales de otras reglas (retroceso, archivado) no se siguen: solo se cuentan.",
      "Todo es hipotético: no paga comisiones de la cuenta, no ocupa huecos ni margen y no decide nada."),
    nuevo ? h("p", {clase: "aviso"}, "El motor de la agresiva que está en marcha arrancó antes de P13-F (02/12) y todavía no mide las referencias. "
      + "Empezarán a aparecer cuando se reinicie ese proceso (python -m agresiva.motor); hasta entonces aquí solo se ven las señales descartadas.") : null,
    h("div", {clase: "agr-tira", role: "list", "aria-label": "Resumen de la sombra"},
      [["En el agua", num(s.n_referencias_abiertas || 0, 0), "referencias abiertas"],
        ["Cerradas", num(s.n_referencias_cerradas || 0, 0), s.sin_resultado ? `${s.sin_resultado} sin datos` : "con resultado en R"],
        ["R medio", s.total?.n ? conSigno(s.total.r_media, 3) : "—", s.total?.n ? `acierto ${pct(s.total.acierto_pct)}` : "sin cierres"],
        ["Descartadas", num(s.n_descartes || 0, 0), "señales no abiertas"]]
        .map(([k, v, pie]) => h("div", {role: "listitem"}, h("span", {}, k), h("b", {clase: "num"}, v), h("small", {}, pie))))),
    controlesSenal(d.controles),
    seccion(titulo("Ventas (cortos) en sombra", "Por qué se miden las ventas",
      "Desde la v4 la cuenta no abre cortos de ruptura (lado excluido). La regla base los sigue igual, sin dinero, para tener evidencia de las ventas que no se operan.",
      "Si los cortos empezaran a ganar con claridad (muestra suficiente y t alto), sería motivo para revisar el filtro; hoy solo se miden."),
    (() => {
      const c = (s.por_lado || {})["-1"] || {};
      const abiertos = (s.referencias_abiertas || []).filter((x) => x.lado === -1).length;
      return h("div", {clase: "agr-tira", role: "list", "aria-label": "Ventas en sombra"},
        [["Ventas abiertas", num(abiertos, 0), "en el agua ahora"], ["Ventas cerradas", num(c.n || 0, 0), "con resultado en R"],
          ["R medio de las ventas", c.n ? conSigno(c.r_media, 3) : "—", c.n ? `acierto ${pct(c.acierto_pct)}${hay(c.t) ? ` · t ${num(c.t, 1)}` : ""}` : "sin cierres todavía"],
          ["Veredicto", c.n >= 30 ? (c.r_media > 0 ? "ganan" : "pierden") : "pocos casos", c.n >= 30 ? "con 30 o más cierres" : `faltan ${Math.max(0, 30 - (c.n || 0))} para leer algo`]]
          .map(([k, v, pie]) => h("div", {role: "listitem"}, h("span", {}, k), h("b", {clase: "num"}, v), h("small", {}, pie))));
    })()),
    seccion(titulo("¿Aciertan los filtros?", "Cómo leer las barras", "R medio por señal de cada grupo, a 1× y con costes de tomador. A la derecha de la raya, gana; a la izquierda, pierde.",
      "Si «lo que quitan los filtros» pierde más que «lo que opera», los filtros aciertan. Con menos de 30 cierres por grupo no es concluyente."),
    s.total?.n ? [barrasDiv(filas, {formato: (v) => `${conSigno(v, 3)} R`, etiqueta: "R medio en sombra por grupo"}),
      lados.some((x) => hay(x.v)) ? [h("h3", {}, "Por lado"), barrasDiv(lados, {formato: (v) => `${conSigno(v, 3)} R`, etiqueta: "R medio en sombra por lado"})] : null]
      : vacio("Aún no se ha cerrado ninguna referencia: el resultado aparece cuando la primera llegue a su stop, sus objetivos o las 48 h.")),
    seccion("En el agua ahora", (s.referencias_abiertas || []).length
      ? h("div", {clase: "agr-tiras"}, s.referencias_abiertas.map((x) => h("div", {clase: "agr-sombra-fila"},
        h("span", {clase: ["agr-op-lado", x.lado === 1 ? "largo" : "corto"], "aria-hidden": "true"}, x.lado === 1 ? "▲" : "▼"),
        h("span", {clase: "agr-op-id"}, h("strong", {}, x.coin), h("small", {}, `${(LADO[String(x.lado)] || ["?"])[0]} · ${fechaMs(x.t_senal + 900000)}`)),
        h("span", {}, x.pasa_filtros ? chip("la habría operado", "ok") : chip(`filtrada: ${FILTRO[x.filtro] || x.filtro || "—"}`, "hipo")),
        h("span", {clase: "agr-op-salida"}, h("small", {}, `entrada ${precio(x.entrada)} · stop ${precio(x.stop)} (${pct(x.stop_pct, 2)})`), pips(x.toc, (x.objetivos || []).length || 5, "objetivos tocados: ")))))
      : vacio(nuevo ? "Sin referencias: el motor en marcha aún no las mide." : "Ninguna referencia abierta ahora mismo.")),
    seccion("Cerradas en sombra", (s.referencias_cerradas || []).length
      ? h("div", {clase: "agr-tiras"}, s.referencias_cerradas.map((x) => h("div", {clase: ["agr-sombra-fila", hay(x.r) ? (x.r >= 0 ? "gana" : "pierde") : null]},
        h("span", {clase: ["agr-op-lado", x.lado === 1 ? "largo" : "corto"], "aria-hidden": "true"}, x.lado === 1 ? "▲" : "▼"),
        h("span", {clase: "agr-op-id"}, h("strong", {}, x.coin), h("small", {}, `${fechaMs(x.t_senal + 900000)} → ${fechaMs(x.cerrada_ms)}`)),
        h("span", {}, x.pasa_filtros ? chip("la habría operado", "ok") : chip(`filtrada: ${FILTRO[x.filtro] || x.filtro || "—"}`, "hipo")),
        h("span", {clase: "agr-op-r"}, barraR(x.r), h("small", {clase: "num"}, hay(x.r) ? `${conSigno(x.r, 2)} R · ${SALIDA[x.salida] || x.salida || ""}` : "sin datos")))))
      : vacio("Todavía no hay referencias cerradas.")),
    seccion(titulo("Señales descartadas", "Señales que no se abrieron", "Cada señal que la cuenta no abrió, con su motivo. «Sin hueco» = ya había 3 abiertas.",
      "Solo las de la regla base tienen su resultado arriba (referencias); las demás no se siguen."),
    Object.keys(s.descartes_por_motivo || {}).length ? columnas(Object.entries(s.descartes_por_motivo).map(([k, n]) => ({etq: k, v: n})),
      {formato: (v) => num(v, 0), etiqueta: "Señales descartadas por motivo", clase: "agr-columnas neutras", flechas: false}) : null,
    (s.descartes || []).length ? h("details", {clase: "plegable"}, h("summary", {}, `Las ${s.descartes.length} más recientes`),
      h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, s.descartes.map((x) => h("li", {},
        h("strong", {}, x.coin), ` · ${(LADO[String(x.lado)] || ["?"])[0]} · ${nombreRegla(x.regla)} · ${hay(x.t) ? fechaMs(x.t + 900000) : x.ts || ""}: `,
        h("span", {clase: "tenue"}, x.motivo)))))) : vacio("Ninguna señal descartada.")),
  ];
}

// ---------------------------------------------------------------- historia (prueba atrás)
function mc(m, etq) {
  if (!m) return h("p", {clase: "tenue"}, `${etq}: sin operaciones suficientes.`);
  return h("div", {clase: "agr-mc"}, h("h3", {}, etq), listaDef([
    ["Probabilidad de quebrar", h("strong", {clase: m.prob_quiebra_pct >= 20 ? "agr-liq-txt" : null}, pct(m.prob_quiebra_pct, 1))],
    [`${m.unidad === "días" ? "Días" : "Operaciones"} hasta quebrar (mediana)`, (() => {
      const v = m.mediana_pasos_hasta_quiebra ?? m.mediana_operaciones_hasta_quiebra;
      return hay(v) ? num(v, 0) : "no quiebra";
    })()],
    ["Probabilidad de acabar perdiendo", pct(m.prob_acabar_perdiendo_pct, 1)],
    ["Final típico (mediana)", `${num(m.final_mediana_x, 2)} × la cuenta`],
    ["Final malo / bueno (10 % / 90 %)", `${num(m.final_p10_x, 2)} × / ${num(m.final_p90_x, 2)} ×`],
    ["Peor caída típica", pct(m.caida_max_mediana_pct, 1)],
  ]), h("p", {clase: "muy-tenue"}, m.unidad === "días"
    ? `${num(m.corridas, 0)} secuencias de ${m.pasos_por_corrida} días sorteados de los reales de la prueba (cada día con todas sus operaciones: así se respeta que suelen ir juntas).`
    : `${num(m.corridas, 0)} secuencias de ${m.operaciones_por_corrida} operaciones sorteadas de las reales de la prueba.`));
}

function historia(d) {
  const x = d.historia;
  if (!x) return seccion("Prueba con historia", vacio("Aún no se ha pasado. Se lanza con: python -m agresiva.historia"));
  const t = x.total || {}, a = t.agresiva || {}, g = t.gemela || {};
  const filas = Object.values(x.por_regla || {}).map((r) => filaRegla(r.nombre, r));
  return [
    seccion(titulo("Prueba con historia", "Qué es esta prueba",
      `Las mismas reglas y la misma cuenta sobre ${x.dias} días de velas de 15 min de Binance (${x.desde} a ${x.hasta}). ${x.universo_diario ? `Cada día se operan las ${x.universo_diario} monedas de más volumen de los 7 días anteriores (${x.monedas.length} distintas en total).` : `${x.monedas.length} monedas.`}`,
      `Limitaciones: ${x.limitaciones.join("; ")}.`),
    h("section", {clase: "embudo kpis"},
      kpi("Operaciones", num(x.operaciones, 0), `${num(x.senales, 0)} señales · ${num(x.sin_hueco, 0)} sin hueco`),
      kpi("Gemela", resultado(g.pnl_usd, 2, " $"), `R medio ${num(g.r_media, 3)} · acierto ${pct(g.acierto_pct)}`),
      kpi("Agresiva", resultado(a.pnl_usd, 2, " $"), `riesgo medio ${pct(a.riesgo_pct_media, 1)} · ${num(a.liquidaciones || 0, 0)} liquidaciones · ${num(a.stops || 0, 0)} stops`, a.pnl_usd < 0 ? "agr-mal" : null),
      kpi("Quiebras", num(x.quiebras, 0), x.quiebras ? `etapas de ${(x.dias_por_etapa_quebrada || []).map((v) => num(v, 1)).join(", ")} días` : "no quebró", x.quiebras ? "agr-mal" : null)),
    h("p", {clase: "muy-tenue"}, `Generada ${x.generado} · fuente: ${x.fuente}`)),
    seccion("Por regla (historia)", tabla([
      {t: "Regla", v: (r) => h("strong", {}, r.nombre)}, {t: "Cerradas", v: (r) => num(r.n, 0), der: true},
      {t: "Acierto", v: (r) => pct(r.g.acierto_pct), der: true}, {t: "R medio", v: (r) => conSigno(r.g.r_media, 3), der: true},
      {t: "Gemela $", v: (r) => resultado(r.g.pnl_usd, 2, " $"), der: true}, {t: "Agresiva $", v: (r) => resultado(r.a.pnl_usd, 2, " $"), der: true},
      {t: "Liquidaciones", v: (r) => num(r.a.liquidaciones || 0, 0), der: true},
    ], filas)),
    seccion(titulo("Simulación de ruina", "Qué es la simulación de ruina",
      "Se sortean al azar, con reposición, los días reales de la prueba (lo que ganó o perdió la cuenta cada día, en %) y se encadenan miles de veces.",
      "Da una idea de lo probable que es quebrar si el futuro se parece a la prueba. No es una promesa: si el mercado cambia, cambia todo."),
    h("div", {clase: "agr-mcs"}, mc(x.monte_carlo?.agresiva, "Cuenta agresiva"), mc(x.monte_carlo?.gemela, "Gemela (tamaño normal)"))),
    variantesHistoria(x, d.historia_variantes || {}),
  ];
}

// F2-06 (A1-G-106 y A1-G-110): la misma prueba con el universo elegido por el volumen de Hyperliquid (como en vivo) y sin
// el techo del stop. Cada una sale de su propio comando; aquí solo se ponen juntas.
const VARIANTES = {base: "Principal", hl: "Universo por volumen de Hyperliquid", sin_techo: "Sin techo de stop",
  hl_sin_techo: "Hyperliquid y sin techo de stop"};
const COMANDO = {hl: "--universo hl", sin_techo: "--sin-techo-stop", hl_sin_techo: "--universo hl --sin-techo-stop"};

function variantesHistoria(base, variantes) {
  const filas = [{clave: "base", x: base}, ...Object.keys(COMANDO).map((k) => ({clave: k, x: variantes[k]}))];
  return seccion(titulo("Variantes de la prueba", "Por qué hay variantes",
    "La principal elige cada día las monedas por el volumen de Binance; en vivo se eligen por el de Hyperliquid con un mínimo de volumen. La variante sin techo deja el stop a 1,5 × ATR aunque pase del 3 %.",
    "Cada variante se lanza aparte (python -m agresiva.historia con la opción de la tabla). Mientras no se lance, sale «sin pasar»."),
  tabla([
    {t: "Variante", v: (f) => h("strong", {}, VARIANTES[f.clave])},
    {t: "Universo", v: (f) => (f.x ? (f.x.fuente_universo === "hl" ? "Hyperliquid" : f.x.fuente_universo === "binance" ? "Binance" : (f.x.fuente_universo || "Binance")) : "—")},
    {t: "Operaciones", v: (f) => (f.x ? num(f.x.operaciones, 0) : h("span", {clase: "muy-tenue"}, `sin pasar (${COMANDO[f.clave]})`)), der: true},
    {t: "R medio (gemela)", v: (f) => (f.x ? conSigno(f.x.total?.gemela?.r_media, 3) : "—"), der: true},
    {t: "Agresiva $", v: (f) => (f.x ? resultado(f.x.total?.agresiva?.pnl_usd, 2, " $") : "—"), der: true},
    {t: "Quiebras", v: (f) => (f.x ? num(f.x.quiebras, 0) : "—"), der: true},
    {t: "Periodo", v: (f) => (f.x ? `${f.x.desde} a ${f.x.hasta}` : "—")},
  ], filas));
}

// F2-06 (A1-G-109): cada versión de reglas con su fecha de registro, juzgada SOLO con lo que se abrió después.
function porVersion(d) {
  const filas = (d.por_version || []).slice().reverse();
  if (!filas.length) return null;
  return seccion(titulo("Por versión de reglas", "Cada versión, solo con datos posteriores",
    "Las reglas se cambiaron mirando resultados pasados. Para no premiar a una versión con lo mismo que sirvió para elegirla, cada una se mide solo con las operaciones que se abrieron después de registrarla y antes de la siguiente.",
    "Con menos de 30 operaciones no se puede concluir nada. Una cuenta antigua no tiene fecha de registro para su primera versión: sale marcada."),
  tabla([
    {t: "Versión", v: (f) => h("strong", {}, `v${f.version}`)},
    {t: "Registrada", v: (f) => (f.sin_registro ? "sin fecha de registro" : fecha(f.registrada))},
    {t: "Hasta", v: (f) => (hay(f.hasta) ? fecha(f.hasta) : "vigente")},
    {t: "Cerradas", v: (f) => num(f.gemela?.n || 0, 0), der: true},
    {t: "R medio (gemela)", v: (f) => (f.gemela?.n ? conSigno(f.gemela.r_media, 3) : "—"), der: true},
    {t: "Agresiva $", v: (f) => (f.agresiva?.n ? resultado(f.agresiva.pnl_usd, 2, " $") : "—"), der: true},
    {t: "Lectura", v: (f) => ((f.gemela?.n || 0) < 30 ? "pocos casos" : "")},
  ], filas));
}

// ---------------------------------------------------------------- reglas del juego
function juego(d) {
  const c = d.criterios || {};
  return [
    seccion("Reglas del juego", listaDef([
      ["Cuenta", `${usd(c.cuenta_inicial_usd, 0)} ficticios, aparte de todo lo demás`],
      ["Velas", "15 min (las de 5 min se comen en comisiones)"],
      // F1-07 (A3-U-010): «hasta» N: hoy pueden ser menos las que pasan el mínimo de volumen.
      ["Monedas", `hasta ${c.universo_n} de más volumen en Hyperliquid con un mínimo de ${num(c.volumen_min_usd / 1e6, 0)} M$ al día; hoy ${(d.universo || []).length}: ${(d.universo || []).join(", ") || "—"}`],
      ["Agresiva", `riesgo fijo del ${c.riesgo_pct} % de la cuenta hasta el stop (con comisiones). El apalancamiento (${c.apalancamiento}×, recortado al máximo de cada moneda y a sus tramos) solo decide el margen aislado: como mucho ${c.margen_max_pct} % por operación y ${c.margen_total_max_pct} % en total; si no cabe, se arriesga menos. Máx. ${c.max_abiertas} abiertas.`],
      ["Órdenes", `mínimo ${usd(c.min_orden_usd, 0)} por orden, como en Hyperliquid; cantidades redondeadas a lo que admite cada moneda`],
      ["Reglas de entrada", (c.reglas || []).map(nombreRegla).join(" · ")],
      Object.keys(c.reglas_archivadas || {}).length ? ["Reglas archivadas (no se operan)",
        Object.entries(c.reglas_archivadas).map(([r, m]) => `${nombreRegla(r)}: ${m}`).join(" · ")] : null,
      ["Stop", `${c.stop_atr} × ATR(14), entre ${c.stop_min_pct} % y ${c.stop_max_pct} %`],
      ["Objetivos", `${(c.objetivos_r || []).join(" / ")} veces la distancia del stop; 20 % en cada uno; stop a la entrada tras el primero`],
      ["Cierre por tiempo", `${c.horas_max} h`],
      ["Liquidación", "si llega antes que el stop, se cierra todo contra el libro y se conserva el margen que sobre (como en Hyperliquid); si el precio salta por debajo de 2/3 del mantenimiento, rescate: se pierde todo el margen"],
      ["Disparo", "stop y liquidación con precio de marca aproximado: los tienen que tocar la vela de 1 min de Hyperliquid y la de Binance del mismo minuto"],
      ["Gemela", `misma señal con riesgo del ${c.gemela_riesgo_pct} % hasta el stop, hasta ${c.gemela_apal_max}×`],
      ["Costes", `comisión ${c.comision_taker_pct} % a mercado y ${c.comision_maker_pct} % en objetivos; deslizamiento ${c.desliz_pct} % en stops; funding real pagado cada hora (dentro del margen aislado: mueve la liquidación)`],
      ["Frenos", `pausa ${c.pausa_freno_h} h al perder ${c.freno_caida_pct} %; sin entradas el resto del día al perder ${c.freno_diario_pct} % en el día; quiebra por debajo del ${c.quiebra_pct} %`],
      ["Real", "imposible: no hay código de órdenes y el motor se para si el bot no está en simulado"],
    ])),
    (d.cambios_reglas || []).length ? seccion("Cambios de reglas", h("ul", {clase: "lista-simple"},
      d.cambios_reglas.map((x) => h("li", {}, h("strong", {}, fecha(x.ts)), ` · ${x.texto}`)))) : null,
    porVersion(d),
    seccion("Últimas señales", tabla([
      {t: "Cuándo", v: (x) => fechaMs(x.t + 900000)}, {t: "Moneda", v: (x) => h("strong", {}, x.coin)},
      {t: "Lado", v: (x) => (LADO[String(x.lado)] || ["?"])[0]}, {t: "Regla", v: (x) => nombreRegla(x.regla)},
      {t: "Precio", v: (x) => precio(x.precio), der: true},
    ], d.ultimas_senales || [], {vacioTexto: "Sin señales desde que arrancó el motor."}),
    (d.descartadas || []).length ? h("details", {clase: "plegable"}, h("summary", {}, "Señales que no se abrieron"),
      h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, d.descartadas.map((x) => h("li", {}, `${x.coin} · ${nombreRegla(x.regla)}: ${x.motivo}`))))) : null),
    (d.reinicios || []).length ? seccion("Etapas anteriores", tabla([
      {t: "Etapa", v: (x) => num(x.etapa, 0)}, {t: "Desde", v: (x) => fecha(x.inicio)}, {t: "Hasta", v: (x) => fecha(x.fin)},
      {t: "Días", v: (x) => num((x.fin - x.inicio) / 86400, 1), der: true}, {t: "Final", v: (x) => usd(x.final_usd), der: true},
      {t: "Cómo acabó", v: (x) => x.estado_final}, {t: "Peor caída", v: (x) => pct(x.caida_max_pct), der: true},
    ], d.reinicios)) : null,
    (d.alertas || []).length ? seccion("Avisos del motor", h("ul", {clase: "lista-simple"}, d.alertas.map((x) => h("li", {}, `${fecha(x.ts)} · ${x.mensaje}`)))) : null,
  ];
}

// ---------------------------------------------------------------- montaje
function pintar() {
  if (!raiz) return;
  const d = datos;
  if (!d || !d.ts) {
    reemplazar(raiz, h("h1", {}, "Cuenta agresiva"), vacio("El motor de la cuenta agresiva aún no ha escrito nada. Arranca con INICIAR.bat o con: python -m agresiva.motor"));
    return;
  }
  reemplazar(raiz, h("div", {clase: "agresiva"}, selectorCuenta("agresiva"), cabecera(d), kpis(d),
    pestanasVista("agresiva", [
      ["resumen", "Resumen", () => [seccion("Evolución", h("div", {clase: "agr-curvas una"}, curva(d, 1, "Cuenta agresiva"))), frenos(d),
        h("details", {clase: "plegable"}, h("summary", {}, "Control del apalancamiento (gemela, ya no es la comparación)"),
          h("div", {clase: "cuerpo"}, h("p", {clase: "muy-tenue"}, "La gemela recibe las mismas señales con riesgo normal. Desde el 02/12/2026 la comparación oficial es la regla base sin filtros (arriba); la gemela solo dice cuánto suma o resta el apalancamiento."),
            curva(d, 2, "Gemela"), comparativa(d)))]],
      ["abiertas", `Abiertas (${(d.abiertas || []).length})`, () => abiertas(d)],
      ["cerradas", "Cerradas", () => cerradas(d)],
      ["reglas", "Por regla", () => porRegla(d)],
      ["sombra", `Sombra (${d.sombra?.n_referencias_abiertas ?? 0})`, () => sombra(d)],
      ["historia", "Prueba con historia", () => historia(d)],
      ["tmi", "Mathematical Indicator", () => h("p", {}, h("a", {href: "#/tmi"}, "Abrir la cuenta TMI independiente →"))],
      ["juego", "Reglas del juego", () => juego(d)],
    ], "Secciones de la cuenta agresiva"),
    h("p", {clase: "muy-tenue"}, "Dinero ficticio con precios reales. Con menos de 30 cierres por regla nada es concluyente. Este experimento no decide nada del bot de ballenas ni puede pasar a real.")));
}

async function cargar() {
  datos = await obtener("/api/agresiva");
  cargado = Date.now();
}

export const vista = {
  async entrar(el, arg) {
    raiz = el;
    if (["abiertas", "cerradas", "juego"].includes(arg)) elegirPestana("agresiva", arg);
    reemplazar(el, h("p", {clase: "cargando"}, "Cargando la cuenta agresiva…"));
    try {
      await cargar();
    } catch (e) {
      reemplazar(el, errorCarga(`No se pudo leer la cuenta agresiva: ${e.message}`));
      return;
    }
    pintar();
  },
  async actualizar() {        // el sondeo general llega cada pocos segundos: aquí cada 15 s con señales abiertas, si no cada 30 s
    if (!raiz || Date.now() - cargado < ((datos?.abiertas || []).length ? 15000 : 30000)) return;
    try { await cargar(); } catch { return; }
    const activo = document.activeElement;
    if (raiz && !(activo && raiz.contains(activo) && activo.tagName === "SUMMARY")) pintar();
  },
  salir() { raiz = null; },
};
