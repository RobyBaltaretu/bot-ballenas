// LIGA DE ESTRATEGIAS (P13). Tabla de todas las participantes con su estado, su evidencia y lo que les falta para la
// siguiente puerta. Solo lee /api/liga: ningún botón promociona, aprueba ni cambia nada. Ordenar no es promocionar.

import {obtener} from "../api.js";
import {chip, errorCarga, h, listaDef, plegable, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {conSigno, diaCorto, fecha, num} from "../formato.js";
import {ticket} from "../componentes.js";

// Cada estado con su texto: el color nunca es la única pista.
const ESTADOS = {
  SOMBRA: ["Sombra", null, "Se mide sin capital: resultado hipotético."],
  REGISTRADA: ["Registrada", null, "Alta en la liga, sin muestra todavía."],
  SIMULADO_EXPERIMENTAL: ["Simulado experimental", "aviso", "Cuenta simulada independiente: no toca la principal."],
  SIMULADO_PROBATORIO: ["Simulado probatorio", "info", "Opera en simulado con 0,25 % por operación y 1 posición."],
  SIMULADO_CONFIRMATORIO: ["Simulado confirmatorio", "info", "Superó una 2.ª puerta con muestra nueva (0,5 %)."],
  SIMULADO_APROBADO: ["Simulado aprobado", "ok", "Superó la 3.ª puerta (1 %). Sigue siendo dinero ficticio."],
  BLOQUEADA: ["Bloqueada", "mal", "Fallo de integridad, contabilidad o datos: no opera."],
  CADUCADA: ["Caducada", null, "La versión superó su fecha de caducidad."],
  RECHAZADO: ["Rechazada", "mal", "Su intervalo entero quedó por debajo de 0."],
};

// Lo que hace HOY cada estrategia en la cuenta principal (panel.anotar_operativa). Es otra cosa que su peldaño: el peldaño
// es la evidencia que lleva la liga; si abre posiciones lo decide la configuración (03/12/2026, a petición de Roberto).
const SITUACION = {
  opera_decision: ["Opera en simulado", "ok", "Opera en la cuenta simulada porque lo decidiste tú (configuración). La liga sigue midiendo su evidencia aparte y su peldaño no cambia por operar."],
  opera_liga: ["Opera (nivel de la liga)", "info", "Opera en la cuenta simulada con el riesgo del nivel que le dio la liga."],
  apagada: ["Apagada", null, "Apagada en la configuración: no abre posiciones; sus señales se siguen midiendo en sombra."],
  archivada: ["Archivada", null, "No superó el laboratorio: no abre posiciones; se sigue midiendo en sombra."],
  observacion: ["Solo observación", null, "Módulo solo de observación: no abre posiciones."],
  sombra: ["Solo sombra", null, "No abre posiciones: se mide sin capital."],
};

function operaChip(f) {
  const o = f.operativa;
  if (!o) return null;
  const [t, clase, ayuda] = SITUACION[o.situacion] || [o.situacion, null, ""];
  return chip(t, clase, {titulo: `${ayuda} ${o.motivo || ""}`.trim()});
}

function estadoChip(e) {
  const [t, clase, ayuda] = ESTADOS[e] || [e || "desconocido", "aviso", ""];
  return chip(t, clase, {titulo: ayuda});
}

function ic(v) {
  return Array.isArray(v) ? `[${conSigno(v[0], 3)}, ${conSigno(v[1], 3)}]` : "—";
}

function condicion(c) {
  return h("li", {clase: c.cumple ? "cumple" : "falla"},
    h("strong", {}, c.cumple ? "✓ " : "✕ "), c.condicion,
    h("span", {clase: "tenue"}, ` · observado: ${typeof c.observado === "object" ? JSON.stringify(c.observado) : c.observado}`),
    c.falta != null ? h("span", {clase: "tenue"}, ` · faltan ${c.falta}`) : null,
    c.obligatoria ? null : h("span", {clase: "tenue"}, " · informativa"));
}

function ficha(f) {
  const m = f.metricas || {};
  const o = f.operativa;
  const pares = [
    o ? ["¿Opera ahora?", `${(SITUACION[o.situacion] || [o.situacion])[0]}: ${o.motivo}`] : null,
    ["Peldaño en la liga", `${(ESTADOS[f.estado] || [f.estado])[0]}. Es su evidencia, no si opera${o?.opera && !(f.estado || "").startsWith("SIMULADO_") ? ": opera por tu decisión aunque su peldaño sea Sombra" : ""}.`],
    ["Familia", f.familia], ["Cuenta", f.cuenta], ["Evaluación", f.tipo_evaluacion], ["Versión", `${f.version} · ${f.hash}`],
    ["Operaciones cerradas", m.n_cerradas], ["Días naturales · efectivos", `${num(m.dias_naturales, 1)} · ${m.dias_efectivos ?? "—"}`],
    ["n efectivo", m.n_efectivo], ["R medio neto (bruto)", m.r_neto_medio != null ? `${conSigno(m.r_neto_medio, 3)} R (${conSigno(m.r_bruto_medio, 3)} R)` : null],
    [`Intervalo IC${Math.round((m.nivel_confianza || 0.9) * 100)}`, ic(m.ic_r_neto)],
    ["Unidad del intervalo", m.ic_unidad ? `${m.ic_unidad} (${m.ic_dias ?? "?"} días; las operaciones del mismo día cuentan juntas)` : null],
    ["PnL hipotético (sombras)", m.pnl_hipotetico_r != null ? `${conSigno(m.pnl_hipotetico_r, 2)} R` : null],
    ["PnL simulado (cuenta ficticia)", m.pnl_simulado_usd != null ? `${conSigno(m.pnl_simulado_usd, 2)} $` : null],
    ["Caída máxima", m.caida_max_r != null ? `${num(m.caida_max_r, 2)} R` : (m.caida_max_pct != null ? `${num(m.caida_max_pct, 1)} %` : null)],
    ["Costes (sobre el bruto)", m.costes_r != null ? `${num(m.costes_r, 2)} R (${m.costes_sobre_bruto != null ? num(m.costes_sobre_bruto * 100, 0) + " %" : "—"})` : null],
    ["Uplift frente a la referencia", m.uplift_medio != null ? `${conSigno(m.uplift_medio, 3)} R ${ic(m.ic_uplift)}` : null],
    m.referencia_nota ? ["Referencia", m.referencia_nota] : null,
    ["Acierto · payoff", m.acierto_pct != null ? `${num(m.acierto_pct, 1)} % · ${m.payoff ?? "—"}` : null],
    ["Subperiodos (R medio)", (m.subperiodos_r || []).map((x) => conSigno(x, 2)).join(" · ") || null],
    ["Las 5 mejores explican", m.top5_frac_beneficio != null ? `${num(m.top5_frac_beneficio * 100, 0)} % del beneficio` : null],
    ["Sin las mejores (1/2/5)", m.total_sin_mejores ? Object.values(m.total_sin_mejores).map((x) => conSigno(x, 2)).join(" · ") : null],
    ["DSR · PBO", `${m.dsr ?? "—"} · ${m.pbo ?? (m.pbo_nota || "—")}`], ["Variantes probadas", m.n_variantes],
    ["Calidad de datos", m.calidad_datos != null ? `${num(m.calidad_datos * 100, 0)} % con datos frescos` : null],
    ["Caduca", f.caduca_ts ? `${diaCorto(f.caduca_ts)} UTC` : null],
    ["Último cambio", f.ultima_transicion ? `${f.ultima_transicion.de} → ${f.ultima_transicion.a} (${fecha(f.ultima_transicion.ts)}): ${f.ultima_transicion.motivo}` : "ninguno"],
    ["Motivo del estado", f.motivo], f.motivo_no_promocionable ? ["No promocionable", f.motivo_no_promocionable] : null,
    !f.siguiente && f.sin_puerta ? ["Sin puerta", `${f.sin_puerta}. Las condiciones de abajo solo informan.`] : null,
    f.pendiente_degradacion ? ["Degradación pendiente", `${f.pendiente_degradacion.n} confirmación(es): ${f.pendiente_degradacion.motivo}`] : null,
  ];
  const extra = [];
  if (f.familia === "agresiva") {
    const hist = m.historia?.total?.agresiva;
    extra.push(seccion("Tres muestras que no se mezclan",
      listaDef([
        ["Historia (backtest)", hist ? `${hist.n} operaciones · ${conSigno(hist.pnl_usd, 2)} $ · ${conSigno(hist.r_media, 3)} R de media` : null],
        ["Forward por versión de reglas", Object.entries(m.forward_por_version || {}).map(([v, x]) => `v${v}: ${x.n} (${conSigno(x.r_medio, 3)} R)`).join(" · ") || null],
        ["Versión actual (la que cuenta)", `v${m.version_reglas ?? "?"}: ${m.n_cerradas} cierres`],
      ]), h("p", {clase: "tenue"}, "La historia negativa no se borra ni la reinician las rachas recientes. «Confirmatorio» aquí es solo una etiqueta de evidencia: la agresiva sigue en su propia cuenta ficticia y nunca pasa a real.")));
  }
  if (f.familia === "carry") {
    extra.push(seccion("Oportunidades, rechazos y ciclos", listaDef([
      ["Oportunidades en la última pasada", m.oportunidades], ["Ciclos cerrados (esta versión)", m.n_cerradas],
      ["Funding previsto · realizado", `${m.funding_previsto_usd ?? "—"} $ · ${m.funding_realizado_usd ?? "—"} $`],
      ["Neto · escenario adverso", `${conSigno(m.pnl_neto_usd, 4)} $ · ${conSigno(m.resultado_adverso_usd, 4)} $`],
      ["Desequilibrios · exposición desnuda", `${m.desequilibrios ?? 0} · ${m.exposicion_desnuda_usd ?? 0} $`],
      ["Rechazos por moneda", m.rechazos ? Object.entries(m.rechazos).map(([c, x]) => `${c}: ${x}`).join(" · ") : "ninguno"],
    ]), h("p", {clase: "tenue"}, "Promover una oportunidad (abrir sus dos patas en la cuenta ficticia) no es promover la estrategia. Nunca hay carry real.")));
  }
  return h("article", {clase: "liga-ficha"},
    h("header", {}, h("h3", {}, f.nombre || f.id), estadoChip(f.estado), operaChip(f),
      f.etiqueta ? chip("Candidata a testnet (solo etiqueta)", "aviso", {titulo: "No inicia testnet: lo decide Roberto"}) : null),
    ticket(null, pares, {clase: "liga-recibo"}), ...extra,
    plegable(f.siguiente ? `Condiciones de la siguiente puerta (${f.siguiente})` : "Condiciones (solo informan: sin puerta)", true,
      f.condiciones?.length ? h("ul", {clase: "lista-simple liga-condiciones"}, f.condiciones.map(condicion)) : vacio("Sin puerta siguiente.")),
    f.versiones_anteriores?.length ? plegable("Versiones anteriores (su muestra se conserva)", false,
      h("ul", {clase: "lista-simple"}, f.versiones_anteriores.map((x) => h("li", {}, `${x.version}: ${x.estado} · ${x.n ?? 0} cierres · cerrada ${fecha(x.cerrada_ts)}`)))) : null);
}

// ---------------------------------------------------------------- escalera de puertas (fase 3 del rediseño)
// En vez de una tabla de 22 filas: una ESCALERA. Cada peldaño es un nivel simulado (sombra → 0,25 % → 0,5 % → 1 %) y cada
// participante es una ficha sobre el suyo, con su R neto (signo y flecha) y cuántas condiciones de su siguiente puerta
// cumple. Aparte, las cuentas independientes (agresiva, carry) y lo que está fuera (bloqueada, caducada, rechazada).
// Pulsar una ficha enseña su hoja debajo. Ordenar o pulsar no promociona nada: la escalera solo dibuja el estado.
const PELDANOS = [
  {id: "sombra", t: "Sombra", sub: "sin capital · hipotético", estados: ["SOMBRA", "REGISTRADA"]},
  {id: "prob", t: "Probatorio", sub: "0,25 % · 1 posición", estados: ["SIMULADO_PROBATORIO"]},
  {id: "conf", t: "Confirmatorio", sub: "0,5 %", estados: ["SIMULADO_CONFIRMATORIO"]},
  {id: "apro", t: "Aprobado", sub: "1 % · sigue siendo ficticio", estados: ["SIMULADO_APROBADO"]},
];
const CARRILES = [
  {id: "aparte", t: "Cuentas aparte", sub: "experimento con su propia cuenta ficticia", estados: ["SIMULADO_EXPERIMENTAL"]},
  {id: "fuera", t: "Fuera", sub: "bloqueadas, caducadas o rechazadas", estados: ["BLOQUEADA", "CADUCADA", "RECHAZADO"]},
];
let elegida = null;

function progreso(f) {
  const obligatorias = (f.condiciones || []).filter((c) => c.obligatoria).length;
  const cumple = Math.max(0, obligatorias - (f.criterios_pendientes || []).length);
  return {cumple, total: obligatorias};
}

function ficha_(f, alElegir) {
  const m = f.metricas || {};
  const {cumple, total} = progreso(f);
  const r = m.r_neto_medio;
  return h("button", {type: "button", clase: ["liga-ficha-btn", r == null ? null : r >= 0 ? "sube" : "baja"], "aria-pressed": String(f.id === elegida),
    "aria-label": `${f.nombre || f.id}: ${(ESTADOS[f.estado] || [f.estado])[0]}${f.operativa ? ` (${(SITUACION[f.operativa.situacion] || [f.operativa.situacion])[0]})` : ""}, ${r == null ? "sin muestra" : `${conSigno(r, 3)} R`} en ${m.n_cerradas ?? 0} cierres. Ver su hoja`,
    onClick: () => alElegir(f.id)},
  h("span", {clase: "lf-nombre"}, f.nombre || f.id, f.operativa && f.operativa.situacion !== "sombra" ? [" ", operaChip(f)] : null),
  h("span", {clase: "lf-r num"}, r == null ? h("span", {clase: "tenue"}, "sin muestra") : `${r > 0 ? "▲" : r < 0 ? "▼" : ""} ${conSigno(r, 2)} R`,
    h("small", {}, ` · ${m.n_cerradas ?? 0}`)),
  f.siguiente && total ? h("span", {clase: "lf-puerta", title: `Cumple ${cumple} de ${total} condiciones obligatorias de ${f.siguiente}`},
    h("i", {estilo: {width: `${cumple / total * 100}%`}}), h("small", {}, `${cumple}/${total}`)) : h("span", {clase: "lf-puerta sin"}, h("small", {}, "sin puerta")));
}

function escalera(filas, alElegir) {
  const de = (estados) => filas.filter((f) => estados.includes(f.estado)).sort((a, b) => (a.puesto ?? 99) - (b.puesto ?? 99));
  const peldano = (p, k) => h("div", {clase: ["peldano", `p-${p.id}`], estilo: {"--k": String(k)}, role: "group", "aria-label": `${p.t}: ${de(p.estados).length}`},
    h("div", {clase: "peldano-fichas"}, de(p.estados).map((f) => ficha_(f, alElegir))),
    h("div", {clase: "peldano-base"}, h("strong", {}, p.t), h("small", {}, p.sub), h("b", {clase: "num"}, String(de(p.estados).length))));
  const carril = (c) => (de(c.estados).length ? h("div", {clase: ["liga-carril", `c-${c.id}`], role: "group", "aria-label": c.t},
    h("div", {clase: "lc-cab"}, h("strong", {}, c.t), h("small", {}, c.sub)), h("div", {clase: "peldano-fichas"}, de(c.estados).map((f) => ficha_(f, alElegir)))) : null);
  return h("div", {clase: "liga-escalera"},
    h("div", {clase: "escalera"}, PELDANOS.map(peldano)),
    h("div", {clase: "liga-carriles"}, CARRILES.map(carril)),
    h("p", {clase: "muy-tenue"}, "La barrita de cada ficha es cuántas condiciones obligatorias de su siguiente puerta cumple. Las puertas solo llevan a niveles simulados: nunca a testnet ni a real."));
}

// Resumen arriba: qué estrategias de la liga abren posiciones hoy y cuáles no, con su motivo.
function queOpera(filas) {
  const con = filas.filter((f) => f.operativa);
  if (!con.length) return null;
  const grupo = (titulo, lista) => (lista.length ? h("div", {}, h("strong", {}, `${titulo} · ${lista.length}`),
    h("ul", {clase: "lista-simple"}, lista.map((f) => h("li", {}, h("strong", {}, f.nombre || f.id), " ", operaChip(f),
      h("span", {clase: "tenue"}, ` · peldaño ${(ESTADOS[f.estado] || [f.estado])[0]} · ${f.operativa.motivo}`))))) : null);
  const de = (sits) => con.filter((f) => sits.includes(f.operativa.situacion));
  return seccion("Qué opera hoy",
    grupo("Abren posiciones en la cuenta simulada", de(["opera_decision", "opera_liga"])),
    grupo("Solo se miden en sombra", de(["sombra", "apagada", "observacion"])),
    grupo("Archivadas (se siguen midiendo en sombra)", de(["archivada"])));
}

function cuerpo(d) {
  const filas = d.filas || [];
  if (!filas.length) return [vacio("La liga aún no tiene participantes (el bot la registra al arrancar).")];
  if (!filas.some((f) => f.id === elegida)) elegida = filas[0].id;
  const hoja = h("div", {clase: "liga-hoja", "aria-live": "polite"});
  const zonaEscalera = h("div", {});
  const elegir = (id) => {
    elegida = id;
    reemplazar(zonaEscalera, escalera(filas, elegir));
    reemplazar(hoja, ficha(filas.find((f) => f.id === id)));
    hoja.scrollIntoView?.({block: "nearest", behavior: "smooth"});
  };
  reemplazar(zonaEscalera, escalera(filas, elegir));
  reemplazar(hoja, ficha(filas.find((f) => f.id === elegida)));
  return [
    h("p", {clase: "tenue"}, `Política ${d.politica?.id} v${d.politica?.version} · hash ${d.politica?.hash} · autopromoción ${d.autopromocion ? "activa (solo a niveles simulados)" : "apagada"}. ${d.nota}.`),
    queOpera(filas),
    seccion("La escalera", h("p", {clase: "tenue"}, "Cada peldaño es la EVIDENCIA que lleva la liga. Si una estrategia abre posiciones o no lo dice su etiqueta (Opera en simulado · Apagada · Archivada…): lo decide la configuración. Por eso una estrategia puede operar estando en el peldaño Sombra."), zonaEscalera),
    seccion("Hoja de la participante elegida", hoja),
    plegable("Clasificación completa (tabla)", false, tabla([
      {t: "#", v: (f) => f.puesto, der: true},
      {t: "Estrategia", v: (f) => h("div", {}, h("strong", {}, f.nombre || f.id),
        h("div", {clase: "tenue mono"}, `${(f.version || "").split(":").pop()} · ${f.hash} · ${f.familia}`))},
      {t: "Peldaño · ¿opera?", v: (f) => h("div", {}, estadoChip(f.estado), " ", operaChip(f), h("div", {clase: "tenue"}, f.cuenta))},
      {t: "Ops · días", v: (f) => `${f.metricas?.n_cerradas ?? 0} · ${num(f.metricas?.dias_naturales, 0)}`, der: true},
      {t: "R neto (IC)", v: (f) => f.metricas?.r_neto_medio != null
        ? h("div", {}, conSigno(f.metricas.r_neto_medio, 3), h("div", {clase: "tenue"}, ic(f.metricas?.ic_r_neto))) : "—", der: true},
      {t: "Uplift", v: (f) => f.metricas?.uplift_medio != null ? conSigno(f.metricas.uplift_medio, 3) : "—", der: true},
      // A-07: sin puerta (selectores, archivadas, offline) no se aparenta que «le falta poco».
      {t: "Le falta", v: (f) => f.siguiente
        ? `${(f.criterios_pendientes || []).length} de ${(f.condiciones || []).filter((c) => c.obligatoria).length}`
        : "sin puerta", der: true},
    ], filas, {titulo: "Liga de estrategias (los números negativos se muestran igual que los positivos)"})),
    seccion("Últimos cambios", tabla([
      {t: "Cuándo", v: (e) => fecha(e.ts)}, {t: "Qué", v: (e) => e.tipo}, {t: "Participante", v: (e) => e.participante},
      {t: "De → a", v: (e) => `${e.de ?? "—"} → ${e.a ?? "—"}`}, {t: "Motivo", v: (e) => e.motivo},
    ], [...(d.eventos || [])].reverse(), {vacioTexto: "Sin promociones ni degradaciones todavía."})),
    h("p", {clase: "muy-tenue"}, "Implementar la puerta no significa que ninguna estrategia la haya superado. La liga nunca promociona a testnet ni a real: eso exige una decisión manual de Roberto."),
  ];
}

export const vista = {
  async entrar(main) {
    const raiz = h("div", {clase: "liga"}, h("p", {clase: "cargando"}, "Cargando la liga…"));
    reemplazar(main, h("h1", {}, "Liga de estrategias"), raiz);
    const cargar = async () => {
      try {
        reemplazar(raiz, ...cuerpo(await obtener("/api/liga")));
      } catch (e) {
        reemplazar(raiz, errorCarga(`No se pudo leer la liga: ${e.message}`));
      }
    };
    await cargar();
    this.t = setInterval(() => { if (!raiz.isConnected) clearInterval(this.t); else cargar(); }, 60000);
  },
  salir() {
    clearInterval(this.t);
  },
};
