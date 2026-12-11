// Screenshots der gebauten Seite (dist/) mit Playwright-Firefox, ohne Server:
// node tools/shot.mjs <ausgabeordner>
// Erzeugt je Darstellung (hell, dunkel) und Breite (breit, schmal) ein PNG: <breite>-<darstellung>.png
import {readFile} from 'node:fs/promises';
import {extname, join} from 'node:path';
import {firefox} from 'playwright';

const out = process.argv[2] ?? '.';
const root = new URL('../dist/', import.meta.url).pathname;
const types = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css'};
const browser = await firefox.launch();
for (const [name, width] of [['breit', 1440], ['schmal', 900]]) {
  for (const mode of ['hell', 'dunkel']) {
    const page = await browser.newPage({viewport: {width, height: 900}});
    await page.route('http://app.test/**', async route => {
      const path = new URL(route.request().url()).pathname;
      try {
        const body = await readFile(join(root, path === '/' ? 'index.html' : path));
        await route.fulfill({body, contentType: types[extname(path)] ?? 'application/octet-stream'});
      } catch { await route.fulfill({status: 404}); }
    });
    await page.goto('http://app.test/');
    // Startdarstellung ist hell; für dunkel den Umschalter in der Top-Bar nutzen.
    if (mode === 'dunkel') await page.getByLabel('Dunkel umschalten').click();
    await page.waitForTimeout(800);
    // Übergänge beenden, sonst friert der Screenshot Zwischenzustände ein.
    await page.evaluate(() => document.getAnimations().forEach(a => { try { a.finish(); } catch {} }));
    await page.screenshot({path: join(out, `${name}-${mode}.png`)});
    await page.close();
  }
}
await browser.close();
