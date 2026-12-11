-- ================================================
--   INSTALAR ROLLOS TAGSHIP PARA MAC
--   Para empezar, tocá el botón ▶ de arriba.
-- ================================================

set bienvenida to "🖨️  T A G S H I P  🏷️" & return & "Creado por y para vendedores online" & return & return & "Vamos a instalar todos los tamaños de etiqueta de TagShip en tu Mac." & return & return & "Antes de seguir, conectá la TagShip por USB y prendela."
set r to display dialog bienvenida with title "TagShip" buttons {"Cancelar", "Instalar"} default button "Instalar" cancel button "Cancelar" with icon note
set progress description to "Instalando tamaños de etiqueta..."
set progress additional description to "No cierres esta ventana."

try
	set resultado to do shell script "/bin/bash -c " & quoted form of configurar() & " tagship" with prompt "TagShip necesita la contraseña de tu Mac para instalar los tamaños de etiqueta." with administrator privileges
	display dialog "🖨️  ¡TU TAGSHIP ESTÁ LISTA!  🏷️" & return & return & resultado & return & return & "CÓMO IMPRIMIR:" & return & "1. Cerrá Chrome y volvé a abrirlo." & return & "2. Al imprimir, en \"Destino\" elegí la TagShip del rollo que tengas puesto." with title "TagShip" buttons {"Listo"} default button 1 with icon note
on error mensaje number n
	if n is not -128 then display dialog mensaje with title "TagShip" buttons {"OK"} default button 1 with icon caution
end try

-- Instalación de la impresora (no hace falta tocar nada de acá abajo)
on configurar()
	return "#!/bin/bash
