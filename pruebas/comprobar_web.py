#!/usr/bin/env python3
"""Pruebas básicas de la web estática de docs/.

Uso (desde la raíz del repositorio, sin instalar nada):

    python3 pruebas/comprobar_web.py

Comprueba en cada página HTML:
  - que el HTML se puede leer y las etiquetas principales están bien cerradas;
  - atributo lang en <html>, <title>, meta description y viewport;
  - un único <h1> por página (salvo redirecciones);
  - enlaces e imágenes internas que existen y anclas (#id) que existen;
  - imágenes con alt, width y height;
  - enlaces target="_blank" con rel="noopener";
  - que no queden console.log olvidados ni rutas locales de desarrollo.
Además valida sitemap.xml (XML correcto y direcciones que existen), robots.txt y CNAME.

Devuelve código 0 si todo está bien y 1 si hay algún problema.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
DOMINIO = "teotsai.com"

# Elementos que no se cierran nunca
VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
          "meta", "source", "track", "wbr"}
# Elementos cuyo cierre es opcional en HTML y no conviene exigir
CIERRE_OPCIONAL = {"p", "li", "dt", "dd", "option", "tr", "td", "th", "thead",
                   "tbody", "tfoot", "html", "head", "body"}


class Analizador(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pila: list[tuple[str, int]] = []
        self.errores: list[str] = []
        self.ids: set[str] = set()
        self.enlaces: list[tuple[str, str, dict]] = []  # (etiqueta, url, atributos)
        self.imagenes: list[dict] = []
        self.h1 = 0
        self.lang_html = None
        self.title = ""
        self._en_title = False
        self.metas: dict[str, str] = {}
        self.refresh = False
        self.scripts_inline: list[str] = []
        self._en_script = False

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if "id" in a:
            if a["id"] in self.ids:
                self.errores.append(f"id repetido: {a['id']}")
            self.ids.add(a["id"])
        if tag == "html":
            self.lang_html = a.get("lang")
        elif tag == "title":
            self._en_title = True
        elif tag == "meta":
            if a.get("name"):
                self.metas[a["name"].lower()] = a.get("content", "")
            if a.get("http-equiv", "").lower() == "refresh":
                self.refresh = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "img":
            self.imagenes.append(a)
        elif tag == "script":
            self._en_script = True
        for attr in ("href", "src"):
            if attr in a:
                self.enlaces.append((tag, a[attr], a))
        if tag not in VACIOS:
            self.pila.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        # <br/> y similares: se tratan como apertura sin cierre
        pila_antes = len(self.pila)
        self.handle_starttag(tag, attrs)
        if tag not in VACIOS and len(self.pila) > pila_antes:
            self.pila.pop()

    def handle_endtag(self, tag):
        if tag == "title":
            self._en_title = False
        if tag == "script":
            self._en_script = False
        if tag in VACIOS:
            return
        # Cierra elementos de cierre opcional que hayan quedado abiertos
        while self.pila and self.pila[-1][0] != tag and self.pila[-1][0] in CIERRE_OPCIONAL:
            self.pila.pop()
        if self.pila and self.pila[-1][0] == tag:
            self.pila.pop()
        else:
            abierto = self.pila[-1] if self.pila else None
            self.errores.append(
                f"línea {self.getpos()[0]}: </{tag}> no corresponde"
                + (f" (abierto <{abierto[0]}> en la línea {abierto[1]})" if abierto else ""))

    def handle_data(self, data):
        if self._en_title:
            self.title += data
        if self._en_script:
            self.scripts_inline.append(data)

    def cerrar(self):
        self.close()
        restantes = [t for t in self.pila if t[0] not in CIERRE_OPCIONAL]
        for tag, linea in restantes:
            self.errores.append(f"<{tag}> abierto en la línea {linea} sin cerrar")


def destino_local(pagina: Path, url: str) -> Path:
    u = urlparse(url)
    ruta = unquote(u.path)
    base = DOCS if ruta.startswith("/") else pagina.parent
    destino = (base / ruta.lstrip("/")).resolve() if ruta else pagina
    if ruta.endswith("/") or destino.is_dir():
        destino = destino / "index.html"
    return destino


def ids_de(pagina: Path, cache: dict) -> set[str]:
    if pagina not in cache:
        an = Analizador()
        an.feed(pagina.read_text(encoding="utf-8"))
        cache[pagina] = an.ids
    return cache[pagina]


def comprobar_pagina(pagina: Path, cache_ids: dict) -> list[str]:
    problemas: list[str] = []
    html = pagina.read_text(encoding="utf-8")
    an = Analizador()
    an.feed(html)
    an.cerrar()
    cache_ids[pagina] = an.ids
    problemas += an.errores

    if not html.lstrip().lower().startswith("<!doctype html>"):
        problemas.append("falta <!doctype html> al principio")
    if not an.lang_html:
        problemas.append("falta el atributo lang en <html>")
    if not an.title.strip():
        problemas.append("falta <title> o está vacío")
    if not an.refresh:
        if not an.metas.get("description", "").strip():
            problemas.append("falta meta description o está vacía")
        if "viewport" not in an.metas:
            problemas.append("falta meta viewport")
        if an.h1 != 1:
            problemas.append(f"debe haber un único <h1> y hay {an.h1}")

    for img in an.imagenes:
        nombre = img.get("src", "?")
        if "alt" not in img:
            problemas.append(f"imagen sin alt: {nombre}")
        if not img.get("width") or not img.get("height"):
            problemas.append(f"imagen sin width/height: {nombre}")

    for tag, url, attrs in an.enlaces:
        if attrs.get("target") == "_blank":
            rel = attrs.get("rel", "").split()
            if "noopener" not in rel and "noreferrer" not in rel:
                problemas.append(f'target="_blank" sin rel="noopener": {url}')
        if url.startswith(("mailto:", "tel:", "data:", "javascript:")):
            if url.startswith("javascript:"):
                problemas.append(f"enlace javascript: {url}")
            continue
        u = urlparse(url)
        if u.scheme in ("http", "https") or url.startswith("//"):
            if u.scheme == "http":
                problemas.append(f"enlace sin https: {url}")
            continue
        if url.startswith("#"):
            if url != "#" and url[1:] not in an.ids:
                problemas.append(f"ancla que no existe: {url}")
            continue
        destino = destino_local(pagina, url)
        if not destino.exists():
            problemas.append(f"{'imagen o recurso' if tag != 'a' else 'enlace'} que no existe: {url}")
        elif u.fragment and destino.suffix == ".html" and u.fragment not in ids_de(destino, cache_ids):
            problemas.append(f"ancla que no existe en la otra página: {url}")

    if "console.log" in html:
        problemas.append("console.log olvidado")
    if re.search(r"/(home|tmp|Users)/[A-Za-z0-9_.-]+/", html):
        problemas.append("ruta local de desarrollo en el HTML")
    return problemas


def comprobar_css() -> list[str]:
    problemas = []
    for css in DOCS.rglob("*.css"):
        texto = css.read_text(encoding="utf-8")
        sin_comentarios = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
        if sin_comentarios.count("{") != sin_comentarios.count("}"):
            problemas.append(f"{css.relative_to(RAIZ)}: llaves {{ }} desequilibradas")
        for url in re.findall(r"url\(['\"]?([^)'\"]+)", sin_comentarios):
            if not url.startswith(("data:", "http")) and not (css.parent / url).exists():
                problemas.append(f"{css.relative_to(RAIZ)}: recurso que no existe: {url}")
    return problemas


def comprobar_sitemap() -> list[str]:
    problemas = []
    sitemap = DOCS / "sitemap.xml"
    if not sitemap.exists():
        return ["falta docs/sitemap.xml"]
    try:
        arbol = ET.parse(sitemap)
    except ET.ParseError as e:
        return [f"sitemap.xml no es XML válido: {e}"]
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    for loc in arbol.getroot().findall("s:url/s:loc", ns):
        u = urlparse(loc.text.strip())
        if u.netloc != DOMINIO:
            problemas.append(f"sitemap.xml: dominio inesperado: {loc.text}")
            continue
        destino = destino_local(DOCS / "index.html", "/" + u.path.lstrip("/"))
        if not destino.exists():
            problemas.append(f"sitemap.xml: la página no existe: {loc.text}")
    robots = DOCS / "robots.txt"
    if robots.exists() and f"https://{DOMINIO}/sitemap.xml" not in robots.read_text(encoding="utf-8"):
        problemas.append("robots.txt no apunta al sitemap")
    cname = DOCS / "CNAME"
    if cname.exists() and cname.read_text(encoding="utf-8").strip() != DOMINIO:
        problemas.append("CNAME no coincide con el dominio esperado")
    return problemas


def main() -> int:
    total = 0
    cache_ids: dict = {}
    paginas = sorted(DOCS.rglob("*.html"))
    for pagina in paginas:
        problemas = comprobar_pagina(pagina, cache_ids)
        rel = pagina.relative_to(RAIZ)
        if problemas:
            print(f"✗ {rel}")
            for p in problemas:
                print(f"    - {p}")
        else:
            print(f"✓ {rel}")
        total += len(problemas)
    for nombre, problemas in (("CSS", comprobar_css()), ("sitemap, robots y CNAME", comprobar_sitemap())):
        print(("✗ " if problemas else "✓ ") + nombre)
        for p in problemas:
            print(f"    - {p}")
        total += len(problemas)
    print(f"\n{len(paginas)} páginas revisadas, {total} problema(s).")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
