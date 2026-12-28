# TagStudio para el celular

Una sola app que pregunta qué impresora tenés. Usa el mismo editor de la web (`studio/`): no hay que tocar nada acá
cuando cambia el editor.

- `armar.py` arma `www/` con `studio/index.html`, las librerías y las letras adentro.
- `src/nativo.js`: Bluetooth, compartir archivos, botón Atrás y teclado. `src/inicio.html`: elegir impresora.
- `android/`: proyecto de Android (Capacitor). Pide Node 24 y Java 21.
- `ios/`: proyecto de iPhone. GitHub lo compila y lo abre en un iPhone simulado; para instalarlo en uno real hace falta la
  cuenta de desarrollador de Apple.
- GitHub la compila y la prueba en un Android simulado con cada cambio. Desde `main` deja el instalador en la
  versión `tagstudio-android` de Releases.

La app no pide cuenta. Etiquetas Full y Recortar PDF quedan solo en la web, para clientes con número de compra.

## Subir a la App Store

`.github/workflows/subir-iphone.yml` se corre a mano desde main: arma la app, la firma con la cuenta de Apple y la sube a TestFlight. Necesita el secreto `APPLE_KEY_P8` (el contenido del archivo .p8) y las variables `APPLE_KEY_ID`, `APPLE_ISSUER_ID` y `APPLE_TEAM_ID` del repositorio. La clave de App Store Connect tiene que tener rol Admin para que Apple cree el certificado sola. La app es solo para iPhone; en iPad se abre en modo compatible.
