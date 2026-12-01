// OBJETIVO: veredicto por periodos de dos semanas que se renuevan solos (criterios fijados de antemano, calculados por
// código; el periodo 1 fue la prueba del 04/11 al 18/11), los periodos ya cerrados y el informe del analista.
// El veredicto no lo decide ninguna IA. Lo que proponga el analista son textos: esta vista no permite aplicar nada.

import {obtener} from "../api.js";
import {chip, errorCarga, h, pestanasVista, reemplazar, seccion, vacio} from "../dom.js";
import {fecha, num, resultado} from "../formato.js";

const RESULTADOS = {
  pendiente: ["Aún sin resultado", null, "Falta un laboratorio de este periodo (se ejecuta los domingos)."],
  sin_laboratorio: ["Sin laboratorio", null, "El periodo acabó sin un laboratorio que lo juzgara."],
  adelante: ["Adelante", "ok", "Hay una estrategia validada y en vivo no la contradice."],
  cambiar_de_rumbo: ["Cambiar de rumbo", "aviso", "Ninguna estrategia de dirección vale, pero el carry de funding aguanta (provisional: faltan costes por medir)."],
  no_vale: ["No vale", "mal", "Nada ha superado los criterios: no se pone dinero real."],
};
const ESTADOS = {cumple: ["Cumple", "ok"], no_cumple: ["No cumple", "mal"], pendiente: ["Pendiente", null]};
const RECOMENDACION = {mantener: "ok", vigilar: "aviso", retirar: "mal"};
const FECHA = new Intl.DateTimeFormat("es-ES", {day: "2-digit", month: "2-digit", timeZone: "UTC"});   // periodos en UTC


/** «Periodo 2 · 16/11–29/11» (el fin es exclusivo: se enseña el último día que cuenta). El 0 es la prueba original. */
function nombrePeriodo(v) {
  if (!v.inicio || !v.fin) return "Periodo";
  const fechas = `${FECHA.format(new Date(v.inicio * 1000))}–${FECHA.format(new Date((v.fin - 1) * 1000))}`;
  return v.prueba ? `Prueba de dos semanas · ${fechas}` : `Periodo ${v.periodo ?? "—"} · ${fechas}`;
}

/** Veredicto del periodo: solo lo que calculó el código (criterios, alarmas y días que quedan). P09-T01: sin Ceto. */
function cabecera(v, alarmasActivas) {
  const [titulo, clase, texto] = RESULTADOS[v.resultado] || RESULTADOS.pendiente;
  const cr = v.criterios || [];
  const cumplen = cr.filter((c) => c.estado === "cumple").length, fallan = cr.filter((c) => c.estado === "no_cumple").length;
  return seccion(v.terminada ? `Veredicto final · ${nombrePeriodo(v)}` : `${nombrePeriodo(v)} · si terminara hoy`,
    h("p", {}, chip(titulo, clase), ` ${texto}`),
    h("p", {clase: "tenue"}, `Criterios: ${cumplen} cumplen, ${fallan} no cumplen y ${cr.length - cumplen - fallan} pendientes de ${cr.length}.` +
      (v.terminada ? "" : ` Quedan ${num(v.dias_restantes, 0)} días.`) + ((alarmasActivas || []).length ? ` ${alarmasActivas.length} alarma(s) activas.` : "")),
    h("p", {clase: "muy-tenue"}, "Calculado por código con criterios fijados el 04/11, iguales en cada periodo."));
}

function criterios(v) {
  return seccion("Criterios", h("ul", {clase: "lista"}, v.criterios.map((c) => h("li", {}, h("div", {clase: "fila"},
    h("div", {clase: "centro"}, h("div", {clase: "titulo"}, c.texto), h("div", {clase: "sub"}, c.detalle)),
    h("div", {clase: "derecha"}, chip(...ESTADOS[c.estado])))))));
}

/** «Semana 4 · 23/11–29/11» (de lunes a domingo, UTC; el fin es exclusivo). */
const nombreSemana = (s) => `Semana ${s.semana} · ${FECHA.format(new Date(s.desde * 1000))}–${FECHA.format(new Date((s.hasta - 1) * 1000))}`;

