/* The look in a browser of part 1 of the automatic refresh, the prices (spec 2026-11-27 automatic
   refresh, 4.2 and 4.6; its plan's Task 10, Step 3): the branch's page on a scratch database of
   the whole universe, served with --no-schedule and no FMP key, its live prices answered here.
   In both themes, under the reduced-motion setting, with the scrollbars shown, at 1,600 and
   1,366px wide. Each check prints ok or FAIL; the script exits 1 on any FAIL. Each state is saved
   as a screenshot in the folder given, which must lie outside the repository: the page shows real
   companies.

     node look_page.mjs <screenshots folder>

   The server is the branch's on the scratch database, at LOOK_BASE (http://127.0.0.1:8499); the
   script refuses the live server's port, 8470. Under
   --no-schedule it holds no live price, so the page's GET /api/prices is answered here: every row
   the Screen reads with a price, at its record's price moved a little at each ask, up, down or not
   at all, its day's change against the record's price, and `live: false` when a check asks for
   it. A company's logo is answered 404 here, since the server would fetch one it lacks from
   FMP's image host: the look calls no vendor. The page asks at load and 10 seconds after each answer; a check asks at once through
   FairbandPage.prices.ask, and reads the page once the answer is drawn. The Settings block's
   saves go to the scratch server's schedule.json, and the last check puts both values back.
   LOOK_ONLY names the parts to run, by commas (screen, columns, company, settings); all of them
   without it. */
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

const BASE = process.env.LOOK_BASE || 'http://127.0.0.1:8499';
/* The look writes the Settings block's values: never on the live server. */
if (new URL(BASE).port === '8470') {
  console.error('look_page.mjs runs on a scratch server, never on the live one at port 8470');
  process.exit(2);
}
const OUT = process.argv[2];
if (!OUT) {
  console.error('usage: node look_page.mjs <screenshots folder>');
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });

const HIGH = 800;
const COMBOS = [['dark', 1600], ['light', 1600], ['dark', 1366], ['light', 1366]];
const BEHIND = 'Quotes run up to 15 minutes behind the market.';
/* The two text tokens of a price's move (spec 4.6 point 4), as the browser computes them. */
const MOVE = {
  dark: { up: 'rgb(26, 163, 145)', down: 'rgb(211, 112, 78)' },
  light: { up: 'rgb(0, 122, 101)', down: 'rgb(163, 69, 36)' }
};
const WORDS = ['Well below', 'Below', 'Near', 'Above', 'Well above'];

const failures = [];
function check(name, ok, detail) {
  const said = detail === undefined ? '' : ' :: ' + (typeof detail === 'string' ? detail
    : JSON.stringify(detail));
  console.log((ok ? 'ok    ' : 'FAIL  ') + name + said);
  if (!ok) failures.push(name);
}
function note(text) { console.log('note  ' + text); }
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/* The records the page opens on: each row's ticker and price, read once from the server. */
const RECORDS = (await (await fetch(BASE + '/api/screen?live=1')).json()).rows;
const CLOSES = {};
RECORDS.forEach((r) => { if (typeof r.price === 'number' && r.price > 0) CLOSES[r.ticker] = r.price; });

function hash(text) {
  let x = 7;
  for (const c of text) x = (x * 31 + c.charCodeAt(0)) >>> 0;
  return x;
}

function localDay(date) {
  const two = (n) => String(n).padStart(2, '0');
  return date.getFullYear() + '-' + two(date.getMonth() + 1) + '-' + two(date.getDate());
}

/* The invented market: each company starts within 2.5% of its record's price, and each ask moves
   it 0.3% up, 0.3% down or not at all, by its ticker and the ask's number. The day's change is
   against the record's price, the previous close. `live` false answers no prices. */
function market() {
  const m = { asks: 0, live: true, at: null, now: {} };
  Object.entries(CLOSES).forEach(([t, close]) => {
    m.now[t] = close * (1 + ((hash(t) % 501) - 250) / 10000);
  });
  m.answer = () => {
    m.asks += 1;
    if (!m.live) return { live: false, at: null, day: null, interval: 10, prices: {} };
    const prices = {};
    Object.entries(CLOSES).forEach(([t, close]) => {
      m.now[t] *= 1 + (((hash(t) + m.asks) % 3) - 1) * 0.003;
      const price = Math.round(m.now[t] * 100) / 100;
      prices[t] = [price, Math.round((price - close) * 100) / 100];
    });
    const now = new Date();
    m.at = now.toISOString();
    return { live: true, at: m.at, day: localDay(now), interval: 10, prices };
  };
  return m;
}

