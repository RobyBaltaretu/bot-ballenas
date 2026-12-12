#!/usr/bin/env bash
# Copia de seguridad de los DATOS del bot a Cloudflare R2 (incremental). Nunca copia .env ni el código.
#   - r2:<cubo>/bot-ballenas/actual          lo último (lo que se restaura)
#   - r2:<cubo>/bot-ballenas/anteriores/...  versiones anteriores de lo que cambia o se borra (se guardan 14 días)
#   - r2:<cubo>/bot-ballenas/semanales/AAAA-Wnn  una foto completa por semana que este script NUNCA borra (F4-01,
#     A2-S-022). Para que tampoco se pueda borrar con el token (servidor comprometido), pon en el cubo de R2 una regla
#     de bloqueo/retención para el prefijo bot-ballenas*/semanales/ (Cloudflare → R2 → el cubo → Settings → Bucket lock
#     rules). Ver ACCIONES_ROBERTO.md.
# Antes de sincronizar se comprueba que el ledger (la verdad contable) no ha encogido: si encoge (archivo truncado o
# borrado), NO se sincroniza (el espejo copiaría el daño) y se avisa.
# La lanza cada día el temporizador bot-ballenas-copia.timer. A mano:  sudo -u botballenas bash despliegue/copia_seguridad.sh
set -euo pipefail
DESTINO="${DESTINO:-/opt/bot-ballenas}"
CONF="$DESTINO/.copia.env"
PY="$DESTINO/.venv/bin/python"

if [ ! -f "$CONF" ]; then
  echo "Copias no configuradas (falta $CONF). Ejecuta: sudo bash $DESTINO/despliegue/configurar_copias.sh"
  exit 0
fi
# shellcheck disable=SC1090
. "$CONF"
export RCLONE_CONFIG_R2_TYPE=s3
export RCLONE_CONFIG_R2_PROVIDER=Cloudflare
export RCLONE_CONFIG_R2_ACCESS_KEY_ID="$R2_CLAVE_ID"
export RCLONE_CONFIG_R2_SECRET_ACCESS_KEY="$R2_CLAVE_SECRETA"
export RCLONE_CONFIG_R2_ENDPOINT="https://${R2_CUENTA}.r2.cloudflarestorage.com"
export RCLONE_CONFIG_R2_NO_CHECK_BUCKET=true
RAIZ="${RAIZ_PRUEBA:-r2:${R2_CUBO}/bot-ballenas}"   # RAIZ_PRUEBA: solo para las pruebas
# CP-A12: copia CIFRADA en el propio equipo antes de subir (rclone crypt) si se configuró una clave. R2 solo ve datos
# cifrados y nombres de archivo cifrados. Sin la clave no se puede restaurar: guárdala en tu gestor de contraseñas.
if [ -n "${R2_CIFRADO_CLAVE:-}" ] && [ -z "${RAIZ_PRUEBA:-}" ]; then
  export RCLONE_CONFIG_CIFRADO_TYPE=crypt
  export RCLONE_CONFIG_CIFRADO_REMOTE="r2:${R2_CUBO}/bot-ballenas-cifrado"
  export RCLONE_CONFIG_CIFRADO_PASSWORD="$R2_CIFRADO_CLAVE"
  export RCLONE_CONFIG_CIFRADO_FILENAME_ENCRYPTION=standard
  RAIZ="cifrado:"
fi
FECHA="$(date -u +%Y-%m-%dT%H%M%SZ)"
SEMANA="$(date -u +%G-W%V)"

# F4-01 (A2-S-022): bytes de todo el ledger (actual + archivados al rotar). Solo puede crecer.
ledger_bytes() {  # $1 = carpeta del bot
  local total=0 f t
  for f in "$1"/registro/ledger*.jsonl; do
    [ -f "$f" ] || continue
    t=$(wc -c < "$f"); total=$((total + t))
  done
  echo "$total"
}
ledger_encogio() {  # $1 = carpeta del bot; 0 (verdadero) si el ledger es menor que en la última copia buena
  local antes ahora
  [ -f "$1/.copia_ledger_bytes" ] || return 1
  antes=$(tr -dc '0-9' < "$1/.copia_ledger_bytes"); ahora=$(ledger_bytes "$1")
  [ -n "$antes" ] && [ "$ahora" -lt "$antes" ]
}

if ledger_encogio "$DESTINO"; then
  "$PY" "$DESTINO/despliegue/avisos.py" "⚠️ Copia de seguridad NO hecha: el ledger del bot ha encogido desde la última copia ($(cat "$DESTINO/.copia_ledger_bytes") → $(ledger_bytes "$DESTINO") bytes). Puede ser un archivo truncado o borrado: revisa registro/ antes de nada. La copia de R2 conserva la versión buena." || true
  echo "Ledger más pequeño que en la última copia: no se sincroniza."
  exit 1
fi

FILTRO="$(mktemp)"
trap 'rm -f "$FILTRO"' EXIT
cat > "$FILTRO" <<'EOF'
- .env
- .copia.env
- .venv/**
- __pycache__/**
- datos_backtest/**
- *.tmp
- *.lock
- *.lock.info
- panel_latido.json
+ config.json
+ config.json.*.bak
+ estado*.json
+ papel.json
+ aprendizaje*.json
+ aprendizaje*.jsonl
+ liga_estado.json*
+ promociones.json
+ estrategia_elegida.json
+ cerebro_modelo.json
+ laboratorio_holdout.json
+ laboratorio_variantes.json
+ config_copias/**
+ laboratorio_validacion.csv
+ ballenas.json
+ investigacion.json
+ incidentes.json
+ papel_*.json
+ carry_*.json
+ agresiva_*.json
+ preregistro_estado.json
+ calendario_macro.json
+ archivo_reinicios/**
+ registro/**
+ datos_mercado/**
+ datos_archivo/**
+ datos_lab_versiones/**
- **
EOF

if rclone sync "$DESTINO" "$RAIZ/actual" --filter-from "$FILTRO" --backup-dir "$RAIZ/anteriores/$FECHA" \
     --fast-list --transfers 4 --retries 3 --low-level-retries 10 --stats-one-line -q; then
  rclone delete "$RAIZ/anteriores" --min-age 14d -q 2>/dev/null || true      # aún no existe la primera vez
  rclone rmdirs "$RAIZ/anteriores" --leave-root -q 2>/dev/null || true
  # Foto semanal (copia dentro de R2): una por semana ISO, nunca la borra este script.
  if [ -z "$(rclone lsf "$RAIZ/semanales/$SEMANA" --max-depth 1 -q 2>/dev/null | head -1)" ]; then
    rclone copy "$RAIZ/actual" "$RAIZ/semanales/$SEMANA" --fast-list --transfers 4 --retries 3 -q \
      || "$PY" "$DESTINO/despliegue/avisos.py" "⚠️ La foto semanal de la copia ($SEMANA) ha fallado; la diaria sí está hecha." || true
  fi
  ledger_bytes "$DESTINO" > "$DESTINO/.copia_ledger_bytes"
  date -u +%Y-%m-%dT%H:%M:%SZ > "$DESTINO/.ultima_copia"
  echo "Copia hecha: $FECHA"
else
  "$PY" "$DESTINO/despliegue/avisos.py" "⚠️ La copia de seguridad diaria del bot a Cloudflare R2 ha FALLADO. Revisa: journalctl -u bot-ballenas-copia" || true
  exit 1
fi
