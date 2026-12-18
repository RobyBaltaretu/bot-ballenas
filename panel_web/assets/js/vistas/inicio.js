// Resumen (simplificación, 18/12/2026): las tres cuentas de un vistazo y por separado. Arriba, la «carrera»: el
// rendimiento de cada cuenta desde su dinero inicial en el mismo gráfico (porcentaje, porque cada cuenta tiene su
// propio dinero: NUNCA se suman). Debajo, una columna por cuenta y lo que requiere atención.
// Los datos vienen de /api/datos → cuentas (cuentas_panel.resumen), que se sondea cada 10 s.

import {h, reemplazar, vacio} from "../dom.js";
import {estado} from "../estado.js";
import {atenciones} from "../atenciones.js";
import {conSigno, fechaMin, hace, hay, num, textoES, usd} from "../formato.js";
import {svg} from "../grafico.js";

let raiz = null;
const tono = (v) => (hay(v) ? (v > 0 ? "sube" : v < 0 ? "baja" : null) : null);
const ESTADO = {activa: "operando", pausa: "en pausa", parada: "parada", sin_datos: "sin datos"};

/** Rendimiento de cada cuenta frente a su inicial, en %, sobre el mismo eje de tiempo. */
function carrera(cuentas) {
  const series = cuentas.filter((c) => hay(c.inicial) && c.inicial > 0 && (c.curva || []).length > 1)
    .map((c) => ({c, p: c.curva.map(([t, v]) => [t, (v / c.inicial - 1) * 100])}));
  if (!series.length) return vacio("Aún no hay historia de valor de ninguna cuenta.");
  const W = 1000, H = 280;
  const ts = series.flatMap((s) => s.p.map((x) => x[0]));
  const vs = series.flatMap((s) => s.p.map((x) => x[1])).concat([0]);
  const t0 = Math.min(...ts), t1 = Math.max(...ts);
  let min = Math.min(...vs), max = Math.max(...vs);
  const pad = Math.max(2, (max - min) * 0.12);
  min -= pad; max += pad;
  const x = (t) => ((t - t0) / ((t1 - t0) || 1)) * W;
  const y = (v) => H - ((v - min) / ((max - min) || 1)) * H;
  const lienzo = svg("svg", {viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", role: "img",
    "aria-label": `Rendimiento de cada cuenta desde su inicio: ${series.map((s) => `${s.c.nombre} ${conSigno(s.c.rend_pct, 1, " %")}`).join(", ")}`});
  // Rejilla horizontal cada 10 % (o 5 % si el rango es corto) y el cero marcado.
  const paso = max - min > 60 ? 20 : max - min > 25 ? 10 : 5;
  const marcas = [];
  for (let v = Math.ceil(min / paso) * paso; v <= max; v += paso) {
    lienzo.append(svg("line", {x1: 0, x2: W, y1: y(v), y2: y(v), class: v === 0 ? "cero" : "guia", "vector-effect": "non-scaling-stroke"}));
    const etq = h("span", {clase: ["eje-y", v === 0 ? "cero" : null]}, `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)} %`);
    etq.style.top = `${(y(v) / H) * 100}%`;
    marcas.push(etq);
  }
  const finales = [];
  for (const s of series) {
    const d = s.p.map(([t, v], i) => `${i ? "L" : "M"}${x(t).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
    lienzo.append(svg("path", {d, class: `serie c-${s.c.id}`, "vector-effect": "non-scaling-stroke"}));
    const [tf, vf] = s.p[s.p.length - 1];
    const fin = h("span", {clase: ["fin-serie", `c-${s.c.id}`]}, h("span", {clase: "bandera", "aria-hidden": "true"}),
      h("span", {clase: "fin-nombre"}, s.c.nombre), " ", conSigno(vf, 1, " %"));
    fin.style.top = `${(y(vf) / H) * 100}%`;
    fin.style.left = `${(x(tf) / W) * 100}%`;
    finales.push(fin);
  }
  // Las etiquetas finales no se pisan: se separan en vertical si caen muy juntas.
  finales.sort((a, b) => parseFloat(a.style.top) - parseFloat(b.style.top));
  for (let i = 1; i < finales.length; i++) {
    const prev = parseFloat(finales[i - 1].style.top), cur = parseFloat(finales[i].style.top);
    if (cur - prev < 9) finales[i].style.top = `${prev + 9}%`;
  }
  return h("figure", {clase: "carrera"},
    h("div", {clase: "carrera-lienzo"}, lienzo, marcas, finales),
    h("figcaption", {clase: "muy-tenue"}, `Rendimiento desde el dinero inicial de cada cuenta, del ${fechaMin(t0)} a ahora. `
      + "Son tres cuentas separadas: el gráfico compara, no suma."));
}

function columna(c) {
  if (c.error) {
    return h("article", {clase: ["col-cuenta", `c-${c.id}`]}, h("h2", {}, c.nombre), h("p", {clase: "aviso"}, `No se pudo leer: ${c.error}`));
  }
  const s = c.stats || {};
  const est = c.estado?.codigo;
  return h("a", {clase: ["col-cuenta", `c-${c.id}`], href: `#/cuenta/${c.id}`},
    h("div", {clase: "col-cab"}, h("h2", {}, h("span", {clase: "bandera", "aria-hidden": "true"}), c.nombre),
      h("span", {clase: ["estado", est === "activa" ? "ok" : est === "pausa" ? "aviso" : "mal"]}, ESTADO[est] || "sin estado")),
    h("p", {clase: "col-desc tenue"}, c.descripcion),
    h("div", {clase: "col-valor num"}, usd(c.valor)),
    h("div", {clase: ["col-rend", "num", tono(c.rend_usd)]}, `${conSigno(c.rend_usd, 2, " $")} (${conSigno(c.rend_pct, 1, " %")})`),
    h("dl", {clase: "col-datos"},
      h("dt", {}, "Hoy"), h("dd", {clase: ["num", tono(c.hoy_usd)]}, conSigno(c.hoy_usd, 2, " $")),
      h("dt", {}, "Abiertas"), h("dd", {clase: "num"}, num(c.abiertas ?? 0, 0)),
      h("dt", {}, "Cerradas"), h("dd", {clase: "num"}, num(s.n ?? 0, 0)),
      h("dt", {}, "R medio"), h("dd", {clase: ["num", tono(s.r_media)]}, hay(s.r_media) ? conSigno(s.r_media, 2) : "—"),
      h("dt", {}, "Caída"), h("dd", {clase: "num"}, hay(c.caida_pct) ? `${num(c.caida_pct, 1)} %` : "—")),
    (c.prerregistros || []).length ? h("div", {clase: "col-pre"},
      h("span", {clase: "muy-tenue"}, "Prerregistro"),
      c.prerregistros.map((p) => h("div", {clase: "pre-mini"},
        h("span", {clase: "pre-mini-nombre"}, p.estrategia || "Estrategia"),
        h("span", {clase: "num muy-tenue"}, `${num(p.n ?? 0, 0)} de ${num(p.muestra, 0)}`),
        h("span", {clase: "pre-mini-barra", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(p.muestra || 0),
                   "aria-valuenow": String(p.n || 0), "aria-label": `Prerregistro de ${p.estrategia || "la estrategia"}`},
          h("span", {estilo: {"--uso": String(Math.min(1, (p.n || 0) / (p.muestra || 1)))}}))))) : null,
    (c.frenos_en_aviso || []).length ? h("p", {clase: "aviso"}, `Cerca del freno: ${c.frenos_en_aviso.join(", ")}`) : null,
    c.estado?.motivo ? h("p", {clase: "aviso"}, textoES(c.estado.motivo)) : null);
}

function atencion(d, cuentas) {
  const lista = atenciones(d).map(([tipo, que, detalle]) => ({tipo, que, detalle, cuenta: "Principal"}));
  for (const c of cuentas) for (const a of c.avisos || []) {
    if (c.id !== "principal") lista.push({tipo: "aviso", que: a, cuenta: c.nombre});
  }
  return h("section", {clase: "atencion"}, h("h2", {}, "Requiere atención"),
    lista.length ? h("ul", {clase: "lista-atencion"}, lista.map((x) => h("li", {clase: x.tipo},
      h("strong", {}, textoES(x.que)), x.detalle ? [" ", h("span", {clase: "tenue"}, typeof x.detalle === "string" ? textoES(x.detalle) : x.detalle)] : null,
      h("span", {clase: "muy-tenue"}, ` · ${x.cuenta}`))))
      : h("p", {clase: "tenue"}, "Nada. Las tres cuentas funcionan con normalidad."));
}

function pintar() {
  if (!raiz) return;
  const d = estado.datos;
  if (!d) {
    reemplazar(raiz, h("p", {clase: "cargando"}, estado.error ? `Sin conexión con el panel: ${estado.error}` : "Cargando…"));
    return;
  }
  const cuentas = d.cuentas || [];
  reemplazar(raiz,
    h("div", {clase: "portada"},
      h("header", {clase: "portada-cab"}, h("h1", {}, "Resumen"),
        h("p", {clase: "tenue"}, `Tres cuentas simuladas, cada una con su dinero y sus reglas. Datos del bot ${hace(d.bot?.ts, d.ahora)}.`)),
      carrera(cuentas),
      h("div", {clase: "franja-cuentas"}, cuentas.map(columna)),
      atencion(d, cuentas),
      h("nav", {clase: "pie-portada", "aria-label": "Sistema"},
        h("a", {href: "#/salud"}, "Salud del sistema"), h("a", {href: "#/configuracion"}, "Configuración"))));
}

export const vista = {
  entrar(el) { raiz = el; pintar(); },
  actualizar() { pintar(); },
  salir() { raiz = null; },
};