const browser = await chromium.launch({
  executablePath: CHROME, args: ['--no-sandbox'], ignoreDefaultArgs: ['--hide-scrollbars']
});

/* A page in its own context, the theme and the window given, under the reduced-motion setting,
   with its prices answered by a market of its own. An error the page throws fails the run. */
async function open(scheme, width, seed) {
  const context = await browser.newContext({
    colorScheme: scheme, reducedMotion: 'reduce', viewport: { width, height: HIGH }
  });
  if (seed) await context.addInitScript(seed);
  const page = await context.newPage();
  const m = market();
  await page.route('**/api/prices', (r) => r.fulfill({ json: m.answer() }));
  /* no logo: the server would fetch one it lacks from FMP's image host */
  await page.route(/\/api\/companies\/[^/]+\/logo/, (r) => r.fulfill({ status: 404, body: '' }));
  page.on('pageerror', (e) => check('the page throws no error', false, e.message));
  return { page, m, context };
}

/* The page loaded on `hash`, its rows in and the prices drawn on them, each answer counted as it
   is drawn (window.lookPriced), and the marks gone. The page's first ask can land before its
   rows, which the scratch server reads at the records, holding no live price: a live server
   would give them at its prices (live=1). So one more ask once the rows are in. */
async function ready(page, hash = '') {
  await page.goto(BASE + '/' + hash);
  await page.waitForFunction(() => window.FairbandPage && FairbandPage.rows() &&
    FairbandPage.rows().length > 0 && FairbandPage.prices && FairbandPage.onPrices);
  await page.evaluate(() => {
    const drawn = FairbandPage.onPrices;
    window.lookPriced = 0;
    FairbandPage.onPrices = function () { drawn(); window.lookPriced += 1; };
  });
  await ask(page);
  await wait(1600);
}

