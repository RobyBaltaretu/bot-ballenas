// COMPONENTES DE LA FASE 3 DEL REDISEÑO (03/12/2026): piezas que sustituyen a las tarjetas y tablas típicas.
//   · ticket: hoja de datos con guías de puntos («recibo»), para leer muchos datos de una cosa sin una rejilla de cajas;
//   · columnas: pilares que suben o bajan desde el cero (semanas, grupos que se comparan), con banda opcional;
//   · barrasDiv: barras horizontales que salen del cero a izquierda (negativo) o derecha (positivo);
//   · regleta: dónde cae un valor frente a un listón (t frente a lo que exige el laboratorio);
//   · manometro: semicírculo con aguja (cuánto se ha comido un freno de su límite);
//   · marcador: dos cifras enfrentadas (agresiva frente a gemela);
//   · pips: puntos llenos o vacíos (objetivos tocados de 5);
//   · sello: el veredicto como un sello estampado.
// Todo con dom.h (sin innerHTML) y posiciones por CSSOM (la CSP prohíbe estilos en línea en el HTML). El color nunca va
// solo: cada valor lleva signo, flecha o texto. Solo dibujan datos que ya existen; no calculan nada que decida.

import {h} from "./dom.js";
import {conSigno, hay, num} from "./formato.js";
import {svg} from "./grafico.js";

const limitar = (v, a, b) => Math.max(a, Math.min(b, v));
const signoClase = (v) => (!hay(v) ? null : v > 0 ? "sube" : v < 0 ? "baja" : null);
const flecha = (v) => (!hay(v) ? "" : v > 0 ? "▲ " : v < 0 ? "▼ " : "");

/** Hoja de datos «recibo»: filas [[etiqueta, valor, nota?]] con guía de puntos entre las dos. Las filas null se saltan;
 *  un valor ausente se lee «— sin dato» (nunca un hueco que parezca cero). */
export function ticket(titulo, filas, {pie, clase} = {}) {
  return h("div", {clase: ["ticket", clase]},
    titulo ? h("div", {clase: "ticket-titulo"}, titulo) : null,
    h("dl", {clase: "ticket-filas"}, filas.filter(Boolean).map(([k, v, nota]) => h("div", {clase: "ticket-fila"},
      h("dt", {}, k),
      h("dd", {}, v === null || v === undefined || v === "" ? h("span", {clase: "tenue"}, "— sin dato") : v,
        nota ? h("small", {}, nota) : null)))),
    pie ? h("div", {clase: "ticket-pie"}, pie) : null);
}

/** Pilares desde el cero. filas: [{etq, v, sub, titulo}] (v null = sin datos: pilar rayado). banda: [lo, hi, texto]. */
export function columnas(filas, {formato = (v) => conSigno(v, 2), banda = null, etiqueta = "Gráfico de columnas", clase, flechas = true} = {}) {
  const vals = filas.map((f) => f.v).filter(hay);
  let min = Math.min(0, ...vals, ...(banda ? [banda[0]] : [])), max = Math.max(0, ...vals, ...(banda ? [banda[1]] : []));
  if (max - min < 1e-9) { max = 1; min = min < 0 ? min : 0; }
  const pad = (max - min) * 0.12;
  if (max > 0) max += pad;
  if (min < 0) min -= pad;
  const y = (v) => (max - v) / (max - min) * 100;             // % desde arriba
  const cero = y(0);
  const zona = h("div", {clase: "col-zona"},
    banda ? h("div", {clase: "col-banda", estilo: {top: `${y(banda[1])}%`, height: `${Math.max(0.6, y(banda[0]) - y(banda[1]))}%`}},
      h("span", {}, banda[2] || "")) : null,
    h("div", {clase: "col-cero", estilo: {top: `${cero}%`}}),
    filas.map((f, k) => {
      const v = f.v;
      const pilar = hay(v)
        ? h("div", {clase: ["col-pilar", signoClase(v), f.clase], estilo: {top: `${y(Math.max(v, 0))}%`, height: `${Math.max(0.8, Math.abs(v) / (max - min) * 100)}%`, "--k": String(k)}},
          h("b", {clase: v < 0 ? "abajo" : null}, `${flechas ? flecha(v) : ""}${formato(v)}`))
        : h("div", {clase: "col-pilar vacio", estilo: {top: `${cero - 18}%`, height: "18%"}}, h("b", {}, "sin datos"));
      return h("div", {clase: "col", title: f.titulo || `${f.etq}: ${hay(v) ? formato(v) : "sin datos"}`}, pilar);
    }));
  return h("figure", {clase: ["columnas", clase], role: "img",
    "aria-label": `${etiqueta}: ${filas.map((f) => `${f.etq} ${hay(f.v) ? formato(f.v) : "sin datos"}`).join(", ")}`},
  zona,
  h("div", {clase: "col-pies", "aria-hidden": "true"}, filas.map((f) => h("div", {}, h("span", {}, f.etq), f.sub ? h("small", {}, f.sub) : null))));
}

