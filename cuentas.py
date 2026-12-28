"""Activación de cuentas de TagStudio con el número de compra de Mercado Libre.

Configuración (en Render → Environment):
  FIREBASE_SERVICE_ACCOUNT   JSON completo de la clave privada de Firebase (obligatorio)
  ADMIN_KEY                  una contraseña tuya, para conectar Mercado Libre
  ML_CLIENT_ID / ML_CLIENT_SECRET   datos de tu aplicación de Mercado Libre
  ML_SKU_PATRON             (opcional) qué SKU cuentan como impresora. Por defecto: tagship solo, o tagship + número
                             + letra opcional (tagship230, tagship15b, tagship56d…). No entran mini ni rollos.
  MAX_CUENTAS_POR_COMPRA     (opcional) cuántas cuentas puede activar un mismo número. Por defecto 2
  BASE_URL                   (opcional) dirección pública. Por defecto https://tagstudio.onrender.com

Mientras Mercado Libre no esté conectado, se acepta cualquier número con formato válido
y queda registrado como "sin_verificar". Apenas conectás Mercado Libre, la verificación es real.
"""
import os
import re
import json
import time
import hashlib
import threading
import traceback
from urllib.parse import quote

import requests
from flask import Blueprint, request, jsonify, redirect

import firebase_admin
from firebase_admin import credentials, auth as fb_auth, firestore

bp = Blueprint("cuentas", __name__)

ML_API = "https://api.mercadolibre.com"
ML_ID = os.environ.get("ML_CLIENT_ID", "").strip()
ML_SECRET = os.environ.get("ML_CLIENT_SECRET", "").strip()
ADMIN_KEY = os.environ.get("ADMIN_KEY", "").strip()
BASE_URL = os.environ.get("BASE_URL", "https://tagstudio.onrender.com").strip().rstrip("/")
REDIRECT_URI = BASE_URL + "/ml/callback"
MAX_CUENTAS = int(os.environ.get("MAX_CUENTAS_POR_COMPRA", "2") or 2)
SKU_RE = re.compile(os.environ.get("ML_SKU_PATRON", r"^tagship(\s*\d+\s*[a-z]?)?$"), re.IGNORECASE)

_db = None
_tok = {"access": None, "exp": 0, "seller": None}
_lock = threading.Lock()


def db():
    """Cliente de Firestore con permisos de servidor (o None si falta la clave)."""
    global _db
    if _db is None:
        raw = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "").strip()
        if not raw:
            return None
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(json.loads(raw)))
        _db = firestore.client()
    return _db


# ---------------- Mercado Libre ----------------

def ml_conectado():
    d = db()
    if not (ML_ID and ML_SECRET and d):
        return False
    return d.collection("config").document("ml").get().exists


def ml_token():
    """Access token vigente. Lo renueva solo con el refresh token guardado."""
    with _lock:
        if _tok["access"] and time.time() < _tok["exp"] - 120:
            return _tok["access"]
        ref = db().collection("config").document("ml")
        snap = ref.get()
        if not snap.exists:
            raise RuntimeError("Mercado Libre no está conectado")
        r = requests.post(
            ML_API + "/oauth/token",
            data={
                "grant_type": "refresh_token",
                "client_id": ML_ID,
                "client_secret": ML_SECRET,
                "refresh_token": snap.to_dict().get("refresh_token"),
            },
            headers={"accept": "application/json"},
            timeout=20,
        )
        if r.status_code != 200:
            raise RuntimeError("No se pudo renovar el token de ML: " + r.text[:300])
        j = r.json()
        # Mercado Libre entrega un refresh token nuevo cada vez: hay que guardarlo
        ref.set(
            {"refresh_token": j["refresh_token"], "user_id": j.get("user_id"),
             "actualizado": firestore.SERVER_TIMESTAMP},
            merge=True,
        )
        _tok.update(access=j["access_token"], exp=time.time() + int(j.get("expires_in", 21600)),
                    seller=j.get("user_id"))
        return _tok["access"]


def ml_get(path):
    return requests.get(ML_API + path, headers={"Authorization": "Bearer " + ml_token()}, timeout=20)


