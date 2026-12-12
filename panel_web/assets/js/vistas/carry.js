// CARRY de funding (19/11/2026): pestaña de «Estrategias». Muestra lo que hace el motor simulado (carry/motor.py, proceso
// aparte): las dos patas de cada posición con el funding cobrado, el radar de funding por moneda frente al listón, y los
// cierres. Dinero ficticio con precios y funding reales. Sin «rentable»: con menos de 30 cierres nada es concluyente.

import {obtener} from "../api.js";
import {cifraViva} from "../anim.js";
import {chip, errorCarga, h, listaDef, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {fecha, num, resultado} from "../formato.js";
import {titulo} from "../info.js";
import {explicacion} from "./explicaciones.js";
import {columnas, ticket} from "../componentes.js";

function queEs() {
  const x = explicacion("carry");
  return h("section", {clase: "explica", "aria-label": "Qué es el carry"}, h("p", {clase: "explica-resumen"}, x.resumen),
    h("div", {clase: "explica-rejilla"},
      [["Qué hace", x.hace], ["Cómo funciona", x.como], ["Qué persigue", x.persigue]].map(([e, t], k) =>
        h("div", {clase: "explica-bloque", estilo: {"--k": String(k)}}, h("div", {clase: "explica-etq"}, e), h("p", {}, t)))));
}

function pata(etq, linea, detalle, clase) {
  return h("div", {clase: ["carry-pata", clase]}, h("div", {clase: "carry-pata-etq"}, etq), h("div", {clase: "carry-pata-linea"}, linea),
    h("div", {clase: "carry-pata-det"}, detalle));
}

function posicion(p) {
  const neto = p.neto_estimado_usd;
  return h("article", {clase: ["carry-pos", p.congelada ? "congelada" : null]},
    h("header", {clase: "carry-pos-cab"}, h("strong", {}, p.coin), chip(`${num(p.horas, 1)} h abierta`),
      p.funding_anual_actual_pct != null ? chip(`funding ${num(p.funding_anual_actual_pct, 1)} %/año`, "info") : null,
      p.congelada ? chip("DESEQUILIBRIO: revisar", "mal") : null),
    h("div", {clase: "carry-patas"},
      pata("Corto en perpetuo", `${num(p.sz, 5)} ${p.coin}`, `entró a ${num(p.entrada_perp, 2)} $ · marca ${num(p.marca_perp, 2)} $`, "corto"),
      h("div", {clase: "carry-flujo", "aria-hidden": "true"}, [0, 1, 2, 3].map((k) => h("i", {estilo: {"--k": String(k)}})),
        h("span", {}, `+${num(p.funding_usd, 4)} $`)),
      pata("Largo al contado", `${num(p.sz, 5)} ${p.coin}`, `entró a ${num(p.entrada_spot, 2)} $ · ahora ${num(p.precio_spot, 2)} $`, "largo")),
    ticket(null, [
      ["Funding cobrado (real)", `${num(p.funding_usd, 4)} $`],
      ["Base (diferencia entre patas)", [resultado(p.base_usd, 4, " $"), p.base_pct != null ? ` · ${num(p.base_pct, 3)} %` : ""]],
      ["Comisiones de apertura", `${num(p.comisiones_usd, 4)} $`],
      ["Resultado estimado si cerrara ya", resultado(neto, 4, " $")],
      ["Margen hasta la liquidación del corto", p.distancia_liquidacion_pct != null ? `${num(p.distancia_liquidacion_pct, 1)} % de subida` : "—"],
      ["Capital usado", p.capital_usd ? `${num(p.capital_usd, 2)} $ (contado + margen)` : "—"],
    ], {clase: "carry-hoja"}));
}

function radar(d) {
  const lis = d.radar || [];
  if (!lis.length) return vacio("Aún no hay lectura de funding.");
  // F2-05 (A3-U-024): el listón es el que abre la puerta de verdad (beneficio neto adverso a 72 h > 0, ≈ 124 %/año);
  // el filtro del 20 %/año queda como marca secundaria.
  const liston = listonEfectivo(d);
  const minimo = d.criterios?.funding_min_anual_pct ?? 20;
  const tope = Math.max(liston * 1.15, ...lis.map((r) => r.funding_anual_pct), 10);
  return h("ul", {clase: "carry-radar"}, lis.map((r) => {
    const llega = r.funding_anual_pct >= liston;
    return h("li", {clase: llega ? "llega" : null},
      h("span", {clase: "radar-moneda"}, r.coin),
      h("div", {clase: "radar-barra", title: `${num(r.funding_anual_pct, 1)} %/año de funding; para entrar hace falta ` +
        `≥ ${num(liston, 0)} %/año (filtro previo: ${num(minimo, 0)} %)`},
        h("span", {clase: "radar-relleno", estilo: {width: `${Math.max(0, Math.min(100, r.funding_anual_pct / tope * 100))}%`}}),
        h("i", {clase: "radar-liston secundario", estilo: {left: `${minimo / tope * 100}%`}}),
        h("i", {clase: "radar-liston", estilo: {left: `${Math.min(100, liston / tope * 100)}%`}})),
      h("span", {clase: "radar-valor"}, cifraViva(`carry.${r.coin}`, r.funding_anual_pct, (n) => `${num(n, 1)} %`)),
      h("span", {clase: "radar-motivo"}, (d.descartadas || {})[r.coin] ? "" : llega ? "cumple" : ""));
  }));
}

/** Listón efectivo del carry: el funding anual con el que el escenario adverso a 72 h sale positivo (CRITERIO_NETO).
 * Si el motor aún no lo publica (versión anterior), el filtro del 20 %. */
function listonEfectivo(d) {
  return d.criterios?.funding_minimo_neto_anual_pct ?? d.criterios?.funding_min_anual_pct ?? 20;
}

/** F2-05 (A1-Q-010): veredicto del laboratorio de la MISMA regla que opera esta cuenta (criterio neto y 14 días), con
 * la rentabilidad por día de calendario. */
function laboratorio(d) {
  const lab = d.laboratorio;
  const tituloSec = titulo("Lo que dice el laboratorio", "Lo que dice el laboratorio", "La misma regla que opera esta " +
    "cuenta (criterio neto a 72 h y salida a 14 días), probada con la historia: fuera de muestra y en el holdout.",
    "La rentabilidad es por día de calendario: cuenta también los días sin posición. Usa el contado de Binance como " +
    "referencia, así que es una aproximación.");
  if (!lab) return seccion(tituloSec, vacio("Aparece tras el próximo laboratorio."));
  if (lab.error) return seccion(tituloSec, vacio(`No se pudo calcular en el último laboratorio: ${lab.error}`));
  const fm = lab.fuera_de_muestra || {}, ho = lab.holdout || {};
  const linea = (x) => x.n ? `${num(x.n, 0)} ciclos · ${num(x.rentab_anual_calendario_pct, 2)} %/año por calendario ` +
    `(${num(x.rentab_anual_capital_pct, 1)} %/año por día invertido)` : `ningún ciclo en ${num(x.dias_calendario, 0)} días`;
  const desc = Object.entries(lab.descartes_entrada || {}).map(([k, v]) => `${k}: ${v}`).join(" · ");
  return seccion(tituloSec,
    h("p", {}, chip(lab.estado === "supera" ? "supera" : lab.estado === "no_supera" ? "no supera" : "sin muestra suficiente",
      lab.estado === "supera" ? "ok" : null), " ", h("span", {clase: "tenue"}, lab.motivo || "")),
    listaDef([
      ["Fuera de muestra", linea(fm)],
      ["Holdout", linea(ho)],
      ["Listón de entrada", `${num(lab.criterio?.funding_minimo_neto_anual_pct, 0)} %/año de funding ` +
        `(${lab.criterio?.id || "criterio neto"})`],
      ["Por qué no entraba", desc || "—"],
    ]));
}

/** Estado del hilo del carry dentro del bot (RA-09): si murió, carry_estado.json se queda con la última pasada. */
function chipHilo(hilo) {
  if (!hilo || !hilo.en_bot) return null;
  if (hilo.vivo === false) {
    return chip(`Hilo del carry PARADO dentro del bot${hilo.motivo ? `: ${hilo.motivo}` : ""}`, "mal",
      {titulo: "Lo que ves abajo es la última pasada. Se recupera con un reinicio ordenado del bot (/aplicarconfig)."});
  }
  if (hilo.estado === "fallo" || hilo.estado === "otro_proceso") {
    return chip(`Hilo vivo, pero ${hilo.estado === "fallo" ? "con fallo" : "esperando"}: ${hilo.motivo || ""}`, "aviso",
      {titulo: "Lo reintenta en la siguiente vuelta."});
  }
  return hilo.vivo ? chip("Hilo del carry vivo en el bot", "ok") : null;
}

function cuerpo(d) {
  if (!d || !d.ts) {
    return [queEs(), d && d.hilo ? h("p", {}, chipHilo(d.hilo)) : null,
      // F1-07 (A3-U-010): desde el 29/11 el carry corre en un hilo del bot; el proceso aparte compite por carry.lock.
      vacio("El carry aún no ha escrito nada. Corre dentro del bot (hilo): si el hilo está parado, haz un reinicio ordenado del bot (/aplicarconfig). No lances python -m carry.motor aparte.")];
  }
  const edad = Date.now() / 1000 - d.ts;
  const vivo = d.estado === "activo" && edad < 3 * (d.intervalo_s || 600);
  const cuenta = d.cuenta || {}, res = d.resumen || {};
  const estado = d.estado === "activo"
    ? (vivo ? chip("Motor en marcha", "ok") : chip(`Motor parado desde ${fecha(d.ts)}`, "aviso", {titulo: "Corre dentro del bot: reinicio ordenado (/aplicarconfig). No lances python -m carry.motor aparte."}))
    : chip(`${d.estado}: ${d.motivo || ""}`, "aviso");
  return [
    queEs(),
    h("p", {}, estado, " ", chipHilo(d.hilo), " ", chip("Dinero ficticio · precios y funding reales", null), " ",
      h("span", {clase: "muy-tenue"}, `última pasada ${fecha(d.ts)}`)),
    // Fase 4 del rediseño: tira de datos en vez de cuatro cajas.
    h("div", {clase: "agr-tira", role: "list", "aria-label": "Resumen del carry"},
      [["Cuenta simulada", `${num(cuenta.equity_usd, 2)} $`, [resultado(cuenta.rendimiento_usd, 2, " $"), ` desde ${num(cuenta.inicial_usd, 0)} $`]],
        ["Funding cobrado", `${num(res.funding_cobrado_usd, 3)} $`, "real, de las tasas de Hyperliquid"],
        ["Posiciones", `${(d.posiciones || []).length} / ${d.criterios?.max_posiciones ?? "—"}`, "dos patas cada una"],
        ["Cerradas", num(res.n_cerradas, 0), res.n_cerradas ? [resultado(res.pnl_neto_usd, 3, " $"), " netos"] : "sin cierres todavía"],
        ["Listón de entrada", `${num(listonEfectivo(d), 0)} %/año`, `neto adverso a ${d.criterios?.horizonte_neto_h ?? 72} h > 0 · ` +
          `comisiones ${num(d.coste_ida_vuelta_pct, 2)} % ida y vuelta`]]
        .map(([k, v, pie]) => h("div", {role: "listitem"}, h("span", {}, k), h("b", {clase: "num"}, v), h("small", {}, pie)))),
    d.ultima_puerta && typeof d.ultima_puerta === "object" ? h("p", {clase: "muy-tenue"}, "Última oportunidad evaluada: ",
      chip(d.ultima_puerta.ok ? "pasó la puerta" : "no pasó la puerta", d.ultima_puerta.ok ? "ok" : null),
      ` ${(d.ultima_puerta.condiciones || []).filter((c) => c.cumple).length} de ${(d.ultima_puerta.condiciones || []).length} condiciones`,
      d.ultima_puerta.motivo ? ` · ${d.ultima_puerta.motivo}` : "") : null,
    seccion(titulo("Posiciones abiertas", "Posiciones abiertas",
      "Cada posición son dos patas: un corto en el perpetuo que cobra el funding y la misma cantidad comprada al contado que cubre el precio.",
      "No hay stop de precio: la cobertura es la otra pata. Sale por funding hundido, base abierta, liquidez peor, riesgo de liquidación o tiempo."),
    (d.posiciones || []).length ? (d.posiciones || []).map(posicion)
      : vacio(`Ninguna abierta: hace falta un funding de al menos ${num(listonEfectivo(d), 0)} %/año para que, con costes ` +
        `dobles y base en contra, 72 h de funding dejen beneficio.`)),
    seccion(titulo("Radar de funding", "Radar de funding",
      "Funding medio reciente de cada moneda con contado verificado, en % anual (lo que cobraría un corto). La marca ámbar es el listón que abre la puerta; la gris, el filtro previo del 20 %/año.",
      `Además debe ser positivo la mayor parte del tiempo, amortizar las comisiones (${num(d.coste_ida_vuelta_pct, 2)} % ida y vuelta) y tener poca base.`),
    radar(d),
    // P06-T01: separa «no hay oportunidad» (datos buenos, no compensa) de «datos inválidos» (no se puede juzgar).
    d.resumen_evaluaciones?.n ? h("p", {clase: "muy-tenue"},
      `Última pasada: ${d.resumen_evaluaciones.por_categoria?.oportunidad ?? 0} oportunidad(es), ` +
      `${d.resumen_evaluaciones.por_categoria?.sin_oportunidad ?? 0} sin oportunidad, ` +
      `${d.resumen_evaluaciones.por_categoria?.datos_invalidos ?? 0} con datos inválidos.`) : null,
    Object.keys(d.descartadas || {}).length ? h("details", {clase: "plegable"}, h("summary", {}, "Por qué no entra cada moneda"),
      h("div", {clase: "cuerpo"}, h("ul", {clase: "lista-simple"}, Object.entries(d.descartadas).map(([c, m]) => h("li", {}, `${c}: ${m}`))))) : null),
    laboratorio(d),
    seccion("Cierres", (d.cerradas || []).length ? columnas([...(d.cerradas || [])].slice(-24).map((x) => ({etq: x.coin, v: x.pnl_neto_usd,
      titulo: `${x.coin} ${fecha(x.ts)}: ${num(x.pnl_neto_usd, 4)} $ (${x.motivo || ""})`})), {formato: (v) => `${num(v, 3)} $`, etiqueta: "Neto de cada cierre del carry"}) : null,
    tabla([
      {t: "Moneda", v: (x) => h("strong", {}, x.coin)}, {t: "Cuándo", v: (x) => fecha(x.ts)},
      {t: "Horas", v: (x) => num(x.horas, 1), der: true}, {t: "Funding", v: (x) => `${num(x.funding_cobrado_usd, 4)} $`, der: true},
      {t: "Comisiones", v: (x) => `${num(x.comisiones_usd, 4)} $`, der: true}, {t: "Base", v: (x) => resultado(x.base_usd, 4, " $"), der: true},
      {t: "Neto", v: (x) => resultado(x.pnl_neto_usd, 4, " $"), der: true}, {t: "Motivo", v: (x) => x.motivo},
    ], [...(d.cerradas || [])].reverse(), {vacioTexto: "Aún no se ha cerrado ningún carry."})),
    h("p", {clase: "muy-tenue"}, "Con menos de 30 cierres nada de esto es concluyente. No activa nada en real: pasar a real exige promoción y aprobación expresa."),
  ];
}

/** Contenedor que carga /api/carry y se repinta cada 30 s mientras esté en pantalla. */
export function pestanaCarry() {
  const raiz = h("div", {clase: "carry"}, h("p", {clase: "cargando"}, "Cargando carry…"));
  const cargar = async () => {
    try {
      reemplazar(raiz, ...[].concat(cuerpo(await obtener("/api/carry"))));
    } catch (e) {
      reemplazar(raiz, errorCarga(`No se pudo leer el carry: ${e.message}`));
    }
  };
  cargar();
  const t = setInterval(() => { if (!raiz.isConnected) clearInterval(t); else cargar(); }, 30000);
  return raiz;
}
