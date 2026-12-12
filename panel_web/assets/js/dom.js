// Construcción del DOM SIN innerHTML: todo texto dinámico (monedas, motivos, errores del exchange, logs...) entra
// como textContent. Así ningún dato puede convertirse en HTML o script.

import {marcarEntrada} from "./anim.js";   // (anim.js importa h de aquí: ciclo inocuo, solo se usan dentro de funciones)

const EVENTO = /^on[A-Z]/;

export function h(etiqueta, atributos, ...hijos) {
  const el = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(atributos || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "clase") el.className = Array.isArray(v) ? v.filter(Boolean).join(" ") : v;
    else if (k === "texto") el.textContent = String(v);
    else if (EVENTO.test(k)) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "estilo") {                                         // CSSOM: permitido por la CSP
      for (const [p, val] of Object.entries(v)) { if (p.startsWith("--")) el.style.setProperty(p, val); else el.style[p] = val; }
    }
    else if (k === "valor") el.value = v;
    else if (k === "marcado") el.checked = !!v;
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  agregar(el, hijos);
  return el;
}

export function agregar(el, hijos) {
  for (const x of hijos.flat(Infinity)) {
    if (x === null || x === undefined || x === false) continue;
    el.append(x instanceof Node ? x : document.createTextNode(String(x)));
  }
  return el;
}

export function reemplazar(el, ...hijos) {
  // F5-02 (A3-U-018): un repintado no pliega lo que el usuario desplegó (ni despliega lo que plegó). Solo dentro de
  // una vista: al cambiar de vista (<main> entero) cada desplegable empieza como lo pinta su vista.
  const previos = el.tagName === "MAIN" ? null : estadoDesplegables(el);
  el.replaceChildren();
  agregar(el, hijos);
  if (previos?.size) restaurarDesplegables(el, previos);
  return el;
}

/** Clave estable de un <details>: `data-clave` si la tiene; si no, el texto del resumen sin cifras (los recuentos
 *  cambian entre sondeos) y su orden entre los que se llaman igual. */
function clavesDesplegables(el) {
  const vistas = new Map();
  return [...el.querySelectorAll("details")].map((d) => {
    const base = d.dataset.clave || (d.querySelector(":scope > summary")?.textContent || "").replace(/[\d.,]+/g, "#").trim();
    const n = vistas.get(base) || 0;
    vistas.set(base, n + 1);
    return [`${base}§${n}`, d];
  });
}

export function estadoDesplegables(el) {
  return new Map(clavesDesplegables(el).map(([k, d]) => [k, d.open]));
}

export function restaurarDesplegables(el, previos) {
  for (const [k, d] of clavesDesplegables(el)) if (previos.has(k)) d.open = previos.get(k);
}

export const $ = (id) => document.getElementById(id);

/** ¿Está el usuario escribiendo o eligiendo algo dentro de 'raiz'? Entonces no se repinta (no se pierde lo escrito). */
export function escribiendo(raiz) {
  const a = document.activeElement;
  return !!(raiz && a && a !== raiz && raiz.contains(a) && ["INPUT", "SELECT", "TEXTAREA"].includes(a.tagName));
}

// Pestaña elegida por vista: solo en memoria (vuelve a la primera al recargar).
const PESTANA_ELEGIDA = new Map();
export function elegirPestana(clave, id) { PESTANA_ELEGIDA.set(clave, id); }
export function pestanaElegida(clave) { return PESTANA_ELEGIDA.get(clave); }

/** Pestañas de una vista: parten una página larga en pantallas cortas (18/11/2026, sin scroll infinito).
 *  opciones: [[id, título, () => contenido]]. Solo se construye la pestaña visible. Devuelve el elemento. */