def sku_de(item):
    """SKU del ítem vendido. Si la orden no lo trae, lo busca en la publicación."""
    for k in ("seller_sku", "seller_custom_field"):
        v = (item.get(k) or "").strip()
        if v:
            return v
    iid = item.get("id")
    if not iid:
        return ""
    r = ml_get(f"/items/{iid}?include_attributes=all")
    if r.status_code != 200:
        return ""
    j = r.json()
    var_id = item.get("variation_id")
    for var in j.get("variations") or []:
        if var_id and str(var.get("id")) == str(var_id):
            for a in var.get("attributes") or []:
                if a.get("id") == "SELLER_SKU" and a.get("value_name"):
                    return a["value_name"].strip()
            if var.get("seller_custom_field"):
                return var["seller_custom_field"].strip()
    for a in j.get("attributes") or []:
        if a.get("id") == "SELLER_SKU" and a.get("value_name"):
            return a["value_name"].strip()
    return (j.get("seller_custom_field") or "").strip()


def es_impresora(sku):
    return bool(SKU_RE.match((sku or "").strip()))


def seller_id():
    if not _tok.get("seller"):
        r = ml_get("/users/me")
        if r.status_code == 200:
            _tok["seller"] = r.json().get("id")
    return _tok.get("seller")


def buscar_ordenes(numero, log=None):
    """Busca la compra de varias formas, porque Mercado Libre muestra distintos números:
    número de orden, número de paquete (compras de varios productos o Full) o búsqueda."""
    def anotar(nombre, r):
        if log is not None:
            log.append({"consulta": nombre, "estado": r.status_code,
                        "detalle": (r.text[:160] if r.status_code != 200 else "ok")})
        print(f"[activar] {nombre} -> {r.status_code}", flush=True)

    ordenes = []
    r = ml_get(f"/orders/{numero}")
    anotar("orden", r)
    if r.status_code == 200:
        return [r.json()]
    p = ml_get(f"/packs/{numero}")
    anotar("paquete", p)
    if p.status_code == 200:
        for o in p.json().get("orders", []):
            rr = ml_get(f"/orders/{o.get('id')}")
            anotar(f"orden del paquete {o.get('id')}", rr)
            if rr.status_code == 200:
                ordenes.append(rr.json())
        if ordenes:
            return ordenes
    sid = seller_id()
    if sid:
        for q in (f"/orders/search?seller={sid}&q={numero}",):
            sr = ml_get(q)
            anotar("búsqueda " + q.split("&", 1)[1].split("=")[0], sr)
            if sr.status_code == 200 and log is not None:
                res = sr.json().get("results", [])
                log[-1]["resultados"] = len(res)
                log[-1]["ejemplos"] = [{"orden": o.get("id"), "paquete": o.get("pack_id"),
                                        "fecha": (o.get("date_created") or "")[:10]} for o in res[:3]]
            if sr.status_code == 200:
                for o in sr.json().get("results", []):
                    if coincide(o, numero):
                        ordenes.append(o)
                if ordenes:
                    return ordenes
    # El número que ve el comprador ("compra" u "operación") no es el de tu venta, pero está cerca:
    # Mercado Libre numera todo seguido. Ejemplos reales:
    #   compra de un solo vendedor:  ...335 → tu venta (paquete) ...337
    #   carrito con otros vendedores: ...863 → tu venta ...873 (en el medio están las ventas de los demás)
    if numero.isdigit():
        base = int(numero)
        sid = sid or seller_id()

        def probar(n):
            rr = ml_get(f"/orders/{n}")
            if rr.status_code == 200:
                anotar(f"orden vecina {n}", rr)
                o = rr.json()
                if str((o.get("seller") or {}).get("id")) == str(sid):
                    return [o]
            pp = ml_get(f"/packs/{n}")
            if pp.status_code == 200:
                anotar(f"paquete vecino {n}", pp)
                found = []
                for o in pp.json().get("orders", []):
                    r2 = ml_get(f"/orders/{o.get('id')}")
                    if r2.status_code == 200:
                        found.append(r2.json())
                return found
            return []

        # 1) los más cercanos (compra de un solo vendedor)
        for k in (2, 1, 3, -1, -2, 4):
            found = probar(base + k)
            if found:
                return found
        # 2) tus ventas recientes, buscando un número cercano en cualquier dato de la venta (rápido)
        found = escanear_ventas(numero, sid, log)
        if found:
            return found
        # 3) último recurso para compras más viejas: números un poco más lejos (carritos de varios vendedores)
        for k in [d for d in range(5, 31)] + [-d for d in range(3, 11)]:
            if log is not None and k in (8, 9, 10, 11, 12):
                for kind in ("orders", "packs"):
                    rr = ml_get(f"/{kind}/{base + k}")
                    anotar(f"detalle {kind} {base + k}", rr)
            found = probar(base + k)
            if found:
                if log is not None:
                    log.append({"consulta": "vecino lejano", "estado": 200, "detalle": f"encontrado a {k} números"})
                return found
        return []
    return ordenes


