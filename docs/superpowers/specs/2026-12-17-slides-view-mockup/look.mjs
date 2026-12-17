// Open the built mockup in the cached Chromium and save a screenshot of each slide.
//   node look.mjs <page.html> <shots dir> [dark|light] [width] [height] [slide ids, comma separated]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const require = createRequire(import.meta.url);
const npx = path.join(os.homedir(), '.npm/_npx');
const core = fs.readdirSync(npx).map((d) => path.join(npx, d, 'node_modules/playwright-core'))
  .filter((p) => fs.existsSync(p))[0];
const { chromium } = require(core);
const cache = path.join(os.homedir(), '.cache/ms-playwright');
const build = fs.readdirSync(cache).filter((d) => /^chromium-\d+$/.test(d)).sort().pop();
const [file, shots, theme = 'dark', width = '1920', height = '1040', only = ''] = process.argv.slice(2);
fs.mkdirSync(shots, { recursive: true });
const browser = await chromium.launch({
  executablePath: path.join(cache, build, 'chrome-linux64/chrome'),
  args: ['--no-sandbox'], ignoreDefaultArgs: ['--hide-scrollbars'],
});
const page = await browser.newPage({
  viewport: { width: Number(width), height: Number(height) }, colorScheme: theme,
  reducedMotion: 'reduce',
});
const errors = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto('file://' + path.resolve(file));
await page.waitForSelector('.sl');
if (theme === 'light') await page.click('.mock-seg button:has-text("Light")');
const ids = await page.evaluate(() => window.MOCK_SLIDES);
const tag = `${width}-${theme}`;
for (let i = 0; i < ids.length; i++) {
  if (only && !only.split(',').includes(ids[i])) continue;
  await page.click(`.app-research__links li:nth-child(${i + 1}) button`);
  await page.waitForTimeout(250);
  const over = await page.evaluate(() => {
    const sl = document.querySelector('.sl');
    const body = sl.querySelector('.sl-body');
    const out = [];
    if (body.scrollHeight > body.clientHeight + 1) out.push(`body ${body.scrollHeight}>${body.clientHeight}`);
    if (sl.scrollWidth > sl.clientWidth + 1) out.push(`width ${sl.scrollWidth}>${sl.clientWidth}`);
    const z = Number(getComputedStyle(sl).zoom);
    return { out, zoom: z.toFixed(3) };
  });
  await page.screenshot({ path: path.join(shots, `${tag}-${String(i + 1).padStart(2, '0')}-${ids[i]}.png`) });
  console.log(tag, i + 1, ids[i], 'zoom', over.zoom, over.out.length ? 'OVERFLOW ' + over.out.join('; ') : 'fits');
}
if (!only) {
  await page.click('.mock-seg button:has-text("All slides")');
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(shots, `${tag}-all.png`), fullPage: false });
}
console.log('errors', errors.length ? errors : 'none');
await browser.close();
