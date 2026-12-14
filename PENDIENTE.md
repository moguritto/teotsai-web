# Pendiente · teotsai-web

Actualizado: 14-12-2026. Para que cualquier persona o IA pueda seguir sin contexto.

## Estado

- Web estática en gallego (textos legales en castellano) en `docs/`, lista para GitHub Pages. `python3 pruebas/comprobar_web.py` da 0 problemas.
- PR abiertos, en cadena (fusionar en este orden):
  1. [#1 Mejoras de la web](https://github.com/moguritto/teotsai-web/pull/1) · https://github.com/moguritto/teotsai-web/pull/1 → `main`
  2. [#2 Propuestas para decidir](https://github.com/moguritto/teotsai-web/pull/2) · https://github.com/moguritto/teotsai-web/pull/2 → rama de #1 (colores AA, letra propia, borrador de privacidad)
  3. PR de `mejoras/despliegue-y-redirecciones` → rama de #2 (este: `DESPLIEGUE.md` y este archivo)

## Decide Mannu

- Qué commits de #2 aceptar (colores, letra, política de privacidad).
- La política de privacidad necesita revisión legal antes de publicarse.
- El aviso legal tiene datos personales del titular: confirmar que quieres publicarlos así.
- Cuándo cambiar el DNS en IONOS (`DESPLIEGUE.md`).

## Siguiente paso técnico

- Tras cambiar el DNS: comprobar en Search Console qué direcciones antiguas del WordPress siguen recibiendo visitas o enlaces y, si alguna da 404, crear su carpeta con redirección como `docs/gemini/index.html`.
- No hay política de cookies porque la web no usa cookies propias ni analítica; si se añade analítica, hará falta.