def escanear_ventas(numero, sid, log=None, paginas=20):
    """Recorre tus últimas ventas (hasta 1000) buscando el número o uno cercano."""
    if not sid:
        return []
    # Se buscan números cercanos al que puso el cliente: un poco antes o hasta 30 después
    # (en un carrito con otros vendedores, entre el número de operación y tu venta están las ventas de los demás)
    base = int(numero)
    vecinos = [numero] + [str(base + k) for k in range(-10, 31) if k]
    revisadas, mas_vieja = 0, ""
    for pg in range(paginas):
        r = ml_get(f"/orders/search?seller={sid}&sort=date_desc&limit=50&offset={pg * 50}")
        if r.status_code != 200:
            if log is not None:
                log.append({"consulta": "escaneo de ventas", "estado": r.status_code, "detalle": r.text[:160]})
            break
        res = r.json().get("results", [])
        revisadas += len(res)
        if res:
            mas_vieja = (res[-1].get("date_created") or "")[:10]
        for o in res:
            texto = json.dumps(o)
            if any(v in texto for v in vecinos):
                if log is not None:
                    log.append({"consulta": "escaneo de ventas", "estado": 200,
                                "detalle": f"encontrada en la página {pg + 1}",
                                "orden": o.get("id"), "paquete": o.get("pack_id")})
                return [o]
        if len(res) < 50:
            break
    if log is not None:
        log.append({"consulta": "escaneo de ventas", "estado": 200, "detalle": "no apareció en las últimas ventas",
                    "ventas_revisadas": revisadas, "venta_mas_vieja_revisada": mas_vieja})
    return []


def coincide(o, numero):
    """La venta corresponde al número: es su orden o paquete, el número aparece dentro de la venta,
    o es el número de compra del comprador (que va casi pegado al de la venta)."""
    if str(o.get("id")) == numero or str(o.get("pack_id")) == numero:
        return True
    try:
        if numero in json.dumps(o):
            return True
        return abs(int(o.get("id")) - int(numero)) <= 10
    except Exception:
        return False


def verificar_compra(numero):
    """(True, "") si el número es una compra pagada de una impresora a tu cuenta."""
    ordenes = buscar_ordenes(numero)
    if not ordenes:
        return False, ("No encontramos esa compra. Revisá el número en Mercado Libre, "
                       "en Mis compras → detalle de la compra."), None
    seller = _tok.get("seller")
    en_devolucion = False
    for o in ordenes:
        if seller and str((o.get("seller") or {}).get("id")) != str(seller):
            continue
        if o.get("status") != "paid":
            continue
        if not any(es_impresora(sku_de(it.get("item") or {})) for it in o.get("order_items", [])):
            continue
        if tiene_devolucion(o):
            en_devolucion = True
            continue
        return True, "", str(o.get("pack_id") or o.get("id"))
    if en_devolucion:
        return False, ("Esa compra tiene una devolución o un reclamo abierto. "
                       "Si es un error, escribinos por WhatsApp."), None
    return False, ("Ese número de compra no corresponde a una impresora TagShip "
                   "o la compra fue cancelada."), None


def tiene_devolucion(orden):
    """True si la compra fue reembolsada o tiene un reclamo/devolución abierto."""
    for p in orden.get("payments") or []:
        if p.get("status") in ("refunded", "charged_back", "cancelled"):
            return True
    tags = [str(t).lower() for t in (orden.get("tags") or [])]
    if any("return" in t or "refund" in t for t in tags):
        return True
    try:
        r = ml_get(f"/post-purchase/v1/claims/search?resource=order&resource_id={orden.get('id')}")
        if r.status_code == 200:
            for c in (r.json() or {}).get("data") or []:
                if str(c.get("status", "")).lower() == "opened":
                    return True
    except Exception:
        traceback.print_exc()
    return False


# ---------------- Activación ----------------

