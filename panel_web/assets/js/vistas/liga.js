// LIGA DE ESTRATEGIAS (P13). Tabla de todas las participantes con su estado, su evidencia y lo que les falta para la
// siguiente puerta. Solo lee /api/liga: ningún botón promociona, aprueba ni cambia nada. Ordenar no es promocionar.

import {obtener} from "../api.js";
import {chip, errorCarga, h, listaDef, plegable, reemplazar, seccion, tabla, vacio} from "../dom.js";
import {conSigno, fecha, num} from "../formato.js";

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
  const pares = [
    ["Familia", f.familia], ["Cuenta", f.cuenta], ["Evaluación", f.tipo_evaluacion], ["Versión", `${f.version} · ${f.hash}`],
    ["Operaciones cerradas", m.n_cerradas], ["Días naturales · efectivos", `${num(m.dias_naturales, 1)} · ${m.dias_efectivos ?? "—"}`],
    ["n efectivo", m.n_efectivo], ["R medio neto (bruto)", m.r_neto_medio != null ? `${conSigno(m.r_neto_medio, 3)} R (${conSigno(m.r_bruto_medio, 3)} R)` : null],
    [`Intervalo IC${Math.round((m.nivel_confianza || 0.9) * 100)}`, ic(m.ic_r_neto)],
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
    ["Caduca", f.caduca_ts ? new Date(f.caduca_ts * 1000).toLocaleDateString("es-ES") : null],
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
    h("header", {}, h("h3", {}, f.nombre || f.id), estadoChip(f.estado),
      f.etiqueta ? chip("Candidata a testnet (solo etiqueta)", "aviso", {titulo: "No inicia testnet: lo decide Roberto"}) : null),
    listaDef(pares), ...extra,
    plegable(f.siguiente ? `Condiciones de la siguiente puerta (${f.siguiente})` : "Condiciones (solo informan: sin puerta)", false,
      f.condiciones?.length ? h("ul", {clase: "lista-simple liga-condiciones"}, f.condiciones.map(condicion)) : vacio("Sin puerta siguiente.")),
    f.versiones_anteriores?.length ? plegable("Versiones anteriores (su muestra se conserva)", false,
      h("ul", {clase: "lista-simple"}, f.versiones_anteriores.map((x) => h("li", {}, `${x.version}: ${x.estado} · ${x.n ?? 0} cierres · cerrada ${fecha(x.cerrada_ts)}`)))) : null);
}

function cuerpo(d) {
  const filas = d.filas || [];
  if (!filas.length) return [vacio("La liga aún no tiene participantes (el bot la registra al arrancar).")];
  return [
    h("p", {clase: "tenue"}, `Política ${d.politica?.id} v${d.politica?.version} · hash ${d.politica?.hash} · autopromoción ${d.autopromocion ? "activa (solo a niveles simulados)" : "apagada"}. ${d.nota}.`),
    seccion("Clasificación", tabla([
      {t: "#", v: (f) => f.puesto, der: true},
      {t: "Estrategia", v: (f) => h("div", {}, h("strong", {}, f.nombre || f.id),
        h("div", {clase: "tenue mono"}, `${(f.version || "").split(":").pop()} · ${f.hash} · ${f.familia}`))},
      {t: "Estado", v: (f) => h("div", {}, estadoChip(f.estado), h("div", {clase: "tenue"}, f.cuenta))},
      {t: "Ops · días", v: (f) => `${f.metricas?.n_cerradas ?? 0} · ${num(f.metricas?.dias_naturales, 0)}`, der: true},
      {t: "R neto (IC)", v: (f) => f.metricas?.r_neto_medio != null
        ? h("div", {}, conSigno(f.metricas.r_neto_medio, 3), h("div", {clase: "tenue"}, ic(f.metricas?.ic_r_neto))) : "—", der: true},
      {t: "Uplift", v: (f) => f.metricas?.uplift_medio != null ? conSigno(f.metricas.uplift_medio, 3) : "—", der: true},
      // A-07: sin puerta (selectores, archivadas, offline) no se aparenta que «le falta poco».
      {t: "Le falta", v: (f) => f.siguiente
        ? `${(f.criterios_pendientes || []).length} de ${(f.condiciones || []).filter((c) => c.obligatoria).length}`
        : "sin puerta", der: true},
    ], filas, {titulo: "Liga de estrategias (los números negativos se muestran igual que los positivos)"})),
    seccion("Cada participante", ...filas.map(ficha)),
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
