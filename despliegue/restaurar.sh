#!/usr/bin/env bash
# Restaura los DATOS del bot desde la última copia en Cloudflare R2 (por ejemplo, en una máquina nueva).
# Requisitos: bot instalado (instalar_vps.sh) y copias configuradas (configurar_copias.sh) con los mismos datos de R2.
# Uso:  sudo bash /opt/bot-ballenas/despliegue/restaurar.sh            (restaura de verdad, pide confirmación)
#       sudo bash /opt/bot-ballenas/despliegue/restaurar.sh --prueba   (CP-A12: restaura en una carpeta temporal,
#        comprueba que es idéntica a la copia y la compara con los datos de ahora; NO toca el bot)
#       ... restaurar.sh --semana 2026-W50 [--prueba]   (F4-01: desde la foto semanal, que no se borra a los 14 días;
#        las semanas que hay: rclone lsf r2:<cubo>/bot-ballenas/semanales/ o cifrado:semanales/)
set -euo pipefail
PRUEBA=0
SEMANA=""
while [ $# -gt 0 ]; do
  case "$1" in
    --prueba) PRUEBA=1 ;;
    --semana) SEMANA="${2:-}"; shift ;;
    *) echo "Opción desconocida: $1"; exit 1 ;;
  esac
  shift
done
if [ -n "$SEMANA" ] && ! printf '%s' "$SEMANA" | grep -qE '^[0-9]{4}-W[0-9]{2}$'; then
  echo "--semana debe ser como 2026-W50"; exit 1
fi
CUAL="actual"
[ -n "$SEMANA" ] && CUAL="semanales/$SEMANA"
DESTINO="${DESTINO:-/opt/bot-ballenas}"
USUARIO="${USUARIO:-botballenas}"
CONF="$DESTINO/.copia.env"
[ -f "$CONF" ] || { echo "Primero: sudo bash $DESTINO/despliegue/configurar_copias.sh"; exit 1; }
# shellcheck disable=SC1090
. "$CONF"
export RCLONE_CONFIG_R2_TYPE=s3 RCLONE_CONFIG_R2_PROVIDER=Cloudflare RCLONE_CONFIG_R2_NO_CHECK_BUCKET=true
export RCLONE_CONFIG_R2_ACCESS_KEY_ID="$R2_CLAVE_ID" RCLONE_CONFIG_R2_SECRET_ACCESS_KEY="$R2_CLAVE_SECRETA"
export RCLONE_CONFIG_R2_ENDPOINT="https://${R2_CUENTA}.r2.cloudflarestorage.com"
ORIGEN="r2:${R2_CUBO}/bot-ballenas/$CUAL"
if [ -n "${R2_CIFRADO_CLAVE:-}" ]; then            # copias cifradas (CP-A12): mismas variables que copia_seguridad.sh
  export RCLONE_CONFIG_CIFRADO_TYPE=crypt RCLONE_CONFIG_CIFRADO_FILENAME_ENCRYPTION=standard
  export RCLONE_CONFIG_CIFRADO_REMOTE="r2:${R2_CUBO}/bot-ballenas-cifrado" RCLONE_CONFIG_CIFRADO_PASSWORD="$R2_CIFRADO_CLAVE"
  ORIGEN="cifrado:$CUAL"
fi

if [ "$PRUEBA" = 1 ]; then
  TMP="$(mktemp -d)"
  echo ">> Prueba de restauración en $TMP (el bot sigue en marcha y sus datos no se tocan)..."
  rclone copy "$ORIGEN" "$TMP" --transfers 4 --retries 3 -q
  rclone check "$ORIGEN" "$TMP" --one-way -q && echo "OK: la carpeta restaurada es idéntica a la copia."
  for f in estado.json papel.json promociones.json registro/ledger.jsonl; do
    if [ -f "$TMP/$f" ]; then echo "  $f: en la copia $(wc -c < "$TMP/$f") bytes · ahora $(wc -c < "$DESTINO/$f" 2>/dev/null || echo 0) bytes"
    else echo "  FALTA en la copia: $f"; fi
  done
  echo "Copia hecha el: $(cat "$DESTINO/.ultima_copia" 2>/dev/null || echo desconocido)"
  rm -rf "$TMP"
  exit 0
fi

echo "Contenido de la última copia:"
rclone size "$ORIGEN" || { echo "No encuentro la copia en R2."; exit 1; }
read -r -p "Esto SUSTITUYE los datos actuales del bot por los de la copia. ¿Seguir? escribe RESTAURAR: " r < /dev/tty
[ "$r" = "RESTAURAR" ] || { echo "Cancelado."; exit 1; }

systemctl stop bot-ballenas bot-ballenas-panel bot-ballenas-agresiva bot-ballenas-tmi || true
APARTE="$DESTINO/datos_antes_de_restaurar_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$APARTE"
for f in estado.json papel.json aprendizaje.json promociones.json config.json; do
  [ -f "$DESTINO/$f" ] && cp -a "$DESTINO/$f" "$APARTE/" || true
done
rclone copy "$ORIGEN" "$DESTINO" --transfers 4 --retries 3 -q
chown -R "$USUARIO:$USUARIO" "$DESTINO"
echo "Restaurado. Lo que había antes se ha guardado en $APARTE."
echo "Arranca el bot:  sudo systemctl start bot-ballenas bot-ballenas-panel bot-ballenas-agresiva bot-ballenas-tmi"
