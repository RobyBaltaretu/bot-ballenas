#!/usr/bin/env bash
# Conecta este servidor a tu Cloudflare Tunnel para ver el panel en tu dominio con inicio de sesión (Cloudflare Access).
# Antes, en Cloudflare Zero Trust -> Networks -> Tunnels: abre tu túnel (o crea uno), elige "Debian" y la arquitectura
# del servidor (arm64 en Oracle ARM) y copia el comando o el token (texto largo que empieza por eyJ).
# Uso:  sudo bash /opt/bot-ballenas/despliegue/cloudflare_linux.sh
set -euo pipefail
if ! command -v cloudflared >/dev/null 2>&1; then
  case "$(uname -m)" in
    aarch64|arm64) arq=arm64 ;;
    x86_64) arq=amd64 ;;
    *) echo "Arquitectura no soportada: $(uname -m)"; exit 1 ;;
  esac
  # F4-01 (A2-S-018): desde el repositorio oficial de paquetes de Cloudflare, firmado con su clave: apt comprueba la
  # firma de cada paquete (antes: el .deb «latest» de GitHub instalado con dpkg sin comprobar nada). Para fijar una
  # versión concreta: CLOUDFLARED_VERSION=2026.x.y sudo -E bash cloudflare_linux.sh
  echo ">> Instalando cloudflared ($arq) desde el repositorio firmado de Cloudflare (pkg.cloudflare.com)..."
  mkdir -p --mode=0755 /usr/share/keyrings
  curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg -o /usr/share/keyrings/cloudflare-main.gpg
  echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
    > /etc/apt/sources.list.d/cloudflared.list
  apt-get update -qq
  if [ -n "${CLOUDFLARED_VERSION:-}" ]; then
    apt-get install -y -qq "cloudflared=${CLOUDFLARED_VERSION}" && apt-mark hold cloudflared >/dev/null
  else
    apt-get install -y -qq cloudflared
  fi
fi
echo "cloudflared: $(cloudflared --version 2>/dev/null | head -1)"
read -r -s -p "Pega el comando o el token del túnel (no se muestra): " entrada < /dev/tty; echo
token="$(printf '%s' "$entrada" | tr ' ' '\n' | grep -E '^eyJ' | head -1 || true)"
[ -n "$token" ] || { echo "No encuentro el token (empieza por eyJ)."; exit 1; }
cloudflared service uninstall >/dev/null 2>&1 || true
cloudflared service install "$token"
sleep 5
if systemctl is-active --quiet cloudflared; then
  echo "Túnel conectado. En Cloudflare debería salir 'Healthy'."
  echo "La ruta pública debe apuntar a  http://localhost:8080  (el panel solo escucha dentro del servidor)."
  echo "Si el túnel lo usaba antes tu PC: desconéctalo allí (herramientas\\desconectar-cloudflare.bat)."
else
  echo "El servicio cloudflared no está activo. Mira: journalctl -u cloudflared -n 50"
fi
