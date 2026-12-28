/* Lo que la app le agrega a las páginas: Bluetooth propio, guardar o compartir archivos, botón Atrás y teclado.
   Se carga antes que el editor. */
import { Capacitor } from '@capacitor/core';
import { App } from '@capacitor/app';
import { Filesystem, Directory } from '@capacitor/filesystem';
import { Share } from '@capacitor/share';
import { BleClient, ConnectionPriority } from '@capacitor-community/bluetooth-le';

const $ = s => document.querySelector(s);
const visible = s => { const e = $(s); return !!e && !e.hidden; };
const enEditor = document.documentElement.classList.contains('app');

/* ---- Guardar o compartir ---- */
const aBase64 = blob => new Promise((res, rej) => {
  const r = new FileReader();
  r.onload = () => res(r.result.slice(r.result.indexOf(',') + 1)); r.onerror = () => rej(r.error);
  r.readAsDataURL(blob);
});
window.TagStudioApp = {
  async guardar(blob, nombre){
    const { uri } = await Filesystem.writeFile({ path:nombre, data:await aBase64(blob), directory:Directory.Cache });
    try { await Share.share({ files:[uri] }); return 'compartido'; }
    catch(e){ if (/cancel/i.test(e.message || '')) return 'declined'; throw e; }
  }
};

/* ---- Bluetooth: la misma forma que en Chrome, así mini.js no cambia ---- */
let iniciado = null;
const iniciar = () => iniciado || (iniciado = BleClient.initialize({ androidNeverForLocation:true }).catch(e => { iniciado = null; throw e; }));
class Caracteristica extends EventTarget {
  constructor(id, servicio, uuid, tope){ super(); Object.assign(this, { id, servicio, uuid, tope }); }
  startNotifications(){
    return BleClient.startNotifications(this.id, this.servicio, this.uuid, v => {
      this.value = v; this.dispatchEvent(new Event('characteristicvaluechanged'));
    });
  }
  writeValueWithoutResponse(b){ return BleClient.writeWithoutResponse(this.id, this.servicio, this.uuid, new DataView(b.buffer, b.byteOffset, b.byteLength)); }
  writeValueWithResponse(b){ return BleClient.write(this.id, this.servicio, this.uuid, new DataView(b.buffer, b.byteOffset, b.byteLength)); }
}
class Impresora extends EventTarget {
  constructor(d){
    super(); this.id = d.deviceId; this.name = d.name;
    this.gatt = { connect:async () => {
      // si quedó una conexión vieja a medias, la nueva falla
      await BleClient.disconnect(this.id).catch(() => {});
      await BleClient.connect(this.id, () => this.dispatchEvent(new Event('gattserverdisconnected')));
      // tope: cuántos bytes entran por envío. La prioridad alta (solo Android) evita que los datos lleguen de a poco
      const tope = await BleClient.getMtu(this.id).then(m => m - 3).catch(() => 0);
      if (Capacitor.getPlatform() === 'android') await BleClient.requestConnectionPriority(this.id, ConnectionPriority.CONNECTION_PRIORITY_HIGH).catch(() => {});
      return { getPrimaryService:async s => ({ getCharacteristic:async c => new Caracteristica(this.id, s, c, tope) }) };
    } };
  }
}
const conocidas = new Map();
const bluetooth = {
  async requestDevice(o){
    await iniciar();
    let d;
    try { d = await BleClient.requestDevice({ optionalServices:o.optionalServices }); }
    catch(e){ if (/cancel/i.test(e.message || '')) throw new DOMException('cancelled', 'NotFoundError'); throw e; }
    if (!conocidas.has(d.deviceId)) conocidas.set(d.deviceId, new Impresora(d));
    return conocidas.get(d.deviceId);
  }
};
Object.defineProperty(navigator, 'bluetooth', { value:bluetooth, configurable:true });

/* ---- Botón Atrás de Android ---- */
App.addListener('backButton', () => {
  if (!enEditor){ App.exitApp(); return; }
  if (visible('#modal')){ $('#modal').click(); return; }
  if ($('#ed.drawer-open')){ $('#ed').classList.remove('drawer-open'); return; }
  if (document.body.classList.contains('sheet-open')){ document.body.classList.remove('sheet-open'); return; }
  if (visible('#editor')){ $('#btnHome').click(); return; }
  if (visible('#tpl')){ $('#tplBack').click(); return; }
  App.exitApp();
});

/* ---- Teclado: esconde la barra de herramientas y deja el panel justo arriba, para que se vea lo que se escribe ---- */
if (enEditor && window.visualViewport){
  const vv = window.visualViewport, raiz = document.documentElement;
  const campo = () => { const a = document.activeElement; return a && a.closest('.drawer, .props') && a.matches('textarea, input:not([type=range]):not([type=checkbox]):not([type=color]):not([type=file])') ? a : null; };
  const acomodar = () => {
    const c = campo();
    raiz.classList.toggle('teclado', !!c);
    if (!c) return;
    raiz.style.setProperty('--tapado', Math.max(0, window.innerHeight - vv.height - vv.offsetTop) + 'px');
    raiz.style.setProperty('--alto', vv.height + 'px');
    c.scrollIntoView({ block:'center' });
  };
  vv.addEventListener('resize', acomodar);
  document.addEventListener('focusin', () => requestAnimationFrame(acomodar));
  document.addEventListener('focusout', () => setTimeout(acomodar, 150));
}

/* ---- Cambiar de impresora ---- */
if (enEditor) document.addEventListener('DOMContentLoaded', () => {
  // El selector de impresora es el mismo de la web, pero adentro de la app y recordando la elegida
  document.addEventListener('click', e => {
    const a = e.target.closest('.imp-sw a');
    if (!a) return;
    e.preventDefault();
    const i = a.classList.contains('imp-m') ? 'mini' : 'tagship';
    if (location.pathname === '/' + i + '.html') return;
    try { localStorage.setItem('app-impresora', i); } catch(err){}
    location.replace('/' + i + '.html');
  });
  $('#home .crop-sub').textContent = 'Elegí un tamaño y empezá con una plantilla o en blanco.';
  document.querySelectorAll('.drawer .hint').forEach(h => { h.textContent = h.textContent.replace('en este navegador', 'en este celular'); });
  if (!document.documentElement.classList.contains('mini')) $('#btnQueue').textContent = 'Descargar';
});
