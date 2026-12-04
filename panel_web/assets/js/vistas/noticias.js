// NOTICIAS CRIPTO (03/12/2026, pedido por Roberto). Titulares de fuentes gratuitas (RSS públicos) con enlace a la noticia
// completa, las monedas que nombran (marcadas si están en una posición tuya, en la agresiva o en el piloto) y lo que hizo
// el precio antes y después, y (desde el 03/12, decisión de Roberto) el titular y el resumen en español y el veredicto del
// analista de IA (noticias_ia.py): una opinión sobre el texto que no decide nada. Solo lee /api/noticias. El texto viene de fuera: se pinta SIEMPRE como texto (dom.h usa
// textContent) y los enlaces se abren en otra pestaña sin enviar referer. Nada de esto decide operaciones.

import {obtener} from "../api.js";
import {chip, errorCarga, h, pestanasVista, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {conSigno, fecha, hace} from "../formato.js";

const FILTROS = [
  ["todas", "Todas"],
  ["importantes", "Importantes (IA)"],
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
  return true;
}

function dia(ts) {
  if (!ts) return "Sin fecha";
  const d = new Date(ts * 1000);
  const hoy = new Date();
  const ayer = new Date(Date.now() - 86400000);
  if (d.toDateString() === hoy.toDateString()) return "Hoy";
  if (d.toDateString() === ayer.toDateString()) return "Ayer";
  const t = d.toLocaleDateString("es-ES", {weekday: "long", day: "numeric", month: "long"});
  return t.charAt(0).toUpperCase() + t.slice(1);
}

const HORA = new Intl.DateTimeFormat("es-ES", {hour: "2-digit", minute: "2-digit"});
const hora = (ts) => HORA.format(new Date(ts * 1000));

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

function veredicto(n) {
  const a = n.ia;
  if (!a) return null;
  const [ts, cs] = SESGO[a.sesgo] || [a.sesgo, null];
  const [ti, ci] = IMPORTANCIA[a.importancia] || [a.importancia, null];
  return h("div", {clase: "noticia-ia"},
    h("div", {clase: "noticia-ia-cab"},
      h("small", {clase: "tenue"}, "Veredicto del analista de IA:"),
      chip(ts, cs, {punto: false, titulo: "Efecto probable en el precio, según la IA"}),
      chip(ti, ci, {punto: false}),
      (a.monedas || []).length ? h("small", {clase: "tenue"}, `afecta a ${a.monedas.join(", ")}`) : null),
    a.lectura ? h("p", {}, a.lectura) : null,
    h("small", {clase: "muy-tenue"}, "Es una opinión de la IA sobre el texto: puede equivocarse y no decide operaciones."));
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
    reemplazar(main, h("h1", {}, "Noticias cripto"), raiz);
    const cargar = async () => {
      try {
        const d = await obtener("/api/noticias");
        const zona = h("div", {});
        reemplazar(zona, ...cuerpo(d, zona));
        reemplazar(raiz, pestanasVista("noticias", [
          ["ultimas", "Últimas", () => zona],
          ["fuentes", "Fuentes", () => seccion(null, fuentes(d), h("p", {clase: "muy-tenue"},
            `Se leen solo estas fuentes, sin cuenta ni clave. Si una falla, las demás siguen. Último repaso: ${d.ts ? fecha(d.ts) : "nunca"}.`),
            h("p", {clase: "tenue"}, estadoIA(d.ia_estado)),
            h("p", {clase: "muy-tenue"}, "A la IA (Groq) solo se envía el texto público de cada noticia: nada de tu cuenta, " +
              "posiciones ni configuración. Tiene topes al día por modelo (consultas y tokens, por debajo del plan gratuito de Groq); " +
              "si el principal agota su cupo, sigue con el de reserva. Su respuesta se muestra como texto."))],
        ], "Noticias"));
      } catch (e) {
        reemplazar(raiz, errorCarga(`No se pudieron leer las noticias: ${e.message}`));
      }
    };
    await cargar();
    this.t = setInterval(() => { if (!raiz.isConnected) clearInterval(this.t); else cargar(); }, 300000);
  },
  salir() {
    clearInterval(this.t);
  },
};