function filaSemana(s) {
  return h("li", {}, h("div", {clase: "fila"},
    h("div", {clase: "centro"}, h("div", {clase: "titulo"}, nombreSemana(s)),
      h("div", {clase: "sub"}, !s.empezada ? "Aún no ha empezado"
        : `${s.n} cerradas${s.en_curso && s.latente_usd !== null ? " + abiertas" : ""}${s.desconocidas ? ` · ${s.desconocidas} sin resultado` : ""}`)),
    h("div", {clase: "derecha"}, s.empezada ? h("div", {clase: "titulo"}, resultado(s.total_eur, 2, " €")) : null,
      s.empezada ? h("div", {clase: "sub"}, chip(s.llega_al_objetivo ? "En objetivo" : s.en_positivo ? "En positivo" : "En negativo",
        s.llega_al_objetivo ? "ok" : s.en_positivo ? null : "mal")) : null)));
}

/** Todas las semanas de lunes a domingo desde el 02/11, la más reciente primero. */
function todasLasSemanas(lista) {
  if (!(lista || []).length) return null;
  return seccion("Todas las semanas desde el 02/11", h("ul", {clase: "lista"}, lista.map(filaSemana)),
    h("p", {clase: "muy-tenue"}, "De lunes a domingo (hora UTC). Cuentan las operaciones cerradas en esa semana; la semana en curso suma también lo abierto."));
}

function semanas(v) {
  const o = v.objetivo;
  const pct = o.pct_semana_sobre_saldo;
  return seccion("Objetivo semanal", h("ul", {clase: "lista"}, v.semanas.map((s) => h("li", {}, h("div", {clase: "fila"},
    h("div", {clase: "centro"}, h("div", {clase: "titulo"}, nombreSemana(s)),
      h("div", {clase: "sub"}, !s.empezada ? "Aún no ha empezado"
        : `${s.n} cerradas${s.en_curso && s.latente_usd !== null ? " + abiertas" : ""}${s.desconocidas ? ` · ${s.desconocidas} sin resultado` : ""}`)),
    h("div", {clase: "derecha"}, s.empezada ? h("div", {clase: "titulo"}, resultado(s.total_eur, 2, " €")) : null,
      s.empezada ? h("div", {clase: "sub"}, chip(s.llega_al_objetivo ? "En objetivo" : s.en_positivo ? "En positivo" : "En negativo",
        s.llega_al_objetivo ? "ok" : s.en_positivo ? null : "mal")) : null))))),
  h("p", {clase: "muy-tenue"}, `Objetivo: ${o.eur_semana[0]}–${o.eur_semana[1]} € por semana`,
    pct ? ` (${num(pct[0], 0)}–${num(pct[1], 0)} % semanal). ` : ". ",
    "Solo informa: en dos semanas pesa mucho la suerte."));
}

/** Periodos ya cerrados, archivados solos al terminar (registro/veredictos.jsonl). */
function periodos(lista) {
  if (!(lista || []).length) return seccion("Periodos cerrados", vacio("Aún no hay periodos cerrados archivados."));
  return seccion("Periodos cerrados", h("ul", {clase: "lista"}, lista.map((p) => {
    const [titulo, clase] = RESULTADOS[p.resultado] || RESULTADOS.pendiente;
    const total = (p.semanas || []).reduce((a, s) => a + (s.total_eur || 0), 0);
    const n = (p.semanas || []).reduce((a, s) => a + (s.n || 0), 0);
    return h("li", {}, h("div", {clase: "fila"},
      h("div", {clase: "centro"}, h("div", {clase: "titulo"}, nombrePeriodo(p)),
        h("div", {clase: "sub"}, `${n} cerradas · laboratorio ${p.lab_generado ? `del ${FECHA.format(new Date(p.lab_generado))}` : "ninguno"}`
          + (p.lab_fuente && p.lab_fuente !== "estrategia_elegida.json" ? " (reconstruido)" : "")
          + (p.archivado_tarde ? " · archivado con retraso" : ""))),
      h("div", {clase: "derecha"}, h("div", {clase: "titulo"}, resultado(total, 2, " €")), chip(titulo, clase))));
  })), h("p", {clase: "muy-tenue"}, "Periodos de dos semanas de lunes a domingo desde el 02/11. Cada uno se archiva solo al terminar, con el "
    + "laboratorio que le tocaba, y no se reescribe. La prueba de dos semanas (04/11–18/11) se calculó con su regla de entonces "
    + "(valía cualquier laboratorio desde el 04/11). «Reconstruido»: laboratorio sacado de sus registros de entonces."));
}

