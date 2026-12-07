// Pictures and the words of the formulas panel on the scratch server (port 8499):
//   PLAYWRIGHT=<folder that holds node_modules/playwright-core> CHROME=<chrome binary> \
//   node shots.mjs <out folder> <year> <symbol> [<symbol> ...]
// The pictures and the words hold vendor data: write them outside the repository.
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const require = createRequire(process.env.PLAYWRIGHT + '/');
const { chromium } = require('playwright-core');
const [out, year, ...symbols] = process.argv.slice(2);
const browser = await chromium.launch({
  executablePath: process.env.CHROME, args: ['--no-sandbox'],
  ignoreDefaultArgs: ['--hide-scrollbars'],
});
for (const symbol of symbols) {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 5200 }, colorScheme: 'dark', reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  await page.goto(`http://127.0.0.1:8499/#company/${symbol}/valuation`);
  try {
    await page.waitForSelector('.app-valuation__formulas', { timeout: 45000 });
  } catch (e) {
    console.log(symbol, 'NO PANEL', JSON.stringify(errors));
    await context.close();
    continue;
  }
  await page.waitForTimeout(500);
  if (year !== '4') {
    await page.selectOption('.app-valuation__year', year).catch(() => {});
    await page.waitForTimeout(300);
  }
  const panel = page.locator('.app-valuation__formulas');
  writeFileSync(`${out}/${symbol}-year${year}.txt`, await panel.innerText());
  const box = await panel.boundingBox();
  await page.screenshot({
    path: `${out}/${symbol}-year${year}.png`,
    clip: { x: box.x - 8, y: box.y - 8, width: box.width + 16, height: box.height + 16 },
  });
  console.log(symbol, 'ok', Math.round(box.width), 'x', Math.round(box.height),
    'errors', JSON.stringify(errors));
  await context.close();
}
await browser.close();
