// NOTICIAS CRIPTO (03/12/2026, pedido por Roberto). Titulares de fuentes gratuitas (RSS públicos) con enlace a la noticia
// completa, las monedas que nombran (marcadas si están en una posición tuya, en la agresiva o en el piloto) y lo que hizo
// el precio antes y después. Solo lee /api/noticias. El texto viene de fuera: se pinta SIEMPRE como texto (dom.h usa
// textContent) y los enlaces se abren en otra pestaña sin enviar referer. Nada de esto decide operaciones.

import {obtener} from "../api.js";
import {chip, errorCarga, h, pestanasVista, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {conSigno, fecha, hace} from "../formato.js";

const FILTROS = [
  ["todas", "Todas"],
  ["tuyas", "Tus monedas"],
  ["piloto", "Mercados del piloto"],
  ["es", "En español"],
];
let filtro = "todas";

function pasa(n) {
  if (filtro === "tuyas") return (n.en_posicion || []).length || (n.en_agresiva || []).length;
  if (filtro === "piloto") return (n.en_piloto || []).length;
  if (filtro === "es") return n.idioma === "es";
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

function tarjeta(n) {
  return h("article", {clase: "noticia"},
    h("header", {},
      h("h3", {}, n.titulo),
      h("div", {clase: "noticia-meta tenue"},
        `${n.fuente_nombre || n.fuente} · ${n.publicada_ts ? hora(n.publicada_ts) : "sin hora"}`,
        n.idioma === "en" ? h("span", {clase: "idioma", title: "Noticia en inglés"}, " · EN") : null)),
    (n.monedas || []).length ? h("div", {clase: "noticia-monedas"}, monedas(n)) : null,
    n.resumen ? h("p", {clase: "noticia-resumen"}, n.resumen) : null,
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

function cuerpo(d, zona) {
  const botones = FILTROS.map(([id, t]) => h("button", {type: "button", "aria-pressed": String(id === filtro),
    onClick: () => { filtro = id; reemplazar(zona, ...cuerpo(d, zona)); }}, t));
  const seg = d.seguidas || {};
  const tuyas = [...new Set([...(seg.posiciones || []), ...(seg.agresiva || [])])];
  return [
    h("p", {clase: "tenue"}, d.nota),
    h("p", {clase: "tenue"}, `Actualizadas ${d.ts ? hace(d.ts, d.ahora) : "nunca"} · cada ${d.intervalo_min} min · ` +
      (tuyas.length ? `tus monedas ahora: ${tuyas.join(", ")}` : "sin posiciones abiertas")),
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
            `Se leen solo estas fuentes, sin cuenta ni clave. Si una falla, las demás siguen. Último repaso: ${d.ts ? fecha(d.ts) : "nunca"}.`))],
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