/* One ask of the prices, now, and its answer drawn. */
async function ask(page) {
  const n = await page.evaluate(() => window.lookPriced);
  await page.evaluate(() => FairbandPage.prices.ask());
  await page.waitForFunction((n) => window.lookPriced > n, n, { timeout: 10000 });
  await page.evaluate(() => new Promise((resolve) =>
    requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function shot(page, name, options = {}) {
  const file = path.join(OUT, name + '.png');
  await page.screenshot(Object.assign({ path: file }, options));
  return file;
}

/* The rows' CSS animations held at their start, so a screenshot shows the tint and the arrow at
   full strength, and let go again. */
async function freeze(page) {
  await page.evaluate(() => document.getAnimations().forEach((a) => {
    if (a.animationName) { a.pause(); a.currentTime = 0; }
  }));
}
async function thaw(page) {
  await page.evaluate(() => document.getAnimations().forEach((a) => {
    if (a.animationName && a.playState === 'paused') a.play();
  }));
}

/* The keys of the Screen's column heads, in order. */
function heads(page) {
  return page.evaluate(() => Array.from(document.querySelectorAll('#screen thead th'))
    .map((th) => th.getAttribute('data-key')));
}

/* The marks on the Screen: the tinted cells, by their column's key, with their direction and
   animation; the arrows and their colours; the status line. */
function marks(page) {
  return page.evaluate(() => {
    const keys = Array.from(document.querySelectorAll('#screen thead th'))
      .map((th) => th.getAttribute('data-key'));
    const tinted = Array.from(document.querySelectorAll('#screen td.fb-changed'));
    const arrows = Array.from(document.querySelectorAll('#screen .fb-screen__move'));
    const line = document.querySelector('#controls .app-status');
    return {
      tinted: tinted.length,
      columns: Array.from(new Set(tinted.map((td) => keys[td.cellIndex]))),
      directed: tinted.every((td) => {
        const dir = td.classList.contains('fb-up') ? 'fb-up'
          : td.classList.contains('fb-down') ? 'fb-down' : null;
        const arrow = td.querySelector('.fb-screen__move');
        const style = getComputedStyle(td);
        return dir && arrow && arrow.classList.contains(dir) &&
          style.animationName === (dir === 'fb-up' ? 'fb-changed-up' : 'fb-changed-down') &&
          style.animationDuration === '1.2s' && style.animationTimingFunction === 'ease-out';
      }),
      arrows: arrows.length,
      colours: Array.from(new Set(arrows.map((a) =>
        (a.classList.contains('fb-up') ? 'up ' : 'down ') + a.textContent + ' ' +
        getComputedStyle(a).color))).sort(),
      line: line ? line.textContent : null,
      lineTinted: !!document.querySelector('#controls .fb-changed')
    };
  });
}

/* The left edges of the column heads and of every cell of the rows of `tickers`, the top and the
   height of each of those rows within the table, and the table's height. */
function edges(page, tickers) {
  return page.evaluate((tickers) => {
    const round = (x) => Math.round(x * 100) / 100;
    const table = document.querySelector('#screen table');
    const box = table.getBoundingClientRect();
    const heads = Array.from(table.querySelectorAll('thead th'))
      .map((th) => round(th.getBoundingClientRect().left));
    const cells = {};
    const rows = {};
    table.querySelectorAll('tbody tr').forEach((tr) => {
      const link = tr.querySelector('.fb-screen__company');
      if (!link || tickers.indexOf(link.textContent) === -1) return;
      cells[link.textContent] = Array.from(tr.children)
        .map((td) => round(td.getBoundingClientRect().left));
      const r = tr.getBoundingClientRect();
      rows[link.textContent] = [round(r.top - box.top), round(r.height)];
    });
    return { heads, cells, rows, height: round(box.height) };
  }, tickers);
}

/* The largest move between two measures, in px: the heads, the cells, the rows' tops and
   heights, the table's height. */
function shift(a, b) {
  const most = { heads: 0, cells: 0, rows: 0, height: Math.abs(a.height - b.height) };
  a.heads.forEach((x, i) => { most.heads = Math.max(most.heads, Math.abs(x - b.heads[i])); });
  Object.keys(a.cells).forEach((t) => a.cells[t].forEach((x, i) => {
    most.cells = Math.max(most.cells, Math.abs(x - ((b.cells[t] || [])[i] ?? x)));
  }));
  Object.keys(a.rows).forEach((t) => a.rows[t].forEach((x, i) => {
    most.rows = Math.max(most.rows, Math.abs(x - ((b.rows[t] || [])[i] ?? x)));
  }));
  return most;
}
const still = (moved) => Object.values(moved).every((x) => x < 0.5);

/* The status line's time as the page writes it, from the answer's time. */
function clockOf(iso) {
  const d = new Date(iso);
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}

/* ------------------------------------------------------------------ the Screen */

/* A price update on the Screen: the price cells tinted in their move's colours with their
   arrows, no other cell, the line counting nothing and naming the prices' time; 1.6 seconds on
   nothing left; no head, cell or row moved as the arrows went. Then Price vs value, the filter
   by its word, Refresh prices against `live`, the rows read again at the records once `live`
   turns false, and the order of a table sorted by Day. */
async function screen(scheme, width) {
  const tag = scheme + '-' + width;
  const { page, m, context } = await open(scheme, width);
  await ready(page);
  const keys = await heads(page);
  check(tag + ': the default columns put Day right after Price',
    keys.indexOf('dayChange') === keys.indexOf('price') + 1 &&
    keys.filter((k) => k === 'dayChange').length === 1, keys);

  await ask(page);
  const at1Marks = await marks(page);
  const watched = await page.evaluate(() => Array.from(document.querySelectorAll('#screen tbody tr'))
    .slice(0, 40).map((tr) => tr.querySelector('.fb-screen__company').textContent));
  const at1 = await edges(page, watched);
  await freeze(page);
  const tintShot = await shot(page, tag + '-update');
  await thaw(page);
  check(tag + ': an update tints the price cells that moved', at1Marks.tinted > 0,
    at1Marks.tinted + ' cells');
  check(tag + ': no other cell tints', at1Marks.columns.length === 1 &&
    at1Marks.columns[0] === 'price', at1Marks.columns);
  check(tag + ': each tinted cell fades in its move\'s colour, 1.2 s, with its arrow',
    at1Marks.directed);
  check(tag + ': the arrows take the move\'s tokens', at1Marks.arrows === at1Marks.tinted &&
    at1Marks.colours.length === 2 &&
    at1Marks.colours[0] === 'down ▼ ' + MOVE[scheme].down &&
    at1Marks.colours[1] === 'up ▲ ' + MOVE[scheme].up, at1Marks.colours);
  check(tag + ': the status line counts nothing', !/changed/.test(at1Marks.line) &&
    !at1Marks.lineTinted, at1Marks.line);
  check(tag + ': the status line begins prices HH:MM · ',
    at1Marks.line.indexOf('prices ' + clockOf(m.at) + ' · ') === 0, at1Marks.line);
  const hover = await page.evaluate(() => {
    const span = document.querySelector('#controls .app-status span');
    return span ? span.getAttribute('title') : null;
  });
  check(tag + ': the time\'s hover says the quotes run behind', hover === BEHIND, hover);

  await wait(1600);
  const at2Marks = await marks(page);
  const at2 = await edges(page, watched);
  check(tag + ': 1.6 seconds on no tint and no arrow is left',
    at2Marks.tinted === 0 && at2Marks.arrows === 0, at2Marks);
  const went = shift(at1, at2);
  check(tag + ': no row\'s height and no column\'s place changes as the arrows go', still(went),
    went);
  await shot(page, tag + '-after');
  /* the arrows' coming: the rows with none, then the next update's with theirs */
  await ask(page);
  const at3 = await edges(page, watched);
  const came = shift(at2, at3);
  check(tag + ': no row\'s height and no column\'s place changes as the arrows come', still(came),
    came);
  await wait(1600);

  /* the header over the arrow of a row scrolled under it: what the page shows at the arrow's
     glyph is the Price head, not the arrow */
  await page.evaluate(() => { document.querySelector('.app-main').scrollTop = 517; });
  let under = [];
  for (let i = 0; i < 3 && !under.length; i++) {
    await ask(page);
    under = await page.evaluate(() => {
      const th = document.querySelector('#screen thead th[data-key="price"]')
        .getBoundingClientRect();
      const found = [];
      document.querySelectorAll('#screen .fb-screen__move').forEach((a) => {
        const range = document.createRange();
        range.selectNodeContents(a);
        const r = range.getBoundingClientRect();
        const x = r.left + r.width / 2;
        const y = r.top + r.height / 2;
        if (y > th.top && y < th.bottom && x > th.left && x < th.right) {
          const hit = document.elementFromPoint(x, y);
          found.push(hit && hit.closest('thead') ? 'under the head' : 'over the head');
        }
      });
      return found;
    });
    if (!under.length) await wait(1600);
  }
  await freeze(page);
  await shot(page, tag + '-scrolled');
  await thaw(page);
  check(tag + ': the arrow of a row scrolled under the header draws under it',
    under.length > 0 && under.every((x) => x === 'under the head'), under);
  await page.evaluate(() => { document.querySelector('.app-main').scrollTop = 0; });
  await wait(1600);

  /* Price vs value: 0.85x, right-aligned, the word in its hover, the row's own figures */
  const ratio = await page.evaluate(() => {
    const keys = Array.from(document.querySelectorAll('#screen thead th'))
      .map((th) => th.getAttribute('data-key'));
    const at = keys.indexOf('designation');
    const th = document.querySelectorAll('#screen thead th')[at];
    const byTicker = {};
    FairbandPage.rows().forEach((r) => { byTicker[r.ticker] = r; });
    const words = { 'well-below': 'Well below', below: 'Below', near: 'Near', above: 'Above',
      'well-above': 'Well above' };
    let numbers = 0;
    const wrong = [];
    Array.from(document.querySelectorAll('#screen tbody tr')).forEach((tr) => {
      const r = byTicker[tr.querySelector('.fb-screen__company').textContent];
      const td = tr.children[at];
      const text = td.textContent;
      if (text === '—') {
        if (r.priceToValue != null && words[r.designation]) wrong.push(r.ticker + ' dash');
        return;
      }
      numbers += 1;
      if (!/^\d+\.\d\dx$/.test(text) || text !== r.priceToValue.toFixed(2) + 'x' ||
          td.getAttribute('title') !== words[r.designation] ||
          getComputedStyle(td).textAlign !== 'right') {
        wrong.push(r.ticker + ' ' + text + ' ' + td.getAttribute('title'));
      }
    });
    const sample = Array.from(document.querySelectorAll('#screen tbody tr'))
      .map((tr) => tr.children[at]).find((td) => /x$/.test(td.textContent));
    return { numbers, wrong: wrong.slice(0, 5), wrongs: wrong.length,
      head: th.textContent, headAlign: getComputedStyle(th).textAlign,
      sample: sample ? [sample.textContent, sample.getAttribute('title')] : null };
  });
  check(tag + ': Price vs value reads 0.85x, two decimals, right-aligned, its word on hover',
    ratio.numbers > 1000 && ratio.wrongs === 0 && ratio.headAlign === 'right', ratio);
  /* the filter by the word, on the live words */
  const wellBelow = '.fb-menu--filters label.fb-menu__row:has(span:text-is("Well below"))';
  await page.click('button:has-text("Filters ▾")');
  await page.click(wellBelow);
  await wait(300);
  const narrowed = await page.evaluate(() => {
    const byTicker = {};
    FairbandPage.rows().forEach((r) => { byTicker[r.ticker] = r; });
    const drawn = Array.from(document.querySelectorAll('#screen tbody tr'))
      .map((tr) => byTicker[tr.querySelector('.fb-screen__company').textContent].designation);
    return { drawn: drawn.length, words: Array.from(new Set(drawn)),
      want: FairbandPage.rows().filter((r) => r.designation === 'well-below').length };
  });
  await shot(page, tag + '-filter');
  check(tag + ': the Filters menu\'s PRICE VS VALUE narrows by the word',
    narrowed.drawn === narrowed.want && narrowed.drawn > 0 &&
    narrowed.words.length === 1 && narrowed.words[0] === 'well-below', narrowed);
  await page.click(wellBelow);
  await page.click('button:has-text("Filters ▾")');
  await wait(300);

  /* Refresh prices: gone while prices are live, back with live false, gone again */
  const buttons = () => page.evaluate(() => ({
    prices: document.querySelectorAll('button[aria-label="Refresh prices"]').length,
    all: document.querySelectorAll('button[aria-label="Refresh all"]').length,
    line: document.querySelector('#controls .app-status').textContent
  }));
  const live = await buttons();
  check(tag + ': no Refresh prices while prices are live, Refresh all stays',
    live.prices === 0 && live.all === 1, live);
  await shot(page, tag + '-header-live', { clip: { x: 0, y: 0, width, height: 120 } });
  m.live = false;
  await ask(page);
  const off = await buttons();
  check(tag + ': Refresh prices is back with live false, and the line names no prices\' time',
    off.prices === 1 && off.all === 1 && off.line.indexOf('prices ') !== 0, off);
  /* the rows read again once as live prices turn off: the record's prices, not the last laid */
  const reread = await page.waitForFunction((closes) => FairbandPage.rows()
    .every((r) => closes[r.ticker] == null || r.price === closes[r.ticker]), CLOSES,
  { timeout: 10000 }).then(() => true, () => false);
  await page.evaluate(() => new Promise((resolve) =>
    requestAnimationFrame(() => requestAnimationFrame(resolve))));
  const record = await page.evaluate((closes) => {
    const keys = Array.from(document.querySelectorAll('#screen thead th'))
      .map((th) => th.getAttribute('data-key'));
    const at = keys.indexOf('price');
    const drawn = Array.from(document.querySelectorAll('#screen tbody tr')).slice(0, 40);
    const wrong = drawn.map((tr) => {
      const t = tr.querySelector('.fb-screen__company').textContent;
      const shown = Number(tr.children[at].textContent.replace(/[^\d.]/g, ''));
      return closes[t] == null || Math.abs(shown - closes[t]) < 0.006 ? null : t + ' ' + shown;
    }).filter(Boolean);
    const live = FairbandPage.rows().filter((r) => closes[r.ticker] != null &&
      r.price !== closes[r.ticker]).length;
    return { drawn: drawn.length, wrong: wrong.slice(0, 5), live,
      refresh: document.querySelectorAll('button[aria-label="Refresh prices"]').length };
  }, CLOSES);
  check(tag + ': with live false the Screen shows the record\'s prices and the header has ' +
    'Refresh prices again', reread && record.drawn > 0 && record.wrong.length === 0 &&
    record.live === 0 && record.refresh === 1, record);
  await shot(page, tag + '-header-off', { clip: { x: 0, y: 0, width, height: 120 } });
  m.live = true;
  await ask(page);
  await wait(1600);

  /* a table sorted by Day keeps its order true after an update, ascending then descending */
  for (const direction of ['asc', 'desc']) {
    await page.click('#screen thead th[data-key="dayChange"]');
    await page.waitForFunction((d) => {
      const th = document.querySelector('#screen thead th[data-key="dayChange"]');
      return th.getAttribute('aria-sort') === (d === 'asc' ? 'ascending' : 'descending');
    }, direction);
    /* the server's rows of the new sort, at the records: the scratch store holds a stored quote
       for add_company.py's company alone, so almost none has a day's change until the next
       answer */
    await page.waitForFunction(() => FairbandPage.rows()
      .filter((r) => r.dayChange == null).length > 1000, null, { timeout: 10000 });
    for (let i = 0; i < 2; i++) {
      await ask(page);
      const order = await page.evaluate((down) => {
        const rows = FairbandPage.rows();
        const drawn = Array.from(document.querySelectorAll('#screen tbody tr'))
          .map((tr) => tr.querySelector('.fb-screen__company').textContent);
        let bad = null;
        for (let j = 1; j < rows.length && !bad; j++) {
          const a = rows[j - 1];
          const b = rows[j];
          const x = a.dayChange;
          const y = b.dayChange;
          const fine = x == null ? y == null && a.ticker < b.ticker
            : y == null ? true
              : x === y ? a.ticker < b.ticker
                : down ? x > y : x < y;
          if (!fine) bad = [a.ticker, x, b.ticker, y];
        }
        return { bad, same: drawn.join() === rows.map((r) => r.ticker).join(),
          figures: rows.filter((r) => r.dayChange != null).length,
          first: rows.slice(0, 3).map((r) => r.ticker + ' ' + r.dayChange) };
      }, direction === 'desc');
      check(tag + ': sorted by Day ' + direction + ', update ' + (i + 1) + ' leaves the order true',
        order.bad === null && order.same && order.figures > 1000, order);
    }
    await freeze(page);
    await shot(page, tag + '-sorted-day-' + direction);
    await thaw(page);
  }
  await page.click('#screen thead th[data-key="ticker"]');
  await wait(1500);
  await context.close();
  return tintShot;
}

/* ------------------------------------------------------------------ the saved list of columns */

/* A browser that saved its columns before the Day column existed gets it once, after Price; a
   reload gives no second; hidden from the Columns menu, it stays hidden after a reload. */
async function savedColumns(scheme, width) {
  const tag = scheme + '-' + width;
  const seed = () => {
    if (window.sessionStorage.getItem('look.seeded')) return;
    window.localStorage.setItem('fairband.columns',
      JSON.stringify(['ticker', 'name', 'price', 'designation', 'phase']));
    window.localStorage.removeItem('fairband.columns.day');
    window.sessionStorage.setItem('look.seeded', '1');
  };
  const { page, context } = await open(scheme, width, seed);
  await ready(page);
  const first = await heads(page);
  check(tag + ': a saved list gains Day once, right after Price',
    first.join() === 'ticker,name,price,dayChange,designation,phase', first);
  await shot(page, tag + '-saved-columns');
  await page.reload();
  await ready(page);
  const again = await heads(page);
  check(tag + ': a reload gives no second Day', again.join() === first.join(), again);
  await page.click('button:has-text("Columns ▾")');
  await page.click('.fb-menu label.fb-menu__row:has(span:text-is("Day"))');
  await page.click('button:has-text("Columns ▾")');
  await page.reload();
  await ready(page);
  const hidden = await heads(page);
  check(tag + ': hidden from the Columns menu, Day stays hidden after a reload',
    hidden.join() === 'ticker,name,price,designation,phase', hidden);
  await context.close();
}

/* ------------------------------------------------------------------ one company in full */

/* The drawer's meter head and the company page's: the live price and "0.95 × the reviewed value"
   with no chip; the company page's head with the prices' time, its hover, and the day's change in
   its move's colour; the Overview's forward P/E the row's. */
async function company(scheme, width) {
  const tag = scheme + '-' + width;
  const { page, m, context } = await open(scheme, width);
  await ready(page);
  const candidates = await page.evaluate(() => FairbandPage.rows()
    .filter((r) => r.reviewed != null && r.price > 0 && r.edges != null && r.peForward != null &&
      r.dayChange != null)
    .map((r) => r.ticker));
  let symbol = null;
  for (const t of candidates) {
    const overview = await fetch(BASE + '/api/companies/' + encodeURIComponent(t) + '/page/overview');
    if (overview.ok) { symbol = t; break; }
  }
  if (!symbol) {
    check(tag + ': a reviewed row whose page data the store holds (add_company.py)', false,
      candidates.length + ' reviewed rows');
    await context.close();
    return;
  }
  note(tag + ': the company opened is ' + symbol);

  const point = await page.evaluate((t) => {
    const keys = Array.from(document.querySelectorAll('#screen thead th'))
      .map((th) => th.getAttribute('data-key'));
    const tr = Array.from(document.querySelectorAll('#screen tbody tr'))
      .find((x) => x.querySelector('.fb-screen__company').textContent === t);
    tr.scrollIntoView({ block: 'center' });
    const r = tr.children[keys.indexOf('price')].getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }, symbol);
  await page.mouse.click(point.x, point.y);
  await page.waitForSelector('.app-drawer .fb-band__head');
  await page.waitForFunction(() => !document.querySelector('.app-drawer__body.is-loading'));
  await ask(page);
  const head = (scope) => page.evaluate(([scope, t]) => {
    const r = FairbandPage.shown(t);
    const h = document.querySelector(scope + ' .fb-band__head');
    if (!h) return null;
    const price = h.querySelector('.fb-band__price');
    const gap = h.querySelector('.fb-band__gap');
    return {
      price: price ? price.textContent : null,
      gap: gap ? gap.textContent : null,
      parts: h.children.length,
      chips: h.querySelectorAll('[class*="chip"]').length,
      want: [r.price.toFixed(2), (r.price / r.reviewed).toFixed(2) + ' × the reviewed value']
    };
  }, [scope, symbol]);
  const drawer = await head('.app-drawer');
  check(tag + ': the drawer\'s meter head shows the live price and the number in words, no chip',
    drawer && drawer.price.replace(/[^\d.]/g, '') === drawer.want[0] &&
    drawer.gap === drawer.want[1] && drawer.parts === 2 && drawer.chips === 0, drawer);
  await shot(page, tag + '-drawer');

  await page.evaluate((t) => { location.hash = '#company/' + encodeURIComponent(t); }, symbol);
  await page.waitForSelector('.app-company__quote p.figure-lg');
  await page.waitForSelector('#company .fb-band__head', { timeout: 15000 });
  await wait(800);
  await ask(page);
  const overview = await head('#company');
  check(tag + ': the Overview\'s meter head shows the live price and the number in words, no chip',
    overview && overview.price.replace(/[^\d.]/g, '') === overview.want[0] &&
    overview.gap === overview.want[1] && overview.parts === 2 && overview.chips === 0, overview);
  const top = await page.evaluate((t) => {
    const r = FairbandPage.shown(t);
    const price = document.querySelector('.app-company__quote p.figure-lg');
    const change = document.querySelector('.app-company__quote .app-company__change');
    const at = document.querySelector('.app-company__quote .app-company__at');
    const pe = Array.from(document.querySelectorAll('#company .app-kv__row'))
      .find((row) => row.querySelector('.app-kv__k').textContent === 'Forward P/E');
    const forward = Math.abs(r.peForward).toLocaleString('en-US',
      { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + 'x';
    return {
      price: price.textContent, want: r.price.toFixed(2),
      change: change ? change.textContent : null,
      tone: change ? change.className : null,
      colour: change ? getComputedStyle(change).color : null,
      dayChange: r.dayChange,
      at: at ? at.textContent : null, hover: at ? at.getAttribute('title') : null,
      forward: pe ? pe.querySelector('.app-kv__v').textContent : null,
      wantForward: (r.peForward < 0 ? '−' : '') + forward
    };
  }, symbol);
  const dir = Math.abs(top.dayChange) < 0.005 ? 'flat' : top.dayChange > 0 ? 'up' : 'down';
  check(tag + ': the company page\'s head shows the live price',
    top.price.replace(/[^\d.]/g, '') === top.want, top);
  check(tag + ': the head shows the prices\' time with its hover', top.at === clockOf(m.at) &&
    top.hover === BEHIND, [top.at, top.hover]);
  check(tag + ': the head\'s change is in its move\'s colour',
    top.tone.indexOf('fb-day--' + dir) !== -1 && (dir === 'flat' || top.colour === MOVE[scheme][dir]),
    [top.change, top.tone, top.colour]);
  check(tag + ': the Overview\'s forward P/E is the row\'s, at the live price',
    top.forward === top.wantForward, [top.forward, top.wantForward]);
  await shot(page, tag + '-company');
  const box = await page.evaluate(() => document.querySelector('.app-company__head')
    .getBoundingClientRect().toJSON());
  await shot(page, tag + '-company-head', { clip: { x: 0, y: Math.max(0, box.top - 8), width,
    height: box.height + 16 } });
  await context.close();
}

/* ------------------------------------------------------------------ the Settings block */

/* The block saves a tick of the switch and a number, each read back from the server; a number
   out of range is refused under its field, which shows what the server holds, and the sentence
   still stands 4 seconds on; Reset puts the default back. */
async function settings(scheme, width) {
  const tag = scheme + '-' + width;
  const { page, context } = await open(scheme, width);
  await ready(page, '#settings');
  await page.waitForSelector('section.app-automatic #automatic-price_seconds');
  const held = async () => (await (await fetch(BASE + '/api/schedule')).json()).fields
    .reduce((o, f) => Object.assign(o, { [f.name]: f.value }), {});
  const saved = (name, value) => page.waitForResponse((r) => r.url().endsWith('/api/schedule') &&
    r.request().method() === 'PUT' && JSON.parse(r.request().postData()).changes[name] === value);
  const row = (name) => page.evaluate((name) => {
    const r = document.querySelector('[data-automatic="' + name + '"]');
    const input = r.querySelector('input');
    const error = r.querySelector('.app-set__error');
    return { checked: input.checked, value: input.value, reset: !!r.querySelector('.app-set__reset'),
      error: error ? error.textContent : null };
  }, name);

  let done = saved('automatic', false);
  await page.locator('#automatic-automatic').click({ force: true });
  await done;
  await wait(300);
  const offRow = await row('automatic');
  const offFile = await held();
  check(tag + ': a tick off is saved', !offRow.checked && offRow.reset && offFile.automatic === false,
    [offRow, offFile]);
  await page.locator('section.app-automatic').screenshot({ path: path.join(OUT, tag + '-settings-off.png') });
  done = saved('automatic', true);
  await page.locator('#automatic-automatic').click({ force: true });
  await done;
  await wait(300);
  const onRow = await row('automatic');
  check(tag + ': a tick on is saved', onRow.checked && !onRow.reset &&
    (await held()).automatic === true, onRow);

  done = saved('price_seconds', 15);
  await page.fill('#automatic-price_seconds', '15');
  await page.press('#automatic-price_seconds', 'Enter');
  await done;
  await wait(300);
  const fifteen = await row('price_seconds');
  check(tag + ': a number is saved at Enter', fifteen.value === '15' && fifteen.reset &&
    (await held()).price_seconds === 15, fifteen);

  done = saved('price_seconds', 4);
  await page.fill('#automatic-price_seconds', '4');
  await page.press('#automatic-price_seconds', 'Tab');
  await done;
  await wait(300);
  const refused = await row('price_seconds');
  check(tag + ': a number out of range is refused under its field, which shows the server\'s',
    /^price_seconds: /.test(refused.error || '') && refused.value === '15' &&
    (await held()).price_seconds === 15, refused);
  await page.locator('section.app-automatic').screenshot({ path: path.join(OUT, tag + '-settings-refused.png') });
  await wait(4000);
  const later = await row('price_seconds');
  check(tag + ': the refusal still stands 4 seconds on', later.error === refused.error, later);

  done = saved('price_seconds', 10);
  await page.click('[data-automatic="price_seconds"] .app-set__reset');
  await done;
  await wait(300);
  const back = await row('price_seconds');
  check(tag + ': Reset puts the default back', back.value === '10' && !back.reset && !back.error &&
    (await held()).price_seconds === 10, back);
  await page.locator('section.app-automatic').screenshot({ path: path.join(OUT, tag + '-settings.png') });
  await context.close();
}

const PARTS = { screen, columns: savedColumns, company, settings };
const ONLY = process.env.LOOK_ONLY ? process.env.LOOK_ONLY.split(',') : Object.keys(PARTS);
for (const [scheme, width] of COMBOS) {
  for (const part of ONLY) await PARTS[part](scheme, width);
}
await browser.close();
console.log(failures.length ? 'FAIL ' + failures.length : 'ok');
process.exit(failures.length ? 1 : 0);
