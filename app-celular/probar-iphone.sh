#!/usr/bin/env bash
# Prueba corta en el iPhone simulado de GitHub: abre el inicio, la Mini y la TagShip I y saca capturas
set -eu
app=$1 id=ar.tagship.tagstudio
mkdir -p capturas
equipo=$(xcrun simctl list devices available | grep -E 'iPhone' | grep -oE '[0-9A-F-]{36}' | head -1)
xcrun simctl bootstatus "$equipo" -b > /dev/null
abrir(){
  xcrun simctl install "$equipo" "$app"
  xcrun simctl launch "$equipo" "$id"
  sleep 15
  xcrun simctl io "$equipo" screenshot --type=jpeg "capturas/$1.jpg"
  sips -Z 900 "capturas/$1.jpg" > /dev/null
  xcrun simctl spawn "$equipo" launchctl list | grep -q "$id" || { echo "La app se cerró sola en $1"; exit 1; }
  xcrun simctl terminate "$equipo" "$id"
}
abrir 1-inicio
# simctl no puede tocar la pantalla: se cambia la página de entrada de la copia instalada
for i in mini tagship; do cp "$app/public/$i.html" "$app/public/index.html"; abrir "2-$i"; done
for f in capturas/*.jpg; do echo "CAPTURA $f $(base64 -i "$f" | tr -d '\n')"; done
