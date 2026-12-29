/* TagStudio para la Mini: pantalla de inicio, plantillas e impresión directa para la TagShip Mini.
   El editor es el de TagStudio (studio/index.html), que le pasa sus funciones en "ed". */
window.MiniStudio = function(ed){
"use strict";
const { $, esc, toast, ask, sleep, MM, INK, PAPER, T, R, L, pos } = ed;

const ANCHO = 48;          // mm que imprime el cabezal, probado con la máquina: si se manda más ancho sale desarmado (el rollo mide 57)
const PUNTOS = 384;        // puntos del cabezal, 8 por mm
const LARGO_MIN = 10, LARGO_MAX = 500, ROLLO_MM = 3000;
const clave = mm => 'c' + ANCHO + 'x' + Math.max(LARGO_MIN, Math.min(LARGO_MAX, Math.round(mm)));
const coma = n => String(Math.round(n * 10) / 10).replace('.', ',');

/* ================= La impresora ================= */
// Comandos de la LuckJingle S1. El avance final (1B 4A) lo decide quien imprime: por eso acá el margen es corto.
const MARGEN = 5;   // mm: lo mínimo para que lo impreso salga entero y se pueda cortar
const mini = { enviar:null, ok:null, dispositivo:null, enviarRapido:null, paquete:128, permisos:0, conPermiso:null, bateria:null, conBateria:null, consulta:null };
// Por ff03 la Mini avisa cuántos paquetes más puede recibir (01 n) y de qué tamaño (02 bajo alto).
// Siguiendo esos avisos se le puede mandar todo seguido: si los datos le llegan de a poco, frena y arranca a cada rato.
const estado = b => {
  if (b[0] === 1){ mini.permisos += b[1]; if (mini.conPermiso) mini.conPermiso(true); }
  else if (b[0] === 2) mini.paquete = Math.min(mini.paquete, b[1] | b[2] << 8) || 20;
};
const esperarPermiso = () => mini.permisos > 0 ? Promise.resolve(true) : new Promise(res => {
  const listo = v => { clearTimeout(t); mini.conPermiso = null; res(v); }, t = setTimeout(() => listo(false), 3000);
  mini.conPermiso = listo;
});
const bateriaBaja = () => !!mini.bateria && mini.bateria <= 15;
const avisarConexion = () => {
  const b = $('#mnConn'); if (!b) return;
  b.classList.toggle('on', !!mini.enviar);
  b.textContent = !mini.enviar ? 'Conectar la Mini' : mini.bateria ? `Mini · Batería ${mini.bateria} %` : 'Mini conectada';
  b.classList.toggle('baja', !!mini.enviar && bateriaBaja());
};
const recibido = bytes => {
  // Batería: responde 00 62 o 00 00 62; el último número es el porcentaje. Cualquier otra cosa se ignora
  const n = bytes.length, v = bytes[n - 1];
  if (mini.conBateria && (n === 2 || n === 3) && bytes.slice(0, -1).every(b => b === 0) && v >= 1 && v <= 100){ mini.conBateria(v); return; }
  if (mini.ok && new TextDecoder().decode(bytes).includes('OK')) mini.ok();
};
// Si la Mini no contesta no se muestra nada: nunca frena la conexión ni la impresión
const pedirBateria = () => mini.consulta || (mini.consulta = (async () => {
  try {
    const llega = new Promise(res => { const t = setTimeout(() => res(null), 1500); mini.conBateria = v => { clearTimeout(t); res(v); }; });
    const pedido = Uint8Array.of(0x10, 0xff, 0x50, 0xf1);
    if (mini.enviarRapido && mini.permisos > 0){ mini.permisos--; await mini.enviarRapido(pedido); } else await mini.enviar(pedido);
    const v = await llega;
    if (v && mini.enviar) mini.bateria = v;
  } catch(e){ console.warn('sin batería', e); }
  mini.conBateria = mini.consulta = null; avisarConexion();
})());
const esperarOK = ms => new Promise(res => {
  const t = setTimeout(() => { mini.ok = null; res(false); }, ms);
  mini.ok = () => { clearTimeout(t); mini.ok = null; res(true); };
});
// Códigos completos: Bluefy (iPhone) rechaza los cortos (0xff00) y ni siquiera abre la lista
const uuid = n => `0000${n}-0000-1000-8000-00805f9b34fb`;
// Bluefy a veces tira un número o un texto en vez de un Error
const textoError = e => e && e.message ? (e.name ? e.name + ': ' : '') + e.message : typeof e === 'object' ? JSON.stringify(e) : String(e);
const perdida = () => { mini.enviar = mini.enviarRapido = mini.bateria = null; if (mini.conPermiso) mini.conPermiso(false); avisarConexion(); };

async function engancharBluetooth(d){
  const srv = await d.gatt.connect(), s = await srv.getPrimaryService(uuid('ff00'));
  const avisos = await s.getCharacteristic(uuid('ff01')), w = await s.getCharacteristic(uuid('ff02'));
  await avisos.startNotifications();
  avisos.addEventListener('characteristicvaluechanged', e => { const v = e.target.value; recibido(new Uint8Array(v.buffer, v.byteOffset, v.byteLength)); });
  mini.permisos = 0; mini.enviarRapido = null;
  mini.paquete = w.tope || 128;   // en el navegador no se sabe cuánto entra por envío: 128 entra siempre
  if (w.writeValueWithoutResponse) try {
    const e = await s.getCharacteristic(uuid('ff03'));
    e.addEventListener('characteristicvaluechanged', ev => { const v = ev.target.value; estado(new Uint8Array(v.buffer, v.byteOffset, v.byteLength)); });
    await e.startNotifications();
    mini.enviarRapido = b => w.writeValueWithoutResponse(b);
  } catch(e){ console.warn('sin avisos de estado', e); }
  mini.enviar = b => w.writeValueWithResponse ? w.writeValueWithResponse(b) : w.writeValue(b);
  mini.dispositivo = d;
  avisarConexion();
  await pedirBateria();
}
// La Mini se anuncia siempre como PPS…: se listan solo esas. "todos" es la salida por si alguna se llama distinto
async function conectarBluetooth(todos){
  const d = await navigator.bluetooth.requestDevice({ ...(todos ? { acceptAllDevices:true } : { filters:[{ namePrefix:'PPS' }] }), optionalServices:[uuid('ff00')] });
  if (d !== mini.dispositivo) d.addEventListener('gattserverdisconnected', perdida);
  await engancharBluetooth(d);
}
const hayBluetooth = () => !!(navigator.bluetooth && navigator.bluetooth.requestDevice);

// Abre la ventana para conectar. Devuelve true si quedó conectada
function conectar(){
  return new Promise(res => {
    if (!hayBluetooth()){ ayudaSinBluetooth(); res(false); return; }
    const m = $('#modal'), c = $('#modalCard');
    c.innerHTML = `<h2>Conectá tu Mini</h2><p>Prendela y dejala cerca del celu. Si la usaste con otra app, cerrala: la Mini se conecta con una sola a la vez.</p>
      <div class="mn-opt"><p>${window.TagStudioApp ? 'Se abre una lista. Tocá la que dice “PPS”: esa es tu Mini.' : 'Se abre una lista del navegador. Elegí la que dice “PPS”, que es tu Mini, y tocá Vincular.'}</p><button class="btn primary" id="mnBle">Conectar por Bluetooth</button> <button class="btn ghost" id="mnTodos" style="margin-top:8px" hidden>No aparece: ver todos los Bluetooth</button></div>
      <p class="err" id="mnErr" role="alert"></p><div class="modal-actions"><button class="btn ghost" id="mnNo">Cancelar</button></div>`;
    m.hidden = false;
    const fin = v => { m.hidden = true; res(v); };
    const probar = fn => async () => {
      $('#mnErr').textContent = '';
      try { await fn(); toast('Mini conectada'); fin(true); }
      catch(e){
        if (e && e.name === 'NotFoundError' && /cancel|chooser/i.test(e.message || '')){ $('#mnTodos').hidden = false; return; }
        console.error(e);
        if ($('#mnErr')) $('#mnErr').textContent = 'No se pudo conectar. Fijate que esté prendida y que sea la Mini la que elegiste, y probá de nuevo.' + (ed.isIOS() ? ' Si no apareció ninguna lista, revisá en Ajustes → Bluefy que Bluetooth esté permitido.' : '') + ' (Detalle: ' + textoError(e) + ')';
      }
    };
    $('#mnBle').onclick = probar(() => conectarBluetooth());
    $('#mnTodos').onclick = probar(() => conectarBluetooth(true));
    $('#mnNo').onclick = () => fin(false);
    m.onclick = e => { if (e.target === m) fin(false); };
  });
}
async function asegurarConexion(){
  if (mini.enviar) return true;
  if (mini.dispositivo){ try { await engancharBluetooth(mini.dispositivo); return true; } catch(e){} }
  return conectar();
}

/* ---- Armar la tira ---- */
// Pasa el diseño a renglones de 48 bytes (1 = negro)
function aRenglones(cv){
  const c = document.createElement('canvas'); c.width = PUNTOS; c.height = cv.height;
  const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(cv, 0, 0);
  const p = x.getImageData(0, 0, PUNTOS, c.height).data, filas = [];
  for (let y = 0; y < c.height; y++){
    const f = new Uint8Array(48);
    for (let i = 0; i < PUNTOS; i++) if (p[(y * PUNTOS + i) * 4] < 128) f[i >> 3] |= 128 >> (i & 7);
    filas.push(f);
  }
  return filas;
}
function armarTira(filas, o){
  const blanca = new Uint8Array(48), corte = new Uint8Array(48).fill(0xF0), sep = [];
  const n = Math.round(o.separacion * 8);
  for (let i = 0; i < n; i++) sep.push(o.lineaCorte && i === n >> 1 ? corte : blanca);
  const tira = [];
  for (let k = 0; k < o.copias; k++){ if (k) tira.push(...sep); tira.push(...filas); }
  return tira;
}

/* ---- Mandar a la impresora ---- */
const BLOQUE = 1000;   // renglones por bloque: se puede cancelar entre uno y otro
async function imprimirTira(tira, o, avance){
  const mandar = async (b, av) => { for (let i = 0; i < b.length;){
    const rapido = mini.enviarRapido && await esperarPermiso(), n = rapido ? mini.paquete : 128;
    if (!mini.enviar) throw new Error('desconectada');
    const parte = b.slice(i, i + n);
    if (rapido){ mini.permisos--; await mini.enviarRapido(parte); }
    else { mini.enviarRapido = null; await mini.enviar(parte); await sleep(35); }
    i += parte.length; if (av) av(i / b.length); } };
  if (mini.consulta) await mini.consulta;
  await mandar(new Uint8Array(12));
  await mandar(Uint8Array.of(0x10, 0xff, 0xf1, 3));
  const okD = esperarOK(1500);
  await mandar(Uint8Array.of(0x10, 0xff, 0x10, 0, o.densidad));
  await okD;
  let confirmo = true, hechas = 0;
  while (hechas < tira.length && !o.cancelado){
    const parte = tira.slice(hechas, hechas + BLOQUE), h = parte.length;
    const b = new Uint8Array(8 + 48 * h);
    b.set([0x1d, 0x76, 0x30, 0, 48, 0, h & 255, h >> 8]);
    parte.forEach((f, i) => b.set(f, 8 + i * 48));
    const ok = esperarOK(h * 60 + 30000);   // tope: lo que tarda en mandarse más lo que tarda en imprimir
    await mandar(b, f => avance((hechas + h * f) / tira.length));
    confirmo = await ok && confirmo;
    hechas += h;
  }
  await mandar(Uint8Array.of(0x1b, 0x4a, MARGEN * 8));
  await mandar(Uint8Array.of(0x10, 0xff, 0xf1, 0x45));
  await sleep(1200);
  await pedirBateria();
  return confirmo;
}

/* ================= Ventana de impresión ================= */
const PREF = 'tagship-mini-impresion-v1';
const pref = Object.assign({ densidad:1, separacion:2, lineaCorte:false }, (() => { try { return JSON.parse(localStorage.getItem(PREF) || '{}'); } catch(e){ return {}; } })());
const guardarPref = () => { try { localStorage.setItem(PREF, JSON.stringify(pref)); } catch(e){} };

function dibujoActual(){ return ed.toPortrait(ed.toThermal(ed.renderLabelCanvas())); }
function tiraComoCanvas(tira){
  const c = document.createElement('canvas'); c.width = PUNTOS; c.height = tira.length;
  const x = c.getContext('2d'), id = x.createImageData(PUNTOS, tira.length);
  tira.forEach((f, y) => { for (let i = 0; i < PUNTOS; i++){ const k = (y * PUNTOS + i) * 4, v = f[i >> 3] & (128 >> (i & 7)) ? 0 : 255; id.data[k] = id.data[k+1] = id.data[k+2] = v; id.data[k+3] = 255; } });
  x.putImageData(id, 0, 0);
  return c;
}
function imprimir(){
  if (!ed.canvas().getObjects().length){ toast('El diseño está vacío: agregale algo antes de imprimir.'); return; }
  ventanaImprimir(recortar(aRenglones(dibujoActual())), 1, ed.nombre());
}
async function reimprimir(url, x){ ventanaImprimir(aRenglones(await ed.loadImgEl(url)), x.n, x.name); }
function ventanaImprimir(filas, copias, nombre){
  const m = $('#modal'), c = $('#modalCard');
  const sinConexion = !hayBluetooth();
  const tira = () => armarTira(filas, Object.assign({ copias }, pref));
  c.innerHTML = `<h2>Imprimir</h2>
    <div class="lbl"><span>Copias</span></div>
    <div class="mn-copies"><button id="mnMenos" aria-label="Una menos">−</button><input class="field" id="mnCop" type="number" inputmode="numeric" min="1" max="100" value="${copias}" aria-label="Cantidad de copias"><button id="mnMas" aria-label="Una más">+</button></div>
    <p class="mn-use" id="mnUso"></p>
    ${mini.enviar && mini.bateria ? `<p class="mn-use">Batería de la Mini: ${mini.bateria} %${bateriaBaja() ? '. Conviene cargarla' : ''}</p>` : ''}
    <label class="check"><input type="checkbox" id="mnCor" ${pref.lineaCorte ? 'checked' : ''}> Línea para cortar entre copias</label>
    <div class="lbl"><span>Intensidad</span></div>
    <div class="seg" id="mnDen"><button data-v="0">Suave</button><button data-v="1">Normal</button><button data-v="2">Fuerte</button></div>
    <details class="mn-more"><summary>Más opciones</summary>
      <div class="lbl"><span>Separación entre copias</span><span id="mnSepV"></span></div><input type="range" id="mnSep" min="0" max="10" step="1" value="${pref.separacion}" aria-label="Separación entre copias en milímetros"></details>
    <div class="modal-actions"><button class="btn ghost" id="mnNo">Cancelar</button><button class="btn primary" id="mnGo">Imprimir</button></div>`;
  m.hidden = false;
  const pintar = () => {
    const mm = tira().length / 8 + MARGEN;
    $('#mnUso').textContent = `Usa ${coma(mm / 10)} cm de rollo. Con un rollo de 3 metros entran unas ${Math.max(1, Math.floor(ROLLO_MM / mm)) * copias} iguales.`;
    $('#mnSepV').textContent = pref.separacion + ' mm';
    c.querySelectorAll('#mnDen button').forEach(b => b.classList.toggle('on', +b.dataset.v === pref.densidad));
  };
  const ponerCopias = (n, escribir) => { copias = Math.max(1, Math.min(100, parseInt(n, 10) || 1)); if (escribir) $('#mnCop').value = copias; pintar(); };
  $('#mnMenos').onclick = () => ponerCopias(copias - 1, true); $('#mnMas').onclick = () => ponerCopias(copias + 1, true);
  $('#mnCop').oninput = e => ponerCopias(e.target.value); $('#mnCop').onchange = e => ponerCopias(e.target.value, true);
  const cambio = (id, k, f) => { $(id).oninput = e => { pref[k] = f(e.target); guardarPref(); pintar(); }; };
  cambio('#mnCor', 'lineaCorte', t => t.checked);
  cambio('#mnSep', 'separacion', t => +t.value);
  c.querySelectorAll('#mnDen button').forEach(b => b.onclick = () => { pref.densidad = +b.dataset.v; guardarPref(); pintar(); });
  const cerrar = () => { m.hidden = true; };
  $('#mnNo').onclick = cerrar; m.onclick = e => { if (e.target === m) cerrar(); };
  $('#mnGo').onclick = async () => {
    const t = tira();
    if (sinConexion){ ayudaSinBluetooth(t); return; }
    if (await asegurarConexion() && await conProgreso(t)){
      const url = tiraComoCanvas(filas).toDataURL('image/png');
      ed.anotar(nombre, Array(copias).fill({ url, w:ANCHO, h:filas.length / 8 }));
    }
  };
  pintar();
}
async function conProgreso(tira){
  const m = $('#modal'), c = $('#modalCard'), o = Object.assign({}, pref, { cancelado:false });
  c.innerHTML = `<h2>Imprimiendo</h2><p id="mnTxt">No cierres esta página hasta que termine.</p><div class="mn-bar"><i id="mnBar"></i></div>
    <div class="modal-actions"><button class="btn ghost" id="mnStop">Frenar</button></div>`;
  m.hidden = false; m.onclick = null;
  $('#mnStop').onclick = e => { o.cancelado = true; e.target.disabled = true; $('#mnTxt').textContent = 'Frenando: termina el pedazo que ya empezó.'; };
  let luz = null, salio = false;
  try { luz = await navigator.wakeLock.request('screen'); } catch(e){}
  try {
    const ok = await imprimirTira(tira, o, f => { $('#mnBar').style.width = Math.round(f * 100) + '%'; });
    salio = !o.cancelado;
    m.hidden = true;
    toast(o.cancelado ? 'Impresión frenada' : ok ? 'Listo, ya podés cortar' + (bateriaBaja() ? `. A la Mini le queda ${mini.bateria} % de batería` : '') : 'La Mini no confirmó. Si no salió, apagala, prendela y probá de nuevo.');
  } catch(e){
    console.error(e); perdida(); m.hidden = true;
    toast('Se cortó la conexión con la Mini. Apagala, prendela y probá de nuevo.');
  }
  if (luz) luz.release().catch(() => {});
  return salio;
}

/* ---- iPhone y navegadores sin Bluetooth ---- */
function ayudaSinBluetooth(tira){
  const m = $('#modal'), c = $('#modalCard'), ios = ed.isIOS();
  c.innerHTML = ios ? `<h2>Imprimir desde iPhone</h2><p>Safari no trae Bluetooth para páginas. Elegí una de estas formas:</p>
      <div class="mn-opt"><b>Usar el navegador Bluefy</b><p>Es gratis y ya trae Bluetooth. Abrí esta misma dirección desde ahí y, cuando pregunte, permitile usar Bluetooth. Los diseños que guardaste en Safari no pasan solos.</p><div class="row"><a class="btn ghost" href="https://apps.apple.com/app/id1492822055" target="_blank" rel="noopener">Bajar Bluefy</a><button class="btn ghost" id="mnLink">Copiar dirección</button></div></div>
      ${tira ? `<div class="mn-opt"><b>Imprimir con LuckJingle</b><p>Guardá el diseño como imagen e imprimila desde la app de siempre.</p><button class="btn ghost" id="mnImg">Guardar imagen</button></div>` : ''}
      <div class="modal-actions"><button class="btn ghost" id="mnNo">Cerrar</button></div>`
    : `<h2>Este navegador no puede imprimir</h2><p>Para conectarse con la Mini hace falta Chrome o Edge, en una computadora o en un Android. Abrí esta misma dirección desde ahí.</p>
      <div class="modal-actions">${tira ? '<button class="btn ghost" id="mnImg">Guardar como imagen</button>' : ''}<button class="btn ghost" id="mnLink">Copiar dirección</button><button class="btn primary" id="mnNo">Entendido</button></div>`;
  m.hidden = false;
  $('#mnNo').onclick = () => { m.hidden = true; };
  m.onclick = e => { if (e.target === m) m.hidden = true; };
  $('#mnLink').onclick = async () => { try { await navigator.clipboard.writeText(location.origin + '/mini'); toast('Dirección copiada'); } catch(e){ toast(location.origin + '/mini'); } };
  if (tira) tiraComoCanvas(tira).toBlob(blob => {
    const b = $('#mnImg'); if (!b) return;
    const f = new File([blob], 'mini-studio.png', { type:'image/png' });
    b.onclick = async () => {
      if (ios && navigator.canShare && navigator.canShare({ files:[f] })){ try { await navigator.share({ files:[f] }); } catch(e){} }
      else if (await ed.saveFile(blob, 'mini-studio.png') === 'saved') toast('Imagen guardada');
    };
  }, 'image/png');
}

/* ================= Plantillas ================= */
// 4 unidades por mm: el ancho de la Mini son 192
const P = 'Poppins', C = 96;
const plantillas = {
  30:[
    { id:'precio', name:'Precio', build:async () => [ T('Nombre del producto', { left:C, top:26, width:184, fontFamily:P, fontWeight:600, fontSize:15 }), T('$ 12.500', { left:C, top:76, width:188, fontFamily:'Archivo Black', fontSize:37 }) ] },
    { id:'gracias', name:'Gracias', build:async () => [ pos(await ed.makeIcon('heart'), 30, 60, 38), T('¡Gracias por tu compra!', { originX:'left', left:58, top:60, textAlign:'left', width:130, fontFamily:P, fontWeight:800, fontSize:18, lineHeight:1.05 }) ] },
    { id:'codigo', name:'Producto y código', build:async () => [ T('Nombre del producto', { left:C, top:18, width:184, fontFamily:P, fontWeight:700, fontSize:14 }), pos(ed.makeBarcode({ format:'CODE128', value:'SKU-0001', showText:true }, 56), C, 74, 160) ] },
    { id:'red', name:'QR a tu Instagram', build:async () => [ pos(ed.makeQR({ mode:'instagram', value:'tumarca' }), 54, 60, 94), T('Seguinos', { originX:'left', left:108, top:46, textAlign:'left', width:82, fontFamily:P, fontWeight:800, fontSize:16 }), T('@tumarca', { originX:'left', left:108, top:72, textAlign:'left', width:82, fontSize:11, fontWeight:600 }) ] },
    { id:'fecha', name:'Freezer', build:async () => [ T('Comida', { originX:'left', left:8, top:22, textAlign:'left', width:176, fontFamily:P, fontWeight:800, fontSize:22 }), L(8, 42, 184, 42, { strokeWidth:2 }), T('Hecho:  __ / __ / __', { originX:'left', left:8, top:64, textAlign:'left', width:176, fontSize:14, fontWeight:600 }), T('Vence:  __ / __ / __', { originX:'left', left:8, top:94, textAlign:'left', width:176, fontSize:14, fontWeight:600 }) ] }
  ],
  48:[
    { id:'redondo', name:'Sello redondo', build:async () => [ ed.Ci({ left:C, top:C, radius:88, strokeWidth:3 }), T('Hecho a mano', { left:C, top:66, width:150, fontFamily:'Pacifico', fontSize:23 }), pos(await ed.makeIcon('heart'), C, 104, 24), T('@tumarca', { left:C, top:136, width:120, fontFamily:P, fontWeight:600, fontSize:13 }) ] },
    { id:'logo', name:'Logo y marca', build:async () => [ pos(ed.makePlaceholder(96, 96), C, 66), T('Tu marca', { left:C, top:138, width:184, fontFamily:P, fontWeight:800, fontSize:25 }), T('@tumarca', { left:C, top:166, width:184, fontSize:13, fontWeight:600 }) ] },
    { id:'fragil', name:'Frágil', build:async () => [ R({ left:C, top:C, width:184, height:184, fill:INK, rx:12, ry:12 }), T('FRÁGIL', { left:C, top:80, width:176, fontFamily:'Archivo Black', fontSize:40, fill:PAPER }), T('Manipular con cuidado', { left:C, top:128, width:160, fontFamily:P, fontWeight:600, fontSize:14, fill:PAPER }) ] },
    { id:'wifi', name:'QR con texto', build:async () => [ pos(ed.makeQR({ mode:'link', value:'tumarca.com.ar' }), C, 82, 148), T('Escaneame', { left:C, top:174, width:184, fontFamily:P, fontWeight:800, fontSize:19 }) ] }
  ],
  70:[
    { id:'cupon', name:'Cupón', build:async () => [ R({ left:C, top:140, width:184, height:268, rx:12, ry:12, strokeWidth:2.5, strokeDashArray:[10, 7] }), T('Volvé pronto', { left:C, top:44, width:170, fontFamily:'Pacifico', fontSize:23 }), T('10% OFF', { left:C, top:104, width:176, fontFamily:'Archivo Black', fontSize:34 }), T('en tu próxima compra', { left:C, top:142, width:160, fontFamily:P, fontWeight:600, fontSize:13 }), R({ left:C, top:192, width:140, height:42, rx:8, ry:8, fill:INK }), T('VOLVE10', { left:C, top:193, width:136, fontFamily:'Archivo Black', fontSize:21, fill:PAPER }), T('Válido por 30 días', { left:C, top:242, width:160, fontSize:12 }) ] },
    { id:'cuidado', name:'Instrucciones', build:async () => [ T('Cómo cuidarlo', { left:C, top:30, width:180, fontFamily:P, fontWeight:800, fontSize:22 }), L(8, 54, 184, 54, { strokeWidth:2 }), T('Lavar a mano con agua fría.\nNo usar lavandina.\nSecar a la sombra.\nPlanchar del revés.', { left:C, top:148, width:172, textAlign:'left', fontSize:15, fontWeight:600, lineHeight:1.55 }), T('@tumarca', { left:C, top:254, width:180, fontSize:13, fontWeight:600 }) ] }
  ]
};
const cartel = { id:'cartel', orient:'h', name:'Cartel largo', build:async () => [ T('¡FELIZ CUMPLE!', { left:300, top:100, width:584, fontFamily:'Archivo Black', fontSize:66 }) ] };
Object.entries(plantillas).forEach(([mm, l]) => { ed.sizeFromKey(clave(+mm)); ed.TPLS[clave(+mm)] = l; });
ed.sizeFromKey(clave(150));

/* ================= Acciones de inicio ================= */
function elegirArchivo(accept, fn){
  const i = document.createElement('input'); i.type = 'file'; i.accept = accept;
  i.onchange = () => { if (i.files[0]) fn(i.files[0]); };
  i.click();
}
// Abre una imagen a todo el ancho y con el largo justo
async function abrirImagen(src, estilo){
  const im = await ed.loadImgEl(src), r = im.naturalHeight / im.naturalWidth;
  const mm = Math.max(LARGO_MIN, Math.min(LARGO_MAX, Math.ceil(ANCHO * r)));
  await ed.start(clave(mm), { build:async () => {
    const o = await ed.makeImage(src, ANCHO * MM, mm * MM);
    if (estilo !== 'bn'){ o.imgStyle = estilo; await ed.applyImageStyle(o); }
    return [pos(o, C, mm * MM / 2)];
  } });
}
const foto = () => elegirArchivo('image/*', async f => {
  try { await abrirImagen(await ed.fileToDataURL(f), 'tramado'); } catch(e){ console.error(e); toast('No pude abrir esa imagen. Probá con un PNG o JPG.'); }
});
const pdf = () => elegirArchivo('application/pdf', async f => {
  toast('Abriendo el PDF…');
  try {
    await ed.ensurePdfJs();
    const doc = await window.pdfjsLib.getDocument({ data:new Uint8Array(await f.arrayBuffer()), isEvalSupported:false }).promise;
    const n = doc.numPages > 1 ? await ed.choosePdfPage(doc.numPages) : 0;
    if (n == null) return;
    const pg = await doc.getPage(n + 1), v1 = pg.getViewport({ scale:1 }), vp = pg.getViewport({ scale:1400 / v1.width });
    const cv = document.createElement('canvas'); cv.width = Math.round(vp.width); cv.height = Math.round(vp.height);
    const x = cv.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height);
    await pg.render({ canvasContext:x, viewport:vp }).promise;
    // saca los márgenes blancos de la hoja, así entra lo más grande posible
    const p = x.getImageData(0, 0, cv.width, cv.height).data;
    let x0 = cv.width, x1 = -1, y0 = cv.height, y1 = -1;
    for (let j = 0; j < cv.height; j++) for (let i = 0; i < cv.width; i++) if (p[(j * cv.width + i) * 4 + 1] < 200){ if (i < x0) x0 = i; if (i > x1) x1 = i; if (j < y0) y0 = j; if (j > y1) y1 = j; }
    if (x1 < 0){ toast('Esa página está en blanco.'); return; }
    const o = document.createElement('canvas'); o.width = x1 - x0 + 1; o.height = y1 - y0 + 1;
    o.getContext('2d').drawImage(cv, -x0, -y0);
    await abrirImagen(o.toDataURL('image/png'), 'bn');
  } catch(e){ console.error(e); toast('No se pudo abrir ese PDF.'); }
});
function nota(){
  const m = $('#modal'), c = $('#modalCard');
  c.innerHTML = `<h2>Nota o lista</h2><div class="seg" id="mnTipo"><button data-v="nota" class="on">Nota</button><button data-v="lista">Lista para tildar</button></div>
    <input class="field" id="mnTit" maxlength="40" placeholder="Título (opcional)" aria-label="Título" style="margin-bottom:8px">
    <textarea class="field" id="mnTex" rows="6" placeholder="Escribí tu nota" aria-label="Texto"></textarea>
    <div class="modal-actions"><button class="btn ghost" id="mnNo">Cancelar</button><button class="btn primary" id="mnOk">Armar</button></div>`;
  m.hidden = false;
  let lista = false;
  c.querySelectorAll('#mnTipo button').forEach(b => b.onclick = () => {
    lista = b.dataset.v === 'lista'; c.querySelectorAll('#mnTipo button').forEach(x => x.classList.toggle('on', x === b));
    $('#mnTex').placeholder = lista ? 'Una cosa por renglón' : 'Escribí tu nota';
  });
  $('#mnNo').onclick = () => { m.hidden = true; }; m.onclick = e => { if (e.target === m) m.hidden = true; };
  $('#mnOk').onclick = async () => {
    const tit = $('#mnTit').value.trim(), tex = $('#mnTex').value.trim();
    if (!tit && !tex){ $('#mnTex').focus(); return; }
    m.hidden = true;
    await Promise.all(['400 18px Inter', '600 18px Inter', '800 24px Poppins'].map(f => document.fonts.load(f).catch(() => {})));
    const objs = []; let y = 8;
    const poner = (o, x) => { o.set({ originX:'left', left:x, top:y + o.height / 2 }); o.setCoords(); objs.push(o); return o.height; };
    if (tit){ y += poner(T(tit, { width:180, textAlign:'left', fontFamily:P, fontWeight:800, fontSize:24, lineHeight:1.1 }), 6) + 6; objs.push(L(6, y, 186, y, { strokeWidth:2 })); y += 10; }
    if (lista) tex.split('\n').map(s => s.trim()).filter(Boolean).forEach(s => {
      objs.push(R({ left:15, top:y + 11, width:15, height:15, rx:3, ry:3, strokeWidth:2 }));
      y += Math.max(22, poner(T(s, { width:152, textAlign:'left', fontSize:18, fontWeight:600 }), 32)) + 8;
    });
    else if (tex) y += poner(T(tex, { width:180, textAlign:'left', fontSize:18, lineHeight:1.3 }), 6);
    const mm = Math.ceil((y + 8) / MM);
    if (mm > LARGO_MAX) toast('Es muy larga: se corta a los 50 cm.');
    await ed.start(clave(mm), { build:async () => objs });
  };
}