# TagShip - configuracion de impresion para Mac. Corre como administrador.
# Uso: tagship-mac.sh \"100x150,50x25,...\"
ROLLOS=\"${1:-100x150,100x190,50x40,50x25,50x25 doble banda}\"
# Link directo al .dmg del driver de Mac (si la Mac no tiene el driver, se baja e instala solo)
DRIVER_URL=\"\"
LOG=\"\"
fail() { echo \"$1\" >&2; exit 1; }

ORIG=\"\"
for q in $(lpstat -e 2>/dev/null); do
  case \"$q\" in TagShip_*) continue ;; esac
  if grep -qE 'Label -?(9X|8X)' \"/etc/cups/ppd/$q.ppd\" 2>/dev/null; then ORIG=\"$q\"; break; fi
done
if [ -n \"$ORIG\" ]; then
  URI=\"$(lpstat -v \"$ORIG\" | awk '{print $NF}')\"
  BASEPPD=\"/etc/cups/ppd/$ORIG.ppd\"
else
  MODEL=\"/Library/Printers/PPDs/Contents/Resources/Label_TSPL-9X20.ppd.gz\"
  if [ ! -f \"$MODEL\" ] && [ -n \"$DRIVER_URL\" ]; then
    # Instalar el driver original de la TagShip
    DMG=\"$(mktemp /tmp/tagship-driver.XXXXXX).dmg\"
    if curl -fsSL \"$DRIVER_URL\" -o \"$DMG\"; then
      MNT=\"$(mktemp -d /tmp/tagship-mnt.XXXXXX)\"
      if hdiutil attach -nobrowse -quiet -mountpoint \"$MNT\" \"$DMG\"; then
        PKG=\"$(find \"$MNT\" -maxdepth 2 -name '*.pkg' | head -1)\"
        [ -n \"$PKG\" ] && installer -pkg \"$PKG\" -target / >/dev/null 2>&1
        hdiutil detach -quiet \"$MNT\"
      fi
      rmdir \"$MNT\" 2>/dev/null
    fi
    rm -f \"$DMG\"
    sleep 3
  fi
  URI=\"$(lpinfo -v 2>/dev/null | awk '$2 ~ /^usb:\\/\\// {print $2}' | grep -iE 'label|9x|8x|tagship|yhd' | head -1)\"
  [ -f \"$MODEL\" ] || fail \"Falta el driver de la TagShip. Instalá primero el driver del tutorial y volvé a abrir este instalador.\"
  [ -n \"$URI\" ] || fail \"No encontramos la TagShip. Revisá que esté conectada por USB y prendida, y volvé a abrir este instalador.\"
  BASEPPD=\"$(mktemp /tmp/tagship-base.XXXXXX)\"
  gunzip -c \"$MODEL\" > \"$BASEPPD\"
fi

IFS=',' read -ra LISTA <<< \"$ROLLOS\"
for R in \"${LISTA[@]}\"; do
  R=\"$(echo \"$R\" | xargs)\"
  case \"$R\" in
    100x150)             W=100; H=150; ROT=2; NOM=\"TagShip 100x150\" ;;
    100x190)             W=100; H=195; ROT=2; NOM=\"TagShip 100x190\" ;;
    50x40)               W=55;  H=44;  ROT=0; NOM=\"TagShip 50x40\" ;;
    50x25)               W=50;  H=25;  ROT=2; NOM=\"TagShip 50x25\" ;;
    \"50x25 doble banda\"|50x25-doble-banda) W=103; H=25; ROT=0; NOM=\"TagShip 50x25 doble banda\" ;;
    *) continue ;;
  esac
  Q=\"TagShip_$(echo \"$NOM\" | sed 's/^TagShip //; s/ /_/g')\"
  PW=$(awk \"BEGIN{printf \\\"%d\\\", $W*72/25.4+0.5}\")
  PH=$(awk \"BEGIN{printf \\\"%d\\\", $H*72/25.4+0.5}\")
  LAB2=\"$(echo \"$NOM\" | sed 's/^TagShip //; s/x/ x /')\"
  K=\"TS${W}x${H}mm\"; LAB=\"${W} x ${H} mm\"
  TMP=\"$(mktemp /tmp/tagship.XXXXXX)\"
  tr -d '\\r' < \"$BASEPPD\" | awk -v k=\"$K\" -v lab=\"$LAB\" -v pw=\"$PW\" -v ph=\"$PH\" -v rot=\"$ROT\" '
    BEGIN { ps = \"\\\"<</PageSize[\" pw \" \" ph \"]/HWResolution[203 203]/ImagingBBox null>>setpagedevice\\\"\" }
    /^\\*DefaultPageSize:/       { print \"*DefaultPageSize: \" k;       print \"*PageSize \" k \"/\" lab \": \" ps; next }
    /^\\*DefaultPageRegion:/     { print \"*DefaultPageRegion: \" k;     print \"*PageRegion \" k \"/\" lab \": \" ps; next }
    /^\\*DefaultImageableArea:/  { print \"*DefaultImageableArea: \" k;  print \"*ImageableArea \" k \"/\" lab \": \\\"0 0 \" pw \" \" ph \"\\\"\"; next }
    /^\\*DefaultPaperDimension:/ { print \"*DefaultPaperDimension: \" k; print \"*PaperDimension \" k \"/\" lab \": \\\"\" pw \" \" ph \"\\\"\"; next }
    /^\\*DefaultOP_PrintDensity:/ { print \"*DefaultOP_PrintDensity: 10\"; next }
    /^\\*DefaultOP_PrintSpeed:/   { print \"*DefaultOP_PrintSpeed: 8\"; next }
    /^\\*DefaultOP_Rotate:/       { print \"*DefaultOP_Rotate: \" rot; next }
    { print }' > \"$TMP\"
  lpadmin -x \"$Q\" 2>/dev/null
  if lpadmin -p \"$Q\" -D \"$NOM\" -E -v \"$URI\" -P \"$TMP\"; then LOG=\"$LOG\\n✓ $LAB2\"; fi
  rm -f \"$TMP\"
  [ \"$R\" = \"100x150\" ] && lpadmin -d \"$Q\" 2>/dev/null
done
[ -z \"$LOG\" ] && fail \"No pudimos configurar los rollos. Escribinos por WhatsApp y te ayudamos.\"
printf \"Instalamos estos tamaños de etiqueta:\\n%b\" \"$LOG\"
"
end configurar
