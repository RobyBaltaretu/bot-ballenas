// NOTICIAS CRIPTO (03/12/2026, pedido por Roberto). Titulares de fuentes gratuitas (RSS públicos) con enlace a la noticia
// completa, las monedas que nombran (marcadas si están en una posición tuya, en la agresiva o en el piloto) y lo que hizo
// el precio antes y después, y (desde el 03/12, decisión de Roberto) el titular y el resumen en español y el veredicto del
// analista de IA (noticias_ia.py): una opinión sobre el texto que no decide nada. Desde el 05/12 (Roberto) el análisis es de
// «analista sénior»: impacto, si ya está descontada, postura de 1-3 días (compra / venta / esperar) con su porqué, datos
// clave, riesgo y qué vigilar; y la pestaña Marcador mide si esas posturas aciertan. Solo lee /api/noticias. El texto viene de fuera: se pinta SIEMPRE como texto (dom.h usa
// textContent) y los enlaces se abren en otra pestaña sin enviar referer. Nada de esto decide operaciones.
// Desde el 05/12/2026 (Roberto) es el CENTRO DE INTELIGENCIA (vistas/inteligencia.js, /api/inteligencia): Resumen,
// Acontecimientos (con el análisis profundo), Titulares (lo de antes), Calendario, Alertas, Evaluación y Fuentes.

import {obtener} from "../api.js";
import {chip, errorCarga, escribiendo, h, pestanasVista, reemplazar, seccion, tabla, vacio} from "../dom.js";
import * as I from "./inteligencia.js";
import {conSigno, fecha, hace, horaMin, nombreDia} from "../formato.js";

const FILTROS = [
  ["todas", "Todas"],
  ["importantes", "Importantes (IA)"],
  ["postura", "Compra o venta (IA)"],
  ["tuyas", "Tus monedas"],
  ["piloto", "Mercados del piloto"],
  ["es", "En español"],
];
let filtro = "todas";

function pasa(n) {
  if (filtro === "tuyas") return (n.en_posicion || []).length || (n.en_agresiva || []).length;
  if (filtro === "piloto") return (n.en_piloto || []).length;
  if (filtro === "es") return n.idioma === "es";
  if (filtro === "importantes") return n.ia?.importancia === "alta";
  if (filtro === "postura") return n.ia?.postura === "compra" || n.ia?.postura === "venta";
  return true;
}

// F5-01 (A3-U-014): días y horas en UTC, como el resto del panel (la cabecera de cada día dice «(UTC)»).
const dia = (ts) => nombreDia(ts);
const hora = horaMin;

function movimiento(v, etiqueta) {
  if (v == null) return h("span", {clase: "tenue"}, `${etiqueta} —`);
  return h("span", {clase: v > 0 ? "sube" : v < 0 ? "baja" : null}, `${etiqueta} ${conSigno(v, 2, " %")}`);
}

function reaccion(n) {
  const r = n.reaccion;
  if (!r) return null;
  return h("div", {clase: "noticia-reaccion"},
    h("small", {clase: "tenue"}, "Lo que hizo el precio (velas de 1 h): "),
    Object.entries(r).map(([m, x]) => h("span", {clase: "reac-moneda"}, h("strong", {}, m), " ",
      movimiento(x.antes_1h, "1 h antes"), " · ", movimiento(x.despues_1h, "1 h después"), " · ", movimiento(x.despues_4h, "4 h después"))));
}

function monedas(n) {
  const pos = new Set(n.en_posicion || []), ag = new Set(n.en_agresiva || []), pil = new Set(n.en_piloto || []);
  return (n.monedas || []).map((m) => {
    if (pos.has(m)) return chip(`${m} · en tu posición`, "aviso", {titulo: "El bot tiene una posición abierta en esta moneda"});
    if (ag.has(m)) return chip(`${m} · en la agresiva`, "aviso", {titulo: "La cuenta agresiva tiene una operación abierta en esta moneda"});
    if (pil.has(m)) return chip(`${m} · piloto`, "info", {titulo: "Es uno de los 10 mercados del piloto"});
    return chip(m, null);
  });
}

const SESGO = {alcista: ["▲ alcista", "ok"], bajista: ["▼ bajista", "mal"], neutral: ["● neutral", null], mixto: ["◆ mixto", "aviso"]};
const IMPORTANCIA = {alta: ["importancia alta", "info"], media: ["importancia media", null], baja: ["importancia baja", null]};

