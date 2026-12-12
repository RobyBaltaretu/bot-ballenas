// CENTRO DE INTELIGENCIA DE MERCADO (05/12/2026, pedido por Roberto). Lo pinta la vista Noticias con /api/inteligencia:
// acontecimientos (varias noticias del mismo hecho = un acontecimiento con todas sus fuentes), sus siete puntuaciones con
// el criterio de cada una (ⓘ), su estado e historial, el análisis profundo de la IA en 14 apartados (con sus versiones),
// el calendario, las alertas, el contexto de riesgo EN SOMBRA y la evaluación retrospectiva.
// MODO OBSERVACIÓN: nada de esto abre, cierra ni cambia operaciones. El texto viene de fuera (medios, organismos, IA): se
// pinta SIEMPRE como texto (dom.h usa textContent) y los enlaces se abren aparte sin referer.

import {chip, h, listaDef, plegable, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {ayuda} from "../info.js";
import {conSigno, fecha, fechaMin, hace} from "../formato.js";

const NIVEL = {critico: ["crítico", "mal"], alto: ["alto", "aviso"], moderado: ["moderado", "info"], bajo: ["bajo", null],
  irrelevante: ["irrelevante", null], agrupado: ["resumen", null]};
const ESTADO = {detectado: ["detectado", null], en_verificacion: ["en verificación", "aviso"], confirmado: ["confirmado", "ok"],
  en_seguimiento: ["en seguimiento", "info"], actualizado: ["actualizado", "info"], desmentido: ["desmentido", "mal"],
  resuelto: ["resuelto", null], archivado: ["archivado", null]};
const DIRECCION = {alcista: ["▲ alcista", "ok"], bajista: ["▼ bajista", "mal"], neutral: ["● neutral", null],
  mixto: ["◆ mixto", "aviso"], indeterminado: ["? indeterminado", null]};
const TIPO_HECHO = {amenaza_teorica: "amenaza teórica", demostracion_experimental: "demostración experimental",
  vulnerabilidad_explotable: "vulnerabilidad explotable", ataque_confirmado: "ataque confirmado", intencion: "intención",
  autorizacion: "autorización", operacion_confirmada: "operación confirmada", suspension_confirmada: "suspensión confirmada",
  movimiento_onchain_no_identificado: "movimiento on-chain sin identificar (no es una venta)", decision_oficial: "decisión oficial",
  dato_publicado: "dato publicado", declaracion: "declaración", dato_medido: "dato medido", rumor: "rumor", otro: "otro"};
const PUNTUACIONES = [["impacto", "Impacto"], ["sistemico", "Riesgo sistémico"], ["credibilidad", "Credibilidad"],
  ["relevancia", "Relevancia"], ["novedad", "Novedad"], ["urgencia", "Urgencia"], ["confianza", "Confianza del análisis"]];
const HORIZONTE = {inmediato: "inmediato (0-15 min)", intradia: "intradía (15 min-24 h)", corto: "corto (1-7 días)",
  medio: "medio (1-3 meses)", largo: "largo (3-12 meses o más)"};
const DESCONTADO = {conocido: "ya era conocido", programado: "estaba en el calendario", parcial: "descontado en parte",
  sorpresa: "sorpresa", ya_movido: "el precio ya se había movido", secundarios_pendientes: "faltan efectos secundarios",
  sin_informacion: "no hay información para saberlo"};
const ACCION = {vigilar: "vigilar", esperar_confirmacion: "esperar confirmación", alerta_riesgo: "alerta de riesgo", ninguna: "ninguna"};
const NIVEL_FUENTE = {1: ["N1 oficial", "ok"], 2: ["N2 medio", "info"], 3: ["N3 temprana", "aviso"]};

const cuando = fechaMin;           // F5-01 (A3-U-014): «dd/mm hh:mm UTC», como el resto del panel
function falta(ts, ahora) {
  const s = ts - ahora;
  if (s <= 0) return hace(ts, ahora);
  if (s < 3600) return `dentro de ${Math.round(s / 60)} min`;
  if (s < 2 * 86400) return `dentro de ${Math.round(s / 3600)} h`;
  return `dentro de ${Math.round(s / 86400)} días`;
}
const tituloDe = (e) => e.titulo_es || e.titulo || "(sin titular)";
const pctTxt = (v) => (v == null ? "—" : `${String(v).replace(".", ",")} %`);

function chipDe(mapa, k, opts) {
  const [t, c] = mapa[k] || [k || "—", null];
  return chip(t, c, {punto: false, ...opts});
}

export function criteriosAyuda(d, clave, nombre) {
  const t = (d.criterios || {})[clave];
  return t ? ayuda(nombre, t) : null;
}

// ------------------------------------------------------------------ piezas
function barras(e, d) {
  const p = e.puntuaciones || {};
  return h("div", {clase: "intel-barras"}, PUNTUACIONES.map(([k, t]) => h("div", {clase: "intel-barra"},
    h("span", {clase: "intel-barra-nombre"}, t, " ", criteriosAyuda(d, k, t)),
    h("span", {clase: ["intel-barra-pista", k === "sistemico" ? "sistemico" : null], estilo: {"--v": `${Math.max(0, Math.min(100, p[k] || 0))}%`}}),
    h("span", {clase: "intel-barra-valor"}, p[k] ?? "—"))));
}

function fuentesLista(e) {
  return h("ol", {clase: "intel-fuentes"}, (e.fuentes || []).map((f, k) => {
    const [tn, cn] = NIVEL_FUENTE[f.nivel] || ["N?", null];
    return h("li", {},
      h("span", {clase: "intel-ref"}, `F${k + 1}`), " ",
      chip(tn, cn, {punto: false, titulo: "Nivel de la fuente: 1 = oficial o primaria, 2 = medio especializado, 3 = detección temprana (no confirma sola)"}), " ",
      h("strong", {}, f.fuente_nombre || f.fuente), h("span", {clase: "tenue"}, ` · ${cuando(f.publicada_ts)} · `),
      f.rumor ? chip("rumor", "aviso", {punto: false}) : null,
      f.desmentido ? chip("desmiente", "mal", {punto: false}) : null,
      f.sospechosa ? chip("texto sospechoso (instrucciones para una IA)", "mal", {punto: false}) : null,
      h("div", {clase: "intel-fuente-titulo"}, f.titulo || ""),
      f.enlace ? h("a", {href: f.enlace, target: "_blank", rel: "noopener noreferrer nofollow"}, f.enlace) : null);
  }), e.n_fuentes > (e.fuentes || []).length ? h("li", {clase: "tenue"}, `… y ${e.n_fuentes - e.fuentes.length} fuentes más`) : null);
}

function reaccionTabla(e) {
  const r = e.reaccion;
  if (!r) return vacio("Sin precios archivados alrededor de la publicación.");
  const v = (x) => (x == null ? h("span", {clase: "tenue"}, "—") : h("span", {clase: x > 0 ? "sube" : x < 0 ? "baja" : null}, conSigno(x, 2, " %")));
  return tabla([
    {t: "Moneda", v: (x) => x.m},
    {t: "1 h antes", v: (x) => v(x.antes_1h), der: true},
    {t: "15 min después", v: (x) => v(x.despues_15m), der: true},
    {t: "1 h después", v: (x) => v(x.despues_1h), der: true},
    {t: "4 h después", v: (x) => v(x.despues_4h), der: true},
    {t: "24 h después", v: (x) => v(x.despues_24h), der: true},
  ], Object.entries(r).map(([m, x]) => ({m, ...x})), {titulo: "Lo que hizo el precio desde la primera publicación (coincidencia en el tiempo, no causa)"});
}

function historial(e) {
  return h("ol", {clase: "intel-historial"}, (e.historial || []).map((x) =>
    h("li", {}, h("span", {clase: "tenue"}, cuando(x.ts)), " ", chipDe(ESTADO, x.estado), " ", x.motivo || "")));
}

function apartado(n, titulo, ...cuerpo) {
  const hijos = cuerpo.flat().filter((x) => x !== null && x !== undefined && x !== "");
  return h("section", {clase: "intel-apartado"}, h("h4", {}, `${n}. ${titulo}`),
    hijos.length ? hijos : h("p", {clase: "tenue"}, "— sin dato"));
}

const parrafo = (t) => (t ? h("p", {}, t) : null);

function refs(fs) {
  return (fs || []).map((r) => h("span", {clase: "intel-ref", title: "Fuente citada (lista de fuentes más abajo)"}, r));
}

const PCT1 = new Intl.NumberFormat("es-ES", {maximumFractionDigits: 1});

/** F3-02 (A3-U-013): acierto medido de los análisis (pestaña Evaluación) para ponerlo al lado de su conclusión. */
export function aciertoAnalisis(d) {
  const r = d?.evaluacion?.por_horizonte?.["24h"];
  if (!r || !r.n) return "Acierto a 24 h de estos análisis: aún sin medir.";
  const ic = r.ic_frente_siempre_alcista_pp;
  const ventaja = r.concluyente && Array.isArray(ic) && ic[0] > 0;
  return `Acierto a 24 h de estos análisis: ${PCT1.format(r.acierto_pct)} % en ${r.n} casos y ${r.dias} días ` +
    `(decir siempre «alcista»: ${PCT1.format(r.siempre_alcista_pct)} %)` +
    (r.concluyente ? (ventaja ? "." : ": no se distingue de la referencia.") : ": no concluyente (hacen falta 30 días).");
}

function conclusionIA(texto, d) {
  return texto ? h("div", {clase: "opinion-ia"},
    h("small", {clase: "opinion-ia-rotulo"}, "Opinión de la IA (sin evidencia de que acierte)"),
    h("p", {clase: "intel-conclusion"}, texto),
    h("small", {clase: "opinion-ia-acierto"}, aciertoAnalisis(d))) : null;
}

function hecho(x) {
  const sin = x.verificado === false;
  return h("li", {}, x.texto, " ", refs(x.fuentes),
    sin ? h("small", {clase: "sin-verificar", title: "Lleva cifras que no están en las fuentes que cita: " +
      (x.cifras_sin_verificar || []).join(", ")}, " (cifra sin verificar)") : null);
}

function informeCompleto(e, d) {
  const i = e.informe;
  const esc = i.escenarios || {};
  const per = i.perspectivas || {};
  const con = i.conclusion || {};
  const ESC = [["alcista", "Alcista"], ["base", "Base"], ["bajista", "Bajista"]];
  const PER = [["macro", "Macro"], ["fundamental", "Fundamental y on-chain"], ["tecnica", "Técnica"], ["derivados", "Derivados y flujos"], ["riesgos", "Gestor de riesgos (abogado del diablo)"]];
  return h("div", {clase: "intel-informe"},
    apartado(1, "Titular y resumen", h("p", {}, h("strong", {}, i.titulo_es || "")), parrafo(i.resumen_es)),
    apartado(2, "Qué ha ocurrido", parrafo(i.que_ocurrio)),
    apartado(3, "Por qué importa", parrafo(i.por_que_importa)),
    apartado(4, "Hechos confirmados", (i.hechos || []).length ? h("ul", {}, i.hechos.map(hecho)) : null),
    apartado(5, "Lo que NO está confirmado", (i.no_confirmado || []).length ? h("ul", {}, i.no_confirmado.map((x) =>
      h("li", {}, chip(x.tipo || "?", "aviso", {punto: false}), " ", x.texto))) : null,
    h("p", {clase: "tenue"}, `Tipo de hecho: ${TIPO_HECHO[i.tipo_hecho] || i.tipo_hecho || "—"} · verificación: ${i.verificacion || "—"}`)),
    apartado(6, "Activos afectados", (i.activos || []).length ? tabla([
      {t: "Activo", v: (a) => a.ticker},
      {t: "Relación", v: (a) => a.relacion || "—"},
      {t: "Dirección probable", v: (a) => chipDe(DIRECCION, a.direccion)},
      {t: "Intensidad", v: (a) => a.intensidad || "—"},
    ], i.activos) : null),
    apartado(7, "Horizonte temporal", (i.horizontes || []).length ? h("ul", {}, i.horizontes.map((x) =>
      h("li", {}, h("strong", {}, HORIZONTE[x.horizonte] || x.horizonte), " ", chipDe(DIRECCION, x.direccion), " ", x.nota || ""))) : null),
    apartado(8, "Contexto cuantitativo", parrafo(i.contexto_cuantitativo), reaccionTabla(e)),
    apartado(9, "¿Estaba descontado?", i.descontado ? h("p", {}, h("strong", {}, DESCONTADO[i.descontado.estado] || i.descontado.estado || "—"),
      i.descontado.explicacion ? ` — ${i.descontado.explicacion}` : "") : null),
    apartado(10, "Escenarios", ESC.filter(([k]) => esc[k]).map(([k, t]) => h("div", {clase: ["intel-escenario", `esc-${k}`]},
      h("strong", {}, t), parrafo(esc[k].descripcion),
      listaDef([["Condiciones", esc[k].condiciones], ["Lo invalida", esc[k].invalidacion], esc[k].rango ? ["Rango", esc[k].rango] : null])))),
    apartado(11, "Cinco perspectivas", listaDef(PER.filter(([k]) => per[k]).map(([k, t]) => [t, per[k]]))),
    apartado(12, "Lo que va en contra", (i.en_contra || []).length ? h("ul", {}, i.en_contra.map((x) => h("li", {}, x))) : null),
    apartado(13, "Qué vigilar", (i.vigilar || []).length ? h("ul", {}, i.vigilar.map((x) =>
      h("li", {}, h("strong", {}, x.que || ""), x.umbral ? ` · ${x.umbral}` : ""))) : null),
    apartado(14, "Conclusión", conclusionIA(con.texto || "", d), listaDef([
      ["¿Es importante?", con.importante], ["Riesgo", con.riesgo], ["Oportunidad", con.oportunidad], ["Falta saber", con.falta],
      ["Acción sugerida (solo informativa)", ACCION[con.accion] || con.accion], ["Confianza", i.confianza]])),
    h("p", {clase: "muy-tenue"}, `Análisis v${i.version || 1} de ${cuando(i.ts)} (${i.motivo || "—"}) · modelo ${String(i.modelo || "—").replace(/^openai\//, "")}. ` +
      "Opinión de una IA con los datos públicos citados: puede equivocarse y no decide operaciones."));
}

function detalle(e, d) {
  const v = e.verificacion || {};
  return h("div", {clase: "intel-detalle"},
    barras(e, d),
    listaDef([
      ["Categoría", e.categoria_nombre || e.categoria],
      ["Clasificación interna (no verifica el hecho)", TIPO_HECHO[e.tipo_hecho] || e.tipo_hecho],
      ["Verificación", `${v.fuentes ?? "?"} medios, ${v.independientes ?? "?"} independientes, mejor nivel N${v.nivel ?? "?"}` +
        (v.oficial ? " · hay fuente oficial" : "") + (v.todas_rumor ? " · todo son rumores" : "") + (v.desmentido ? " · hay un desmentido" : "")],
      e.transferencia_exchange ? ["Ojo", "Transferencia a un exchange: NO implica una venta."] : null,
      e.programado ? ["Calendario", `${e.programado.nombre || e.programado.tipo} (${e.programado.fecha || ""}): era conocido de antemano`] : null,
      e.usd ? ["Cifra en dólares", `${new Intl.NumberFormat("es-ES", {notation: "compact"}).format(e.usd)} $`] : null,
      ["Primera publicación", cuando(e.primera_publicacion_ts)],
      ["Detectado", cuando(e.deteccion_ts)],
      e.pide_informe ? ["Análisis pendiente", e.pide_informe] : null,
    ]),
    e.informe ? informeCompleto(e, d) : h("div", {clase: "intel-sin-informe"},
      e.ia_ligera ? [h("p", {}, h("strong", {}, "Lectura rápida de la IA: "), e.ia_ligera.lectura || e.ia_ligera.resumen_es || ""),
        e.ia_ligera.analisis ? parrafo(e.ia_ligera.analisis) : null] : null,
      e.lectura ? parrafo(e.lectura) : null,
      h("p", {clase: "tenue"}, "Sin análisis profundo: solo se pide para acontecimientos de impacto suficiente (o cuando cambia algo " +
        "material), con un tope diario."),
      e.reaccion ? reaccionTabla(e) : null),
    (e.versiones || []).length > 1 ? plegable(`Versiones del análisis (${e.versiones.length}; ninguna se sobrescribe)`, false,
      tabla([{t: "Versión", v: (x) => x.version}, {t: "Cuándo", v: (x) => cuando(x.ts)}, {t: "Motivo", v: (x) => x.motivo || "—"},
        {t: "Confianza", v: (x) => x.confianza || "—"}, {t: "Conclusión", v: (x) => x.conclusion || "—"}], e.versiones)) : null,
    (e.relacionados || []).length ? plegable(`Relacionados (${e.relacionados.length})`, false, h("ul", {}, e.relacionados.map((r) =>
      h("li", {}, h("span", {clase: "tenue"}, `${cuando(r.ts)} · ${r.tipo === "anomalia" ? "dato de mercado" : r.tipo || ""} · `), r.titulo || r.id)))) : null,
    plegable(`Fuentes (${e.n_fuentes || 0})`, true, fuentesLista(e)),
    plegable("Historial del acontecimiento", false, historial(e)));
}

export function tarjetaEvento(e, d) {
  const p = e.puntuaciones || {};
  const dirs = Object.entries(e.direcciones || {}).slice(0, 4);
  const cuerpo = h("div", {});
  let abierto = false;
  const boton = h("button", {type: "button", clase: "intel-abrir", "aria-expanded": "false", onClick: () => {
    abierto = !abierto;
    boton.setAttribute("aria-expanded", String(abierto));
    boton.textContent = abierto ? "Cerrar el análisis" : (e.informe ? "Ver el análisis completo" : "Ver detalle y fuentes");
    reemplazar(cuerpo, abierto ? detalle(e, d) : null);
  }}, e.informe ? "Ver el análisis completo" : "Ver detalle y fuentes");
  return h("article", {clase: ["intel-evento", `nivel-${e.nivel_impacto || "bajo"}`]},
    h("header", {},
      h("div", {clase: "intel-chips"},
        chipDe(NIVEL, e.nivel_impacto, {titulo: "Impacto estimado por el modelo; no indica que el hecho esté verificado"}),
        chipDe(ESTADO, e.estado),
        chip(e.categoria_nombre || e.categoria || "—", null, {punto: false}),
        e.origen === "anomalia" ? chip("dato medido", "info", {punto: false, titulo: "Lo detectó el bot en sus datos de mercado, no una noticia"}) : null,
        e.origen === "stablecoin" ? chip("stablecoin", "info", {punto: false}) : null,
        (e.en_posicion || []).length ? chip(`en tu posición: ${e.en_posicion.join(", ")}`, "aviso", {punto: false}) : null),
      h("h3", {}, tituloDe(e)),
      e.titulo_es && e.titulo && e.titulo_es !== e.titulo ? h("div", {clase: "muy-tenue intel-original"}, `Original: ${e.titulo}`) : null,
      h("div", {clase: "tenue intel-meta"}, `${cuando(e.primera_publicacion_ts)} · ${e.n_fuentes || 0} fuente${e.n_fuentes === 1 ? "" : "s"}` +
        ` · impacto estimado ${p.impacto ?? "—"} · credibilidad estimada ${p.credibilidad ?? "—"}` + (p.sistemico >= 40 ? ` · sistémico ${p.sistemico}` : "")),
      e.tipo_hecho ? h("p", {clase: "muy-tenue"}, `Clasificación interna: ${TIPO_HECHO[e.tipo_hecho] || e.tipo_hecho}. Verificación: ${(ESTADO[e.estado] || [e.estado || "no disponible"])[0]}.`) : null),
    h("p", {clase: "muy-tenue"}, "Relevancia estimada de mercado: ", p.relevancia ?? "no evaluada", ". ",
      "Impacto directo en BTC/ETH no evaluado."),
    e.resumen_es || e.informe?.resumen_es ? h("p", {clase: "intel-resumen"}, e.resumen_es || e.informe.resumen_es) :
      (e.ia_ligera?.lectura ? h("p", {clase: "intel-resumen"}, e.ia_ligera.lectura) : null),
    (e.monedas || []).length || dirs.length ? h("div", {clase: "intel-chips"},
      dirs.length ? dirs.map(([m, x]) => chipDe(DIRECCION, x, {titulo: `${m}: dirección probable según el análisis`})).map((c, k) => [h("strong", {}, dirs[k][0]), c])
        : (e.monedas || []).slice(0, 6).map((m) => chip(m, null))) : null,
    conclusionIA(e.informe?.conclusion?.texto, d),
    boton, cuerpo);
}

// ------------------------------------------------------------------ filtros
const SECCIONES = [
  ["todos", "Todos los activos", (e) => !["resuelto", "archivado"].includes(e.estado)],
  ["criticas", "Críticas y altas", (e) => ["critico", "alto"].includes(e.nivel_impacto) && !["resuelto", "archivado", "desmentido"].includes(e.estado)],
  ["seguimiento", "En seguimiento", (e) => ["en_seguimiento", "actualizado", "en_verificacion"].includes(e.estado)],
  ["institucional", "Institucional", (e) => e.categoria === "institucional"],
  ["tecnologia", "Riesgos tecnológicos", (e) => e.categoria === "tecnologia"],
  ["sistemico", "Sistémicos", (e) => (e.puntuaciones?.sistemico || 0) >= 50],
  ["mercado", "Datos de mercado", (e) => e.origen !== "noticias"],
  ["desmentidos", "Desmentidos", (e) => e.estado === "desmentido"],
  ["cerrados", "Resueltos", (e) => e.estado === "resuelto"],
];
const filtros = {seccion: "todos", moneda: "", categoria: "", estado: "", direccion: "", fuente: "", nivel_fuente: "", confianza: "",
  horizonte: "", fecha: "", impacto: ""};

function opciones(nombre, actual, pares) {
  return h("select", {"aria-label": nombre, onChange: null}, h("option", {value: ""}, nombre),
    pares.map(([v, t]) => h("option", {value: v, selected: v === actual ? true : null}, t)));
}

function pasaFiltros(e, ahora) {
  const f = filtros;
  if (f.moneda && !(e.monedas || []).includes(f.moneda) && !(f.moneda in (e.direcciones || {}))) return false;
  if (f.categoria && e.categoria !== f.categoria) return false;
  if (f.estado && e.estado !== f.estado) return false;
  if (f.impacto && e.nivel_impacto !== f.impacto) return false;
  if (f.direccion && !Object.values(e.direcciones || {}).includes(f.direccion)) return false;
  if (f.fuente && !(e.fuentes || []).some((x) => x.fuente === f.fuente)) return false;
  if (f.nivel_fuente && String(e.verificacion?.nivel) !== f.nivel_fuente) return false;
  if (f.confianza && e.informe?.confianza !== f.confianza) return false;
  if (f.horizonte && !(e.informe?.horizontes || []).some((x) => x.horizonte === f.horizonte) && e.horizonte !== f.horizonte) return false;
  if (f.fecha && (ahora - (e.primera_publicacion_ts || 0)) > Number(f.fecha) * 3600) return false;
  return true;
}

export function acontecimientos(d) {
  const zona = h("div", {});
  const evs = d.acontecimientos || [];
  const monedas = [...new Set(evs.flatMap((e) => [...(e.monedas || []), ...Object.keys(e.direcciones || {})]))].sort();
  const fuentes = [...new Map(evs.flatMap((e) => (e.fuentes || []).map((f) => [f.fuente, f.fuente_nombre || f.fuente]))).entries()];
  const selects = [
    ["moneda", "Activo", monedas.map((m) => [m, m])],
    ["impacto", "Impacto", Object.entries(NIVEL).filter(([k]) => k !== "agrupado").map(([k, [t]]) => [k, t])],
    ["direccion", "Dirección", Object.entries(DIRECCION).map(([k, [t]]) => [k, t])],
    ["categoria", "Categoría", Object.entries(d.categorias || {})],
    ["estado", "Estado", Object.entries(ESTADO).map(([k, [t]]) => [k, t])],
    ["fuente", "Fuente", fuentes],
    ["nivel_fuente", "Nivel de fuente", [["1", "N1 oficial"], ["2", "N2 medio"], ["3", "N3 temprana"]]],
    ["confianza", "Confianza", [["alta", "alta"], ["media", "media"], ["baja", "baja"]]],
    ["horizonte", "Horizonte", Object.entries(HORIZONTE)],
    ["fecha", "Fecha", [["6", "últimas 6 h"], ["24", "últimas 24 h"], ["168", "últimos 7 días"]]],
  ].map(([k, nombre, pares]) => {
    const s = opciones(nombre, filtros[k], pares);
    s.addEventListener("change", () => { filtros[k] = s.value; pintar(); });
    return s;
  });
  const secciones = SECCIONES.map(([id, t]) => h("button", {type: "button", "aria-pressed": String(id === filtros.seccion),
    onClick: (ev) => { filtros.seccion = id; [...ev.target.parentNode.children].forEach((b) => b.setAttribute("aria-pressed", String(b === ev.target))); pintar(); }}, t));
  function pintar() {
    const fn = SECCIONES.find((x) => x[0] === filtros.seccion)[2];
    const filas = evs.filter(fn).filter((e) => pasaFiltros(e, d.ahora));
    reemplazar(zona, filas.length ? h("div", {clase: "intel-lista"}, filas.map((e) => tarjetaEvento(e, d)))
      : vacio(evs.length ? "Ningún acontecimiento con estos filtros." : "Todavía no hay acontecimientos: se forman con las noticias y los datos del bot."));
  }
  pintar();
  return [
    h("div", {clase: "pestanas filtros-noticias", role: "group", "aria-label": "Secciones"}, secciones),
    h("div", {clase: "intel-filtros", role: "group", "aria-label": "Filtros"}, selects),
    zona,
  ];
}

// ------------------------------------------------------------------ resumen
export function resumen(d, irA) {
  const c = d.contexto || {};
  const evs = (d.acontecimientos || []).filter((e) => !["resuelto", "archivado"].includes(e.estado));
  const cuenta = (fn) => evs.filter(fn).length;
  const top = evs.filter((e) => (Math.max(e.puntuaciones?.impacto || 0, e.puntuaciones?.sistemico || 0) >= 40) && e.estado !== "desmentido").slice(0, 5);
  const a24 = (d.alertas || []).filter((a) => d.ahora - a.ts < 86400).length;
  const kpi = (valor, etiqueta, clase, extra) => h("div", {clase: ["intel-kpi", clase]}, h("strong", {}, String(valor)), h("span", {}, etiqueta, extra ? [" ", extra] : null));
  const [tn, cn] = NIVEL[c.nivel] || ["—", null];
  const sc = (d.stablecoins?.filas || []).filter((s) => Math.abs((s.precio || 1) - 1) >= 0.005);
  return [
    h("div", {clase: "intel-kpis"},
      // F3-02 (A3-I-005): es una puntuación heurística sin calibrar: en gris y sin el color de «nivel»
      kpi(c.riesgo_informativo ?? "—", `puntuación heurística (sin calibrar) · ${tn}`, "k-heuristico",
        ayuda("Puntuación de riesgo informativo", `${c.formula || "Media de los 3 acontecimientos activos de más peso."} ` +
          "Regla escrita y SIN CALIBRAR: no es una probabilidad ni dice que el mercado vaya a moverse; la pestaña Evaluación " +
          "dirá si sirve. Solo informa; no cambia ninguna operación.")),
      kpi(cuenta((e) => e.nivel_impacto === "critico"), "críticos", cuenta((e) => e.nivel_impacto === "critico") ? "k-mal" : null),
      kpi(cuenta((e) => e.nivel_impacto === "alto"), "altos", null),
      kpi(cuenta((e) => e.estado === "en_verificacion"), "en verificación", null),
      kpi(cuenta((e) => e.estado === "desmentido"), "desmentidos", null),
      kpi(a24, "alertas en 24 h", null)),
    h("p", {clase: "tenue"}, d.nota),
    sc.length ? seccion("Stablecoins fuera de su paridad", tabla([{t: "Stablecoin", v: (s) => s.simbolo}, {t: "Precio", v: (s) => `${s.precio} $`, der: true},
      {t: "Desvío", v: (s) => conSigno((s.precio - 1) * 100, 2, " %"), der: true}], sc)) : null,
    (c.conflictos || []).length ? seccion("Choques con tus posiciones (solo aviso)",
      h("ul", {clase: "intel-conflictos"}, c.conflictos.map((x) => h("li", {}, chip(`${x.moneda} ${x.lado}`, "aviso", {punto: false}), " frente a ",
        chipDe(DIRECCION, x.direccion), ` · impacto ${x.impacto} · ${x.titulo}`))),
      h("p", {clase: "muy-tenue"}, "Un acontecimiento con dirección contraria a una posición abierta. Nadie cierra ni cambia nada por esto.")) : null,
    seccion("Lo más importante ahora", top.length ? h("div", {clase: "intel-lista"}, top.map((e) => tarjetaEvento(e, d)))
      : vacio("Nada de impacto moderado o mayor ahora mismo."),
    evs.length > top.length ? h("button", {type: "button", clase: "boton", onClick: () => irA("acontecimientos")}, `Ver los ${evs.length} acontecimientos activos`) : null),
    (c.propuestas || []).length ? seccion("Propuestas en sombra", h("ul", {}, c.propuestas.map((x) => h("li", {}, x))),
      h("p", {clase: "muy-tenue"}, c.nota || "")) : null,
    (c.monedas || []).length ? seccion("Monedas con más carga informativa", tabla([
      {t: "Moneda", v: (x) => x.moneda}, {t: "Acontecimientos", v: (x) => x.acontecimientos, der: true},
      {t: "Impacto máximo", v: (x) => x.impacto_max, der: true}, {t: "Alcistas", v: (x) => x.alcistas, der: true},
      {t: "Bajistas", v: (x) => x.bajistas, der: true}], c.monedas)) : null,
    c.mercado ? h("p", {clase: "tenue"}, `BTC ${c.mercado.por_encima ? "por encima" : "por debajo"} de su media de 200 velas de 4 h · ` +
      `24 h ${conSigno(c.mercado.cambio_24h_pct, 2, " %")} · 7 d ${conSigno(c.mercado.cambio_7d_pct, 2, " %")}`) : null,
    seccion("Próximos catalizadores", avisoCalendario(d), calendarioTabla((d.catalizadores || []).slice(0, 3), d)),
  ];
}

// F3-03 (A3-I-015): si las fechas copiadas se acaban, la tabla vacía no significa «no hay citas».
function avisoCalendario(d) {
  const c = d.calendario_cobertura;
  return c && !c.cubre && c.aviso ? h("p", {clase: "aviso"}, c.aviso) : null;
}

function calendarioTabla(filas, d) {
  return tabla([
    {t: "Cuándo", v: (x) => `${cuando(x.ts)} · ${falta(x.ts, d.ahora)}`},
    {t: "Cita", v: (x) => x.nombre},
    {t: "Fuente", v: (x) => x.fuente || "—"},
    {t: "Consenso", v: (x) => x.consenso ?? h("span", {clase: "tenue"}, "no disponible")},
  ], filas, {vacioTexto: "Sin citas en el calendario en los próximos días."});
}

export function calendario(d) {
  const prog = (d.acontecimientos || []).filter((e) => e.programado);
  return [
    seccion("Próximas citas (45 días)", avisoCalendario(d), calendarioTabla(d.catalizadores || [], d),
      h("p", {clase: "muy-tenue"}, "FOMC e IPC de EE. UU. copiados de federalreserve.gov y bls.gov. Sin previsiones de consenso integradas: " +
        "la sorpresa frente a lo esperado no se puede medir y no se inventa.")),
    prog.length ? seccion("Noticias de citas programadas", h("div", {clase: "intel-lista"}, prog.map((e) => tarjetaEvento(e, d)))) : null,
  ];
}

export function alertas(d) {
  const CLASE = {nueva: ["nueva", "info"], "actualización": ["actualización", "aviso"], resumen: ["resumen", null]};
  return [
    h("p", {clase: "tenue"}, "Un acontecimiento da UNA alerta (no una por medio); vuelve a avisar solo si cambia algo material (estado, nivel " +
      "o llega una fuente oficial), con enfriamiento y un tope por hora (lo que sobra se agrupa). Solo en el panel salvo que actives Telegram."),
    tabla([
      {t: "Cuándo", v: (a) => cuando(a.ts)},
      {t: "Clase", v: (a) => chipDe(CLASE, a.clase)},
      {t: "Nivel", v: (a) => chipDe(NIVEL, a.nivel)},
      {t: "Estado", v: (a) => (a.estado ? chipDe(ESTADO, a.estado) : "—")},
      {t: "Acontecimiento", v: (a) => a.titulo || "—"},
      {t: "Monedas", v: (a) => (a.monedas || []).join(", ") || "—"},
      {t: "Impacto · sistémico · credibilidad", v: (a) => (a.impacto == null ? "—" : `${a.impacto} · ${a.sistemico} · ${a.credibilidad}`), der: true},
    ], d.alertas || [], {vacioTexto: "Sin alertas todavía."}),
  ];
}

// ------------------------------------------------------------------ evaluación
function resumenFila(x) {
  if (!x || !x.n) return chip("sin casos aún", null, {punto: false});
  // F2-03: la unidad es el día del análisis; concluyente solo con 30 días distintos.
  if (!x.concluyente) return chip(`${x.n} casos en ${x.dias ?? "?"} días: no concluyente`, "aviso", {punto: false});
  const ic = x.ic_frente_siempre_alcista_pp;
  if (ic && ic[0] > 0) return chip("mejor que «siempre alcista»", "ok", {punto: false});
  if (ic && ic[1] < 0) return chip("peor que «siempre alcista»", "mal", {punto: false});
  return chip("no se distingue de «siempre alcista»", "aviso", {punto: false});
}

const difIc = (v, ic) => (v == null ? "—" : `${conSigno(v, 1, " pp")}${ic ? ` [${conSigno(ic[0], 1)}; ${conSigno(ic[1], 1)}]` : ""}`);

function tablaResumen(titulo, obj, nombre = "Grupo") {
  const filas = Object.entries(obj || {}).map(([k, x]) => ({k, ...x}));
  return tabla([
    {t: nombre, v: (x) => x.k},
    {t: "Casos", v: (x) => x.n, der: true},
    {t: "Días", v: (x) => x.dias ?? "—", der: true},
    {t: "Acierta la dirección", v: (x) => pctTxt(x.acierto_pct), der: true},
    {t: "«Siempre alcista»", v: (x) => pctTxt(x.siempre_alcista_pct), der: true},
    {t: "Diferencia (IC90 por días)", v: (x) => difIc(x.frente_siempre_alcista_pp, x.ic_frente_siempre_alcista_pp), der: true},
    {t: "Mov. a favor", v: (x) => (x.mov_favor_pct == null ? "—" : conSigno(x.mov_favor_pct, 2, " %")), der: true},
    {t: "Ajustado por BTC", v: (x) => (x.mov_favor_ajustado_pct == null ? "—" : conSigno(x.mov_favor_ajustado_pct, 2, " %")), der: true},
    {t: "Lectura", v: resumenFila},
  ], filas, {titulo, vacioTexto: "Sin casos todavía."});
}

export function evaluacion(d, marcadorViejo) {
  const e = d.evaluacion || {};
  if (!e.ts) return [vacio("La evaluación se calcula cada 30 minutos en el panel; todavía no hay ninguna."), marcadorViejo];
  const fp = e.falsos_positivos || {}, fn = e.falsos_negativos || {}, lat = e.latencia || {}, co = e.coste || {};
  return [
    h("p", {clase: "tenue"}, `${e.predicciones} predicciones congeladas (cada análisis guarda lo que dijo y el precio conocido entonces). ` +
      `Los casos del mismo día no son independientes: con menos de ${e.min_casos} días distintos nada es concluyente. Calculado ${hace(e.ts, d.ahora)}.`),
    tablaResumen("Por horizonte (precios POSTERIORES al análisis)", e.por_horizonte, "Horizonte"),
    tablaResumen("En el horizonte que dijo el análisis", {"su horizonte": e.en_su_horizonte}, "—"),
    plegable("Por categoría, fuente y activo", false, tablaResumen("Por categoría", e.por_categoria, "Categoría"),
      tablaResumen("Por fuente principal", e.por_fuente, "Fuente"), tablaResumen("Por activo", e.por_activo, "Activo")),
    plegable("Por modelo de IA", false, tablaResumen("Según el modelo que hizo el análisis", e.por_modelo, "Modelo")),
    plegable("Calibración", false, tablaResumen("Según la confianza que declaró la IA", e.calibracion_confianza, "Confianza"),
      tabla([{t: "Nivel de impacto", v: (x) => x.k}, {t: "Casos", v: (x) => x.n, der: true}, {t: "Días", v: (x) => x.dias ?? "—", der: true},
        {t: "Movimiento medio a 24 h (en valor absoluto)", v: (x) => pctTxt(x.mov_abs_medio_pct), der: true},
        {t: "Lectura", v: (x) => (x.concluyente ? "concluyente" : "no concluyente")}],
      Object.entries(e.calibracion_impacto || {}).map(([k, x]) => ({k, ...x})), {titulo: "¿Se mueve más lo que se puntúa con más impacto?", vacioTexto: "Sin casos."})),
    listaDef([
      ["Falsos positivos", fp.altos_o_criticos ? `${fp.sin_movimiento} de ${fp.altos_o_criticos} (${pctTxt(fp.tasa_pct)})` : "sin casos"],
      ["Criterio", fp.criterio],
      ["Falsos negativos", fn.movimientos ? `${fn.sin_aviso} de ${fn.movimientos} movimientos (${pctTxt(fn.tasa_pct)})` : "sin casos"],
      ["Criterio", fn.criterio],
      ["Latencia de detección (mediana)", lat.deteccion_min == null ? null : `${lat.deteccion_min} min`],
      ["Latencia del análisis (mediana)", lat.analisis_min == null ? null : `${lat.analisis_min} min`],
      ["Brier", e.brier?.aplica ? "—" : `no aplica: ${e.brier?.motivo || ""}`],
      ["Coste en 30 días", `${co.informes_30d ?? 0} análisis profundos · ${co.unidades_informes_30d ?? 0} tokens` +
        (co.unidades_por_acontecimiento ? ` · ~${co.unidades_por_acontecimiento} por acontecimiento relevante` : "")],
    ]),
    h("p", {clase: "muy-tenue"}, e.nota || ""),
    seccion("Posturas de compra o venta por noticia (marcador anterior)", marcadorViejo),
  ];
}

export function fuentesInfo(d, estadoFuentes) {
  const est = estadoFuentes || {};
  const ESTADO_F = {ok: ["al día", "ok"], error: ["falla", "mal"], apagada: ["apagada", null]};
  const TIPO = {oficial: "oficial", medio: "medio", tecnica: "técnica", dato: "dato", calendario: "calendario"};
  return [
    tabla([
      {t: "Fuente", v: (f) => f.nombre},
      {t: "Nivel", v: (f) => chipDe(NIVEL_FUENTE, f.nivel)},
      {t: "Tipo", v: (f) => TIPO[f.tipo] || f.tipo || "—"},
      {t: "Cada", v: (f) => (f.cada_min ? `${f.cada_min} min` : "—"), der: true},
      {t: "Idioma", v: (f) => f.idioma},
      {t: "Estado", v: (f) => { if (["datos_bot", "defillama", "calendario"].includes(f.id)) return "—"; const x = est[f.id];
        const [t, c] = ESTADO_F[x?.estado] || ["sin leer todavía", "aviso"]; return chip(t, c, {titulo: x?.error || ""}); }},
      {t: "Última lectura", v: (f) => (est[f.id]?.ts ? hace(est[f.id].ts, d.ahora) : "—")},
    ], d.fuentes_info || [], {titulo: "Fuentes (públicas y gratuitas, sin claves)"}),
    h("p", {clase: "muy-tenue"}, "N1 = organismo oficial o fuente primaria; N2 = medio especializado; N3 = detección temprana, que nunca " +
      "confirma un rumor por sí sola. Las fuentes oficiales tienen más prioridad y se leen más a menudo."),
    seccion("Cómo se puntúa", listaDef(PUNTUACIONES.map(([k, t]) => [t, (d.criterios || {})[k]]))),
  ];
}
