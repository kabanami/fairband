// Open the built mockup in the cached Chromium, in both themes, with the scrollbars shown and
// under the reduced-motion setting, and save a screenshot of each.
//   node look.mjs <page.html> <shots dir>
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
const [file, shots] = process.argv.slice(2);
fs.mkdirSync(shots, { recursive: true });
const browser = await chromium.launch({
  executablePath: path.join(cache, build, 'chrome-linux64/chrome'),
  args: ['--no-sandbox'], ignoreDefaultArgs: ['--hide-scrollbars'],
});
for (const [width, height, theme] of [[1920, 1040, 'dark'], [1366, 720, 'light']]) {
  const page = await browser.newPage({
    viewport: { width, height }, colorScheme: theme, reducedMotion: 'reduce',
  });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto('file://' + path.resolve(file));
  await page.waitForSelector('#screen tbody tr');
  await page.screenshot({ path: path.join(shots, `${width}-${theme}.png`) });
  const heads = await page.$$eval('#screen thead th', (t) => t.map((x) => x.textContent.trim()));
  console.log(width, theme, heads.join(' | '), 'errors', errors.length ? errors : 'none');
  await page.close();
}
await browser.close();