// F3-02 (A3-U-013): la postura es una OPINIÓN de la IA, no una orden: rótulo llano, atenuada mientras su marcador no
// demuestre que acierta más que «decir siempre compra», y con su acierto medido al lado.
const POSTURA = {compra: ["▲ opinión alcista de la IA (sin evidencia)", "postura-compra"],
  venta: ["▼ opinión bajista de la IA (sin evidencia)", "postura-venta"],
  esperar: ["⏸ opinión de la IA: esperar", "postura-esperar"]};
let MARCADOR = null;          // d.marcador_ia de la última carga (lo fija cargar)
const PCT = new Intl.NumberFormat("es-ES", {maximumFractionDigits: 1});

/** ¿El marcador demuestra ventaja? Solo con 30 días distintos y el IC de la diferencia entero por encima de 0. */
export function posturaConEvidencia(m) {
  const h24 = m?.horizontes?.["24h"];
  const ic = h24?.ic_frente_siempre_compra_pp;
  return Boolean(h24?.concluyente && Array.isArray(ic) && ic[0] > 0);
}

function aciertoPostura(m) {
  const h24 = m?.horizontes?.["24h"];
  if (!h24 || !h24.evaluadas) return "Acierto a 24 h: aún sin medir.";
  const base = `Acierto medido a 24 h: ${PCT.format(h24.acierto_pct)} % en ${h24.evaluadas} casos y ${h24.dias} días ` +
    `(decir siempre «compra»: ${PCT.format(h24.siempre_compra_pct)} %)`;
  return base + (h24.concluyente ? (posturaConEvidencia(m) ? "." : ": no se distingue de la referencia.")
    : ": no concluyente (hacen falta 30 días).");
}
const MAGNITUD = {fuerte: "impacto fuerte", moderado: "impacto moderado", leve: "impacto leve", nulo: "sin impacto"};
const PLAZO = {horas: "en horas", dias: "en días", semanas: "en semanas", largo: "a largo plazo"};
const DESCONTADO = {si: ["ya descontada", "aviso"], parcial: ["descontada en parte", null], no: ["sin descontar", "info"],
  no_se: ["no se sabe si está descontada", null]};
const PRECIO = new Intl.NumberFormat("es-ES", {maximumSignificantDigits: 6});

function postura(a) {
  if (!a.postura) return null;
  const [t, c] = POSTURA[a.postura] || [a.postura, null];
  const atenuada = a.postura !== "esperar" && !posturaConEvidencia(MARCADOR);
  return h("div", {clase: ["noticia-postura", c, atenuada ? "postura-atenuada" : null]},
    h("div", {clase: "postura-cab"},
      h("strong", {}, a.postura_moneda ? `${t} · ${a.postura_moneda}` : t),
      h("small", {}, "próximos 1-3 días"),
      a.confianza ? h("small", {}, `· confianza ${a.confianza}`) : null,
      a.precio_ref ? h("small", {clase: "tenue"}, `· precio al analizar ${PRECIO.format(a.precio_ref.precio)} $`) : null),
    a.postura_porque ? h("p", {}, a.postura_porque) : null,
    a.postura !== "esperar" ? h("small", {clase: "postura-acierto"}, aciertoPostura(MARCADOR)) : null);
}

function linea(etiqueta, texto) {
  return texto ? h("p", {clase: "noticia-linea"}, h("strong", {}, `${etiqueta} `), texto) : null;
}

