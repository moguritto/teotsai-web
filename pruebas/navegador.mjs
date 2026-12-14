// Prueba en navegador real (Chromium con Playwright) de las páginas de docs/.
//
// Uso (desde la raíz del repositorio):
//     node pruebas/navegador.mjs                 (solo comprueba)
//     node pruebas/navegador.mjs /ruta/capturas  (además guarda capturas)
//
// Levanta un servidor local solo en 127.0.0.1 (puerto libre al azar), abre cada
// página en varios anchos y comprueba: que carga sin errores de consola,
// que no falla ningún recurso propio, que no hay desplazamiento horizontal y que
// los enlaces del menú llevan a anclas que existen, que nada se sale por la
// derecha y que la cabecera fija no tapa los títulos al saltar a una sección.
// Anchos: 1280 (escritorio), 768 (tableta), 375 y 360 (móvil). Los fallos de recursos
// externos (p. ej. Google Fonts sin red) solo se avisan.
// Necesita Playwright (npm install playwright, o el que ya traiga el sistema).
import { createServer } from "node:http";
import { readFile, stat, mkdir } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const DOCS = path.join(RAIZ, "docs");
const CAPTURAS = process.argv[2];
const PAGINAS = ["/", "/aviso-legal/", "/politica-de-privacidad/", "/no-existe/"];
const TIPOS = {
  ".html": "text/html; charset=utf-8", ".css": "text/css", ".png": "image/png",
  ".webp": "image/webp", ".jpg": "image/jpeg", ".svg": "image/svg+xml",
  ".xml": "application/xml", ".txt": "text/plain", ".js": "text/javascript",
};

// Servidor estático mínimo que imita a GitHub Pages (index.html y 404.html)
const servidor = createServer(async (req, res) => {
  let ruta = decodeURIComponent(new URL(req.url, "http://x").pathname);
  let fichero = path.join(DOCS, ruta);
  if (!fichero.startsWith(DOCS)) { res.writeHead(403); return res.end(); }
  try {
    if ((await stat(fichero)).isDirectory()) fichero = path.join(fichero, "index.html");
    const datos = await readFile(fichero);
    res.writeHead(200, { "content-type": TIPOS[path.extname(fichero)] || "application/octet-stream" });
    res.end(datos);
  } catch {
    res.writeHead(404, { "content-type": TIPOS[".html"] });
    res.end(await readFile(path.join(DOCS, "404.html")));
  }
});
await new Promise((ok) => servidor.listen(0, "127.0.0.1", ok));
const BASE = `http://127.0.0.1:${servidor.address().port}`;

if (CAPTURAS) await mkdir(CAPTURAS, { recursive: true });
const navegador = await chromium.launch();
const formatos = [
  { nombre: "escritorio-1280", viewport: { width: 1280, height: 800 } },
  { nombre: "tableta-768", viewport: { width: 768, height: 1024 }, isMobile: true, hasTouch: true },
  { nombre: "movil-375", viewport: { width: 375, height: 740 }, isMobile: true, hasTouch: true },
  { nombre: "movil-360", viewport: { width: 360, height: 740 }, isMobile: true, hasTouch: true },
];
let fallos = 0;
const avisos = new Set();

for (const formato of formatos) {
  const contexto = await navegador.newContext({ viewport: formato.viewport, isMobile: formato.isMobile, hasTouch: formato.hasTouch });
  for (const ruta of PAGINAS) {
    const pagina = await contexto.newPage();
    const errores = [];
    pagina.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errores.push(`consola: ${m.text()}`); });
    pagina.on("pageerror", (e) => errores.push(`error JS: ${e.message}`));
    pagina.on("requestfailed", (r) => {
      if (r.url().startsWith(BASE)) errores.push(`recurso que falla: ${r.url()}`);
      else avisos.add(`recurso externo no cargado: ${new URL(r.url()).host}`);
    });
    pagina.on("response", (r) => {
      if (r.url().startsWith(BASE) && r.status() >= 400 && r.url() !== BASE + ruta) errores.push(`recurso ${r.status()}: ${r.url()}`);
    });
    const resp = await pagina.goto(BASE + ruta, { waitUntil: "load" });
    const esperado = ruta === "/no-existe/" ? 404 : 200;
    if (resp.status() !== esperado) errores.push(`estado ${resp.status()} (se esperaba ${esperado})`);
    const datos = await pagina.evaluate(() => ({
      ancho: document.documentElement.scrollWidth,
      vista: window.innerWidth,
      imagenesRotas: [...document.images].filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.src),
      anclas: [...document.querySelectorAll('a[href*="#"]')]
        .map((a) => new URL(a.href))
        .filter((u) => u.origin === location.origin && u.pathname === location.pathname && u.hash)
        .filter((u) => !document.getElementById(decodeURIComponent(u.hash.slice(1))))
        .map((u) => u.hash),
    }));
    const extra = await pagina.evaluate(async () => {
      const fuera = [...document.querySelectorAll("body *")].filter((e) => {
        const r = e.getBoundingClientRect();
        return r.width > 0 && r.right > window.innerWidth + 1 && getComputedStyle(e).position !== "fixed";
      }).map((e) => e.tagName.toLowerCase() + (e.className ? "." + e.className : "")).slice(0, 5);
      const tapados = [];
      const cabecera = document.querySelector("header");
      for (const sec of document.querySelectorAll("main [id]")) {
        sec.scrollIntoView({ behavior: "instant" });  // como al pulsar un enlace #ancla (respeta scroll-padding-top)
        await new Promise((r) => requestAnimationFrame(() => r()));
        const titulo = sec.querySelector("h1, h2");
        if (titulo && cabecera && titulo.getBoundingClientRect().top < cabecera.getBoundingClientRect().bottom - 1) tapados.push(sec.id);
      }
      window.scrollTo(0, 0);
      return { fuera, tapados };
    });
    for (const e of extra.fuera) errores.push(`elemento que se sale por la derecha: ${e}`);
    for (const t of extra.tapados) errores.push(`el título de #${t} queda bajo la cabecera fija`);
    if (datos.ancho > datos.vista + 1) errores.push(`desplazamiento horizontal: ${datos.ancho}px > ${datos.vista}px`);
    for (const i of datos.imagenesRotas) errores.push(`imagen rota: ${i}`);
    for (const a of datos.anclas) errores.push(`ancla que no existe: ${a}`);
    if (CAPTURAS) {
      const nombre = (ruta.replace(/\//g, "_").replace(/^_|_$/g, "") || "inicio") + `-${formato.nombre}.png`;
      await pagina.screenshot({ path: path.join(CAPTURAS, nombre), fullPage: true });
    }
    console.log(`${errores.length ? "✗" : "✓"} ${formato.nombre} ${ruta}`);
    for (const e of errores) console.log(`    - ${e}`);
    fallos += errores.length;
    await pagina.close();
  }
  await contexto.close();
}
await navegador.close();
servidor.close();
for (const a of avisos) console.log(`  (aviso) ${a}`);
console.log(`\n${fallos} problema(s).`);
process.exit(fallos ? 1 : 0);