/* ================= Rollo continuo ================= */
// El papel crece solo: siempre queda lugar libre después de lo último que se puso, y se imprime hasta la línea de corte.
const LIBRE = 20 * MM, PAPEL_MIN = 40 * MM, AIRE = MM;
let moviendo = false;   // mientras se arrastra algo, el principio del papel queda quieto
let fijo = 0;   // corte puesto a mano, en unidades del lienzo desde el principio del papel (0 = automático)
const acostado = () => ed.size().orient === 'h';
const papelLargo = () => ed.size().mm * MM;
function extension(){
  const cajas = ed.canvas().getObjects().filter(o => o.visible !== false).map(o => o.getBoundingRect(true, true));
  if (!cajas.length) return null;
  const h = acostado();
  return [Math.max(0, Math.min(...cajas.map(b => h ? b.left : b.top))), Math.max(...cajas.map(b => h ? b.left + b.width : b.top + b.height))];
}
// Lo que se va a imprimir: [principio, corte]
function zona(){
  const e = extension(), tope = papelLargo();
  if (!e) return [0, fijo || tope];
  return [moviendo ? 0 : Math.max(0, Math.min(e[0] - AIRE, tope - AIRE)), Math.min(tope, Math.max(e[1] + AIRE, fijo))];
}
function acomodar(){
  if (!ed.canvas()) return;
  const e = extension(), fin = Math.max(e ? e[1] : 0, fijo), hay = papelLargo();
  if (e && fijo && fijo <= e[1] + AIRE) fijo = 0;
  const ideal = Math.max(PAPEL_MIN, fin + LIBRE);
  // se achica solo si sobra bastante, para que el papel no salte con cada cambio
  if (hay < fin + LIBRE / 2 || hay > ideal + LIBRE){
    const k = clave(ideal / MM);
    if (k !== ed.size().key){ ed.papel(k); return; }
  }
  pintarCorte(); ed.canvas().requestRenderAll();
}
let turno = 0;
function acomodarLuego(){
  clearTimeout(turno);
  turno = setTimeout(() => { if (ed.ocupado()) return; if (ed.canvas()._currentTransform){ acomodarLuego(); return; } acomodar(); }, 0);
}
function engancharLienzo(){
  const cv = ed.canvas(); if (!cv || cv.__mnRollo) return; cv.__mnRollo = true;
  ['object:added', 'object:removed', 'object:modified', 'text:changed'].forEach(ev => cv.on(ev, acomodarLuego));
  ['object:moving', 'object:scaling', 'object:rotating'].forEach(ev => cv.on(ev, () => { moviendo = true; pintarCorte(); }));
  cv.on('mouse:up', () => { if (moviendo){ moviendo = false; pintarCorte(); cv.requestRenderAll(); } });
}
const enCm = u => coma(u / MM / 10) + ' cm';
function pintarCorte(){
  const cv = ed.canvas(); if (!cv) return;
  engancharLienzo();
  const w = $('#labelWrap'), h = acostado(), z = ed.zoom(), e = extension(), [a, b] = zona();
  let t = $('#mnTag');
  if (!t){
    w.insertAdjacentHTML('beforeend', '<div class="mn-papel" id="mnPapel"></div><button class="mn-tag" id="mnTag" title="Arrastrá para dejar más papel al final"></button>');
    t = $('#mnTag'); arrastrarCorte(t);
  }
  $('#mnPapel').style.cssText = h ? `left:${a * z}px;width:${(b - a) * z}px;top:0;height:100%` : `top:${a * z}px;height:${(b - a) * z}px;left:0;width:100%`;
  w.classList.toggle('mn-h', h);
  t.hidden = !e && !fijo;
  t.textContent = '✂ ' + enCm(b - a);
  t.style.cssText = h ? `left:${b * z + 16}px;top:50%` : `top:${b * z + 16}px;left:50%`;
  $('#docSize').textContent = e || fijo ? `Rollo continuo · ${enCm(b - a)}` : 'Rollo continuo';
  const info = $('#mnInfoL'); if (info) info.textContent = textoLargo();
}
function arrastrarCorte(t){
  t.addEventListener('pointerdown', ev => {
    ev.preventDefault(); t.setPointerCapture(ev.pointerId);
    const h = acostado(), ini = h ? ev.clientX : ev.clientY, b0 = zona()[1], z = ed.zoom();
    const mover = m => {
      const e = extension(), v = Math.min(papelLargo(), b0 + ((h ? m.clientX : m.clientY) - ini) / z);
      fijo = e && v <= e[1] + AIRE ? 0 : Math.max(LARGO_MIN * MM, Math.round(v / MM) * MM); pintarCorte(); ed.canvas().requestRenderAll();
    };
    const soltar = () => { t.removeEventListener('pointermove', mover); t.removeEventListener('pointerup', soltar); t.removeEventListener('pointercancel', soltar); acomodar(); ed.queueSnap(); };
    t.addEventListener('pointermove', mover); t.addEventListener('pointerup', soltar); t.addEventListener('pointercancel', soltar);
  });
}
const textoLargo = () => { const [a, b] = zona(); return !extension() && !fijo ? 'El papel crece solo a medida que diseñás.' : `Largo: ${enCm(b - a)} (${fijo ? 'puesto a mano' : 'automático'})`; };
const infoLargo = () => `<p id="mnInfoL" style="margin:0 0 10px;font-weight:600">${textoLargo()}</p>`;
// Lo nuevo va debajo de lo que ya hay
function ubicar(o){
  const s = ed.size(), e = extension(), h = acostado();
  pos(o, s.W / 2, s.H / 2);
  const b = o.getBoundingRect(true, true), l = h ? b.width : b.height;
  const c = Math.min(LARGO_MAX * MM - l / 2, (e ? e[1] + 2 * MM : 2 * MM) + l / 2);
  return h ? pos(o, c, s.H / 2) : pos(o, s.W / 2, c);
}
// Recuadro alrededor de todo lo diseñado
function marco(grosor){
  const cv = ed.canvas(), h = acostado(), borde = 3 * MM, s = ed.size(), an = (h ? s.H : s.W) - 2 * MM;
  cv.discardActiveObject();
  const e = extension() || [0, 30 * MM], mover = extension() ? MM + borde - e[0] : 0, l = e[1] - e[0] + 2 * borde;
  cv.getObjects().forEach(o => { o.set(h ? 'left' : 'top', (h ? o.left : o.top) + mover); o.setCoords(); });
  const r = R({ width:h ? l : an, height:h ? an : l, rx:6, ry:6, strokeWidth:grosor });
  return h ? pos(r, MM + l / 2, s.H / 2) : pos(r, s.W / 2, MM + l / 2);
}
function girar(){ fijo = 0; ed.canvas().getObjects().forEach(ed.keepInside); acomodar(); }
function zoomJusto(an, al){
  const s = ed.size();
  return Math.min(5, Math.max(Math.min(an / s.W, al / s.H), Math.min(1.2, (acostado() ? al / s.H : an / s.W))));
}
// Los renglones ya vienen cortados en la zona. Acá se saca el blanco que sobra arriba y, si el largo es automático, abajo
function recortar(filas){
  const negro = String(ed.canvas().backgroundColor).toLowerCase() !== String(PAPER).toLowerCase();
  const tinta = f => f.some(x => x), i = filas.findIndex(tinta);
  if (negro || i < 0) return filas;
  let j = filas.length - 1; while (!tinta(filas[j])) j--;
  return filas.slice(i, fijo ? filas.length : Math.min(filas.length, j + 9));   // deja 1 mm después de lo último
}
function definirLargo(){
  const m = $('#modal'), c = $('#modalCard'), [a, b] = zona();
  c.innerHTML = `<h2>Largo del sticker</h2><p>Se ajusta solo a lo que diseñás. Si querés más papel al final, poné el largo acá o arrastrá la etiqueta con la tijera.</p>
    <div class="lbl"><span>Largo en milímetros</span></div><input class="field" id="mnLar" inputmode="numeric" value="${Math.round((b - a) / MM)}" style="max-width:130px">
    <p class="err" id="mnErr" style="margin:8px 0 0" role="alert"></p>
    <div class="modal-actions"><button class="btn ghost" id="mnAuto">Automático</button><button class="btn primary" id="mnOk">Aplicar</button></div>`;
  m.hidden = false;
  const fin = v => { m.hidden = true; fijo = v; acomodar(); ed.queueSnap(); ed.renderProps(); };
  m.onclick = e => { if (e.target === m) m.hidden = true; };
  $('#mnAuto').onclick = () => fin(0);
  $('#mnOk').onclick = () => {
    const v = parseInt($('#mnLar').value, 10), e = extension(), min = e ? Math.ceil((e[1] - a) / MM) : LARGO_MIN;
    if (!(v >= min && v <= LARGO_MAX - 10)) $('#mnErr').textContent = v < min && e ? `Lo que diseñaste ocupa ${min} mm. Achicalo o acercá las cosas para que entre en menos.` : `El largo va de ${LARGO_MIN} a ${LARGO_MAX - 10} milímetros.`;
    else fin(a + v * MM);
  };
}
const enBlanco = () => ed.start(clave(40));
function plantillasCajon(box){
  if (box.dataset.size === 'mini') return;
  box.dataset.size = 'mini'; box.style.gridTemplateColumns = '';
  box.innerHTML = todas.map(({ t, mm }, i) => `<button data-i="${i}" title="${esc(t.name)}" aria-label="${esc(t.name)}" style="aspect-ratio:${ANCHO}/${mm}"><span class="thumb-loading"></span></button>`).join('');
  box.querySelectorAll('[data-i]').forEach(async b => {
    const x = todas[+b.dataset.i];
    b.onclick = async () => {
      if (ed.canvas().getObjects().length && !(await ask('¿Usar esta plantilla?', 'Reemplaza lo que ya diseñaste. Podés volver atrás con Deshacer.', 'Usar plantilla'))) return;
      await ed.applyTemplate(x.t, true);
    };
    b.innerHTML = `<img src="${await ed.templateThumb(x.t, x.k)}" alt="">`;
  });
}

