#!/usr/bin/env bash
# Prueba corta en el Android simulado de GitHub: instala, abre las dos impresoras y saca capturas
set -eu
app=ar.tagship.tagstudio.prueba
mkdir -p capturas
foto(){ adb exec-out screencap -p > "capturas/$1.png"; }
adb install -r TagStudio-prueba.apk
adb logcat -c
adb shell am start -W -n "$app/ar.tagship.tagstudio.MainActivity"
sleep 15; foto 1-inicio
read -r ancho alto < <(adb shell wm size | tail -1 | grep -oE '[0-9]+x[0-9]+' | tr x ' ')
adb shell input tap $((ancho / 2)) $((alto * 44 / 100)); sleep 12; foto 2-mini
adb shell input tap $((ancho * 72 / 100)) $((alto * 14 / 100)); sleep 5; foto 3-conectar
adb shell input keyevent BACK; sleep 3; foto 4-atras
adb logcat -d > capturas/registro.txt
adb shell pidof "$app" > /dev/null || { echo "La app se cerró sola"; grep -A25 'FATAL EXCEPTION' capturas/registro.txt; exit 1; }
grep -E 'Capacitor/Console' capturas/registro.txt || true
