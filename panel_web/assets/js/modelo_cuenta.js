// Proyección de solo lectura. Los campos ausentes conservan null; una cuenta no hereda datos de otra.
export function decisionPrincipal(filas, modo) {
  if (!Array.isArray(filas)) return null;
  const f = filas.find((x) => x.origen === modo && ["rechazada", "abierta", "cerrada", "aprobada", "enviada"].includes(x.estado));
  if (!f) return null;
  if (f.estado === "rechazada") return {ts: f.abierta_ts ?? null, texto: (f.motivos_descarte || []).length
    ? `No abrió ${f.moneda || "la señal"}: ${f.motivos_descarte.join(" · ")}` : `No abrió ${f.moneda || "la señal"}: motivo no disponible`,
    href: f.trade_id ? `#/operacion/${encodeURIComponent(f.trade_id)}` : null};
  const texto = ["abierta", "cerrada"].includes(f.estado) ? `Abrió ${f.moneda || "una posición"}`
    : `Aprobó la señal de ${f.moneda || "una moneda"}; apertura no confirmada`;
  return {ts: f.abierta_ts ?? null, texto, href: f.trade_id ? `#/operacion/${encodeURIComponent(f.trade_id)}` : null};
}

export function decisionAgresiva(aparte) {
  const descartes = (aparte?.descartadas || []).filter((x) => Number.isFinite(x.t));
  const ultima = descartes.reduce((a, x) => !a || x.t > a.t ? x : a, null);
  const senal = (aparte?.ultimas_senales || []).filter((x) => Number.isFinite(x.t))
    .reduce((a, x) => !a || x.t > a.t ? x : a, null);
  if (senal && (!ultima || senal.t > ultima.t)) return null;
  return ultima ? {ts: ultima.t / 1000, texto: `No abrió ${ultima.coin || "la señal"}: ${ultima.motivo || "motivo no disponible"}`,
    href: "#/agresiva/juego"} : null;
}

export function decisionTmi(t) {
  const ultima = (t?.senales || []).filter((x) => Number.isFinite(x.t)).reduce((a, x) => !a || x.t > a.t ? x : a, null);
  if (!ultima) return null;
  const noAbre = ["descartada", "rechazada_global", "no_ejecutada"].includes(ultima.estado);
  const texto = noAbre ? `No abrió ${ultima.coin || "la señal"}: ${ultima.motivo || ultima.estado}`
    : `Señal ${ultima.estado || "sin estado"} en ${ultima.coin || "moneda no disponible"}; consulta el detalle de TMI`;
  return {ts: ultima.t / 1000, texto, href: "#/tmi/senales"};
}

export function resumenDeCuenta(cuenta, d, aparte, filas = null) {
  if (cuenta === "principal") {
    const b = d?.bot;
    return {modo: b?.modo ?? null, ts: b?.ts ?? null, saldo: b?.saldo ?? null,
      posiciones: Array.isArray(b?.posiciones) ? b.posiciones : null,
      pnl24: d?.cerradas?.["1D"]?.pnl ?? null, decision: decisionPrincipal(filas, b?.modo), datosFrescos: b?.datos_frescos ?? null};
  }
  if (cuenta === "agresiva") {
    const a = aparte?.agresiva;
    return {modo: aparte?.simulado === true ? "simulado" : null, ts: aparte?.ts ?? null,
      saldo: a?.equity_usd ?? null, posiciones: Array.isArray(aparte?.abiertas) ? aparte.abiertas : null,
      pnl24: null, decision: decisionAgresiva(aparte), datosFrescos: null};
  }
  if (cuenta === "tmi") {
    const t = aparte?.tmi;
    return {modo: t?.simulado === true ? "simulado" : null, ts: t?.ts ?? null,
      saldo: t?.cuenta?.equity_usd ?? null, posiciones: Array.isArray(t?.abiertas) ? t.abiertas : null,
      pnl24: null, decision: decisionTmi(t), datosFrescos: null};
  }
  throw new Error("Cuenta desconocida");
}
