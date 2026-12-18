// Cada cuenta tiene su propia página (#/cuenta/<id>). Nunca se suman saldos de cuentas distintas.
import {h} from "./dom.js";

export const CUENTAS = {principal: "Principal", agresiva: "Agresiva", tmi: "TMI"};
export const cuentaDeRuta = (arg) => Object.hasOwn(CUENTAS, arg) ? arg : "principal";
export const rutaInicio = (cuenta) => `#/cuenta/${cuentaDeRuta(cuenta)}`;
export const rutaOperaciones = (cuenta, seccion = "") => cuenta === "principal"
  ? `#/operaciones${seccion ? `/${seccion === "historial" ? "historial-24h" : seccion}` : ""}`
  : `#/cuenta/${cuentaDeRuta(cuenta)}/${seccion === "descartes" ? "descartes" : "historial"}`;

export function selectorCuenta(cuenta, destino = "inicio") {
  const select = h("select", {"aria-label": "Cuenta que estás viendo", onChange: (e) => {
    location.hash = destino === "operaciones" ? rutaOperaciones(e.target.value) : rutaInicio(e.target.value);
  }}, Object.entries(CUENTAS).map(([id, nombre]) => h("option", {value: id, selected: id === cuenta || null}, `Cuenta ${nombre}`)));
  return h("label", {clase: "selector-cuenta"}, h("span", {clase: "solo-lector"}, "Seleccionar cuenta"), select);
}
