/* The look in a browser of the automatic refresh's mockup (spec 2026-11-27 automatic refresh, 4.6
   and 12): the page build.py writes, in both themes, under the reduced-motion setting, with the
   scrollbars shown. Each check prints its figures; the script exits 1 on a failure. Each state
   is saved as a screenshot in the folder given, which must lie outside the repository: the page
   shows real companies.

     node look.mjs <the built page> <screenshots folder>

   With LOOK_TIME=1 it times one update instead, from the new prices to the painted table, eight
   times with the rows in place and eight with the table sorted by Day: build the page with
   MOCK_ALL=1 for the cost of every row. */
import { createRequire } from 'module';
import fs from 'fs';
import os from 'os';
import path from 'path';

const require = createRequire(import.meta.url);
const NPX = path.join(os.homedir(), '.npm/_npx');
const PW = fs.readdirSync(NPX).map((d) => path.join(NPX, d, 'node_modules/playwright-core'))
  .find((p) => fs.existsSync(p));
const { chromium } = require(PW);
const BROWSERS = path.join(os.homedir(), '.cache/ms-playwright');
const NEWEST = fs.readdirSync(BROWSERS).filter((d) => /^chromium-\d+$/.test(d))
  .sort((a, b) => Number(a.split('-')[1]) - Number(b.split('-')[1])).pop();
const CHROME = path.join(BROWSERS, NEWEST, 'chrome-linux64/chrome');

const [FILE, OUT] = process.argv.slice(2);
if (!FILE || !OUT) {
  console.error('usage: node look.mjs <the built page> <screenshots folder>');
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({
  executablePath: CHROME, args: ['--no-sandbox'], ignoreDefaultArgs: ['--hide-scrollbars']
});
let fails = 0;

async function open(scheme, width) {
  const page = await browser.newPage({
    viewport: { width, height: 780 }, colorScheme: scheme, reducedMotion: 'reduce'
  });
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.goto('file://' + path.resolve(FILE));
  await page.waitForSelector('#screen tbody tr');
  await page.evaluate(() => { MOCK.state.speed = 0; clearInterval(MOCK.state.timer); });
  return { page, errors };
}

async function time() {
  const { page } = await open('dark', 1600);
  await page.evaluate(() => {
    Object.assign(MOCK.state, { variant: 'c', meter: 'num', apart: 'none' });
    MOCK.render();
  });
  const rows = await page.locator('#screen tbody tr').count();
  for (const column of ['ticker', 'dayChange']) {
    await page.evaluate((c) => {
      MOCK.state.sort = { column: c, direction: 'asc' };
      MOCK.render();
    }, column);
    await page.waitForTimeout(1500);
    const times = [];
    for (let i = 0; i < 8; i++) {
      times.push(await page.evaluate(() => new Promise((resolve) => {
        const t0 = performance.now();
        MOCK.update(null);
        requestAnimationFrame(() => requestAnimationFrame(() => {
          document.querySelector('#screen tbody tr').getBoundingClientRect();
          resolve(performance.now() - t0);
        }));
      })));
      await page.waitForTimeout(1700);
    }
    times.sort((a, b) => a - b);
    console.log(rows, 'rows sorted by', column, 'one update, ms: median', Math.round(times[4]),
      'worst', Math.round(times[7]));
  }
  await page.close();
}

async function look(scheme, width) {
  const { page, errors } = await open(scheme, width);
  const name = (part) => path.join(OUT, [scheme, width, part].join('-') + '.png');
  /* The four versions of the highlight: each update tints and marks the prices that moved, and
     1.6 seconds on no tint and no arrow is left. */
  for (const variant of ['a', 'b', 'c', 'd']) {
    await page.evaluate((v) => { MOCK.state.variant = v; MOCK.render(); }, variant);
    await page.waitForTimeout(1500);
    await page.evaluate(() => MOCK.update(null));
    await page.waitForTimeout(150);
    const tinted = await page.locator('#screen td.fb-changed').count();
    const arrows = await page.locator('#screen .fb-screen__move').count();
    await page.screenshot({ path: name('version-' + variant) });
    await page.waitForTimeout(1600);
    const left = await page.locator('#screen td.fb-changed, #screen .fb-screen__move').count();
    console.log(scheme, width, 'version', variant, 'tinted', tinted, 'arrows', arrows, 'left', left);
    if (!tinted || !arrows || left) fails++;
  }
  /* The forms of the Price vs value cell, and the ways to set the price apart: the row keeps its
     height and the table its window's width. */
  await page.evaluate(() => { MOCK.state.variant = 'c'; MOCK.render(); });
  for (const [key, values] of [
    ['meter', ['chip', 'dial', 'num', 'numbold', 'numword', 'numdot']],
    ['apart', ['none', 'rule', 'bold', 'ground']]
  ]) {
    for (const value of values) {
      await page.evaluate(([k, v]) => { MOCK.state[k] = v; MOCK.render(); }, [key, value]);
      await page.waitForTimeout(150);
      const height = await page.evaluate(() =>
        document.querySelector('#screen tbody tr').getBoundingClientRect().height);
      const wider = await page.evaluate(() => {
        const main = document.querySelector('.app-main');
        return main.scrollWidth - main.clientWidth;
      });
      console.log(scheme, width, key, value, 'row height', height, 'wider than its window by', wider);
      if (height !== 34 || wider > 0) fails++;
      await page.screenshot({ path: name(key + '-' + value) });
    }
    await page.evaluate(() => {
      Object.assign(MOCK.state, { meter: 'num', apart: 'none' });
      MOCK.render();
    });
  }
  if (errors.length) { fails++; console.log(JSON.stringify(errors)); }
  await page.close();
}

if (process.env.LOOK_TIME) await time();
else for (const [scheme, width] of [['dark', 1600], ['light', 1600], ['dark', 1366]]) {
  await look(scheme, width);
}
await browser.close();
console.log(fails ? 'FAIL ' + fails : 'ok');
process.exit(fails ? 1 : 0);