@bp.post("/api/activar")
def activar():
    d = db()
    if not d:
        return jsonify(error="La activación todavía no está configurada en el servidor."), 503
    h = request.headers.get("Authorization", "")
    if not h.startswith("Bearer "):
        return jsonify(error="Iniciá sesión con Google primero."), 401
    try:
        info = fb_auth.verify_id_token(h[7:])
    except Exception:
        return jsonify(error="Tu sesión venció. Volvé a iniciar sesión con Google."), 401
    uid, email = info["uid"], info.get("email", "")

    acc = d.collection("access").document(uid)
    snap = acc.get()
    if snap.exists and snap.to_dict().get("activa"):
        return jsonify(ok=True)

    numero = re.sub(r"\D", "", str((request.get_json(silent=True) or {}).get("orden", "")))
    if not 10 <= len(numero) <= 20:
        return jsonify(error="El número de compra tiene que tener entre 10 y 20 números."), 400

    if ml_conectado():
        try:
            ok, motivo, venta = verificar_compra(numero)
        except Exception:
            traceback.print_exc()
            return jsonify(error="No pudimos verificar la compra con Mercado Libre. "
                                 "Probá de nuevo en unos minutos."), 502
        if not ok:
            return jsonify(error=motivo), 422
        fuente = "mercadolibre"
        numero = venta or numero
    else:
        fuente = "sin_verificar"

    aref = d.collection("activations").document(numero)
    a = aref.get()
    uids = (a.to_dict() or {}).get("uids", []) if a.exists else []
    if uid not in uids and len(uids) >= MAX_CUENTAS:
        return jsonify(error="Ese número de compra ya se usó para activar otra cuenta. "
                             "Si es un error, escribinos por WhatsApp."), 409

    aref.set({"uids": firestore.ArrayUnion([uid]), "emails": firestore.ArrayUnion([email]),
              "fuente": fuente, "actualizado": firestore.SERVER_TIMESTAMP}, merge=True)
    acc.set({"activa": True, "orden": numero, "email": email, "fuente": fuente,
             "fecha": firestore.SERVER_TIMESTAMP})
    return jsonify(ok=True)


# ---------------- Borrar la cuenta (lo piden App Store y Google Play) ----------------

ORIGENES_APP = ("https://localhost", "capacitor://localhost")   # la app de Android y la de iPhone


@bp.after_request
def permitir_app(resp):
    origen = request.headers.get("Origin", "")
    if request.path == "/api/cuenta" and origen in ORIGENES_APP:
        resp.headers["Access-Control-Allow-Origin"] = origen
        resp.headers["Access-Control-Allow-Methods"] = "DELETE, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = "Authorization"
        resp.headers["Vary"] = "Origin"
    return resp


@bp.route("/api/cuenta", methods=["DELETE"])
def borrar_cuenta():
    """Borra la cuenta de quien manda el token: sus diseños, su activación y el usuario."""
    d = db()
    if not d:
        return jsonify(error="No se pudo borrar la cuenta. Escribinos por WhatsApp."), 503
    h = request.headers.get("Authorization", "")
    try:
        info = fb_auth.verify_id_token(h[7:] if h.startswith("Bearer ") else "", check_revoked=True)
    except Exception:
        return jsonify(error="Tu sesión venció. Volvé a entrar y probá de nuevo."), 401
    if info.get("estudio"):
        return jsonify(error="Esta cuenta también se usa en el Estudio de TagShip y no se puede borrar desde acá."), 409
    uid = info["uid"]
    try:
        d.recursive_delete(d.collection("users").document(uid))
        for a in d.collection("activations").where("uids", "array_contains", uid).stream():
            a.reference.update({"uids": firestore.ArrayRemove([uid]),
                                "emails": firestore.ArrayRemove([info.get("email", "")])})
        d.collection("access").document(uid).delete()
        fb_auth.delete_user(uid)   # al final: si algo falló antes, puede volver a entrar y reintentar
    except Exception:
        traceback.print_exc()
        return jsonify(error="No se pudo borrar la cuenta. Probá de nuevo en unos minutos."), 502
    return jsonify(ok=True)


# ---------------- Conectar Mercado Libre (una sola vez) ----------------

def _state():
    return hashlib.sha256(("tagstudio:" + ADMIN_KEY).encode()).hexdigest()[:32]


@bp.get("/ml/conectar")
def ml_conectar():
    if not ADMIN_KEY or request.args.get("clave", "") != ADMIN_KEY:
        return "No autorizado.", 403
    if not ML_ID:
        return "Falta configurar ML_CLIENT_ID en Render.", 500
    url = ("https://auth.mercadolibre.com.ar/authorization?response_type=code"
           f"&client_id={ML_ID}&redirect_uri={quote(REDIRECT_URI, safe='')}&state={_state()}")
    return redirect(url)