function contraMercado(v) {
  const c = v.contra_mercado;
  if (!c || !c.n) return seccion("¿Bot o mercado?", h("p", {clase: "tenue"}, c?.lectura || "Aún no hay datos para comparar."));
  const fila = (texto, valor, clase) => h("li", {}, h("div", {clase: "fila"}, h("div", {clase: "centro"}, h("div", {clase: "titulo"}, texto)),
    h("div", {clase: "derecha"}, h("div", {clase: "titulo"}, resultado(valor, 2, " $")), clase ? chip(clase[0], clase[1]) : null)));
  return seccion("¿Bot o mercado?", h("p", {}, c.lectura),
    h("ul", {clase: "lista"}, fila(`El bot (${c.cortos} cortos, ${c.largos} largos)`, c.bot_usd),
      fila("Las mismas operaciones, todas cortas", c.todo_corto_usd, c.mejor_que_todo_corto ? null : ["Igual o mejor que el bot", "aviso"]),
      fila("Las mismas operaciones, todas largas", c.todo_largo_usd)),
    h("p", {clase: "muy-tenue"}, `${c.nota} Solo informa: no cambia el veredicto.`));
}

const VERIFICACION = {verificado: ["Dato comprobado", "ok"], contradicho: ["No cuadra con los datos", "mal"], no_verificado: ["Sin comprobar", null]};

function hallazgo(x) {
  if (typeof x === "string") return h("li", {}, x);      // informes antiguos
  const [texto, clase] = VERIFICACION[x.verificacion] || VERIFICACION.no_verificado;
  return h("li", {}, `${x.texto} `, chip(texto, clase));
}

function analista(inf) {
  if (!inf) return seccion("Resumen", vacio("Aún no hay operaciones cerradas que resumir."));
  const ia = inf.ia || {};
  const estadoIa = {ok: `Con IA (${ia.modelo})`, retirada: "Calculado por código (IA retirada, P01-T06)",
    sin_clave: "Sin IA: falta GROQ_API_KEY en .env", error: `Error de IA: ${ia.error || "desconocido"}`}[ia.estado] || "—";
  return seccion("Resumen",
    h("p", {}, chip(estadoIa, ia.estado === "ok" ? "ok" : ia.estado === "error" ? "aviso" : null), ` ${fecha(inf.ts)}`),
    h("ul", {clase: "lista-simple"}, (inf.hallazgos || []).map((t) => h("li", {}, t))),
    inf.fuente ? h("p", {clase: "muy-tenue"}, `Fuente: ${inf.fuente}`) : null,
    ia.estado === "ok" ? [
      h("h3", {}, "Análisis de la IA (no es evidencia)"), h("p", {}, ia.resumen),
      h("ul", {clase: "lista-simple"}, (ia.hallazgos || []).map(hallazgo)),
      (ia.estrategias || []).length ? h("ul", {clase: "lista"}, ia.estrategias.map((e) => h("li", {}, h("div", {clase: "fila"},
        h("div", {clase: "centro"}, h("div", {clase: "titulo"}, e.clave), h("div", {clase: "sub"}, e.motivo)),
        h("div", {clase: "derecha"}, chip(e.recomendacion, RECOMENDACION[e.recomendacion])))))) : null,
      (ia.correcciones || []).length ? [h("h3", {}, "Correcciones propuestas (sin aplicar)"),
        h("ul", {clase: "lista-simple"}, ia.correcciones.map((t) => h("li", {}, t)))] : null,
      (ia.ideas || []).length ? h("p", {clase: "muy-tenue"}, `${ia.ideas.length} idea(s) enviadas a investigación: pasan el mismo examen que las demás.`) : null,
    ] : null);
}

export const vista = {
  async entrar(el) {
    reemplazar(el, h("p", {clase: "cargando"}, "Cargando…"));
    let d;
    try {
      d = await obtener("/api/objetivo");
    } catch (e) {
      reemplazar(el, errorCarga(`No se pudo leer el objetivo: ${e.message}`));
      return;
    }
    reemplazar(el, h("div", {clase: "titulo-vista"}, h("h1", {}, "Objetivo y analista")),
      pestanasVista("objetivo", [
        ["veredicto", "Veredicto", () => [cabecera(d.veredicto, d.alarmas_activas), criterios(d.veredicto)]],
        ["semanas", "Semanas", () => [semanas(d.veredicto), todasLasSemanas(d.semanas), contraMercado(d.veredicto)]],
        ["periodos", "Periodos", () => periodos(d.periodos)],
        ["analista", "Resumen", () => [analista(d.analista)]],
      ], "Secciones del objetivo"));
  },
};
