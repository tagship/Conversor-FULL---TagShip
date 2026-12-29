"""Arma www/, lo que va adentro de la app, a partir de studio/.

Son tres páginas: index.html (qué impresora tenés), tagship.html y mini.html. Las dos últimas son el mismo
studio/index.html de la web. Las librerías y las letras se bajan y quedan adentro, así la app anda sin internet.
"""
import ast, hashlib, io, os, pathlib, re, shutil, subprocess, tarfile, urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
REPO, WWW, CACHE = AQUI.parent, AQUI / "www", AQUI / ".cache"
NAVEGADOR = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/130.0.0.0 Mobile Safari/537.36"


def bajar(url):
    CACHE.mkdir(exist_ok=True)
    guardado = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if not guardado.exists():
        pedido = urllib.request.Request(url, headers={"User-Agent": NAVEGADOR})
        with urllib.request.urlopen(pedido, timeout=60) as r:
            guardado.write_bytes(r.read())
    return guardado.read_bytes()


def reemplazar(texto, viejo, nuevo):
    if viejo not in texto:
        raise SystemExit(f"No está en studio/index.html, revisar armar.py: {viejo[:80]}")
    return texto.replace(viejo, nuevo, 1)


def librerias(html):
    """Cambia cada archivo de jsdelivr por una copia sacada del paquete de npm. Firebase va aparte (src/firebase.js)."""
    def local(m):
        paquete, version, ruta = m.groups()
        tgz = bajar(f"https://registry.npmjs.org/{paquete}/-/{paquete}-{version}.tgz")
        with tarfile.open(fileobj=io.BytesIO(tgz)) as t:
            datos = t.extractfile("package/" + ruta).read()
        destino = WWW / "lib" / f"{paquete}-{version}-{ruta.split('/')[-1]}"
        destino.parent.mkdir(exist_ok=True)
        destino.write_bytes(datos)
        return f"/lib/{destino.name}"
    return re.sub(r"https://cdn\.jsdelivr\.net/npm/(?!firebase)([\w.-]+)@([\d.]+)/([\w./-]+\.js)", local, html)


def letras(html):
    link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', html)
    if not link:
        raise SystemExit("No encontré las letras de Google en studio/index.html")
    css = bajar(link[1].replace("&amp;", "&")).decode()
    (WWW / "letras").mkdir(exist_ok=True)
    reglas = []
    for subset, regla in re.findall(r"/\* ([\w-]+) \*/\s*(@font-face \{.*?\})", css, re.S):
        if subset not in ("latin", "latin-ext"):
            continue
        url = re.search(r"url\((https://[^)]+)\)", regla)[1]
        nombre = hashlib.sha256(url.encode()).hexdigest()[:16] + ".woff2"
        (WWW / "letras" / nombre).write_bytes(bajar(url))
        reglas.append(regla.replace(url, nombre))
    if not reglas:
        raise SystemExit("Google no devolvió ninguna letra")
    (WWW / "letras" / "letras.css").write_text("\n".join(reglas), encoding="utf-8")
    html = html.replace(link[0], '<link rel="stylesheet" href="/letras/letras.css">')
    return re.sub(r'<link rel="preconnect"[^>]*>\n?', "", html)


def cambios_mini():
    """Los mismos cambios con los que app.py arma /mini en la web."""
    for nodo in ast.parse((REPO / "app.py").read_text(encoding="utf-8")).body:
        if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", "") == "MINI_CAMBIOS":
            return ast.literal_eval(nodo.value)
    raise SystemExit("No encontré MINI_CAMBIOS en app.py")


def main():
    shutil.rmtree(WWW, ignore_errors=True)
    WWW.mkdir()
    html = letras(librerias((REPO / "studio/index.html").read_text(encoding="utf-8")))
    html = re.sub(r'<link rel="(?:manifest|apple-touch-icon)"[^>]*>\n?', "", html)
    html = reemplazar(html, "</head>", '<link rel="stylesheet" href="/app.css">\n<script src="/nativo.js"></script>\n</head>')
    (WWW / "tagship.html").write_text(reemplazar(html, '<html lang="es">', '<html lang="es" class="app">'), encoding="utf-8")
    mini = html
    for viejo, nuevo in cambios_mini():
        if "manifest" not in viejo:
            mini = reemplazar(mini, viejo, nuevo)
    (WWW / "mini.html").write_text(reemplazar(mini, 'class="mini"', 'class="mini app"'), encoding="utf-8")

    (WWW / "mini").mkdir()
    for nombre in ("mini.js", "mini.css", "tagship-mini.webp", "tagship-mini-chica.webp", "tagship-i-chica.webp", "rollos-5.webp", "rollos-10.webp"):
        shutil.copy(REPO / "studio/mini" / nombre, WWW / "mini" / nombre)
    (WWW / "icons").mkdir()
    shutil.copy(REPO / "studio/icons/iconos-1.js", WWW / "icons/iconos-1.js")
    logos = [re.search(rf'<img class="{c}" src="(data:image/png;base64,[^"]+)"', html)[1] for c in ("logo-light", "logo-dark")]
    marca = re.search(r'<span class="brand">.*?</span>', html, re.S)[0].replace("logo-light", "claro").replace("logo-dark", "oscuro")
    inicio = (AQUI / "src/inicio.html").read_text(encoding="utf-8")
    (WWW / "index.html").write_text(inicio.replace("LOGO_CLARO", logos[0]).replace("LOGO_OSCURO", logos[1]).replace("MARCA", marca), encoding="utf-8")
    shutil.copy(AQUI / "src/app.css", WWW / "app.css")
    subprocess.run([str(AQUI / "node_modules/.bin/esbuild"), "src/nativo.js", "src/firebase.js", "--bundle", "--minify",
                    "--target=chrome90,safari15", "--outdir=www", "--log-level=warning"], cwd=AQUI, check=True)
    print("www/ listo:", sum(f.stat().st_size for f in WWW.rglob("*") if f.is_file()) // 1024, "KB")


if __name__ == "__main__":
    main()
