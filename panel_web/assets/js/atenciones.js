// Lo que requiere atención en la cuenta principal (F5-01: módulo propio para que la cabecera cuente los problemas con
// la misma lista que Inicio). Funciones puras: se prueban con fixtures (tests/web/pruebas_estados.js).

import {h} from "./dom.js";
import {hace, num} from "./formato.js";

export const RETRASO_BOT_S = 120;   // s: más vieja que esto, la foto del bot está «retrasada» (y a los 600 s, sin señales)

export function atenciones(d) {
  const b = d.bot || {};
  const out = [];
  if (!b.ts) out.push(["mal", "El bot no ha escrito datos", "¿Está apagado? Arranca el bot (INICIAR.bat) y vuelve a mirar."]);
  else if (!d.bot_vivo) out.push(["mal", "El bot no da señales", `Su última foto es de ${hace(b.ts, d.ahora)}. Puede estar parado o bloqueado.`]);
  // F5-01 (A3-U-004): entre 2 y 10 minutos, «retrasado» (antes se pasaba de «en vivo» a «sin señales» sin término medio).
  else if (d.ahora - b.ts > RETRASO_BOT_S) out.push(["aviso", "Datos del bot retrasados", `Su última foto es de ${hace(b.ts, d.ahora)}; el ciclo normal tarda segundos.`]);
  if (b.ts && b.datos_frescos === false) out.push(["aviso", "Precios del mercado obsoletos", "Sin precios frescos el bot no abre operaciones."]);
  if (b.ts && b.conciliacion_ok === false) out.push(["mal", "La cuenta no cuadra con el registro del bot", "Mira la sección Observabilidad y las alertas."]);
  for (const [m, motivo] of Object.entries(b.sin_stop || {})) out.push(["mal", `${m}: stop NO confirmado`, motivo]);
  for (const [m, c] of Object.entries(b.congelados || {})) out.push(["aviso", `${m}: mercado congelado`, c.motivo]);
  for (const [m, motivo] of Object.entries(b.riesgo_liquidacion || {})) out.push(["mal", `${m}: riesgo de liquidación`, motivo]);
  // F1-01 / A3-U-023: salida que no se completa (cierre fallido o tiempo máximo vencido).
  for (const p of b.posiciones || []) {
    if (p.salida_atascada) out.push(["mal", `${p.moneda}: salida pendiente`, `${p.salida_atascada.motivo}. Mantiene su stop; el bot lo reintenta.`]);
  }
  for (const x of b.bloqueos || []) out.push(["aviso", "Entradas nuevas bloqueadas", x]);
  if ((b.externas || []).length) out.push(["aviso", `${b.externas.length} posición(es) externa(s)`, "El bot no las toca; cuentan como riesgo."]);
  const sinRiesgo = b.exposicion?.riesgo_desconocido || [];
  if (sinRiesgo.length) out.push(["mal", `Riesgo desconocido: ${sinRiesgo.join(", ")}`,
    "No se sabe cuánto arriesga esa posición (falta su stop o su riesgo). El bot no abre nada nuevo hasta saberlo."]);
  if ((b.posiciones_legado || []).length) out.push(["aviso", "Posiciones antiguas sin identificar", b.posiciones_legado.join(", ")]);
  if (b.cerebro?.error) out.push(["aviso", "Modelo del cerebro no disponible", b.cerebro.error]);
  // F1-05 (A3-U-003): días sin entradas con las entradas permitidas.
  const pq = d.por_que_no;
  if (pq?.aviso) {
    const v7 = pq.ventanas?.["7d"] || {};
    out.push(["aviso", pq.ultima_entrada_ts ? `Sin entradas nuevas desde hace ${num(pq.dias_sin_entradas, 1)} días` : "Sin ninguna entrada registrada",
      `Las entradas están permitidas, pero en 7 días se descartaron ${v7.rechazadas_operables ?? 0} propuestas operables` +
      ((v7.motivos || []).length ? `: ${motivosTop(v7.motivos)}.` : ".")]);
  }
  const inc = d.sistema_resumen?.incidentes_activos;
  if (inc) out.push(["mal", `${inc} incidente(s) técnico(s) activo(s)`, h("a", {href: "#/sistema"}, "Ver en Observabilidad")]);
  return out;
}

export function motivosTop(motivos, n = 3) {
  return (motivos || []).slice(0, n).map(([m, k]) => `${m} (${k})`).join(", ");
}

/** F1-05 (A3-U-003): «¿por qué no está operando?» en una línea: última entrada, propuestas de 24 h y sus 3 motivos
 * principales. Solo describe lo que dice el registro de decisiones; no cambia ninguna regla. */
