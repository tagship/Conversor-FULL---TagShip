"""Mails de las cuentas de TagStudio: confirmar el mail y elegir contraseña.

Firebase no deja cambiar el link ni el diseño de sus mails, así que los manda este servidor con Brevo y llevan
a studio.tagship.ar/cuenta. Si falta la clave o Brevo falla, el navegador usa los mails de Firebase.

Configuración (en Render → Environment):
  BREVO_API_KEY   clave de API de Brevo (SMTP y API → Claves API)
"""
import os
import threading
import time
import traceback
from html import escape
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
from flask import Blueprint, jsonify, request

from cuentas import ORIGENES_APP, db, fb_auth

bp = Blueprint("correos", __name__)

BREVO_KEY = os.environ.get("BREVO_API_KEY", "").strip()
BREVO_API = "https://api.brevo.com/v3/smtp/email"
WEB = "https://studio.tagship.ar"
REMITENTE = {"name": "TagStudio", "email": "cuentas@tagship.ar"}
RESPONDER = {"name": "TagShip", "email": "tagship.ar@gmail.com"}
HORA, DIA = 3600, 86400
TEXTOS = {
    "clave": ("Elegí tu contraseña de TagStudio", "Elegí tu contraseña",
              "Tocá el botón para elegir una contraseña nueva para tu cuenta.", "Elegir contraseña",
              "Si no lo pediste vos, no hace falta que hagas nada: tu cuenta sigue igual."),
    "confirmar": ("Confirmá tu mail en TagStudio", "¡Ya casi está tu cuenta!",
                  "Tocá el botón para confirmar tu mail. Así podés recuperar la cuenta si te olvidás la contraseña.",
                  "Confirmar mi mail", "Si no creaste una cuenta en TagStudio, ignorá este mail."),
}

_envios = {}            # clave -> horas de los últimos envíos
_candado = threading.Lock()


def _permitido(*limites):
    """limites: (clave, cuántos, en cuántos segundos). Anota el envío solo si ninguno se pasó."""
    ahora = time.time()
    with _candado:
        for k in [k for k, v in _envios.items() if v[-1] < ahora - DIA]:
            del _envios[k]
        if any(sum(t > ahora - seg for t in _envios.get(k, ())) >= n for k, n, seg in limites):
            return False
        for k in {k for k, _, _ in limites}:
            _envios[k] = [t for t in _envios.get(k, ()) if t > ahora - DIA] + [ahora]
    return True


def _html(titulo, texto, boton, link, pie):
    return f"""<!DOCTYPE html><html lang="es"><body style="margin:0;padding:0;background:#F4F6FA;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F4F6FA;padding:32px 14px;"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:460px;background:#ffffff;border:1px solid #E3E6EC;border-radius:16px;font-family:Arial,Helvetica,sans-serif;color:#0D111A;"><tr><td align="center" style="padding:32px 28px;">
<img src="{WEB}/icons/logo-claro.png" width="70" alt="TagStudio" style="display:block;border:0;margin:0 auto 24px;">
<h1 style="font-size:22px;line-height:1.25;margin:0 0 10px;">{titulo}</h1>
<p style="font-size:15px;line-height:1.55;color:#5F6775;margin:0 0 24px;">{texto}</p>
<a href="{escape(link)}" style="display:inline-block;background:#024FEB;color:#ffffff;text-decoration:none;font-size:16px;font-weight:bold;padding:14px 28px;border-radius:10px;">{boton}</a>
<p style="font-size:13px;line-height:1.5;color:#5F6775;margin:26px 0 0;">{pie}</p>
</td></tr></table>
<p style="font-family:Arial,Helvetica,sans-serif;font-size:12px;color:#5F6775;margin:16px 0 0;">TagStudio por TagShip</p>
</td></tr></table></body></html>"""


def _mandar(tipo, mail, link):
    asunto, titulo, texto, boton, pie = TEXTOS[tipo]
    r = requests.post(BREVO_API, timeout=10, headers={"api-key": BREVO_KEY}, json={
        "sender": REMITENTE, "replyTo": RESPONDER, "to": [{"email": mail}], "subject": asunto, "tags": ["cuenta"],
        "htmlContent": _html(titulo, texto, boton, link, pie),
        "textContent": f"{titulo}\n\n{texto}\n\n{boton}: {link}\n\n{pie}\n\nTagStudio por TagShip"})
    if not r.ok:
        raise RuntimeError(f"Brevo {r.status_code}: {r.text[:300]}")


def _link(tipo, mail):
    """Pide el código a Firebase y arma el link a la página de TagStudio."""
    largo = fb_auth.generate_password_reset_link(mail) if tipo == "clave" else fb_auth.generate_email_verification_link(mail)
    codigo = parse_qs(urlsplit(largo).query)["oobCode"][0]
    return f"{WEB}/cuenta?" + urlencode({"mode": "resetPassword" if tipo == "clave" else "verifyEmail", "oobCode": codigo})


@bp.after_request
def permitir_app(resp):
    origen = request.headers.get("Origin", "")
    if origen in ORIGENES_APP:
        resp.headers["Access-Control-Allow-Origin"] = origen
        resp.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
        resp.headers["Vary"] = "Origin"
    return resp


@bp.post("/api/cuenta/mail")
def mail_de_cuenta():
    """{"tipo": "clave", "mail": …} para cualquiera, o {"tipo": "confirmar"} con el token de la cuenta."""
    if not (BREVO_KEY and db()):
        return jsonify(error="sin configurar"), 503
    datos = request.get_json(silent=True) or {}
    tipo = datos.get("tipo")
    if tipo == "confirmar":
        h = request.headers.get("Authorization", "")
        try:
            mail = fb_auth.verify_id_token(h[7:] if h.startswith("Bearer ") else "")["email"]
        except Exception:
            return jsonify(error="sesión"), 401
    elif tipo == "clave":
        mail = str(datos.get("mail") or "").strip().lower()
        if "@" not in mail or len(mail) > 254:
            return jsonify(error="mail"), 400
    else:
        return jsonify(error="tipo"), 400
    # Render está detrás de Cloudflare, que pone la IP de quien llama en CF-Connecting-IP
    ip = request.headers.get("CF-Connecting-IP") or request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
    if not _permitido(("m:" + tipo + mail, 1, 30), ("m:" + tipo + mail, 5, HORA), ("ip:" + ip, 20, HORA), ("total", 250, DIA)):
        return jsonify(error="muchos"), 429
    try:
        _mandar(tipo, mail, _link(tipo, mail))
    except (fb_auth.UserNotFoundError, fb_auth.EmailNotFoundError):
        pass                    # misma respuesta: no se avisa qué mails tienen cuenta
    except Exception:
        traceback.print_exc()
        return jsonify(error="envío"), 502
    return jsonify(ok=True)