function veredicto(n) {
  const a = n.ia;
  if (!a) return null;
  const [ts, cs] = SESGO[a.sesgo] || [a.sesgo, null];
  const [ti, ci] = IMPORTANCIA[a.importancia] || [a.importancia, null];
  const imp = a.impacto || {};
  const impacto = [MAGNITUD[imp.magnitud], PLAZO[imp.plazo]].filter(Boolean).join(" ");
  const [td, cd] = DESCONTADO[a.descontado] || [null, null];
  return h("div", {clase: "noticia-ia"},
    h("div", {clase: "noticia-ia-cab"},
      h("small", {clase: "tenue"}, "Analista de IA:"),
      chip(ts, cs, {punto: false, titulo: "Efecto probable en el precio, según la IA"}),
      chip(ti, ci, {punto: false}),
      impacto ? chip(impacto, null, {punto: false, titulo: "Cuánto y cuándo puede mover el precio, según la IA"}) : null,
      td ? chip(td, cd, {punto: false, titulo: "Si el precio ya lo ha reflejado, según la IA"}) : null,
      (a.monedas || []).length ? h("small", {clase: "tenue"}, `afecta a ${a.monedas.join(", ")}`) : null),
    a.lectura ? h("p", {clase: "noticia-lectura"}, a.lectura) : null,
    postura(a),
    a.analisis ? h("p", {}, a.analisis) : null,
    (a.claves || []).length ? h("ul", {clase: "noticia-claves"}, a.claves.map((c) => h("li", {},
      c, (a.claves_sin_verificar || []).includes(c)
        ? h("small", {clase: "sin-verificar", title: "Lleva cifras que no están en la noticia ni en los precios enviados"},
          " (sin verificar)") : null))) : null,
    linea("Riesgo:", a.riesgo),
    linea("Qué vigilar:", a.vigilar),
    h("small", {clase: "muy-tenue"}, "Opinión de la IA con la noticia y los precios públicos: puede equivocarse, no conoce " +
      "tu cuenta y no decide operaciones. Su acierto se mide en la pestaña Marcador."));
}

function tarjeta(n) {
  const traducida = n.ia?.titulo_es && n.idioma !== "es";
  return h("article", {clase: "noticia"},
    h("header", {},
      h("h3", {}, traducida ? n.ia.titulo_es : n.titulo),
      traducida ? h("div", {clase: "noticia-original muy-tenue", lang: "en"}, `Original: ${n.titulo}`) : null,
      h("div", {clase: "noticia-meta tenue"},
        `${n.fuente_nombre || n.fuente} · ${n.publicada_ts ? hora(n.publicada_ts) : "sin hora"}`,
        n.idioma === "en" ? h("span", {clase: "idioma", title: "Noticia en inglés"}, " · EN") : null)),
    (n.monedas || []).length ? h("div", {clase: "noticia-monedas"}, monedas(n)) : null,
    (n.ia?.resumen_es || n.resumen) ? h("p", {clase: "noticia-resumen"}, n.ia?.resumen_es || n.resumen) : null,
    veredicto(n),
    reaccion(n),
    h("a", {clase: "noticia-enlace", href: n.enlace, target: "_blank", rel: "noopener noreferrer nofollow"},
      "Leer la noticia completa ↗"));
}

function lista(d) {
  const filas = (d.noticias || []).filter(pasa);
  if (!filas.length) {
    return vacio(d.noticias?.length ? "Ninguna noticia con este filtro." :
      d.activa ? "Todavía no hay noticias: el panel las descarga cada pocos minutos." : "Las noticias están apagadas en la configuración.");
  }
  const grupos = new Map();
  for (const n of filas) {
    const k = dia(n.publicada_ts || n.vista_ts);
    if (!grupos.has(k)) grupos.set(k, []);
    grupos.get(k).push(n);
  }
  return h("div", {clase: "noticias-lista"}, [...grupos].map(([k, ns]) =>
    h("section", {clase: "noticias-dia"}, h("h2", {}, `${k} · ${ns.length}`), ns.map(tarjeta))));
}

function fuentes(d) {
  const est = d.fuentes || {};
  const ESTADO = {ok: ["Al día", "ok"], error: ["Falla", "mal"], apagada: ["Apagada", null]};
  return tabla([
    {t: "Fuente", v: (f) => f.nombre},
    {t: "Idioma", v: (f) => (f.idioma === "es" ? "Español" : "Inglés")},
    {t: "Estado", v: (f) => { const e = est[f.id]; const [t, c] = ESTADO[e?.estado] || ["Sin leer todavía", "aviso"]; return chip(t, c, {titulo: e?.error || ""}); }},
    {t: "Noticias en el feed", v: (f) => est[f.id]?.n ?? "—", der: true},
    {t: "Última lectura", v: (f) => (est[f.id]?.ts ? hace(est[f.id].ts, d.ahora) : "—")},
    {t: "Error", v: (f) => est[f.id]?.error || ""},
  ], d.lista_fuentes || [], {titulo: "Fuentes de noticias (RSS públicos y gratuitos)"});
}

