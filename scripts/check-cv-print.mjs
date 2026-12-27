#!/usr/bin/env node
// Tarkistaa, että suomen- ja englanninkielinen CV tulostuvat enintään 2 A4-sivulle.
// Käyttö: node scripts/check-cv-print.mjs [public] [maxPages]
// Chrome: CHROME_BIN tai PUPPETEER_EXECUTABLE_PATH.

import { createServer } from "node:http";
import { readFile, stat } from "node:fs/promises";
import { extname, join, resolve, sep } from "node:path";
import puppeteer from "puppeteer";

const siteDir = resolve(process.argv[2] ?? "public");
const maxPages = Number(process.argv[3] ?? process.env.CV_MAX_PAGES ?? 2);
const executablePath = process.env.PUPPETEER_EXECUTABLE_PATH ?? process.env.CHROME_BIN;
const cvRoutes = ["/cv/", "/cv/en/"];

const types = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css",
  ".js": "text/javascript",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".webp": "image/webp",
  ".woff2": "font/woff2",
  ".xml": "application/xml",
};

function countPdfPages(pdfBuffer) {
  const latin1 = Buffer.from(pdfBuffer).toString("latin1");
  const matches = latin1.match(/\/Type\s*\/Page\b/g);
  return matches ? matches.length : 0;
}

const server = createServer(async (req, res) => {
  try {
    let path = resolve(siteDir, "." + decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (path !== siteDir && !path.startsWith(siteDir + sep)) throw new Error("outside");
    if ((await stat(path)).isDirectory()) path = join(path, "index.html");
    res.writeHead(200, { "Content-Type": types[extname(path)] ?? "application/octet-stream" });
    res.end(await readFile(path));
  } catch {
    res.writeHead(404).end();
  }
});
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
const base = `http://127.0.0.1:${server.address().port}`;

const browser = await puppeteer.launch({
  executablePath,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

const errors = [];
try {
  const page = await browser.newPage();
  for (const route of cvRoutes) {
    const response = await page.goto(`${base}${route}`, { waitUntil: "networkidle0" });
    if (!response || !response.ok()) {
      errors.push(`${route}: sivun lataus epäonnistui (HTTP ${response?.status() ?? "none"}).`);
      continue;
    }
    await page.evaluate(() => document.fonts.ready);
    const pdf = await page.pdf({
      preferCSSPageSize: true,
      printBackground: true,
    });
    const pages = countPdfPages(pdf);
    if (pages === 0) {
      errors.push(`${route}: PDF:n sivumäärää ei voitu lukea.`);
    } else if (pages > maxPages) {
      errors.push(`${route}: tulostuu ${pages} sivulle (sallittu enintään ${maxPages}).`);
    } else {
      console.log(`OK: ${route} tulostuu ${pages} sivulle (enintään ${maxPages}).`);
    }
  }
} finally {
  await browser.close();
  server.close();
}

if (errors.length > 0) {
  for (const err of errors) console.error(`VIRHE: ${err}`);
  process.exit(1);
}
