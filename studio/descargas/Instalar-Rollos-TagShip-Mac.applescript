-- ═══════════════════════════════════════════════
--   INSTALAR ROLLOS TAGSHIP EN TU MAC
--   Para empezar, tocá el botón ▶ de arriba.
-- ═══════════════════════════════════════════════

instalarTagShip()













































-- ───────────────────────────────────────────────
--   Instalador de TagShip. No hace falta tocar nada de acá abajo.
-- ───────────────────────────────────────────────
on instalarTagShip()
	set rollos to {{"100x150", "100 x 150"}, {"100x190", "100 x 190"}, {"50x40", "50 x 40"}, {"50x25", "25 x 50 simple banda"}, {"50x25 doble banda", "25 x 50 doble banda"}}
	set bienvenida to "🖨️  T A G S H I P  🏷️" & return & "Creado por y para vendedores online" & return & return & "Vamos a instalar todos los rollos de TagShip en tu Mac." & return & return & "1. Conectá la TagShip por USB y prendela." & return & "2. Tocá Instalar y poné la contraseña de tu Mac." & return & "3. Esperá el cartel ¡Listo! (tarda unos segundos)."
	display dialog bienvenida with title "TagShip" buttons {"Cancelar", "Instalar"} default button "Instalar" cancel button "Cancelar" with icon note
	set total to (count of rollos) + 1
	set progress total steps to total
	set progress completed steps to 0
	set progress description to "Instalando TagShip…"
	set progress additional description to "Preparando la instalación. No cierres esta ventana."
	try
		correr("preparar", "", "TagShip necesita la contraseña de tu Mac para instalar los rollos.")
		set hechos to ""
		repeat with i from 1 to count of rollos
			set r to item i of rollos
			set progress completed steps to i
			set progress description to "Instalando TagShip… (" & i & " de " & (count of rollos) & ")"
			set progress additional description to "Rollo " & (item 2 of r) & ". No cierres esta ventana."
			correr("rollo", item 1 of r, "")
			set hechos to hechos & "✓  " & (item 2 of r) & return
		end repeat
		set progress completed steps to total
		set progress description to "¡Listo!"
		set progress additional description to ""
		try
			correr("terminar", "", "")
		end try
		display dialog "🖨️  ¡TU TAGSHIP ESTÁ LISTA!  🏷️" & return & return & "Instalamos estos rollos:" & return & hechos & return & "CÓMO IMPRIMIR:" & return & "1. Cerrá Chrome y volvé a abrirlo." & return & "2. Al imprimir, en \"Destino\" elegí la TagShip del rollo que tengas puesto." with title "TagShip" buttons {"Listo"} default button 1 with icon note
	on error mensaje number n
		set progress description to "No se pudo terminar"
		set progress additional description to ""
		if n is not -128 then display dialog mensaje & return & return & "Si no se arregla, escribinos por WhatsApp y te ayudamos." with title "TagShip" buttons {"OK"} default button 1 with icon caution
	end try
end instalarTagShip

on correr(modo, rollo, aviso)
	set cmd to "/bin/bash -c " & quoted form of programa() & " tagship " & quoted form of modo & " " & quoted form of rollo
	if aviso is "" then
		do shell script cmd with administrator privileges
	else
		do shell script cmd with prompt aviso with administrator privileges
	end if
	delay 0.3
end correr

on programa()
	return "#!/bin/bash
