#!/bin/sh
# Crea el instalador autoextraíble .run de Linux a partir del AppImage.
# Uso: scripts/make-run.sh <ruta.AppImage> <icono.png> <salida.run>
set -e
APPIMAGE="$1"; ICON="$2"; OUT="$3"
TMP=$(mktemp -d)
cp "$APPIMAGE" "$TMP/LangGraphChat.AppImage"
chmod +x "$TMP/LangGraphChat.AppImage"
cp "$ICON" "$TMP/langgraph-chat.png"
cat > "$OUT" <<'HEADER'
#!/bin/sh
# Instalador de LangGraph Chat para Linux x86_64 (instala para el usuario actual, sin sudo).
# Uso:  sh LangGraphChat.run              instalar / actualizar
#       sh LangGraphChat.run --uninstall  desinstalar (conserva la configuración)
set -e
APP=langgraph-chat
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATA/$APP"; BIN="$HOME/.local/bin"; DESK="$DATA/applications"; ICONS="$DATA/icons/hicolor/256x256/apps"
if [ "$1" = "--uninstall" ]; then
  rm -rf "$DEST" "$BIN/$APP" "$DESK/$APP.desktop" "$ICONS/$APP.png"
  echo "LangGraph Chat desinstalado. La configuración (~/.config/LangGraphChat) se conserva."
  exit 0
fi
[ "$(uname -m)" = "x86_64" ] || { echo "Este paquete es solo para Linux x86_64."; exit 1; }
echo "Instalando LangGraph Chat en $DEST ..."
mkdir -p "$DEST" "$BIN" "$DESK" "$ICONS"
LINE=$(awk '/^__PAYLOAD_BELOW__$/ {print NR + 1; exit 0; }' "$0")
tail -n +"$LINE" "$0" | tar -xz -C "$DEST"
chmod +x "$DEST/LangGraphChat.AppImage"
ln -sf "$DEST/LangGraphChat.AppImage" "$BIN/$APP"
cp "$DEST/langgraph-chat.png" "$ICONS/$APP.png"
cat > "$DESK/$APP.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=LangGraph Chat
Comment=Chat con agente LangGraph
Exec=$DEST/LangGraphChat.AppImage
Icon=$APP
Terminal=false
Categories=Utility;Development;
DESKTOP
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DESK" >/dev/null 2>&1 || true
if ! ldconfig -p 2>/dev/null | grep -q libfuse.so.2; then
  echo "AVISO: falta libfuse2 (Ubuntu 24.04+: sudo apt install libfuse2t64; 22.04: sudo apt install libfuse2)."
  echo "       Sin ella, arranca con: $BIN/$APP --appimage-extract-and-run"
fi
echo "Listo. Ábrelo desde el menú de aplicaciones o con el comando: $APP"
exit 0
__PAYLOAD_BELOW__
HEADER
tar -czf - -C "$TMP" . >> "$OUT"
chmod +x "$OUT"
rm -rf "$TMP"
echo "Creado $OUT"
