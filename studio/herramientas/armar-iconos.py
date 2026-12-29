"""Arma studio/icons/iconos-2.js, la biblioteca de íconos del editor.
Uso: python3 armar-iconos.py CARPETA, donde CARPETA es assets/fill del paquete @phosphor-icons/core (licencia MIT).
Cada línea: archivo|Nombre|palabras para el buscador. Si cambia la lista, subir el número del archivo (lo guarda el navegador)."""
import json, pathlib, re, sys
TEMAS = {
"Stickers para decorar": """shooting-star|Estrella fugaz|deseo cielo noche decorar
rainbow-cloud|Arcoíris con nube|color cielo decorar
sun-horizon|Atardecer|sol amanecer playa
cloud-sun|Sol y nube|clima cielo
cloud-moon|Luna y nube|noche dormir
cloud-snow|Nieve|frio invierno
cloud-lightning|Tormenta|rayo clima
flying-saucer|Plato volador|ovni extraterrestre
castle-turret|Castillo|princesa cuento torre
treasure-chest|Cofre del tesoro|pirata regalo
sailboat|Velero|barco mar verano
beach-ball|Pelota de playa|verano pileta
pinwheel|Molinete|juguete viento chicos
baseball|Pelota de béisbol|deporte
bowling-ball|Bowling|bolos juego
boxing-glove|Guante de box|deporte fuerza
ping-pong|Ping pong|paleta deporte
golf|Golf|deporte
goggles|Antiparras|pileta nieve
sneaker-move|Zapatilla en movimiento|running deporte
rocket|Cohete espacial|espacio chicos
drone|Dron|vuelo juguete
cassette-tape|Cassette|musica retro
radio|Radio|musica retro
piano-keys|Piano|musica teclas
microphone-stage|Micrófono de cantante|musica karaoke
film-slate|Claqueta|cine pelicula
film-strip|Cinta de película|cine foto
smiley-melting|Carita derretida|calor
smiley-blank|Carita sin boca|neutral
mask-sad|Teatro triste|mascara drama
lego-smiley|Muñequito|juguete cara chicos
detective|Detective|misterio espia
heart-straight-break|Corazón partido|desamor
picnic-table|Picnic|parque comida
lighthouse|Faro|mar costa
windmill|Molino|campo viento
cable-car|Teleférico|montana viaje
hurricane|Remolino|viento espiral
spiral|Espiral|decorar dibujo
scribble-loop|Garabato|dibujo decorar rulo
bomb|Bomba|explosion juego
pentagram|Estrella de cinco puntas|decorar
fingerprint-simple|Huellita|dedo
tipi|Tipi|carpa indios chicos
poker-chip|Ficha|juego azar casino
person-simple-tai-chi|Yoga|relax ejercicio
person-simple-ski|Esquiar|nieve invierno
person-simple-snowboard|Snowboard|nieve invierno
disc|Disco|musica cd""",
"Envíos y cajas": """package|Paquete|caja envio bulto pedido
truck|Camión|envio reparto entrega flete transporte
truck-trailer|Camión con acoplado|transporte carga flete
van|Camioneta|envio reparto utilitario furgon
moped|Moto de reparto|delivery cadete envio motomensajeria
motorcycle|Moto|cadete envio delivery
airplane-tilt|Avión|envio aereo viaje internacional
airplane-takeoff|Avión despegando|viaje vuelo
boat|Barco|envio maritimo importado
shipping-container|Contenedor|importacion carga maritimo
warehouse|Depósito|galpon stock almacen
trolley|Carrito de carga|zorra deposito mudanza
trolley-suitcase|Carrito con valija|equipaje mudanza
parachute|Paracaídas|cuidado entrega envio
wine|Copa|fragil vidrio vino
hand-palm|Alto, cuidado|stop mano no tocar frenar
hand-grabbing|Agarrar con cuidado|manipular mano fragil
umbrella|Paraguas|mantener seco lluvia agua
arrow-fat-lines-up|Este lado arriba|flecha arriba posicion
stack|Apilar|apilable capas pila
prohibit|Prohibido|no apilar no permitido
scales|Balanza|peso kilos justicia
barcode|Código de barras|producto precio
qr-code|QR|codigo escanear
scan|Escanear|codigo camara leer
clipboard-text|Remito|lista pedido planilla
signature|Firma|firmar recibido entrega
map-pin|Ubicación|direccion lugar mapa domicilio
map-trifold|Mapa|direccion recorrido
path|Recorrido|ruta camino envio
signpost|Cartel de calle|direccion indicacion
house-line|Casa|domicilio hogar entrega
clock-countdown|Urgente|apuro tiempo rapido hoy
rocket-launch|Cohete|rapido lanzamiento express
lightning|Rayo|rapido flash express electricidad
calendar-check|Fecha confirmada|entrega turno dia
arrows-clockwise|Cambio|cambios devolucion recambio
arrow-u-up-left|Devolución|volver cambio retorno
tray-arrow-down|Recibir|entrada ingreso
tray-arrow-up|Despachar|salida enviar
paper-plane-tilt|Enviar|avioncito papel mensaje
mailbox|Buzón|correo carta""",
"Ventas y precios": """tag|Etiqueta de precio|oferta descuento
tag-simple|Etiqueta|precio oferta
percent|Porcentaje|descuento oferta rebaja
seal-percent|Sello de descuento|oferta promo rebaja porcentaje
seal|Sello|calidad estampilla
seal-check|Verificado|garantia calidad original
certificate|Certificado|garantia calidad diploma
currency-dollar|Pesos|dolar precio plata dinero signo
currency-circle-dollar|Moneda con signo|precio plata dinero pesos dolar
money|Billete|efectivo plata dinero
money-wavy|Billete ondeando|efectivo plata dinero
coins|Monedas|plata cambio dinero
coin|Moneda|plata dinero
credit-card|Tarjeta|pago credito debito cuotas
contactless-payment|Pago sin contacto|tarjeta celular
bank|Banco|transferencia pago
wallet|Billetera|pago plata
piggy-bank|Chanchito|ahorro alcancia
hand-coins|Cobrar|pago plata mano
tip-jar|Propina|frasco plata
cash-register|Caja registradora|cobrar negocio kiosco
receipt|Ticket|recibo factura compra
invoice|Factura|cuenta recibo
calculator|Calculadora|cuentas numeros
shopping-cart|Carrito|compra super tienda
shopping-bag|Bolsa de compra|tienda local
bag|Bolsa|compra tienda
tote|Bolsa de tela|compra
basket|Canasta|compra feria super
storefront|Local|negocio tienda kiosco comercio
gift|Regalo|cumple obsequio sorteo
ticket|Entrada|vale cupon numero sorteo
handshake|Trato hecho|acuerdo gracias socio
medal|Medalla|premio mejor calidad
trophy|Copa ganador|premio campeon
crown-simple|Corona|premium rey reina
ranking|Podio|mejor primero
sparkle|Brillo|nuevo destacado limpio
star|Estrella|favorito calidad destacado
star-four|Destello|nuevo brillo
fire|Fuego|oferta caliente mas vendido hot
chart-line-up|Crecer|ventas suba
megaphone|Megáfono|anuncio promo aviso
thumbs-up|Me gusta|bien ok pulgar like
thumbs-down|No me gusta|mal pulgar
check-circle|Listo|ok aprobado si
check-fat|Tilde|ok si hecho
x-circle|Cancelado|no error cruz
diamond|Diamante|joya premium
sketch-logo|Piedra preciosa|joya brillante gema""",
"Redes y contacto": """whatsapp-logo|WhatsApp|mensaje chat wsp wasap wpp telefono
instagram-logo|Instagram|redes ig foto
facebook-logo|Facebook|redes fb
tiktok-logo|TikTok|redes video
youtube-logo|YouTube|video canal
x-logo|X|twitter redes
twitter-logo|Twitter|redes pajaro
threads-logo|Threads|redes
telegram-logo|Telegram|mensaje chat
messenger-logo|Messenger|mensaje chat facebook
pinterest-logo|Pinterest|redes ideas
linkedin-logo|LinkedIn|trabajo redes
snapchat-logo|Snapchat|redes fantasma
spotify-logo|Spotify|musica
twitch-logo|Twitch|stream juegos
discord-logo|Discord|chat juegos
google-logo|Google|buscar resena
paypal-logo|PayPal|pago
android-logo|Android|celular app
apple-logo|Apple|iphone manzana
app-store-logo|App Store|descargar app iphone
google-play-logo|Google Play|descargar app android
globe|Página web|sitio internet mundo
cursor-click|Hacé clic|web link tocar
link|Link|enlace cadena
at|Arroba|usuario mail
hash|Numeral|hashtag numero
envelope-simple|Mail|correo sobre carta email
envelope-open|Sobre abierto|carta invitacion correo
phone|Teléfono|llamar contacto
phone-call|Llamada|telefono contacto
device-mobile|Celular|telefono movil
chat-circle-dots|Mensaje|chat charla
chats-circle|Conversación|chat mensajes consulta
share-network|Compartir|redes difundir
bell-ringing|Campana|aviso notificacion
heart|Corazón|amor me gusta gracias
user-circle|Persona|usuario contacto perfil
users-three|Grupo|personas comunidad equipo
identification-card|Credencial|tarjeta datos documento
camera|Cámara|foto
video-camera|Video|filmar camara
microphone|Micrófono|audio podcast voz
wifi-high|WiFi|internet clave red
bluetooth|Bluetooth|conexion""",
"Comida y bebida": """fork-knife|Cubiertos|comida restaurante tenedor cuchillo
chef-hat|Gorro de chef|cocina cocinero casero
cooking-pot|Olla|cocina guiso casero
bowl-food|Plato de comida|vianda ensalada
bowl-steam|Comida caliente|sopa vianda
hamburger|Hamburguesa|comida rapida
pizza|Pizza|comida porcion
bread|Pan|panaderia
cake|Torta|cumple pasteleria
cookie|Galletita|cookie pasteleria
ice-cream|Helado|postre cucurucho
popsicle|Palito helado|postre
popcorn|Pochoclo|cine pop
cheese|Queso|fiambre lacteo
egg|Huevo|granja
egg-crack|Huevo roto|cocina
fish|Pescado|sin espinas mar pez
fish-simple|Pez|pescado mar
shrimp|Camarón|mariscos langostino
onigiri|Sushi|arroz onigiri japones
carrot|Zanahoria|verdura vegano
pepper|Morrón o ají|picante verdura
avocado|Palta|verdura
orange-slice|Rodaja de naranja|fruta citrico limon
orange|Naranja|fruta citrico
cherries|Cerezas|fruta
nut|Tuerca|bulon ferreteria
grains|Trigo|gluten harina cereal
grains-slash|Sin TACC|sin gluten celiaco apto
plant|Vegano|planta brote natural
leaf|Hoja|natural vegano organico
coffee|Café|taza desayuno te
coffee-bean|Grano de café|cafe
tea-bag|Té|saquito infusion
jar|Frasco|conserva dulce mermelada
jar-label|Frasco con etiqueta|conserva especias
beer-bottle|Botella de cerveza|alcohol
beer-stein|Cerveza|chopp jarra alcohol
pint-glass|Vaso|bebida jugo
champagne|Champagne|brindis festejo
brandy|Copón|bebida alcohol
martini|Trago|coctel bebida
cheers|Brindis|chin festejo copas
drop|Gota|agua liquido aceite
flame|Llama|caliente gas picante
snowflake|Congelado|frio freezer hielo copo
thermometer-cold|Mantener frío|heladera temperatura
thermometer-hot|Caliente|temperatura
oven|Horno|cocinar cocina
timer|Tiempo de cocción|reloj minutos cronometro
knife|Cuchillo|cocina cortar
hand-soap|Jabón líquido|limpieza alcohol manos""",
"Fiestas y emociones": """confetti|Papelitos|fiesta cumple festejo
balloon|Globo|cumple fiesta
disco-ball|Bola de boliche|fiesta baile
crown|Corona de rey|cumple princesa
heart-straight|Corazón recto|amor
heart-half|Medio corazón|amor
heart-break|Corazón roto|desamor
hand-heart|Mano con corazón|gracias amor solidario
hands-clapping|Aplausos|bravo felicitaciones
hands-praying|Gracias|rezar por favor manos
hand-peace|Paz|dedos amor
hand-waving|Saludo|hola chau mano
hand-fist|Puño|fuerza
smiley|Carita feliz|sonrisa contento
smiley-wink|Guiño|carita
smiley-sticker|Carita sticker|sonrisa
smiley-sad|Carita triste|pena
smiley-angry|Carita enojada|enojo
smiley-meh|Carita seria|neutral
smiley-nervous|Carita nerviosa|susto
smiley-x-eyes|Carita mareada|muerto
mask-happy|Teatro|mascara comedia
ghost|Fantasma|halloween
skull|Calavera|peligro veneno halloween
alien|Marciano|extraterrestre
robot|Robot|maquina
tree-evergreen|Arbolito|navidad pino bosque
star-of-david|Estrella de David|judio
star-and-crescent|Media luna y estrella|islam
cross|Cruz|religion bautismo comunion
church|Iglesia|casamiento bautismo
campfire|Fogón|camping fuego
music-note|Nota musical|musica
music-notes|Notas musicales|musica cancion
guitar|Guitarra|musica
headphones|Auriculares|musica
vinyl-record|Vinilo|musica disco
magic-wand|Varita mágica|magia
baby|Bebé|nacimiento baby shower
baby-carriage|Cochecito|bebe nacimiento
rainbow|Arcoíris|color
yin-yang|Yin yang|equilibrio
infinity|Infinito|siempre amor""",
"Belleza, salud y ropa": """scissors|Tijera|cortar peluqueria costura
hair-dryer|Secador|peluqueria pelo
spray-bottle|Rociador|perfume limpieza spray
flower-lotus|Loto|spa yoga relax
flower|Flor|perfume floreria
flower-tulip|Tulipán|flor floreria
eye|Ojo|pestanas vista
eyes|Ojos|mirar
bathtub|Bañera|spa bano
shower|Ducha|bano
towel|Toalla|bano spa
tooth|Muela|dentista diente
pill|Pastilla|remedio medicamento
prescription|Receta médica|farmacia remedio
first-aid-kit|Botiquín|primeros auxilios salud
first-aid|Cruz de salud|farmacia medico
bandaids|Curitas|salud herida
syringe|Jeringa|vacuna salud
stethoscope|Estetoscopio|medico doctor
heartbeat|Latidos|salud corazon
test-tube|Tubo de ensayo|laboratorio muestra
flask|Matraz|laboratorio quimica
face-mask|Barbijo|salud mascara
wheelchair|Accesible|silla de ruedas discapacidad
t-shirt|Remera|ropa talle
shirt-folded|Camisa doblada|ropa
pants|Pantalón|ropa jean
dress|Vestido|ropa mujer
hoodie|Buzo|ropa abrigo
belt|Cinturón|ropa cuero
sock|Media|ropa
sneaker|Zapatilla|calzado
high-heel|Taco|zapato mujer calzado
boot|Bota|calzado
baseball-cap|Gorra|ropa
cowboy-hat|Sombrero|campo
beanie|Gorro de lana|abrigo invierno
handbag|Cartera|bolso mujer
backpack|Mochila|escuela viaje
eyeglasses|Anteojos|lentes optica
sunglasses|Anteojos de sol|lentes verano
watch|Reloj pulsera|hora
coat-hanger|Percha|ropa placard
yarn|Ovillo de lana|tejido crochet artesanal
needle|Aguja|costura hilo
washing-machine|Lavarropas|lavar lavado ropa
gender-female|Mujer|femenino dama
gender-male|Hombre|masculino caballero""",
"Casa y oficina": """house|Hogar|casa inicio
key|Llave|cerradura
door|Puerta|entrada
bed|Cama|dormitorio sabanas
couch|Sillón|living
armchair|Butaca|sillon
chair|Silla|comedor
lamp|Lámpara|luz velador
lightbulb|Lamparita|luz idea
plug|Enchufe|electricidad cable
battery-full|Batería|pila carga
fan|Ventilador|aire
television-simple|Tele|television pantalla
laptop|Notebook|computadora
desktop|Computadora|pc monitor
printer|Impresora|imprimir
game-controller|Joystick|juegos play
mouse|Mouse|computadora
keyboard|Teclado|computadora
cpu|Chip|electronica procesador
usb|USB|cable pendrive
sim-card|Chip de celular|sim linea
toilet|Baño|inodoro
toilet-paper|Papel higiénico|bano
broom|Escoba|limpieza barrer
trash|Tacho|basura
archive|Archivo|caja guardar
folder|Carpeta|archivo papeles
file-text|Documento|papel hoja
notebook|Cuaderno|escuela apuntes
book|Libro|lectura escuela
book-open|Libro abierto|lectura estudio
newspaper|Diario|noticias
pencil|Lápiz|escribir escuela
pen|Lapicera|escribir firma
paint-brush|Pincel|arte pintura
palette|Paleta de colores|arte pintura
ruler|Regla|medida escuela
paperclip|Clip|adjunto
push-pin|Chinche|fijar nota
note|Nota|papel recordatorio
calendar|Calendario|fecha dia mes
clock|Reloj|hora horario
alarm|Despertador|hora alarma
briefcase|Maletín|trabajo oficina
suitcase-rolling|Valija|viaje equipaje
graduation-cap|Egresado|escuela facultad birrete
student|Estudiante|escuela alumno
chalkboard-teacher|Clase|maestra escuela curso
puzzle-piece|Rompecabezas|juego encastre
lego|Bloque|juguete encastre
magnifying-glass|Lupa|buscar
bell-simple|Timbre|campana aviso
security-camera|Cámara de seguridad|vigilancia""",
"Herramientas y autos": """wrench|Llave inglesa|arreglo taller mecanico
hammer|Martillo|arreglo obra
screwdriver|Destornillador|arreglo tornillo
toolbox|Caja de herramientas|taller ferreteria
pipe-wrench|Llave de caño|plomero
ladder|Escalera|obra
paint-roller|Rodillo|pintura pintor obra
paint-bucket|Balde de pintura|pintor
hard-hat|Casco|obra construccion seguridad
shovel|Pala|jardin obra
axe|Hacha|madera lena
gear|Engranaje|ajuste repuesto mecanica
factory|Fábrica|industria
wall|Pared|ladrillo obra
magnet|Imán|magnetico
car-profile|Auto|vehiculo coche
car-battery|Batería de auto|repuesto
engine|Motor|repuesto auto
tire|Neumático|rueda goma auto
steering-wheel|Volante|auto manejar
gas-pump|Surtidor|nafta combustible
gas-can|Bidón|nafta combustible aceite
bicycle|Bicicleta|bici
scooter|Monopatín|rueda
bus|Colectivo|omnibus transporte
taxi|Taxi|auto viaje
tractor|Tractor|campo agro
train|Tren|transporte
garage|Cochera|garage auto estacionamiento
letter-circle-p|Estacionamiento|parking cochera
headlights|Luces|auto faro
speedometer|Velocímetro|velocidad auto""",
"Animales y naturaleza": """paw-print|Huella|mascota perro gato veterinaria
dog|Perro|mascota
cat|Gato|mascota
bird|Pájaro|ave
rabbit|Conejo|mascota pascua
horse|Caballo|campo
cow|Vaca|campo carne tambo
butterfly|Mariposa|insecto
bug-beetle|Escarabajo|insecto bicho
bone|Hueso|perro mascota
feather|Pluma|liviano ave
tree|Árbol|naturaleza bosque
tree-palm|Palmera|playa verano
potted-plant|Maceta|planta vivero
cactus|Cactus|suculenta planta vivero
clover|Trébol|suerte
acorn|Bellota|bosque
sun|Sol|verano dia calor
moon-stars|Luna y estrellas|noche dormir
moon|Luna|noche
cloud|Nube|clima
cloud-rain|Lluvia|clima agua
wind|Viento|aire
waves|Olas|mar agua
mountains|Montañas|aire libre viaje
island|Isla|playa vacaciones
farm|Granja|campo
barn|Granero|campo
globe-hemisphere-west|Planeta|mundo tierra america
planet|Saturno|espacio
recycle|Reciclar|ecologico reciclable
tent|Carpa|camping
soccer-ball|Pelota de fútbol|deporte
basketball|Pelota de básquet|deporte
volleyball|Pelota de vóley|deporte
tennis-ball|Pelota de tenis|deporte padel
racquet|Raqueta|tenis padel deporte
football|Pelota de rugby|deporte americano
barbell|Pesa|gimnasio gym
person-simple-run|Correr|deporte running
person-simple-bike|Ciclista|bici deporte
person-simple-swim|Nadar|pileta deporte
sword|Espada|juego""",
"Avisos y seguridad": """warning|Atención|peligro cuidado triangulo
warning-circle|Aviso|atencion importante
warning-octagon|Alto|peligro pare
info|Información|ayuda datos
question|Pregunta|duda ayuda
exclamation-mark|Exclamación|importante
prohibit-inset|No permitido|prohibido
cigarette-slash|No fumar|prohibido cigarrillo
cigarette|Fumadores|cigarrillo
fire-extinguisher|Matafuego|extintor incendio
radioactive|Radiactivo|peligro
biohazard|Riesgo biológico|peligro
siren|Sirena|emergencia alarma
lock|Candado|cerrado seguro privado
lock-open|Candado abierto|abierto
shield-check|Protegido|garantia seguro escudo
shield|Escudo|seguridad
eye-slash|Confidencial|privado no mirar
speaker-slash|Silencio|sin sonido
hand-pointing|Señalar|dedo tocar
traffic-cone|Cono|obra precaucion
barricade|Valla|obra cerrado
trademark-registered|Marca registrada|registrado
copyright|Copyright|derechos autor
flag|Bandera|pais marca
flag-checkered|Llegada|carrera meta
target|Blanco|objetivo
fingerprint|Huella digital|seguridad""",
"Flechas y símbolos": """arrow-up|Flecha arriba|subir
arrow-down|Flecha abajo|bajar
arrow-left|Flecha izquierda|
arrow-right|Flecha derecha|seguir
arrow-fat-up|Flecha gruesa arriba|
arrow-fat-down|Flecha gruesa abajo|
arrow-fat-left|Flecha gruesa izquierda|
arrow-fat-right|Flecha gruesa derecha|
arrow-circle-right|Flecha en círculo|siguiente
arrow-bend-down-right|Flecha doblada|
arrow-bend-right-down|Flecha curva abajo|
arrows-left-right|Ida y vuelta|ancho
arrows-vertical|Alto y bajo|medida
caret-double-right|Doble flecha|avanzar
plus|Más|sumar agregar
minus|Menos|restar
x|Cruz equis|cerrar no
check|Tilde simple|ok si
plus-circle|Más en círculo|sumar
equals|Igual|
asterisk|Asterisco|
quotes|Comillas|frase cita
circle|Círculo|punto
square|Cuadrado|
triangle|Triángulo|
hexagon|Hexágono|
number-circle-one|Uno|numero 1
number-circle-two|Dos|numero 2
number-circle-three|Tres|numero 3
number-circle-four|Cuatro|numero 4
number-circle-five|Cinco|numero 5
number-circle-six|Seis|numero 6
number-circle-seven|Siete|numero 7
number-circle-eight|Ocho|numero 8
number-circle-nine|Nueve|numero 9
number-circle-zero|Cero|numero 0
play|Play|reproducir
bookmark-simple|Señalador|guardar
anchor|Ancla|mar
compass|Brújula|norte viaje
spade|Pica|cartas truco
club|Trébol de cartas|cartas
dice-five|Dado|juego azar""",
}
origen, vistos, salida, faltan = pathlib.Path(sys.argv[1]), set(), [], []
for tema, lineas in TEMAS.items():
    lista = []
    for l in lineas.splitlines():
        archivo, nombre, claves = l.split("|")
        f = origen / f"{archivo}-fill.svg"
        if not f.exists() or archivo in vistos: faltan.append(archivo); continue
        vistos.add(archivo)
        dibujo = re.search(r"<svg[^>]*>(.*)</svg>", f.read_text(), re.S)[1].strip()
        lista.append([nombre, claves, dibujo])
    salida.append([tema, lista])
if faltan: raise SystemExit(f"No existen o están repetidos: {faltan}")
destino = pathlib.Path(__file__).parent.parent / "icons/iconos-2.js"
destino.write_text("/* Íconos de Phosphor (phosphoricons.com), licencia MIT, Copyright (c) 2023 Phosphor Icons */\nwindow.ICONOS_TAGSTUDIO=" + json.dumps(salida, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(len(vistos), "íconos,", destino.stat().st_size // 1024, "KB;", {t: len(l) for t, l in salida})