function marcador(m) {
  if (!m) return vacio("El marcador no está disponible.");
  const filas = Object.entries(m.horizontes || {}).map(([hz, x]) => ({hz, ...x}));
  const pct = (v) => (v == null ? "—" : `${String(v).replace(".", ",")} %`);
  const veredictoFila = (x) => {
    if (!x.evaluadas) return chip("sin casos aún", null, {punto: false});
    // F2-03: la unidad es el día (las posturas del mismo día se mueven juntas); concluyente con 30 días distintos.
    if (!x.concluyente) return chip(`${x.evaluadas} casos en ${x.dias ?? "?"} días: no concluyente`, "aviso", {punto: false});
    const ic = x.ic_frente_siempre_compra_pp;
    if (ic && ic[0] > 0) return chip("mejor que «siempre compra»", "ok", {punto: false});
    if (ic && ic[1] < 0) return chip("peor que «siempre compra»", "mal", {punto: false});
    return chip("no se distingue de «siempre compra»", "aviso", {punto: false});
  };
  const icTxt = (v, ic) => (v == null ? "—" : `${conSigno(v, 1, " pp")}${ic ? ` [${conSigno(ic[0], 1)}; ${conSigno(ic[1], 1)}]` : ""}`);
  return [
    h("p", {clase: "tenue"}, `${m.registradas} posturas de compra o venta guardadas · ${m.pendientes} aún sin las primeras 24 h.`),
    tabla([
      {t: "Horizonte", v: (x) => x.hz.replace("h", " h")},
      {t: "Evaluadas", v: (x) => x.evaluadas, der: true},
      {t: "Días", v: (x) => x.dias ?? "—", der: true},
      {t: "Acierta la dirección", v: (x) => pct(x.acierto_pct), der: true},
      {t: "«Siempre compra» acertaría", v: (x) => pct(x.siempre_compra_pct), der: true},
      {t: "Diferencia (IC90 por días)", v: (x) => icTxt(x.frente_siempre_compra_pp, x.ic_frente_siempre_compra_pp), der: true},
      {t: "Movimiento medio a favor", v: (x) => (x.mov_medio_pct == null ? "—" : conSigno(x.mov_medio_pct, 2, " %")), der: true},
      {t: "Solo confianza alta", v: (x) => (x.confianza_alta?.evaluadas ? `${pct(x.confianza_alta.acierto_pct)} de ${x.confianza_alta.evaluadas}` : "—"), der: true},
      {t: "Lectura", v: veredictoFila},
    ], filas),
    h("p", {clase: "muy-tenue"}, m.nota),
  ];
}

const MILES = new Intl.NumberFormat("es-ES");

