// Screenshots der gebauten Seite (dist/) mit Playwright-Firefox, ohne Server:
// node tools/shot.mjs <ausgabeordner> [hell|dunkel]
import {readFile} from 'node:fs/promises';
import {extname, join} from 'node:path';
import {firefox} from 'playwright';

const out = process.argv[2] ?? '.';
const scheme = process.argv[3] === 'hell' ? 'light' : 'dark';
const root = new URL('../dist/', import.meta.url).pathname;
const types = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css'};
const browser = await firefox.launch();
for (const [name, width] of [['breit', 1440], ['schmal', 900]]) {
  const page = await browser.newPage({viewport: {width, height: 900}, colorScheme: scheme});
  await page.route('http://app.test/**', async route => {
    const path = new URL(route.request().url()).pathname;
    try {
      const body = await readFile(join(root, path === '/' ? 'index.html' : path));
      await route.fulfill({body, contentType: types[extname(path)] ?? 'application/octet-stream'});
    } catch { await route.fulfill({status: 404}); }
  });
  await page.goto('http://app.test/');
  await page.waitForTimeout(800);
  await page.screenshot({path: join(out, `${name}.png`)});
  await page.close();
}
await browser.close();