/* ================= Dibujar a mano ================= */
function dejarDeDibujar(){
  const cv = ed.canvas(); if (cv) cv.isDrawingMode = false;
  const b = $('#mnDraw'); if (b) b.remove();
  const r = $('#mnDrawBtn'); if (r) r.classList.remove('on');
}
function dibujar(){
  if ($('#mnDraw')){ dejarDeDibujar(); return; }
  ed.openTool('text'); $('#ed').classList.remove('drawer-open');
  const cv = ed.canvas();
  cv.discardActiveObject(); cv.requestRenderAll();
  if (!cv.__mnDraw){ cv.__mnDraw = true; cv.on('path:created', e => { e.path.set({ tsType:'draw', strokeUniform:true }); ed.queueSnap(); }); }
  cv.freeDrawingBrush = new fabric.PencilBrush(cv);
  cv.freeDrawingBrush.color = INK; cv.freeDrawingBrush.width = 3; cv.isDrawingMode = true;
  const b = document.createElement('div'); b.className = 'mn-draw'; b.id = 'mnDraw';
  b.innerHTML = [[1.6, 4, 'Fino'], [3, 8, 'Medio'], [7, 15, 'Grueso']].map(([w, d, n]) => `<button data-w="${w}" class="${w === 3 ? 'on' : ''}" aria-label="Trazo ${n.toLowerCase()}" title="${n}"><i style="width:${d}px;height:${d}px"></i></button>`).join('') + '<button class="btn primary" id="mnDrawOk">Listo</button>';
  $('#stage').appendChild(b);
  b.querySelectorAll('[data-w]').forEach(x => x.onclick = () => { cv.freeDrawingBrush.width = +x.dataset.w; b.querySelectorAll('[data-w]').forEach(y => y.classList.toggle('on', y === x)); });
  $('#mnDrawOk').onclick = dejarDeDibujar;
  document.querySelectorAll('#rail button').forEach(x => x.classList.toggle('on', x.id === 'mnDrawBtn'));
}