/** Barras horizontales desde el cero. filas: [{etq, v, sub, nota}]. La escala es común a todas las filas. */
export function barrasDiv(filas, {formato = (v) => conSigno(v, 2), etiqueta = "Comparación"} = {}) {
  const tope = Math.max(1e-9, ...filas.map((f) => (hay(f.v) ? Math.abs(f.v) : 0)));
  return h("div", {clase: "barras-div", role: "list", "aria-label": etiqueta}, filas.map((f, k) => {
    const v = f.v;
    const ancho = hay(v) ? `${Math.max(1.5, Math.abs(v) / tope * 50)}%` : "0";
    return h("div", {clase: "bd-fila", role: "listitem", estilo: {"--k": String(k)}},
      h("div", {clase: "bd-etq"}, h("span", {}, f.etq), f.sub ? h("small", {}, f.sub) : null),
      h("div", {clase: "bd-pista", "aria-hidden": "true"},
        h("i", {clase: "bd-cero"}),
        hay(v) ? h("span", {clase: ["bd-barra", v >= 0 ? "der" : "izq", signoClase(v)], estilo: {width: ancho}}) : null),
      h("div", {clase: ["bd-v", "num", signoClase(v)]}, hay(v) ? `${flecha(v)}${formato(v)}` : h("span", {clase: "tenue"}, "sin datos"),
        f.nota ? h("small", {}, f.nota) : null));
  }));
}

/** Regleta: escala de min a max con bandas (por debajo de 0 · hasta el listón · pasa) y un rombo en el valor. */
export function regleta(v, liston, {min = -4, max = null, etiqueta = "t", formato = (x) => num(x, 2)} = {}) {
  const tope = Math.max(max ?? 0, (liston || 0) * 1.25, hay(v) ? v + 0.5 : 0, 1);
  const bajo = Math.min(min, hay(v) ? v - 0.5 : min);
  const x = (t) => `${limitar((t - bajo) / (tope - bajo) * 100, 0, 100)}%`;
  const cero = (0 - bajo) / (tope - bajo) * 100, lis = ((liston || 0) - bajo) / (tope - bajo) * 100;
  const pasa = hay(v) && liston && v >= liston;
  return h("div", {clase: "regleta", role: "img",
    "aria-label": hay(v) ? `${etiqueta} ${formato(v)} frente a un listón de ${formato(liston)}${pasa ? ": lo pasa" : ": no lo pasa"}` : `${etiqueta}: sin datos`},
  h("div", {clase: "rg-pista", "aria-hidden": "true"},
    h("span", {clase: "rg-banda neg", estilo: {left: "0", width: `${cero}%`}}),
    h("span", {clase: "rg-banda mid", estilo: {left: `${cero}%`, width: `${Math.max(0, lis - cero)}%`}}),
    h("span", {clase: "rg-banda pasa", estilo: {left: `${lis}%`, width: `${Math.max(0, 100 - lis)}%`}}),
    h("i", {clase: "rg-cero", estilo: {left: `${cero}%`}}),
    h("i", {clase: "rg-liston", estilo: {left: `${lis}%`}, title: `listón ${formato(liston)}`}),
    hay(v) ? h("b", {clase: ["rg-rombo", pasa ? "pasa" : v < 0 ? "neg" : null], estilo: {left: x(v)}}) : null));
}

