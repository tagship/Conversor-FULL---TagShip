"""Impresión automática: la compu imprime sola lo que llega a la cola de TagStudio.

En la compu queda un programita (agente/agente.ps1) que pregunta cada pocos segundos si hay algo
para imprimir. Acá se arma el trabajo en TSPL, el idioma de la TagShip, así cualquier ajuste de
impresión se cambia en el servidor sin que nadie tenga que reinstalar.

Para no gastar lecturas de Firestore, el servidor solo consulta la cola cuando alguien avisa que
mandó algo (/api/agente/aviso) o, por las dudas, cada REVISAR_CADA segundos.
"""
import base64
import hashlib
import hmac
import json
import math
import os
import secrets
import threading
import time
import zlib

import fitz
from flask import Blueprint, Response, jsonify, request

from cuentas import ORIGENES_APP, db, fb_auth, firestore

bp = Blueprint("agente", __name__)

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agente")
REVISAR_CADA = 300      # segundos entre consultas a la cola si nadie avisó
PRENDIDA_SI = 40        # la compu cuenta como prendida si preguntó hace menos de estos segundos
PUNTOS_MM = 8           # 203 dpi
ANCHO_MAX_MM = 104
# Rollos que salen dados vuelta: igual que en los ajustes del instalador
ROTADOS = {(100, 150), (100, 190), (50, 25)}

_estado = {}            # uid -> {"aviso": bool, "consulta": seg, "visto": seg}
_candado = threading.Lock()


# ---------------- Clave de cada compu ----------------

def _firma(cuerpo):
    base = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "").strip()
    clave = hashlib.sha256(b"agente-tagship:" + base.encode()).digest()
    return hmac.new(clave, cuerpo.encode(), hashlib.sha256).hexdigest()


def crear_clave(uid, compu, desde):
    cuerpo = base64.urlsafe_b64encode(json.dumps({"u": uid, "c": compu, "d": desde}).encode()).decode().rstrip("=")
    return cuerpo + "." + _firma(cuerpo)


def leer_clave(clave):
    cuerpo, _, firma = (clave or "").partition(".")
    if not cuerpo or not hmac.compare_digest(firma.encode(), _firma(cuerpo).encode()):
        return None
    return json.loads(base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4)))


def _bearer():
    h = request.headers.get("Authorization", "")
    return h[7:] if h.startswith("Bearer ") else ""


def _usuario():
    """uid de quien está usando TagStudio, o None."""
    try:
        return fb_auth.verify_id_token(_bearer())["uid"] if db() else None
    except Exception:
        return None


def _agentes(uid):
    return db().collection("users").document(uid).collection("agentes")


def _cola(uid):
    return db().collection("users").document(uid).collection("printQueue")


def _de(uid):
    return _estado.setdefault(uid, {"aviso": True, "consulta": 0, "visto": 0})


# ---------------- TSPL ----------------

def _mapa_de_bits(url, w_mm, h_mm):
    """Imagen (data URL) -> (ancho en bytes, alto en puntos, bits). En TSPL el bit 0 es negro."""
    pix = fitz.Pixmap(base64.b64decode(url.split(",", 1)[1]))
    acostada = w_mm > ANCHO_MAX_MM and h_mm <= ANCHO_MAX_MM
    if acostada:
        w_mm, h_mm = h_mm, w_mm
    ancho = round(min(w_mm, ANCHO_MAX_MM) * PUNTOS_MM)
    alto = round(h_mm * PUNTOS_MM)
    giro = (90 if acostada else 0) + (180 if (round(w_mm), round(h_mm)) in ROTADOS else 0)
    doc = fitz.open()
    hoja = doc.new_page(width=ancho, height=alto)
    hoja.insert_image(hoja.rect, pixmap=pix, rotate=giro % 360, keep_proportion=False)
    gris = hoja.get_pixmap(colorspace=fitz.csGRAY, alpha=False)
    bytes_fila = (ancho + 7) // 8
    relleno = (1 << (bytes_fila * 8 - ancho)) - 1
    datos, muestras = bytearray(), gris.samples
    tabla = bytes(49 if v >= 128 else 48 for v in range(256))   # '1' blanco, '0' negro
    for y in range(alto):
        fila = muestras[y * gris.stride:y * gris.stride + ancho].translate(tabla)
        valor = (int(fila, 2) << (bytes_fila * 8 - ancho)) | relleno
        datos += valor.to_bytes(bytes_fila, "big")
    return bytes_fila, alto, bytes(datos), w_mm, h_mm


def trabajo_tspl(item):
    """Va entregando el trabajo completo en TSPL. Las páginas iguales seguidas salen como copias."""
    paginas = [(p["i"], float(p["w"]), float(p["h"])) for p in item.get("pages", [])]
    k = 0
    while k < len(paginas):
        copias = 1
        while k + copias < len(paginas) and paginas[k + copias] == paginas[k]:
            copias += 1
        i, w, h = paginas[k]
        fila, alto, datos, w, h = _mapa_de_bits(item["imgs"][i], w, h)
        yield (f"\r\nSIZE {w:g} mm,{h:g} mm\r\nGAP 3 mm,0 mm\r\nDIRECTION 0\r\nDENSITY 10\r\nCLS\r\n"
               f"BITMAP 0,0,{fila},{alto},0,").encode()
        yield datos
        yield f"\r\nPRINT 1,{copias}\r\n".encode()
        k += copias


# ---------------- Lo que usa TagStudio ----------------

