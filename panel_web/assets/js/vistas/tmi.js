import {obtener} from "../api.js";
import {errorCarga, h, reemplazar, vacio} from "../dom.js";
import {selectorCuenta} from "../cuentas.js";
import {seccionTMI} from "./agresiva_tmi.js";

let raiz = null;
async function pintar(arg) {
  const el = raiz;
  try {
    const d = await obtener("/api/agresiva");
    if (raiz !== el) return;
    reemplazar(el, h("div", {clase: "cuenta-cab"}, selectorCuenta("tmi"), h("strong", {}, "Cuenta simulada independiente")),
      h("h1", {}, "TMI · Mathematical Indicator"),
      d.tmi ? seccionTMI(d.tmi) : vacio("No hay datos de TMI disponibles."));
    if (arg === "senales" || arg === "cerradas") {
      const titulo = arg === "senales" ? "Señales" : "Cerradas";
      const destino = [...el.querySelectorAll("h2")].find((x) => x.textContent.includes(titulo));
      if (destino) requestAnimationFrame(() => destino.scrollIntoView());
    }
  } catch (e) { if (raiz === el) reemplazar(el, errorCarga(`No se pudo leer TMI: ${e.message}`)); }
}
export const vista = {
  entrar(el, arg) { raiz = el; reemplazar(el, h("p", {clase: "cargando"}, "Cargando TMI…")); return pintar(arg); },
  salir() { raiz = null; },
};
