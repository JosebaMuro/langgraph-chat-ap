#!/usr/bin/env bash
# Prueba del modo autónomo en un emulador: instala el APK, lo abre y comprueba que
#  1) el servicio en primer plano arranca FreeLLMAPI (3001) y el agente (2024),
#  2) el agente responde a través de FreeLLMAPI (sin claves: mensaje de ayuda),
#  3) tras reiniciar el teléfono, todo vuelve a arrancar solo.
# Uso: scripts/android/emulator_test.sh <apk>
set -uo pipefail
APK="$1"
PKG=com.josebamuro.langgraphchat
OUT="$(dirname "$APK")"

fail() {
  echo "::error::$*"
  adb exec-out screencap -p > "$OUT/fallo.png" || true
  adb logcat -d -s LgChat:V AndroidRuntime:E ActivityManager:W | tail -80 || true
  exit 1
}

forward() { adb forward tcp:12024 tcp:2024 >/dev/null; adb forward tcp:13001 tcp:3001 >/dev/null; }

wait_ok() {  # espera a que el agente responda en /ok
  for i in $(seq 1 "$1"); do
    forward
    if curl -sf -m 3 http://127.0.0.1:12024/ok >/dev/null; then echo "agente listo tras ~$((i*2)) s"; return 0; fi
    sleep 2
  done
  return 1
}

adb install -r "$APK" || fail "no se pudo instalar el APK"
adb shell pm grant $PKG android.permission.POST_NOTIFICATIONS || true
adb shell dumpsys deviceidle whitelist +$PKG || true
adb shell am start -W -n $PKG/.MainActivity || fail "no abre la app"

wait_ok 150 || fail "el agente no arranca en el móvil"
fl_ok=""
for i in $(seq 1 90); do  # FreeLLMAPI tarda más que el agente en arrancar
  forward
  if curl -sf -m 5 -X POST http://127.0.0.1:13001/api/auth/desktop-session >/dev/null; then fl_ok=1; echo "FreeLLMAPI listo tras ~$((i*2)) s"; break; fi
  sleep 2
done
[ -n "$fl_ok" ] || fail "FreeLLMAPI no responde"
curl -sf -m 5 http://127.0.0.1:13001/ >/dev/null || fail "el panel de FreeLLMAPI no responde"
echo "FreeLLMAPI OK"

T=$(curl -sf -m 10 -X POST http://127.0.0.1:12024/threads -H 'content-type: application/json' -d '{}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['thread_id'])") || fail "no se crea la conversación"
R=$(curl -s -N -m 90 -X POST "http://127.0.0.1:12024/threads/$T/runs/stream" -H 'content-type: application/json' \
  -d '{"assistant_id":"agent","input":{"messages":[{"type":"human","content":"hola"}]},"stream_mode":["values"]}')
echo "$R" | tail -c 600; echo
echo "$R" | grep -q '"type":"ai"' || fail "el agente no ha contestado"
echo "$R" | grep -q 'FreeLLMAPI' || fail "la respuesta no viene de FreeLLMAPI"

adb shell dumpsys activity services $PKG | grep -q "isForeground=true" || fail "el servicio no está en primer plano"
echo "servicio en primer plano OK"
sleep 3
adb exec-out screencap -p > "$OUT/app.png" || true

echo "== reinicio del teléfono"
adb reboot
adb wait-for-device
for i in $(seq 1 120); do
  [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ] && break
  sleep 2
done
wait_ok 150 || fail "tras reiniciar, el agente no vuelve a arrancar solo"
adb shell dumpsys activity services $PKG | grep -q "isForeground=true" || fail "tras reiniciar, el servicio no está en primer plano"
adb exec-out screencap -p > "$OUT/tras-reinicio.png" || true
echo "Modo autónomo en Android: OK"