/* ================= Pantalla de inicio ================= */
const svg = d => `<svg class="i" viewBox="0 0 24 24">${d}</svg>`;
const ACCIONES = [
  ['Sticker en blanco', 'El papel crece mientras diseñás', '<path d="M12 5v14M5 12h14"/>', enBlanco],
  ['Foto o imagen', 'Tu logo, un dibujo o una foto', '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 9"/>', foto],
  ['Nota o lista', 'Escribís y se arma solo', '<path d="M4 6l1.5 1.5L8 5M4 13l1.5 1.5L8 12M12 6.5h8M12 13.5h8M4 20h16"/>', nota],
  ['Cartel largo', 'Texto grande a lo largo del rollo', '<rect x="2" y="7" width="20" height="10" rx="2"/><path d="M6 12h12"/>', () => ed.start(clave(150), cartel)],
  ['PDF', 'Una página, sin los márgenes', '<path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>', pdf],
  ['Dibujo a mano', 'Con el dedo o el mouse', '<path d="M4 20l1-4L16 5l3 3L8 19zM14 7l3 3"/>', async () => { await ed.start(clave(48)); dibujar(); }]
];
const sec = document.createElement('section'); sec.className = 'st-sec mn-sec';
sec.innerHTML = `<h2>¿Qué querés imprimir?</h2><div class="mn-tiles">${ACCIONES.map(([t, d, i], k) => `<button class="mn-tile" data-k="${k}">${svg(i)}<b>${t}</b><small>${d}</small></button>`).join('')}</div>`;
sec.querySelectorAll('[data-k]').forEach(b => b.onclick = () => ACCIONES[+b.dataset.k][3]());
const tpl = document.createElement('section'); tpl.className = 'st-sec mn-sec';
const todas = Object.entries(plantillas).flatMap(([mm, l]) => l.map(t => ({ t, k:clave(+mm), mm:+mm })));
tpl.innerHTML = `<h2>Plantillas</h2><div class="mn-tpls">${todas.map(({ t, mm }, i) => `<button class="mn-tpl" data-i="${i}"><span style="aspect-ratio:${ANCHO}/${mm}"><i class="thumb-loading"></i></span><b>${esc(t.name)}</b></button>`).join('')}</div>`;
tpl.querySelectorAll('[data-i]').forEach(b => b.onclick = () => { const x = todas[+b.dataset.i]; ed.start(x.k, x.t); });
const home = $('#home');
home.insertBefore(sec, $('#myDesigns')); home.insertBefore(tpl, $('#pie'));
$('#heroCta').insertAdjacentHTML('afterbegin', '<button class="mn-conn" id="mnConn">Conectar la Mini</button>');
$('#mnConn').onclick = async () => { if (!mini.enviar){ await conectar(); return; } await pedirBateria(); toast(!mini.enviar ? 'La Mini se desconectó' : mini.bateria ? `La Mini tiene ${mini.bateria} % de batería` : 'La Mini ya está conectada'); };
$('#btnQueue').innerHTML = $('#btnPrint').innerHTML;
const rb = document.createElement('button'); rb.id = 'mnDrawBtn'; rb.innerHTML = svg(ACCIONES[5][2]) + 'Dibujar'; rb.onclick = dibujar;
$('#rail').insertBefore(rb, document.querySelector('#rail [data-tool="layers"]'));
$('#btnInsertPdf').hidden = true;
// Las miniaturas se dibujan recién cuando están por verse: en celus viejos, dibujarlas todas al abrir traba la página
let cola = Promise.resolve();
const alVerse = new IntersectionObserver(l => l.filter(e => e.isIntersecting).forEach(({ target:b }) => {
  alVerse.unobserve(b);
  const x = todas[+b.dataset.i];
  cola = cola.then(async () => { b.firstElementChild.innerHTML = `<img src="${await ed.templateThumb(x.t, x.k)}" alt="">`; }).catch(e => console.error(e));
}), { rootMargin:'300px' });
tpl.querySelectorAll('[data-i]').forEach(b => alVerse.observe(b));
// Le pide al navegador que no borre los diseños guardados cuando le falta espacio
if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});

return { print:imprimir, reimprimir, resize:definirLargo, stopDrawing:dejarDeDibujar, acomodar, pintarCorte, ubicar, marco, girar, zona, infoLargo, zoom:zoomJusto, plantillas:plantillasCajon,
  corte:v => { if (v !== undefined) fijo = v; return fijo; } };
};
