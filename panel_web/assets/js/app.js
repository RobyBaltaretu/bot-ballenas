// Aplicación del panel: navegación por hash y franja de estado común.
// Sin dependencias externas ni paso de compilación: módulos JavaScript nativos servidos por panel.py.
// Simplificación (18/12/2026, pedido por Roberto): el panel se organiza por CUENTAS. Resumen de las tres, una página
// completa por cuenta (principal, agresiva, TMI), noticias e inteligencia, y salud con la configuración.

import {SOLO_LECTURA} from "./api.js";
import {$, chip, errorCarga, h, reemplazar} from "./dom.js";
import {aplicarTema, estado, iniciarSondeo, preferencias, suscribir} from "./estado.js";
import {frescura} from "./formato.js";
import {iniciarDialogo} from "./info.js";
import {iniciarMarco, marcarLateral, pintarMarco} from "./marco.js";
import {vigilarNumeros} from "./numeros_es.js";

const VISTAS = {
  inicio: () => import("./vistas/inicio.js"),
  cuenta: () => import("./vistas/cuenta.js"),
  operaciones: () => import("./vistas/operaciones.js"),     // historial completo de la principal, con filtros
  operacion: () => import("./vistas/operaciones.js"),       // ficha de una operación de la principal
  noticias: () => import("./vistas/noticias.js"),
  salud: () => import("./vistas/sistema.js"),
  sistema: () => import("./vistas/sistema.js"),             // nombre antiguo de «Salud» (enlaces guardados)
  configuracion: () => import("./vistas/configuracion.js"),
};
// Rutas antiguas que ya no existen: llevan a su sitio nuevo en vez de a un error.
const ANTIGUAS = {agresiva: "#/cuenta/agresiva", tmi: "#/cuenta/tmi", mercado: "#/noticias", mas: "#/inicio",
  estrategias: "#/cuenta/principal/estrategias", estrategia: "#/cuenta/principal/estrategias", liga: "#/inicio",
  objetivo: "#/inicio", aprendizaje: "#/inicio", ballenas: "#/inicio", actividad: "#/cuenta/principal", carry: "#/inicio"};

let vistaActual = null;
let tituloBase = "Panel · Bot de ballenas";

// Título de la pestaña con las posiciones abiertas de las tres cuentas delante, «(4) Resumen · …».
function ponerTitulo() {
  const n = (estado.datos?.cuentas || []).reduce((s, c) => s + (c.abiertas || 0), 0);
  document.title = n ? `(${n}) ${tituloBase}` : tituloBase;
}

const MODOS = {simulado: ["Simulado", "info", "Dinero ficticio con precios reales"], shadow: ["Observada, sin orden", "aviso", "Sin órdenes: resultados modelados"],
  real: ["REAL", "mal", "Dinero real"]};

// Franja compacta: modo y si el bot está vivo; lo que falla se añade como una píldora más.
function pintarFranja() {
  const el = $("franja");
  const d = estado.datos;
  if (!d) {
    reemplazar(el, estado.error ? chip("Sin conexión", "mal", {titulo: estado.error}) : chip("Conectando…", null));
    return;
  }
  const b = d.bot || {};
  const [textoModo, claseModo, explicacion] = MODOS[b.modo] || [`Modo ${b.modo || "desconocido"}`, "aviso", ""];
  const partes = [chip(textoModo, `${claseModo} modo`, {punto: false, titulo: explicacion})];
  if (estado.error) {
    const f = frescura(b.ts, Date.now() / 1000);
    partes.push(chip("Sin conexión", "mal", {titulo: `${estado.error} · últimos datos del bot ${f.texto}`}));
  } else {
    const f = frescura(b.ts, d.ahora);
    if (!b.ts) partes.push(chip("Bot sin datos", "mal", {titulo: "¿Apagado?"}));
    else if (!d.bot_vivo) partes.push(chip("Sin señales", "mal", {titulo: `Bot sin señales · ${f.texto}`}));
    else if (f.clase !== "ok") partes.push(chip("Dato retrasado", f.clase, {titulo: `Última foto del bot ${f.texto}`}));
    if (b.ts && b.datos_frescos === false) partes.push(chip("Mercado retrasado", "aviso"));
    const inc = d.sistema_resumen?.incidentes_activos;
    if (inc) partes.push(h("a", {href: "#/salud"}, chip(`${inc} incidente${inc > 1 ? "s" : ""}`, "mal")));
  }
  if (SOLO_LECTURA) partes.push(chip("Solo consulta", null, {titulo: "Este acceso al panel no permite comandos"}));
  reemplazar(el, ...partes);
}

function ruta() {
  const [, nombre = "inicio", ...resto] = (location.hash || "#/inicio").split("/");
  return {nombre: VISTAS[nombre] ? nombre : "inicio", arg: decodeURIComponent(resto.join("/") || ""), pedido: nombre};
}

// Qué entrada de la navegación se marca para cada ruta.
function claveNav(nombre, arg) {
  if (nombre === "cuenta") return arg.split("/")[0] || "principal";
  if (nombre === "operacion" || nombre === "operaciones") return "principal";
  if (nombre === "sistema") return "salud";
  return nombre;
}

async function navegar() {
  const pedido = (location.hash || "").split("/")[1];
  if (pedido && !VISTAS[pedido] && ANTIGUAS[pedido]) { location.replace(ANTIGUAS[pedido]); return; }
  const {nombre, arg} = ruta();
  marcarLateral(claveNav(nombre, arg));
  if (vistaActual?.salir) vistaActual.salir();
  const main = $("contenido");
  main.dataset.vista = nombre;
  // F5-01: los titulares y resúmenes de noticias se citan tal cual (versiones «Bitcoin Core 28.1»): sin normalizar números.
  main.toggleAttribute("data-literal", nombre === "noticias");
  reemplazar(main, h("p", {clase: "cargando"}, "Cargando…"));
  try {
    const modulo = await VISTAS[nombre]();
    vistaActual = nombre === "operacion" ? modulo.detalle : modulo.vista;
    await vistaActual.entrar(main, arg);
    tituloBase = `${main.querySelector("h1")?.textContent || "Panel"} · Bot de ballenas`;
    ponerTitulo();
    main.focus({preventScroll: true});
    window.scrollTo(0, 0);
  } catch (e) {
    console.error(e);
    reemplazar(main, errorCarga(`No se pudo mostrar esta sección: ${e.message}`));
  }
}

function iniciar() {
  aplicarTema(preferencias.tema);
  iniciarDialogo();
  vigilarNumeros();
  iniciarMarco();
  suscribir(() => {
    pintarFranja();
    pintarMarco();
    ponerTitulo();
    vistaActual?.actualizar?.(estado);
  });
  window.addEventListener("hashchange", navegar);
  iniciarSondeo();
  navegar();
}

iniciar();
