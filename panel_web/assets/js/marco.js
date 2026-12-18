// Armazón del panel (simplificación, 18/12/2026): reloj UTC, tira de las tres cuentas en la cabecera, importe de cada
// cuenta en el menú lateral, botón de tema y altura de la cabecera. Sin teletipo de eventos: no aportaba decisión.
// Todo con textContent / dom.h (nunca innerHTML) y sin estilos en línea salvo propiedades CSSOM.

import {$, h, reemplazar} from "./dom.js";
import {aplicarTema, estado, preferencias} from "./estado.js";
import {conSigno, hace, hay, usd} from "./formato.js";

const pad = (n) => String(n).padStart(2, "0");

function reloj() {
  const el = $("reloj");
  if (!el) return;
  const pintar = () => {
    const d = new Date();
    reemplazar(el, `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`, h("small", {}, "UTC"));
  };
  pintar();
  setInterval(pintar, 15000);
}

const tono = (v) => (hay(v) ? (v > 0 ? "sube" : v < 0 ? "baja" : null) : null);

/** Una cuenta en la cabecera: su color, su nombre, su valor y lo que va hoy. Cada cuenta va aparte (nunca se suman). */
function chipCuenta(c) {
  const estado_ = c.estado?.codigo;
  return h("a", {clase: ["chip-cuenta", `c-${c.id}`, estado_ && estado_ !== "activa" ? "detenida" : null], href: `#/cuenta/${c.id}`,
    title: `${c.nombre}: ${c.estado?.texto || "sin estado"}${c.estado?.motivo ? ` (${c.estado.motivo})` : ""}`},
  h("span", {clase: "bandera", "aria-hidden": "true"}),
  h("span", {clase: "nombre"}, c.nombre),
  h("span", {clase: "v num"}, hay(c.valor) ? usd(c.valor) : "—"),
  hay(c.hoy_usd) && c.hoy_usd !== 0 ? h("span", {clase: ["hoy", "num", tono(c.hoy_usd)]}, conSigno(c.hoy_usd, 2, " $")) : null);
}

/** Cabecera y menú lateral con los datos del bot. Se llama en cada sondeo de /api/datos. */
export function pintarMarco() {
  const d = estado.datos;
  const cuentas = d?.cuentas || [];
  const tira = $("tira-cuentas");
  if (tira) reemplazar(tira, cuentas.filter((c) => !c.error).map(chipCuenta));
  for (const c of cuentas) {
    const el = $(`lat-${c.id}`);
    if (el) el.textContent = hay(c.valor) ? usd(c.valor, 0) : "";
  }
  const ins = $("ins-salud");
  if (ins) ins.textContent = d?.sistema_resumen?.incidentes_activos ? String(d.sistema_resumen.incidentes_activos) : "";
  const pie = $("pie-lateral");
  if (pie) {
    const b = d?.bot || {};
    reemplazar(pie, !d ? "conectando…" : [
      h("div", {}, d.bot_vivo ? "Bot en marcha" : "Bot sin señales"),
      h("div", {clase: "muy-tenue"}, `Última foto ${hace(b.ts, d.ahora)}`),
    ]);
  }
}

// ---------------------------------------------------------------- menú lateral pegado bajo la cabecera
function altoCabecera() {
  const cab = $("cabecera");
  if (!cab) return;
  const poner = () => document.documentElement.style.setProperty("--alto-cabecera", `${cab.offsetHeight}px`);
  poner();
  if (window.ResizeObserver) new ResizeObserver(poner).observe(cab);
  else window.addEventListener("resize", poner);
}

function botonTema() {
  const b = $("cambiar-tema");
  if (!b) return;
  const fijar = () => b.setAttribute("aria-pressed", String(preferencias.tema === "claro"));
  fijar();
  b.addEventListener("click", () => {
    preferencias.tema = preferencias.tema === "claro" ? "terminal" : "claro";
    aplicarTema(preferencias.tema);
    fijar();
  });
}

export function iniciarMarco() {
  reloj();
  altoCabecera();
  botonTema();
}

/** Marca la sección actual en la barra inferior y en el menú lateral. */
export function marcarLateral(clave) {
  for (const a of document.querySelectorAll("a[data-vista]")) {
    if (a.dataset.vista === clave) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
}