@bp.post("/api/agente/crear")
def crear():
    """Arma el instalador de esta cuenta, con su clave adentro."""
    uid = _usuario()
    if not uid:
        return jsonify(error="Iniciá sesión con Google primero."), 401
    acceso = db().collection("access").document(uid).get()
    if not (acceso.exists and acceso.to_dict().get("activa")):
        return jsonify(error="Primero activá tu cuenta con el número de compra."), 403
    compu, desde = secrets.token_hex(8), int(time.time() * 1000)
    _agentes(uid).document(compu).set({"creado": firestore.SERVER_TIMESTAMP})
    local = request.host.split(":")[0] in ("localhost", "127.0.0.1")
    servidor = ("http://" if local else "https://") + request.host
    with open(os.path.join(CARPETA, "instalar.cmd"), encoding="utf-8") as f:
        texto = f.read()
    with open(os.path.join(CARPETA, "agente.ps1"), encoding="utf-8") as f:
        programa = base64.b64encode(f.read().encode("utf-8-sig")).decode()
    texto = (texto.replace("@@SERVIDOR@@", servidor).replace("@@CLAVE@@", crear_clave(uid, compu, desde))
             .replace("@@PROGRAMA@@", programa))
    texto = texto.replace("\r\n", "\n").replace("\n", "\r\n")
    return Response(texto.encode("cp1252"), mimetype="application/octet-stream")


def _situacion(uid):
    """Si alguna compu imprime sola, si está prendida y el tamaño de la última etiqueta que salió."""
    compus = [d.to_dict() for d in _agentes(uid).limit(5).stream()]
    ultima = max(compus, key=lambda c: c.get("salio", 0), default={})
    with _candado:
        visto = _de(uid)["visto"]
    return jsonify(auto=bool(compus), prendida=bool(compus) and time.time() - visto < PRENDIDA_SI,
                   rollo=ultima.get("rollo"))


@bp.post("/api/agente/estado")
def estado_agente():
    uid = _usuario()
    if not uid:
        return jsonify(error="Sin sesión."), 401
    return _situacion(uid)


@bp.post("/api/agente/aviso")
def aviso():
    """TagStudio avisa que mandó algo a la cola."""
    uid = _usuario()
    if not uid:
        return jsonify(error="Sin sesión."), 401
    with _candado:
        _de(uid)["aviso"] = True
    return jsonify(ok=True)


@bp.post("/api/agente/quitar")
def quitar():
    uid = _usuario()
    if not uid:
        return jsonify(error="Sin sesión."), 401
    for d in list(_agentes(uid).stream()):
        d.reference.delete()
    with _candado:
        _de(uid)["aviso"] = True    # así el programita se entera enseguida y se quita
    return jsonify(ok=True)


@bp.after_request
def permitir_app(resp):
    """La app del celu pregunta si la compu está prendida y avisa que mandó algo."""
    origen = request.headers.get("Origin", "")
    if origen in ORIGENES_APP and request.path in ("/api/agente/estado", "/api/agente/aviso"):
        resp.headers["Access-Control-Allow-Origin"] = origen
        resp.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = "Authorization"
        resp.headers["Vary"] = "Origin"
    return resp


# ---------------- Lo que usa el programita de la compu ----------------

@bp.get("/api/agente/trabajo")
def trabajo():
    """204 si no hay nada. Si hay, devuelve el TSPL comprimido y su id en X-Trabajo."""
    c = leer_clave(_bearer())
    if not c:
        return jsonify(error="Clave inválida."), 401
    uid, ahora = c["u"], time.time()
    with _candado:
        e = _de(uid)
        e["visto"] = ahora
        if not e["aviso"] and ahora - e["consulta"] < REVISAR_CADA:
            return Response(status=204)
        e["aviso"], e["consulta"] = False, ahora
    try:
        compu = _agentes(uid).document(c["c"]).get()
        if not compu.exists:
            return jsonify(error="Esta compu ya no está conectada."), 401
        docs = list(_cola(uid).where("created", ">=", c["d"]).order_by("created").limit(1).stream())
    except Exception:
        with _candado:
            _de(uid)["aviso"] = True
        raise
    if not docs:
        return Response(status=204)
    with _candado:
        _de(uid)["aviso"] = True        # puede haber más: que vuelva a preguntar
    item = docs[0].to_dict()
    if item.get("pages"):
        p = item["pages"][-1]
        rollo = f"{math.floor(p['w'] + .5)}x{math.floor(p['h'] + .5)}"
        if (compu.to_dict() or {}).get("rollo") != rollo:
            compu.reference.set({"rollo": rollo, "salio": int(ahora)}, merge=True)
    z = zlib.compressobj(6, zlib.DEFLATED, 31)
    cuerpo = b"".join(z.compress(parte) for parte in trabajo_tspl(item)) + z.flush()
    return Response(cuerpo, mimetype="application/octet-stream", headers={"X-Trabajo": docs[0].id})


@bp.post("/api/agente/listo")
def listo():
    """La impresora ya recibió el trabajo: se saca de la cola."""
    c = leer_clave(_bearer())
    if not c:
        return jsonify(error="Clave inválida."), 401
    if not _agentes(c["u"]).document(c["c"]).get().exists:
        return jsonify(error="Esta compu ya no está conectada."), 401
    ident = str((request.get_json(silent=True) or {}).get("id", ""))
    if not ident or "/" in ident:
        return jsonify(error="Falta el trabajo."), 400
    _cola(c["u"]).document(ident).delete()
    return jsonify(ok=True)