/** Manómetro de 180°: valor frente a su límite; ámbar desde «aviso» (fracción) y rojo al llegar. */
export function manometro({valor, limite, etq, pie, aviso = 0.7, formato = (v) => `${num(v, 1)} %`}) {
  const f = limite ? limitar((valor || 0) / limite, 0, 1) : 0;
  const clase = f >= 1 ? "mal" : f >= aviso ? "aviso" : "ok";
  const cx = 60, cy = 62, r = 48;
  const punto = (fr, rr = r) => [cx - rr * Math.cos(Math.PI * fr), cy - rr * Math.sin(Math.PI * fr)];
  const [x1, y1] = punto(f);
  const [ax, ay] = punto(aviso, r + 7), [bx, by] = punto(aviso, r - 7);
  const [nx, ny] = punto(f, r - 14);
  const lienzo = svg("svg", {viewBox: "0 0 120 70", class: "mano-svg", "aria-hidden": "true"});
  lienzo.append(svg("path", {d: `M${cx - r} ${cy} A${r} ${r} 0 0 1 ${cx + r} ${cy}`, class: "mano-fondo"}));
  if (f > 0.002) lienzo.append(svg("path", {d: `M${cx - r} ${cy} A${r} ${r} 0 0 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`, class: `mano-arco ${clase}`}));
  lienzo.append(svg("line", {x1: ax.toFixed(2), y1: ay.toFixed(2), x2: bx.toFixed(2), y2: by.toFixed(2), class: "mano-aviso"}));
  lienzo.append(svg("line", {x1: cx, y1: cy, x2: nx.toFixed(2), y2: ny.toFixed(2), class: "mano-aguja"}));
  lienzo.append(svg("circle", {cx, cy, r: 4, class: "mano-eje"}));
  return h("figure", {clase: ["manometro", `m-${clase}`], role: "img",
    "aria-label": `${etq}: ${formato(valor)} de ${formato(limite)}${f >= 1 ? " (límite alcanzado)" : f >= aviso ? " (cerca del límite)" : ""}`},
  lienzo,
  h("figcaption", {}, h("b", {clase: "num"}, formato(valor)), h("span", {}, `de ${formato(limite)}`), h("strong", {}, etq), pie ? h("small", {}, pie) : null));
}

/** Marcador enfrentado: dos lados {nombre, cifra, pie, clase} y una línea central. */
export function marcador(izq, der, centro) {
  const lado = (x, cls) => h("div", {clase: ["mc-lado", cls, x.clase]},
    h("div", {clase: "mc-nombre"}, x.nombre), h("div", {clase: "mc-cifra num"}, x.cifra), x.pie ? h("div", {clase: "mc-pie"}, x.pie) : null);
  return h("section", {clase: "marcador", "aria-label": `${izq.nombre} frente a ${der.nombre}`},
    lado(izq, "izq"), h("div", {clase: "mc-centro"}, h("span", {clase: "mc-vs", "aria-hidden": "true"}, "VS"), centro || null), lado(der, "der"));
}

/** n de total puntos llenos (objetivos tocados, condiciones cumplidas). */
export function pips(n, total, etiqueta = "") {
  const k = Math.max(0, Math.min(total, n || 0));
  return h("span", {clase: "pips", role: "img", "aria-label": `${etiqueta}${k} de ${total}`},
    Array.from({length: total}, (_, i) => h("i", {clase: i < k ? "lleno" : null})));
}

/** El veredicto como sello estampado: texto grande con su clase (ok · aviso · mal) y un subtítulo. */
export function sello(texto, clase, sub) {
  return h("div", {clase: ["sello", clase ? `sello-${clase}` : null]}, h("div", {clase: "sello-marco"}, h("span", {}, texto)), sub ? h("p", {}, sub) : null);
}

/** Barra de R (−3 R .. +3 R) para filas de resultados. */
export function barraR(r, tope = 3) {
  if (!hay(r)) return h("span", {clase: "barra-r vacia", "aria-hidden": "true"});
  const w = Math.min(Math.abs(r), tope) / tope * 50;
  return h("span", {clase: "barra-r", "aria-hidden": "true"}, h("span", {clase: r >= 0 ? "gana" : "pierde", estilo: {width: `${w}%`}}));   // estilos de Operaciones
}