# TagShip - configuracion de impresion para Mac. Corre como administrador.
# Uso:  tagship-mac.sh preparar
#       tagship-mac.sh rollo \"100x150\"   (100x150, 100x190, 50x40, 50x25, 50x25 doble banda)
#       tagship-mac.sh terminar
# Cada rollo queda como una impresora con UN SOLO tamaño de papel y sin tamaños
# personalizados: asi la Mac no puede mandar la etiqueta en A4 (pasaba con 25x50 y 100x190).
MODO=\"$1\"; R=\"$(echo \"$2\" | xargs)\"
WORK=\"/tmp/tagship-instalador\"
# Link directo al .dmg del driver de Mac (si la Mac no tiene el driver, se baja e instala solo)
DRIVER_URL=\"\"
fail() { echo \"$1\" >&2; exit 1; }

preparar() {
  rm -rf \"$WORK\"; mkdir -p \"$WORK\" || fail \"No pudimos preparar la instalación.\"
  ORIG=\"\"
  for q in $(lpstat -e 2>/dev/null); do
    case \"$q\" in TagShip_*) continue ;; esac
    if grep -qE 'Label -?(9X|8X)' \"/etc/cups/ppd/$q.ppd\" 2>/dev/null; then ORIG=\"$q\"; break; fi
  done
  if [ -n \"$ORIG\" ]; then
    URI=\"$(lpstat -v \"$ORIG\" | awk '{print $NF}')\"
    cp \"/etc/cups/ppd/$ORIG.ppd\" \"$WORK/base.ppd\"
  else
    MODEL=\"/Library/Printers/PPDs/Contents/Resources/Label_TSPL-9X20.ppd.gz\"
    if [ ! -f \"$MODEL\" ] && [ -n \"$DRIVER_URL\" ]; then
      DMG=\"$WORK/driver.dmg\"; MNT=\"$WORK/mnt\"
      if curl -fsSL \"$DRIVER_URL\" -o \"$DMG\"; then
        mkdir -p \"$MNT\"
        if hdiutil attach -nobrowse -quiet -mountpoint \"$MNT\" \"$DMG\"; then
          PKG=\"$(find \"$MNT\" -maxdepth 2 -name '*.pkg' | head -1)\"
          [ -n \"$PKG\" ] && installer -pkg \"$PKG\" -target / >/dev/null 2>&1
          hdiutil detach -quiet \"$MNT\"
        fi
      fi
      rm -f \"$DMG\"; sleep 3
    fi
    [ -f \"$MODEL\" ] || fail \"Falta el driver de la TagShip. Instalá primero el driver del tutorial y volvé a abrir este instalador.\"
    URI=\"$(lpinfo -v 2>/dev/null | awk '$2 ~ /^usb:\\/\\// {print $2}' | grep -iE 'label|9x|8x|tagship|yhd' | head -1)\"
    if [ -z \"$URI\" ]; then
      # Si ya habia rollos instalados, usar la misma conexion
      for q in $(lpstat -e 2>/dev/null); do
        case \"$q\" in TagShip_*) URI=\"$(lpstat -v \"$q\" | awk '{print $NF}')\"; break ;; esac
      done
    fi
    [ -n \"$URI\" ] || fail \"No encontramos la TagShip. Revisá que esté conectada por USB y prendida, y volvé a abrir este instalador.\"
    gunzip -c \"$MODEL\" > \"$WORK/base.ppd\" || fail \"No pudimos leer el driver de la TagShip.\"
  fi
  echo \"$URI\" > \"$WORK/uri\"
  echo ok
}

rollo() {
  [ -s \"$WORK/base.ppd\" ] && [ -s \"$WORK/uri\" ] || fail \"Se cortó la instalación. Volvé a abrir el instalador.\"
  URI=\"$(cat \"$WORK/uri\")\"
  case \"$R\" in
    100x150)  W=100; H=150; ROT=2; NOM=\"TagShip 100x150\" ;;
    100x190)  W=100; H=195; ROT=2; NOM=\"TagShip 100x190\" ;;
    50x40)    W=55;  H=44;  ROT=0; NOM=\"TagShip 50x40\" ;;
    50x25)    W=50;  H=25;  ROT=2; NOM=\"TagShip 50x25\" ;;
    \"50x25 doble banda\"|50x25-doble-banda) W=103; H=25; ROT=0; NOM=\"TagShip 50x25 doble banda\" ;;
    *) fail \"Rollo desconocido: $R\" ;;
  esac
  Q=\"TagShip_$(echo \"$NOM\" | sed 's/^TagShip //; s/ /_/g')\"
  # medidas exactas en puntos (sin redondear a entero)
  PW=$(awk \"BEGIN{printf \\\"%.2f\\\", $W*72/25.4}\")
  PH=$(awk \"BEGIN{printf \\\"%.2f\\\", $H*72/25.4}\")
  K=\"TS${W}x${H}mm\"; LAB=\"${W} x ${H} mm\"
  PPD=\"$WORK/$Q.ppd\"
  tr -d '\\r' < \"$WORK/base.ppd\" | awk -v k=\"$K\" -v lab=\"$LAB\" -v pw=\"$PW\" -v ph=\"$PH\" -v rot=\"$ROT\" '
    function nq(s,  t) { t = s; return gsub(/\"/, \"\", t) }
    function ia() { hia = 1; print \"*DefaultImageableArea: \" k;  print \"*ImageableArea \" k \"/\" lab \": \\\"0 0 \" pw \" \" ph \"\\\"\" }
    function pd() { hpd = 1; print \"*DefaultPaperDimension: \" k; print \"*PaperDimension \" k \"/\" lab \": \\\"\" pw \" \" ph \"\\\"\" }
    BEGIN { ps = \"\\\"<</PageSize[\" pw \" \" ph \"]/HWResolution[203 203]/ImagingBBox null>>setpagedevice\\\"\" }
    # saltear el resto de un valor entre comillas que ocupa varias lineas
    skip == 1 { if (nq($0) % 2 == 1) skip = 2; next }
    skip == 2 { skip = 0; if ($0 ~ /^\\*End/) next }
    # tamaños de papel del driver y tamaño personalizado: afuera
    /^\\*([A-Za-z_]+\\.)?(PageSize|PageRegion|ImageableArea|PaperDimension|CustomPageSize|ParamCustomPageSize)[ :]/ {
      if (nq($0) % 2 == 1) skip = 1
      next
    }
    /^\\*(MaxMediaWidth|MaxMediaHeight|HWMargins|CenterRegistered):/ { next }
    /^\\*VariablePaperSize:/      { print \"*VariablePaperSize: False\"; next }
    # nuestro unico tamaño
    /^\\*DefaultPageSize:/        { print \"*DefaultPageSize: \" k;       print \"*PageSize \" k \"/\" lab \": \" ps; next }
    /^\\*DefaultPageRegion:/      { print \"*DefaultPageRegion: \" k;     print \"*PageRegion \" k \"/\" lab \": \" ps; next }
    /^\\*DefaultImageableArea:/   { ia(); next }
    /^\\*DefaultPaperDimension:/  { pd(); next }
    /^\\*DefaultOP_PrintDensity:/ { print \"*DefaultOP_PrintDensity: 10\"; next }
    /^\\*DefaultOP_PrintSpeed:/   { print \"*DefaultOP_PrintSpeed: 8\"; next }
    /^\\*DefaultOP_Rotate:/       { print \"*DefaultOP_Rotate: \" rot; next }
    { print }
    END { if (!hia) ia(); if (!hpd) pd() }' > \"$PPD\"
  grep -q \"^\\*PageSize $K/\" \"$PPD\" || fail \"No pudimos preparar el rollo $R.\"
  lpadmin -x \"$Q\" 2>/dev/null
  lpadmin -p \"$Q\" -D \"$NOM\" -E -v \"$URI\" -P \"$PPD\" -o PageSize=\"$K\" -o printer-is-shared=false >/dev/null 2>&1 \\
    || fail \"No pudimos instalar el rollo $R.\"
  [ \"$R\" = \"100x150\" ] && lpadmin -d \"$Q\" 2>/dev/null
  rm -f \"$PPD\"
  echo ok
}

case \"$MODO\" in
  preparar) preparar ;;
  rollo)    rollo ;;
  terminar) rm -rf \"$WORK\"; echo ok ;;
  *) fail \"Uso: tagship-mac.sh preparar | rollo <tamaño> | terminar\" ;;
esac
"
end programa