@bp.get("/ml/callback")
def ml_callback():
    if not ADMIN_KEY or request.args.get("state", "") != _state():
        return "No autorizado.", 403
    code = request.args.get("code", "")
    if not code:
        return "Mercado Libre no devolvió el código. Probá de nuevo.", 400
    d = db()
    if not d:
        return "Falta configurar FIREBASE_SERVICE_ACCOUNT en Render.", 500
    r = requests.post(
        ML_API + "/oauth/token",
        data={"grant_type": "authorization_code", "client_id": ML_ID, "client_secret": ML_SECRET,
              "code": code, "redirect_uri": REDIRECT_URI},
        headers={"accept": "application/json"},
        timeout=20,
    )
    if r.status_code != 200:
        return "No se pudo conectar Mercado Libre: " + r.text[:300], 502
    j = r.json()
    d.collection("config").document("ml").set(
        {"refresh_token": j["refresh_token"], "user_id": j.get("user_id"),
         "conectado": firestore.SERVER_TIMESTAMP}, merge=True)
    _tok.update(access=j["access_token"], exp=time.time() + int(j.get("expires_in", 21600)),
                seller=j.get("user_id"))
    return ("<h2 style='font-family:sans-serif'>Listo: Mercado Libre quedó conectado a TagStudio.</h2>"
            "<p style='font-family:sans-serif'>Desde ahora los números de compra se verifican solos. "
            "Ya podés cerrar esta pestaña.</p>")


@bp.route("/ml/notificaciones", methods=["GET", "POST"])
def ml_notificaciones():
    # Mercado Libre puede pedir una URL de notificaciones: respondemos OK y no hacemos nada
    return "", 200


@bp.get("/ml/diagnostico")
def ml_diagnostico():
    """Para vos: muestra qué responde Mercado Libre con un número de compra.
    Uso: /ml/diagnostico?clave=TU_ADMIN_KEY&orden=2000013842197335"""
    if not ADMIN_KEY or request.args.get("clave", "") != ADMIN_KEY:
        return "No autorizado.", 403
    numero = re.sub(r"\D", "", request.args.get("orden", ""))
    log = []
    try:
        ordenes = buscar_ordenes(numero, log)
    except Exception as e:
        return jsonify(error=str(e)[:300], consultas=log)
    resumen = []
    for o in ordenes:
        items = []
        for it in o.get("order_items", []):
            sku = sku_de(it.get("item") or {})
            items.append({"titulo": (it.get("item") or {}).get("title"), "sku": sku, "es_impresora": es_impresora(sku)})
        resumen.append({"orden": o.get("id"), "paquete": o.get("pack_id"), "estado": o.get("status"),
                        "vendedor_ok": str((o.get("seller") or {}).get("id")) == str(seller_id()),
                        "devolucion": tiene_devolucion(o), "items": items})
    return jsonify(numero=numero, vendedor=seller_id(), consultas=log, ordenes=resumen)


@bp.get("/admin/activar")
def admin_activar():
    """Para vos: activa a mano la cuenta de un cliente por su mail de Google.
    Uso: /admin/activar?clave=TU_ADMIN_KEY&email=cliente@gmail.com&orden=2000...(opcional)"""
    if not ADMIN_KEY or request.args.get("clave", "") != ADMIN_KEY:
        return "No autorizado.", 403
    d = db()
    if not d:
        return "Falta FIREBASE_SERVICE_ACCOUNT.", 500
    email = request.args.get("email", "").strip()
    try:
        user = fb_auth.get_user_by_email(email)
    except Exception:
        return (f"No encontramos una cuenta con {email}. El cliente primero tiene que entrar a "
                "TagStudio y tocar 'Continuar con Google'."), 404
    numero = re.sub(r"\D", "", request.args.get("orden", "")) or "manual"
    d.collection("access").document(user.uid).set({"activa": True, "orden": numero, "email": email,
                                                    "fuente": "manual", "fecha": firestore.SERVER_TIMESTAMP})
    return f"Listo: la cuenta {email} quedó activada. Que recargue TagStudio."


@bp.get("/api/estado-activacion")
def estado():
    """Diagnóstico simple (sin datos privados)."""
    return jsonify(servidor=bool(db()), mercadolibre=ml_conectado())
