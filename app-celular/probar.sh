#!/usr/bin/env bash
# Prueba corta en el Android simulado de GitHub: instala, abre las dos impresoras y saca capturas
set -eu
app=ar.tagship.tagstudio.prueba
mkdir -p capturas
foto(){ adb exec-out screencap -p > "capturas/$1.png"; }
# pantalla más chica: las capturas pesan poco y entran en el registro
adb shell wm size 540x1200; adb shell wm density 210
# en el Android simulado a veces se cuelga la pantalla de inicio y su aviso tapa la app
adb shell settings put global hide_error_dialogs 1
adb install -r TagStudio-prueba.apk
adb logcat -c
adb shell am start -W -n "$app/ar.tagship.tagstudio.MainActivity"
sleep 15
ancho=540; alto=1200
# si igual apareció el aviso de que se colgó la pantalla de inicio de Android, "Wait" lo saca
if adb shell dumpsys window | grep -q 'Application Not Responding'; then adb shell input tap $((ancho * 55 / 100)) $((alto * 61 / 100)); sleep 3; fi
foto 1-inicio
adb shell input tap $((ancho / 2)) $((alto * 44 / 100)); sleep 12; foto 2-mini
adb shell input tap $((ancho * 26 / 100)) $((alto * 37 / 100)); sleep 5; foto 3-conectar
adb shell input tap $((ancho * 37 / 100)) $((alto * 55 / 100)); sleep 5; foto 4-bluetooth
adb shell input keyevent BACK; sleep 2
adb shell input keyevent BACK; sleep 3; foto 5-atras
adb logcat -d > capturas/registro.txt
adb shell pidof "$app" > /dev/null || { echo "La app se cerró sola"; grep -A25 'FATAL EXCEPTION' capturas/registro.txt; exit 1; }
grep -E 'Capacitor|chromium' capturas/registro.txt | tail -60 || true
# las capturas también van en el registro: se pueden ver sin bajar el archivo
for f in capturas/*.png; do echo "CAPTURA $f $(base64 -w0 "$f")"; done