export function pestanasVista(clave, opciones, etiqueta = "Secciones") {
  const ids = opciones.map((o) => o[0]);
  let actual = PESTANA_ELEGIDA.get(clave);
  if (!ids.includes(actual)) actual = ids[0];
  const cuerpo = h("div", {clase: "panel-pestana", role: "tabpanel", id: `panel-${clave}`});
  const botones = opciones.map(([id, titulo]) => h("button", {type: "button", role: "tab", id: `tab-${clave}-${id}`,
    "aria-controls": `panel-${clave}`, "aria-selected": String(id === actual), tabindex: id === actual ? "0" : "-1",
    onClick: () => elegir(id)}, titulo));
  const barra = h("div", {clase: "pestanas pestanas-vista", role: "tablist", "aria-label": etiqueta}, botones);
  barra.addEventListener("keydown", (ev) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(ev.key)) return;
    ev.preventDefault();
    const i = ids.indexOf(actual);
    const siguiente = ev.key === "Home" ? 0 : ev.key === "End" ? ids.length - 1
      : (i + (ev.key === "ArrowRight" ? 1 : -1) + ids.length) % ids.length;
    elegir(ids[siguiente]); botones[siguiente].focus();
  });
  function elegir(id) {
    actual = id;
    PESTANA_ELEGIDA.set(clave, id);
    botones.forEach((b, k) => { b.setAttribute("aria-selected", String(ids[k] === id)); b.tabIndex = ids[k] === id ? 0 : -1; });
    cuerpo.setAttribute("aria-labelledby", `tab-${clave}-${id}`);
    const fn = opciones.find((o) => o[0] === id)[2];
    reemplazar(cuerpo, fn());
    if (primera) primera = false; else marcarEntrada(cuerpo.closest("main") || cuerpo);   // al cambiar de pestaña, entra con animación
  }
  let primera = true;
  elegir(actual);
  return h("div", {clase: "vista-pestanas"}, barra, cuerpo);
}

/** Estado vacío explicado (nunca una tabla en blanco sin motivo). */
export function vacio(texto) {
  return h("p", {clase: "vacio"}, texto);
}

/** Esqueleto de carga (fase 1 del rediseño): líneas que brillan mientras llegan los datos. El texto queda para lectores
 *  de pantalla («Cargando…»), así nadie se queda sin saber qué pasa. */
export function esqueleto(lineas = 3, texto = "Cargando…") {
  return h("div", {clase: "esqueleto", role: "status", "aria-live": "polite"},
    h("span", {clase: "solo-lector"}, texto), Array.from({length: lineas}, () => h("i", {"aria-hidden": "true"})));
}

export function errorCarga(texto) {
  return h("p", {clase: "vacio error-carga", role: "alert"}, texto);
}

/** Tabla accesible. columnas: [{t: título, v: fila => nodo|texto, der: bool}]. En móvil cada celda lleva su etiqueta. */
export function tabla(columnas, filas, {alPulsar, titulo, vacioTexto} = {}) {
  if (!filas || !filas.length) return vacio(vacioTexto || "Sin datos.");
  const cuerpo = filas.map((f) => {
    const tr = h("tr", {clase: alPulsar ? "clicable" : null},
      columnas.map((c) => h("td", {clase: c.der ? "der" : null, "data-etiqueta": c.t}, c.v(f))));
    if (alPulsar) {
      tr.tabIndex = 0;
      tr.addEventListener("click", () => alPulsar(f));
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); alPulsar(f); } });
    }
    return tr;
  });
  return h("div", {clase: "tabla-envoltura"},
    h("table", {clase: "resp"},
      titulo ? h("caption", {}, titulo) : null,
      h("thead", {}, h("tr", {}, columnas.map((c) => h("th", {scope: "col", clase: c.der ? "der" : null}, c.t)))),
      h("tbody", {}, cuerpo)));
}

export function chip(texto, tipo, {punto = true, titulo} = {}) {
  return h("span", {clase: ["chip", tipo, punto ? null : "sin-punto"], title: titulo || null}, texto);
}

export function seccion(titulo, ...hijos) {
  return h("section", {clase: "seccion"}, titulo ? h("h2", {}, titulo) : null, ...hijos);
}

export function plegable(titulo, abierto, ...hijos) {
  return h("details", {clase: "plegable", open: abierto || null}, h("summary", {}, titulo), h("div", {clase: "cuerpo"}, ...hijos));
}

/** Valor de una ficha: un hueco en blanco se lee como «no hay» cuando quizá es «no se sabe». Se distingue:
 *  ausente (null/undefined/"") -> «— sin dato»; lista vacía -> «ninguno»; el resto, tal cual. */
function valorFicha(v) {
  if (v === null || v === undefined || v === "") return h("span", {clase: "tenue", title: "dato no disponible"}, "— sin dato");
  if (Array.isArray(v) && !v.length) return h("span", {clase: "tenue"}, "ninguno");
  return v;
}

export function listaDef(pares) {
  return h("dl", {clase: "lista-def"}, pares.filter(Boolean).map(([k, v]) => [h("dt", {}, k), h("dd", {}, valorFicha(v))]));
}