function estadoIA(e) {
  if (!e) return "";
  if (!e.activa) return "Analista de IA: apagado en la configuración.";
  if (!e.configurada) return "Analista de IA: falta GROQ_API_KEY en .env.";
  const err = e.ultimo_error && (!e.ultimo_ok_ts || e.ultimo_error.ts > e.ultimo_ok_ts) ? ` · último error: ${e.ultimo_error.error}` : "";
  const modelos = (e.modelos || []).map((m) => {
    const nombre = String(m.modelo || "").replace(/^openai\//, "");
    if (m.agotado) return `${nombre}: cupo de hoy agotado`;
    if (!m.consultas) return `${nombre}: sin usar hoy`;
    const unidades = e.tope_unidades ? `${MILES.format(m.unidades)} de ${MILES.format(e.tope_unidades)} tokens`
      : `${MILES.format(m.unidades)} tokens`;
    return `${nombre}: ${m.consultas} de ${e.tope_dia} consultas, ${unidades}`;
  });
  return `Analista de IA: ${e.analizadas_hoy ?? 0} noticias analizadas hoy (${e.analizadas} guardadas, ` +
    `${e.noticias_por_consulta || "?"} por consulta)` + (modelos.length ? ` · ${modelos.join(" · ")}` : "") + err;
}

function cuerpo(d, zona) {
  const botones = FILTROS.map(([id, t]) => h("button", {type: "button", "aria-pressed": String(id === filtro),
    onClick: () => { filtro = id; reemplazar(zona, ...cuerpo(d, zona)); }}, t));
  const seg = d.seguidas || {};
  const tuyas = [...new Set([...(seg.posiciones || []), ...(seg.agresiva || [])])];
  return [
    h("p", {clase: "tenue"}, d.nota),
    h("p", {clase: "tenue"}, `Actualizadas ${d.ts ? hace(d.ts, d.ahora) : "nunca"} · cada ${d.intervalo_min} min · ` +
      (tuyas.length ? `tus monedas ahora: ${tuyas.join(", ")}` : "sin posiciones abiertas")),
    h("p", {clase: "tenue"}, estadoIA(d.ia_estado)),
    h("div", {clase: "pestanas filtros-noticias", role: "group", "aria-label": "Filtrar noticias"}, botones),
    lista(d),
  ];
}

export const vista = {
  async entrar(main) {
    const raiz = h("div", {clase: "noticias"}, h("p", {clase: "cargando"}, "Cargando noticias…"));
    reemplazar(main, h("h1", {}, "Inteligencia de mercado"), raiz);
    const cargar = async () => {
      try {
        const [d, intel] = await Promise.all([obtener("/api/noticias"),
          obtener("/api/inteligencia").catch(() => null)]);   // un panel viejo sin /api/inteligencia sigue mostrando titulares
        MARCADOR = d.marcador_ia || null;
        const zona = h("div", {});
        reemplazar(zona, ...cuerpo(d, zona));
        const marcadorViejo = marcador(d.marcador_ia);
        const sinIntel = () => vacio("El centro de inteligencia todavía no tiene datos (reinicia el panel para cargar el código nuevo).");
        let pest;
        const irA = (id) => { const b = [...pest.querySelectorAll("[role=tab]")].find((x) => x.dataset.id === id); if (b) b.click(); };
        pest = pestanasVista("noticias", [
          ["resumen", "Resumen", () => (intel ? seccion(null, ...I.resumen(intel, irA)) : sinIntel())],
          ["acontecimientos", "Acontecimientos", () => (intel ? seccion(null, ...I.acontecimientos(intel)) : sinIntel())],
          ["ultimas", "Titulares", () => zona],
          ["calendario", "Calendario", () => (intel ? I.calendario(intel) : sinIntel())],
          ["alertas", "Alertas", () => (intel ? seccion(null, ...I.alertas(intel)) : sinIntel())],
          ["evaluacion", "Evaluación", () => (intel ? seccion(null, ...I.evaluacion(intel, marcadorViejo))
            : seccion("¿Aciertan las posturas de la IA?", ...marcadorViejo))],
          ["fuentes", "Fuentes", () => seccion(null, intel ? I.fuentesInfo(intel, d.fuentes) : fuentes(d), h("p", {clase: "muy-tenue"},
            `Si una fuente falla, las demás siguen. Último repaso: ${d.ts ? fecha(d.ts) : "nunca"}.`),
            h("p", {clase: "tenue"}, estadoIA(d.ia_estado)),
            h("p", {clase: "muy-tenue"}, "A la IA (Groq) solo se envía el texto público de cada noticia y precios públicos: nada de tu " +
              "cuenta, posiciones ni configuración. Tiene topes al día por modelo (consultas y tokens, por debajo del plan gratuito de " +
              "Groq) y un tope aparte de análisis profundos. Su respuesta se muestra como texto y no decide operaciones."))],
        ], "Noticias");
        pest.querySelectorAll("[role=tab]").forEach((b, k) => { b.dataset.id = ["resumen", "acontecimientos", "ultimas", "calendario",
          "alertas", "evaluacion", "fuentes"][k]; });
        reemplazar(raiz, pest);
      } catch (e) {
        reemplazar(raiz, errorCarga(`No se pudieron leer las noticias: ${e.message}`));
      }
    };
    await cargar();
    // Cada 5 min, salvo que haya un análisis abierto o un filtro elegido (no se pierde lo que estás leyendo).
    this.t = setInterval(() => {
      if (!raiz.isConnected) { clearInterval(this.t); return; }
      if (raiz.querySelector(".intel-abrir[aria-expanded=true]") || escribiendo(raiz)) return;
      cargar();
    }, 300000);
  },
  salir() {
    clearInterval(this.t);
  },
};
