# Web de TEOTS AI

Web estática (solo HTML y CSS, sin programas que instalar) de **TEOTS AI**, la rama tecnológica de TEOTS: inteligencia artificial para proyectos de consciencia. Los textos de la web están en gallego; el aviso legal y la política de privacidad, en castellano.

- Dirección pública: https://teotsai.com/ (fichero `docs/CNAME`).
- Se publica con **GitHub Pages** desde la carpeta **`docs/`** de la rama `main`: cada cambio que llega a `main` aparece en la web en uno o dos minutos. No hay ningún paso de compilación.

## Estructura

```
docs/                      ← la web publicada
  index.html               portada (todas las secciones: Que é, Que facemos, Principios, Contacto)
  aviso-legal/index.html   aviso legal  (→ /aviso-legal/)
  politica-de-privacidad/index.html   política de privacidad
  404.html                 página de «no encontrada» (usa rutas absolutas: /estilo.css…)
  gemini/, deepmind/       redirecciones a la portada desde direcciones antiguas
  estilo.css               estilos de todas las páginas (colores y letras en el bloque :root)
  img/                     imágenes
  fonts/                   letra Nunito Sans (woff2) servida desde la propia web, con su licencia SIL OFL
  sitemap.xml, robots.txt, CNAME, .nojekyll
pruebas/                   comprobaciones automáticas (ver abajo)
_OLD/                      archivos que ya no se usan (herramientas de la migración); no ejecutarlos
```

Cada página es un `index.html` dentro de una carpeta con el nombre de su dirección (por ejemplo, `docs/aviso-legal/index.html` es `/aviso-legal/`). La cabecera y el pie están repetidos en cada página: si cambias uno, cámbialo en las cuatro (`index.html`, `404.html` y las dos legales).

## Ver la web en local

Hace falta Python 3 (viene con macOS y Linux):

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

y abre http://127.0.0.1:8000/ en el navegador. El servidor solo escucha en tu propio equipo (127.0.0.1). Para pararlo, Ctrl+C.

## Pruebas

```bash
python3 pruebas/comprobar_web.py
```

No necesita instalar nada. Revisa todas las páginas de `docs/`:

- HTML bien cerrado, `lang`, título, descripción, viewport y un único `<h1>`.
- Que cada párrafo está en el idioma que declara: gallego (`gl`) en la web y castellano (`es`) en los textos legales.
- Enlaces, imágenes (también las de `srcset`) y anclas internas que existen; imágenes con `alt`, `width` y `height`; enlaces `target="_blank"` con `rel="noopener"`.
- SEO: `canonical` correcta, etiquetas Open Graph (`og:*`) con imagen existente, datos estructurados (JSON-LD) válidos, títulos y descripciones sin repetir, la 404 con `noindex` y `sitemap.xml` con todas las páginas indexables y solo esas.
- `console.log` olvidados, CSS, `robots.txt` y `CNAME`.

Termina con «0 problema(s)» si todo está bien.

Prueba en un navegador real (opcional; necesita Node.js y Playwright, `npm install playwright` y `npx playwright install chromium`):

```bash
node pruebas/navegador.mjs                     # solo comprueba
node pruebas/navegador.mjs /tmp/capturas       # además guarda capturas
```

Abre cada página a 1280 px (escritorio), 768 px (tableta), 375 y 360 px (móvil) y avisa de errores de consola, recursos que no cargan, desplazamiento horizontal, elementos que se salen de la pantalla, anclas rotas y títulos tapados por la cabecera fija.

## Cambiar un texto desde GitHub

1. Entra en https://github.com/moguritto/teotsai-web y abre la carpeta `docs/`.
2. Abre la página que quieras cambiar (por ejemplo, `docs/index.html` es la portada).
3. Pulsa el icono del lápiz (**Edit this file**, «Editar este archivo»), arriba a la derecha.
4. Busca el texto (Ctrl+F) y cámbialo. Toca solo el texto entre `>` y `<`, no las etiquetas.
5. Pulsa el botón verde **Commit changes…** («Confirmar cambios») y, en la ventana que sale, otra vez **Commit changes**.
6. En uno o dos minutos el cambio aparece en la web.

## Cambiar una imagen

1. Entra en `docs/img/`, pulsa **Add file → Upload files** («Añadir archivo → Subir archivos») y sube la imagen nueva (mejor en .webp o .jpg, de menos de 1600 px de ancho).
2. Edita la página y cambia el nombre del archivo en `src="img/…"`. Si cambian las proporciones, actualiza también `width` y `height` con las medidas reales de la imagen. Pulsa **Commit changes**.

## Publicar con el dominio propio

Los pasos para apuntar teotsai.com a GitHub Pages desde IONOS (sin perder el correo) están en [`DESPLIEGUE.md`](DESPLIEGUE.md). Lo que queda por hacer, en [`PENDIENTE.md`](PENDIENTE.md).
