// F5-01 (A3-U-021): un solo formato numérico en pantalla. Muchos textos llegan ya escritos (motivos del bot, detalles
// del feed, avisos de módulos de Python) con punto decimal («-0.0406%/h»); el panel escribe con coma («0,145 R»).
// Este observador pasa por textoES (formato.js) cada texto que se añade a la página, en un único sitio.
// Excepciones: lo que se cita tal cual (titulares y resúmenes de noticias, marcados con data-literal), código y campos
// de formulario (lo que escribe la persona no se toca).

import {textoES} from "./formato.js";

const SALTAR = "[data-literal], code, pre, script, style, textarea, input, select, option";

function normalizarTexto(nodo) {
  const p = nodo.parentElement;
  if (!p || p.closest(SALTAR)) return;
  const v = nodo.nodeValue;
  if (!v || !/\d\.\d/.test(v)) return;
  const n = textoES(v);
  if (n !== v) nodo.nodeValue = n;            // solo si cambia: así el observador no entra en bucle
}

/** Normaliza todos los textos bajo «raiz» (para la carga inicial y para las pruebas). */
export function normalizarNumeros(raiz) {
  if (raiz.nodeType === Node.TEXT_NODE) { normalizarTexto(raiz); return; }
  if (raiz.nodeType !== Node.ELEMENT_NODE || raiz.closest?.(SALTAR)) return;
  const it = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
  for (let n = it.nextNode(); n; n = it.nextNode()) normalizarTexto(n);
}

export function vigilarNumeros(raiz = document.body) {
  normalizarNumeros(raiz);
  new MutationObserver((cambios) => {
    for (const c of cambios) {
      if (c.type === "characterData") normalizarTexto(c.target);
      else for (const n of c.addedNodes) normalizarNumeros(n);
    }
  }).observe(raiz, {childList: true, subtree: true, characterData: true});
}
