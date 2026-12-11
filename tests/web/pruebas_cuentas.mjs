import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const codigo = await readFile(new URL("../../panel_web/assets/js/modelo_cuenta.js", import.meta.url), "utf8");
const {resumenDeCuenta} = await import(`data:text/javascript;base64,${Buffer.from(codigo).toString("base64")}`);

const principal = {bot: {modo: "simulado", ts: 100, saldo: 1000, posiciones: [{trade_id: "p"}], datos_frescos: true},
  cerradas: {"1D": {pnl: -5}}};
const aparte = {simulado: true, ts: 200, agresiva: {equity_usd: 232}, abiertas: [{id: "a"}, {id: "b"}],
  tmi: {simulado: true, ts: 300, cuenta: {equity_usd: 77}, abiertas: []}};

const p = resumenDeCuenta("principal", principal, aparte);
const a = resumenDeCuenta("agresiva", principal, aparte);
const t = resumenDeCuenta("tmi", principal, aparte);
assert.deepEqual([p.saldo, a.saldo, t.saldo], [1000, 232, 77]);
assert.deepEqual([p.posiciones.length, a.posiciones.length, t.posiciones.length], [1, 2, 0]);
assert.deepEqual([p.pnl24, a.pnl24, t.pnl24], [-5, null, null]);
assert.deepEqual([p.decision, a.decision, t.decision], [null, null, null]);
assert.equal(resumenDeCuenta("agresiva", principal, null).saldo, null);
assert.equal(resumenDeCuenta("tmi", principal, {simulado: true}).posiciones, null);
assert.equal(resumenDeCuenta("principal", {bot: {modo: "simulado"}}, aparte).posiciones, null);
assert.equal(resumenDeCuenta("principal", {bot: {datos_frescos: false}}, aparte).datosFrescos, false);
assert.equal(resumenDeCuenta("principal", null, aparte).saldo, null);
const rechazada = {origen: "simulado", estado: "rechazada", moneda: "ETH", abierta_ts: 250,
  motivos_descarte: ["sin hueco"], trade_id: "desc-1"};
const otraCuenta = {origen: "real", estado: "rechazada", moneda: "BTC", abierta_ts: 300,
  motivos_descarte: ["riesgo"], trade_id: "desc-2"};
assert.match(resumenDeCuenta("principal", principal, aparte, [otraCuenta, rechazada]).decision.texto, /No abrió ETH: sin hueco/);
assert.equal(resumenDeCuenta("principal", principal, aparte, [otraCuenta]).decision, null);
assert.equal(resumenDeCuenta("principal", principal, aparte, [{origen: "simulado", estado: "aprobada", moneda: "SOL"}]).decision.texto,
  "Aprobó la señal de SOL; apertura no confirmada");
const agresiva = {...aparte, descartadas: [{coin: "ADA", motivo: "freno", t: 2000}], ultimas_senales: []};
assert.match(resumenDeCuenta("agresiva", principal, agresiva).decision.texto, /No abrió ADA: freno/);
assert.equal(resumenDeCuenta("agresiva", principal, {...agresiva, ultimas_senales: [{t: 3000}]}).decision, null);
assert.match(resumenDeCuenta("tmi", principal, {...aparte, tmi: {...aparte.tmi,
  senales: [{coin: "ETH", estado: "descartada", motivo: "zona", t: 4000}]}}).decision.texto, /No abrió ETH: zona/);
console.log("15 comprobaciones de aislamiento, decisiones y estados: OK");
