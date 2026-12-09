// The portfolio's acceptance (../2026-12-09-portfolio-design.md, 16.2 to 16.5): the page of a
// running server driven in the cached Chromium, with the scrollbars shown and under the
// reduced-motion setting, at 1366 and 1920 px wide and in both themes. Each check prints
// `PASS name` or `FAIL name: why`; the run exits 1 on a failure. Throwaway code, not product code.
//
//   node accept.mjs <server URL> <shots folder> [<MCP start script>]
//
// The server runs `fairband serve --no-schedule` on a copy of the store with no transaction, and
// no keys file. Its writes go to that copy alone. The screenshots show real companies: the script
// refuses a shots folder inside the repository. The MCP tools are called through `uv run fairband
// mcp --port <the URL's port>` from the working tree, with no key in its environment, or through
// `uv run python <MCP start script>` where one is given.
//
// The script holds no data but the worked example of 8.4 (MSFT, its figures and its dates moved
// one year back, since the server refuses a date after today: 9 Dec 2025, 15 Jan 2026, 10 Feb
// 2026; no figure of 8.4 reads a date), the mockup's invented opening positions (build.py's
// HOLDINGS and CASH), and JPM, 8.6's own example of a ticker not on the Screen. Every price is
// read from the page or the route at run time.
//
// The checks build on one another, and run in this order. The writes run once, at 1366 light
// (the controller's ruling R20):
//   0 the store holds no transaction; leaves it so.
//   1 the worked example entered through the form, row by row; leaves its four rows in force.
//   4 the four rows reversed through the list, the sale first; leaves no row in force. It runs
//     here, before 2, because the example and the mockup's block cannot stand in one portfolio:
//     both hold MSFT and the cash.
//   2 the mockup's block of opening positions; leaves its fourteen rows (13 holdings and cash).
//   3 two refused blocks; leave the store as it was.
// Then in a page of each width and theme, with no write: 6 (the page), 8 (the one-line header),
// 5 (the live price, laid in the browser alone), 1 (the form and its confirmation in the window,
// cancelled), 3 (a block refused by the page) and 4 (the reversed rows' mark). From here on the
// store does not change: 6 (the two tools); 7 (the browser's storage, in a page of its own) and
// the reach of the Columns menu of the Screen, a watchlist and the portfolio at both sizes; 8 (the
// breakpoints); 9; and last, no script error in any page.
// Run it again on a new copy of the store: check 0 refuses a store that holds a transaction.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const [BASE_ARG, SHOTS, MCP_START] = process.argv.slice(2);
if (!BASE_ARG || !SHOTS) {
  console.log('usage: node accept.mjs <server URL> <shots folder> [<MCP start script>]');
  process.exit(2);
}
const BASE = BASE_ARG.replace(/\/+$/, '');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const SHOTS_AT = path.resolve(SHOTS);
if (SHOTS_AT === ROOT || SHOTS_AT.startsWith(ROOT + path.sep)) {
  console.log(`FAIL shots: ${SHOTS_AT} is inside the repository. The screenshots show real ` +
    'companies and their figures: give a folder outside it.');
  process.exit(2);
}
fs.mkdirSync(SHOTS, { recursive: true });

// The worked example of 8.4, its dates one year back.
const EX = { ticker: 'MSFT', open: '2025-12-09', buy: '2026-01-15', sell: '2026-02-10' };
// The mockup's opening positions (build.py): ticker, shares, average cost; and its cash.
const HOLDINGS = [
  ['MSFT', 120, 302.40], ['NVDA', 420, 96.15], ['GOOG', 180, 151.20], ['ASML', 30, 1012.00],
  ['TSM', 110, 188.75], ['META', 50, 498.30], ['AMZN', 120, 176.90], ['V', 60, 271.55],
  ['AZN', 110, 149.80], ['OMC', 180, 88.40], ['RELX', 300, 46.10], ['NVO', 250, 62.35],
  ['BA', 45, 204.60],
];
const CASH = 24500.00;
const OFF_SCREEN = 'JPM';
// The seven columns of the portfolio (10.3), by key and head.
const SEVEN = { shares: 'Shares', cost: 'Avg cost', costBasis: 'Cost basis',
  marketValue: 'Market value', gainValue: 'Gain', gain: 'Gain %', weight: 'Weight' };
// The portfolio's default columns (10.3), by key, in their order.
const FOURTEEN = ['ticker', 'name', 'shares', 'cost', 'price', 'dayChange', 'costBasis',
  'marketValue', 'gainValue', 'gain', 'weight', 'fairValue', 'designation', 'agentStance'];
// A transaction's kind as the list names it (11.2).
const KINDS = { opening: 'Opening', buy: 'Buy', sell: 'Sell', dividend: 'Dividend',
  deposit: 'Deposit', withdrawal: 'Withdrawal' };
// A block whose second line has two parts: the page's own refusal (check 3), sent nowhere.
const TWO_PARTS = 'GOOG, 10, 150.00\nAMZN 5';
const TWO_PARTS_SAYS = 'Not recorded: line 2: a line is a ticker, its shares and its average cost.';
const LOOKS = [[1366, 'light'], [1366, 'dark'], [1920, 'light'], [1920, 'dark']];
const STEP_MS = 30000;
const RUN_MS = 20 * 60 * 1000;

let stage = 'the start';
let failed = 0;
const errors = [];
const started = Date.now();
const stop = setTimeout(() => {
  console.log(`FAIL run: the run passed 20 minutes at ${stage}`);
  process.exit(1);
}, RUN_MS);

// ------------------------------------------------------------------ the browser

const require = createRequire(import.meta.url);
const npx = path.join(os.homedir(), '.npm/_npx');
const core = fs.readdirSync(npx).map((d) => path.join(npx, d, 'node_modules/playwright-core'))
  .filter((p) => fs.existsSync(p))[0];
const { chromium } = require(core);
const cache = path.join(os.homedir(), '.cache/ms-playwright');
const build = fs.readdirSync(cache).filter((d) => /^chromium-\d+$/.test(d)).sort().pop();
const browser = await chromium.launch({
  executablePath: path.join(cache, build, 'chrome-linux64/chrome'),
  args: ['--no-sandbox'], ignoreDefaultArgs: ['--hide-scrollbars'],
});

// The live prices' answer the browser's own route gives: none until check 5 sets one.
const NO_PRICES = { live: false, at: null, day: null, interval: 3600, prices: {} };

// A refusal check 3 asks for: the one answer of 400 that is no error.
let refusals = 0;

// A page at `width` in `theme` on `hash`, in a context of its own: every request but a GET and
// the portfolio's two writes stopped, and counted as an error; /api/prices answered here
// (quote.answer); the page's POSTs counted (sent.posts); the script errors, the console's errors
// but a failed load's, and every answer of 400 or above but the refusals asked for, gathered.
async function open(width, theme, hash, name) {
  const context = await browser.newContext({
    viewport: { width, height: width > 1500 ? 1080 : 768 }, colorScheme: theme,
    reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  page.setDefaultTimeout(STEP_MS);
  page.setDefaultNavigationTimeout(60000);
  const quote = { answer: NO_PRICES };
  const sent = { posts: 0 };
  page.on('request', (r) => { if (r.method() === 'POST') sent.posts++; });
  page.on('pageerror', (e) => errors.push(`${name}: ${String(e)}`));
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) {
      errors.push(`${name}: ${m.text()}`);
    }
  });
  page.on('response', (r) => {
    if (r.status() < 400) return;
    if (r.status() === 400 && refusals > 0) { refusals--; return; }
    errors.push(`${name}: ${r.request().method()} ${new URL(r.url()).pathname} answered ` +
      r.status());
  });
  await page.route('**/*', (route) => {
    const req = route.request();
    const where = new URL(req.url()).pathname;
    if (where === '/api/prices') {
      return route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify(quote.answer) });
    }
    const write = where === '/api/portfolio/transactions' ||
      /^\/api\/portfolio\/transactions\/\d+\/reversal$/.test(where);
    if (req.method() !== 'GET' && !(req.method() === 'POST' && write)) {
      errors.push(`${name}: the page asked ${req.method()} ${where}, which was stopped`);
      return route.abort();
    }
    return route.continue();
  });
  await page.goto(BASE + '/' + hash);
  await page.waitForFunction(() => window.FairbandPage && FairbandPage.rows() != null, null,
    { timeout: 60000 });
  return { page, context, quote, sent };
}

const settle = (page) => page.evaluate(() => new Promise((done) =>
  requestAnimationFrame(() => requestAnimationFrame(() => done()))));

async function shot(page, name) {
  await page.screenshot({ path: path.join(SHOTS, name + '.png') });
}

// `fn` waited for in the page, else an error that says what did not come.
async function until(page, fn, arg, what, ms = STEP_MS) {
  try {
    await page.waitForFunction(fn, arg, { timeout: ms });
  } catch (e) {
    throw new Error(`${what} did not come within ${ms / 1000} s`);
  }
}

// ------------------------------------------------------------------ the checks

async function check(name, fn) {
  stage = name;
  try {
    const said = await fn();
    console.log(`PASS ${name}${said ? ': ' + said : ''}`);
  } catch (e) {
    failed++;
    console.log(`FAIL ${name}: ${e.message}`);
  }
}

// The differences between what a page shows and what it should, gathered, then thrown as one.
function expect() {
  const wrong = [];
  return {
    same(what, got, want) {
      if (got === want) return;
      wrong.push(`${what} reads ${JSON.stringify(got)}, not ${JSON.stringify(want)}`);
    },
    ok(what, holds) { if (!holds) wrong.push(what); },
    end() { if (wrong.length) throw new Error(wrong.join('; ')); },
  };
}

// ------------------------------------------------------------------ the formats (10.2, 10.3, 11.2)

const MINUS = '−';
const group = (text) => String(text).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
function whole(v) {
  const n = Math.round(Math.abs(v));
  return (v < 0 && n !== 0 ? MINUS + '$' : '$') + group(n);
}
function signedWhole(v) {
  const n = Math.round(Math.abs(v));
  return (n === 0 ? '$' : v > 0 ? '+$' : MINUS + '$') + group(n);
}
function pct(v) {
  const s = (v * 100).toFixed(1);
  return (/^-0?\.?0*$/.test(s) ? s.slice(1) : s.replace(/^-/, MINUS)) + '%';
}
function signedPct(v) {
  const s = Math.abs(v * 100).toFixed(1);
  return (s === '0.0' ? '' : v > 0 ? '+' : MINUS) + s + '%';
}
const money = (v) => (v < 0 ? MINUS + '$' : '$') + Math.abs(v).toFixed(2);
function shares(v) {
  if (v == null) return '—';
  const s = Math.abs(v).toFixed(6).replace(/\.?0+$/, '');
  const [i, f] = s.split('.');
  return (v < 0 && s !== '0' ? MINUS : '') + group(i) + (f ? '.' + f : '');
}
// The list's money (11.2): an effect on cash or a realised gain signed with its cents; a price or
// a fee as entered, its cents and up to four decimals; an em dash for none.
function cents(v) {
  if (v == null) return '—';
  const [i, f] = Math.abs(v).toFixed(2).split('.');
  return (i + f === '000' ? '$' : v > 0 ? '+$' : MINUS + '$') + group(i) + '.' + f;
}
function entered(v) {
  if (v == null) return '—';
  const [i, f] = Math.abs(v).toFixed(4).replace(/(\.\d{2}\d*?)0+$/, '$1').split('.');
  return (v < 0 ? MINUS + '$' : '$') + group(i) + '.' + f;
}
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov',
  'Dec'];
function readable(iso) {
  const [y, m, d] = iso.split('-').map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
}
const pad = (n) => String(n).padStart(2, '0');
const now = new Date();
const TODAY = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
const round = (v, dp) => Math.round(v * 10 ** dp) / 10 ** dp;
// A figure as a cell shows it, read back as a number: its sign, digits and point alone.
const number = (text) => Number(String(text).replace(MINUS, '-').replace(/[^\d.-]/g, ''));

// ------------------------------------------------------------------ the server

async function get(where) {
  const r = await fetch(BASE + where, { headers: { 'X-Fairband-Request': '1' },
    signal: AbortSignal.timeout(60000) });
  if (!r.ok) throw new Error(`GET ${where} answered ${r.status}`);
  return r.json();
}

// ------------------------------------------------------------------ the page

// What the portfolio's view shows: the head's six figures by label, or its sentence; the strip's
// parts; the table's column keys, its rows by ticker with each cell by key, and its count; the
// list's lines with their cells; the tab selected.
function view(page) {
  return page.evaluate(() => {
    const text = (el) => el ? el.textContent.replace(/\s+/g, ' ').trim() : null;
    const facts = {};
    for (const f of document.querySelectorAll('#portfolio .app-pf__fact')) {
      const dd = f.querySelector('dd');
      const sub = dd.querySelector('.app-pf__sub');
      facts[text(f.querySelector('dt'))] = {
        figure: dd.firstChild ? dd.firstChild.textContent.trim() : '',
        sub: sub ? text(sub) : null,
      };
    }
    const keys = [...document.querySelectorAll('#screen thead th')].map((t) => t.dataset.key);
    const rows = {};
    const order = [];
    for (const tr of document.querySelectorAll('#screen tbody tr')) {
      const link = tr.querySelector('td.fb-screen__ticker a');
      const ticker = link ? text(link) : text(tr.cells[0]);
      const cells = {};
      [...tr.cells].forEach((td, i) => { cells[keys[i]] = text(td); });
      rows[ticker] = { cells, pointed: tr.classList.contains('is-pointed') };
      order.push(ticker);
    }
    const bar = document.querySelector('#screen .fb-screen__bar');
    const counted = bar ? /([\d,]+) rows?/.exec(bar.innerText) : null;
    const strip = [...document.querySelectorAll('#portfolio .app-pf-strip > div')].map((d) => ({
      text: text(d), title: d.title, grow: parseFloat(d.style.flexGrow),
      loss: d.classList.contains('app-pf-seg--loss'),
      cash: d.classList.contains('app-pf-seg--cash'),
      dim: d.classList.contains('is-dim'),
    }));
    const lines = [...document.querySelectorAll('#portfolio .app-pf__list tbody tr')].map((tr) => ({
      id: tr.dataset.id ? Number(tr.dataset.id) : null,
      cells: [...tr.cells].map(text),
      reversed: tr.classList.contains('app-pf__reversed'),
      button: !!tr.querySelector('.app-pf__reverse'),
    }));
    const tab = document.querySelector('#portfolio .app-pf__tab[aria-selected="true"]');
    return {
      sentence: text(document.querySelector('#portfolio .app-pf > p')),
      facts, keys, rows, order, count: counted ? Number(counted[1].replace(/,/g, '')) : null,
      strip, lines, listNote: text(document.querySelector('#portfolio .app-pf__list p')),
      tab: text(tab), hash: location.hash,
    };
  });
}

// The tab `name` opened, and the reads it starts landed; nothing where it is open already, after
// a write whose answer the view keeps.
async function tab(page, name) {
  const open = await page.$eval('#portfolio .app-pf__tab[aria-selected="true"]',
    (t) => t.textContent);
  if (open === name) {
    await settle(page);
    return;
  }
  const reads = [page.waitForResponse((r) => new URL(r.url()).pathname === '/api/portfolio',
    { timeout: 60000 })];
  if (name === 'Transactions') {
    reads.push(page.waitForResponse((r) =>
      new URL(r.url()).pathname === '/api/portfolio/transactions', { timeout: 60000 }));
  }
  await Promise.all([...reads, page.locator('#portfolio .app-pf__tab', { hasText: name }).click()]);
  await settle(page);
  await page.waitForTimeout(150);
}

// A transaction recorded through the form: the head's button, the kind, each field typed, the
// form's screenshot, Continue, the confirmation's payload and its screenshot, Confirm, and the
// write's answer. Gives the kind and the date the form opened on, the date sent, the payload's
// pairs and the answer.
async function record(page, kind, fields, name) {
  await page.click('#portfolio .app-pf__record');
  await page.waitForSelector('.app-pf-form');
  const opened = await page.$eval('#app-pf-form-kind', (s) => s.value);
  const dated = await page.$eval('#app-pf-form-date', (i) => i.value);
  if (opened !== kind) await page.selectOption('#app-pf-form-kind', kind);
  for (const [field, value] of Object.entries(fields)) {
    await page.fill('#app-pf-form-' + field, value);
  }
  const date = await page.$eval('#app-pf-form-date', (i) => i.value);
  await shot(page, name + '-form');
  await page.click('.app-pf-form__foot .fb-btn--primary');
  await page.waitForSelector('.app-pf-form__confirm');
  const payload = await page.$$eval('.app-pf-form__confirm .fb-payload dt', (dts) =>
    dts.map((dt) => [dt.textContent, dt.nextElementSibling.textContent]));
  await shot(page, name + '-confirm');
  const [answer] = await Promise.all([
    page.waitForResponse((r) => r.request().method() === 'POST' &&
      new URL(r.url()).pathname === '/api/portfolio/transactions', { timeout: 60000 }),
    page.click('.app-dialog .fb-dlg .fb-btn--primary'),
  ]);
  if (answer.status() !== 200) {
    throw new Error(`the write answered ${answer.status()}: ${await answer.text()}`);
  }
  await page.waitForSelector('.app-dialog', { state: 'detached' });
  await settle(page);
  await page.waitForTimeout(150);
  return { opened, dated, payload, date, answer: await answer.json() };
}

// Row `id` reversed through the list's Reverse and its dialog; the list read again.
async function reverse(page, id, name) {
  await page.click(`#portfolio .app-pf__list tr[data-id="${id}"] .app-pf__reverse`);
  await page.waitForSelector('.app-dialog .fb-dlg');
  await shot(page, name + '-confirm');
  const [answer] = await Promise.all([
    page.waitForResponse((r) => r.request().method() === 'POST' &&
      new URL(r.url()).pathname.endsWith('/reversal'), { timeout: 60000 }),
    page.click('.app-dialog .fb-dlg .fb-btn--primary'),
  ]);
  if (answer.status() !== 200) {
    throw new Error(`the reversal answered ${answer.status()}: ${await answer.text()}`);
  }
  await page.waitForSelector('.app-dialog', { state: 'detached' });
  await until(page, (id) => {
    const tr = document.querySelector(`#portfolio .app-pf__list tr[data-id="${id}"]`);
    return tr && tr.classList.contains('app-pf__reversed');
  }, id, `the list's mark on row ${id}`, 60000);
  await settle(page);
}

// What the page should show for `book`, an answer of /api/portfolio, at its stored prices: the
// head's figures, each holding's cells, the table's order (Weight, largest first, ties by
// ticker), the count and the strip's parts (10.4). `price` gives a holding's price where it is
// not the book's (a live one).
function shown(book, price = {}) {
  const held = book.holdings.map((x) => {
    const p = price[x.ticker] ?? x.price;
    return { ...x, price: p, marketValue: x.shares * p };
  });
  const cash = book.totals.cash;
  const holdings = held.reduce((s, x) => s + x.marketValue, 0);
  const total = holdings + cash;
  const basis = held.reduce((s, x) => s + x.costBasis, 0);
  for (const x of held) {
    x.gainValue = x.marketValue - x.costBasis;
    x.gain = x.costBasis > 0 ? x.gainValue / x.costBasis : null;
    x.weight = total > 0 ? x.marketValue / total : null;
  }
  const share = (v) => (total > 0 ? pct(v / total) : null);
  const t = book.totals;
  const day = Object.keys(price).length ? null : t;
  const facts = {
    'Total value': { figure: whole(total), sub: null },
    Holdings: { figure: whole(holdings), sub: share(holdings) },
    Cash: { figure: whole(cash), sub: share(cash) },
    'Cost basis': { figure: whole(basis), sub: null },
    Gain: { figure: signedWhole(holdings - basis),
      sub: basis > 0 ? signedPct((holdings - basis) / basis) : null },
  };
  if (day) {
    const d = day.day == null ? null : Math.abs(day.day * 100).toFixed(2);
    const flat = d == null ? Math.round(Math.abs(day.dayValue)) === 0 : d === '0.00';
    facts.Day = { figure: signedWhole(day.dayValue),
      sub: d == null ? null : (flat ? '' : day.day > 0 ? '+' : MINUS) + d + '%' };
  }
  const rows = {};
  for (const x of held) {
    rows[x.ticker] = {
      shares: shares(x.shares), cost: money(x.cost), costBasis: whole(x.costBasis),
      marketValue: whole(x.marketValue), gainValue: signedWhole(x.gainValue),
      gain: x.gain == null ? '—' : signedPct(x.gain),
      weight: x.weight == null ? '—' : pct(x.weight),
      price: x.price,
    };
  }
  const order = held.filter((x) => !x.offScreen)
    .sort((a, b) => b.weight - a.weight || (a.ticker < b.ticker ? -1 : 1))
    .concat(held.filter((x) => x.offScreen).sort((a, b) => (a.ticker < b.ticker ? -1 : 1)))
    .map((x) => x.ticker);
  const base = cash > 0 ? total : holdings;
  const label = (name, s) => (s >= 0.055 ? name + pct(s) : s >= 0.03 ? name : '');
  const strip = held.filter((x) => x.marketValue > 0)
    .sort((a, b) => b.marketValue - a.marketValue || (a.ticker < b.ticker ? -1 : 1))
    .map((x) => {
      const s = x.marketValue / base;
      return { id: x.ticker, share: s, text: label(x.ticker, s), loss: x.gainValue < 0,
        title: `${x.ticker}: ${whole(x.marketValue)}, ${pct(s)} of the portfolio, gain ` +
          signedPct(x.gain) };
    });
  if (strip.length && cash > 0) {
    strip.push({ id: 'cash', share: cash / base, text: label('Cash', cash / base), loss: false,
      title: `Cash: ${whole(cash)}, ${pct(cash / base)} of the portfolio` });
  }
  return { facts, rows, order, count: held.length, strip, held, total };
}

// Every difference between `seen`, a view of the Holdings tab, and `want`, what shown() gives.
function against(e, seen, want, where) {
  for (const [label, f] of Object.entries(want.facts)) {
    const got = seen.facts[label] || {};
    e.same(`${where} head ${label}`, got.figure, f.figure);
    e.same(`${where} head ${label}'s share`, got.sub, f.sub);
  }
  e.same(`${where} count`, seen.count, want.count);
  e.same(`${where} columns`, seen.keys.join(' '), FOURTEEN.join(' '));
  e.same(`${where} order`, seen.order.join(' '), want.order.join(' '));
  for (const [ticker, cells] of Object.entries(want.rows)) {
    const row = seen.rows[ticker];
    if (!row) { e.ok(`${where} has no row ${ticker}`, false); continue; }
    for (const key of Object.keys(SEVEN)) {
      e.same(`${where} ${ticker} ${SEVEN[key]}`, row.cells[key], cells[key]);
    }
    e.same(`${where} ${ticker} Price`, round(number(row.cells.price), 2), round(cells.price, 2));
  }
  e.same(`${where} strip's parts`, seen.strip.length, want.strip.length);
  want.strip.forEach((p, i) => {
    const got = seen.strip[i] || {};
    e.same(`${where} strip part ${i + 1}'s hover`, got.title, p.title);
    e.same(`${where} strip part ${i + 1}'s words`, (got.text || '').replace(/\s/g, ''), p.text);
    e.same(`${where} strip part ${i + 1}'s colour of a loss`, got.loss, p.loss);
    e.ok(`${where} strip part ${i + 1}'s width ${got.grow} is not its share ${p.share}`,
      near(got.grow, p.share));
  });
}

// A part's width, its flex as the browser keeps it, six figures, against its share.
const near = (grow, share) => Math.abs(grow - share) <= 1e-5 * share;

// ================================================================== the run

console.log(`accept.mjs on ${BASE}, today ${TODAY}, shots in ${SHOTS}`);

await check('0 the store starts with no transaction', async () => {
  const book = await get('/api/portfolio');
  const list = await get('/api/portfolio/transactions');
  if (book.transactions !== 0 || list.lines.length !== 0) {
    throw new Error(`it holds ${list.lines.length} lines: run on a new copy of the store`);
  }
});
if (failed) {
  await browser.close();
  process.exit(1);
}

const A = await open(1366, 'light', '#portfolio', 'entry');
const pageA = A.page;
await until(pageA, () => !!document.querySelector('#portfolio .app-pf'), null, 'the head');
await shot(pageA, '1-0-empty-1366-light');

// After each row: the head and the table on the Holdings tab, the list on the Transactions tab,
// and the route; ends on the Transactions tab.
async function both(page) {
  await tab(page, 'Holdings');
  const holdings = await view(page);
  await tab(page, 'Transactions');
  const list = await view(page);
  return { holdings, list, book: await get('/api/portfolio'),
    lines: (await get('/api/portfolio/transactions')).lines };
}

// The head's Cash and Cost basis, and MSFT's Shares, Avg cost and Cost basis cells, against 8.4.
function example(e, seen, want, book, where) {
  e.same(`${where}: head Cash`, seen.holdings.facts.Cash?.figure, want.cash);
  e.same(`${where}: head Cost basis`, seen.holdings.facts['Cost basis']?.figure, want.basis);
  e.same(`${where}: route cash`, round(book.totals.cash, 2), want.cashN);
  const held = book.holdings.find((x) => x.ticker === EX.ticker);
  if (want.shares == null) {
    e.same(`${where}: rows in the table`, Object.keys(seen.holdings.rows).length, 0);
    e.same(`${where}: holdings in the route`, book.holdings.length, 0);
    e.same(`${where}: the strip's parts`, seen.holdings.strip.length, 0);
    return;
  }
  const row = seen.holdings.rows[EX.ticker];
  if (!row || !held) {
    e.ok(`${where}: no ${EX.ticker} row on the page or in the route`, false);
    return;
  }
  e.same(`${where}: Shares`, row.cells.shares, want.shares);
  e.same(`${where}: Avg cost`, row.cells.cost, want.cost);
  e.same(`${where}: Cost basis`, row.cells.costBasis, want.basis);
  e.same(`${where}: route shares`, held.shares, Number(want.shares));
  e.same(`${where}: route cost basis`, round(held.costBasis, 2), want.basisN);
  e.same(`${where}: route average cost`, round(held.cost, 4), want.costN);
  e.same(`${where}: head Holdings`, seen.holdings.facts.Holdings?.figure,
    whole(held.shares * held.price));
  e.same(`${where}: head Total value`, seen.holdings.facts['Total value']?.figure,
    whole(held.shares * held.price + want.cashN));
}

// The list's line of row `id`: its cells from Date to Realised gain.
function lineOf(seen, id) {
  const line = seen.list.lines.find((l) => l.id === id);
  return line ? line.cells.slice(0, 8).join(' | ') : null;
}

const ids = {};
let screenRows = null;
await check('1 the worked example of 8.4 entered through the form, row by row', async () => {
  const e = expect();
  e.same('the empty head', (await view(pageA)).sentence,
    'No transaction yet. Record your opening positions to start.');
  // Row 1: the opening cash.
  let done = await record(pageA, 'opening', { cash: '24,500.00', date: EX.open }, '1-1-cash');
  const dates = [done.dated];
  const kinds = [done.opened];
  e.same('the date sent', done.date, EX.open);
  e.same('the payload of the cash', JSON.stringify(done.payload),
    JSON.stringify([['date', EX.open], ['cash', '24500.00']]));
  const focus = await pageA.evaluate(() => document.activeElement &&
    document.activeElement.classList.contains('app-pf__record'));
  await shot(pageA, '1-1-cash-head');
  let seen = await both(pageA);
  ids.cash = done.answer.rows[0].id;
  example(e, seen, { cash: '$24,500', basis: '$0', cashN: 24500 }, seen.book, 'row 1');
  e.same('row 1 in the list', lineOf(seen, ids.cash),
    `${readable(EX.open)} | Opening | — | — | — | — | +$24,500.00 | —`);
  // Row 2: the opening position of MSFT.
  done = await record(pageA, 'opening', { holdings: `${EX.ticker}, 120, 302.40`, date: EX.open },
    '1-2-msft');
  dates.push(done.dated);
  kinds.push(done.opened);
  e.same('the payload of MSFT\'s opening', JSON.stringify(done.payload),
    JSON.stringify([['date', EX.open], ['line 1', `${EX.ticker} 120 at 302.40`]]));
  seen = await both(pageA);
  ids.msft = done.answer.rows[0].id;
  example(e, seen, { cash: '$24,500', cashN: 24500, shares: '120', cost: '$302.40',
    costN: 302.4, basis: '$36,288', basisN: 36288 }, seen.book, 'row 2');
  e.same('row 2 in the list', lineOf(seen, ids.msft),
    `${readable(EX.open)} | Opening | ${EX.ticker} | 120 | $302.40 | — | — | —`);
  // Row 3: the buy.
  done = await record(pageA, 'buy', { ticker: EX.ticker, shares: '30', price: '480.00',
    fee: '1.00', date: EX.buy }, '1-3-buy');
  dates.push(done.dated);
  kinds.push(done.opened);
  e.same('the payload of the buy', JSON.stringify(done.payload), JSON.stringify([['kind', 'buy'],
    ['ticker', EX.ticker], ['shares', '30'], ['price', '480.00'], ['fee', '1.00'],
    ['date', EX.buy]]));
  seen = await both(pageA);
  ids.buy = done.answer.rows[0].id;
  example(e, seen, { cash: '$10,099', cashN: 10099, shares: '150', cost: '$337.93',
    costN: 337.9267, basis: '$50,689', basisN: 50689 }, seen.book, 'row 3');
  e.same('row 3 in the list', lineOf(seen, ids.buy),
    `${readable(EX.buy)} | Buy | ${EX.ticker} | 30 | $480.00 | $1.00 | −$14,401.00 | —`);
  // Row 4: the sale.
  done = await record(pageA, 'sell', { ticker: EX.ticker, shares: '50', price: '500.00',
    fee: '1.00', date: EX.sell }, '1-4-sell');
  dates.push(done.dated);
  kinds.push(done.opened);
  e.same('the payload of the sale', JSON.stringify(done.payload), JSON.stringify([
    ['kind', 'sell'], ['ticker', EX.ticker], ['shares', '50'], ['price', '500.00'],
    ['fee', '1.00'], ['date', EX.sell]]));
  e.ok(`the form opened on ${dates.join(', ')}, not on today's date each time`,
    dates.every((d) => d === TODAY));
  e.same('the kind the form opened on, row by row', kinds.join(' '), 'opening buy buy buy');
  seen = await both(pageA);
  ids.sell = done.answer.rows[0].id;
  example(e, seen, { cash: '$35,098', cashN: 35098, shares: '100', cost: '$337.93',
    costN: 337.9267, basis: '$33,793', basisN: 33792.67 }, seen.book, 'row 4');
  e.same('row 4 in the list', lineOf(seen, ids.sell),
    `${readable(EX.sell)} | Sell | ${EX.ticker} | 50 | $500.00 | $1.00 | +$24,999.00 | +$8,102.67`);
  const sale = seen.lines.find((l) => l.id === ids.sell);
  e.same('the route\'s realised gain', round(sale.realised, 2), 8102.67);
  e.same('the route\'s realised gains', round(seen.book.totals.realised, 2), 8102.67);
  e.same('the list\'s lines', seen.list.lines.length, 4);
  e.same('the list\'s order, newest first', seen.list.lines.map((l) => l.id).join(' '),
    [ids.sell, ids.buy, ids.msft, ids.cash].join(' '));
  await shot(pageA, '1-4-list');
  await tab(pageA, 'Holdings');
  await shot(pageA, '1-4-holdings');
  await tab(pageA, 'Transactions');
  // 8.4's last row is a split, which only a split the store holds can stand in for. A split of
  // MSFT dated after the first row would change the shares of rows 2 to 4, which the checks
  // above would show; so the list must hold none, and the split's row is the tests' alone.
  e.same('the split lines in the list', seen.lines.filter((l) => l.kind === 'split').length, 0);
  e.end();
  const said = `the list holds no split of ${EX.ticker} after ${readable(EX.open)}, so the ` +
    'split\'s row of 8.4 is not checked here (the tests pin it)';
  if (!focus) throw new Error('every figure holds, but after the first write the focus is not on '
    + 'the head\'s Record a transaction');
  return `cash $35,098, cost basis $33,793 (route 33,792.67), 100 shares at $337.93 (route ` +
    `337.9267), realised +$8,102.67; the focus stood on Record a transaction after the first ` +
    `write; ${said}`;
});

await check('4 a reversal takes its row out of the head, the table and the strip, and the list '
  + 'marks it', async () => {
  const e = expect();
  if (!ids.sell) throw new Error('check 1 left no row to reverse');
  const on = readable(TODAY);
  const steps = [
    ['sale', ids.sell, { cash: '$10,099', cashN: 10099, shares: '150', cost: '$337.93',
      costN: 337.9267, basis: '$50,689', basisN: 50689 }],
    ['buy', ids.buy, { cash: '$24,500', cashN: 24500, shares: '120', cost: '$302.40',
      costN: 302.4, basis: '$36,288', basisN: 36288 }],
    ['opening of MSFT', ids.msft, { cash: '$24,500', cashN: 24500, basis: '$0' }],
  ];
  for (const [name, id, want] of steps) {
    await reverse(pageA, id, `4-${name.split(' ')[0]}`);
    const seen = await both(pageA);
    example(e, seen, want, seen.book, `after the ${name}'s reversal`);
    const line = seen.list.lines.find((l) => l.id === id);
    e.ok(`the ${name}'s line is not marked reversed ${on} with no button`, line &&
      line.reversed && !line.button && line.cells[9] === 'reversed ' + on);
    if (want.shares) {
      const held = seen.book.holdings[0];
      const s = held.marketValue / (held.marketValue + seen.book.totals.cash);
      const part = seen.holdings.strip.find((p) => p.title.startsWith(EX.ticker + ':'));
      e.ok(`after the ${name}'s reversal the strip's ${EX.ticker} part is not ${pct(s)}`,
        part && near(part.grow, s));
      e.same(`after the ${name}'s reversal the strip's parts, ${EX.ticker} and cash`,
        seen.holdings.strip.length, 2);
    }
  }
  await shot(pageA, '4-list');
  await reverse(pageA, ids.cash, '4-cash');
  const seen = await both(pageA);
  e.same('the head with every row reversed', seen.list.sentence,
    'No transaction yet. Record your opening positions to start.');
  e.same('the route\'s count of rows in force', seen.book.transactions, 0);
  e.same('the list\'s lines', seen.list.lines.length, 4);
  e.ok('a line of the list is not marked reversed', seen.list.lines.every((l) => l.reversed));
  await shot(pageA, '4-all-reversed');
  e.end();
  return `four reversals, the sale first; the strip had 2 parts (MSFT and cash) after the ` +
    `first two and none after MSFT's opening; each line reads "reversed ${on}" with no button`;
});

await check('2 the mockup\'s opening positions entered as one block', async () => {
  const e = expect();
  await tab(pageA, 'Holdings');
  // As a spreadsheet gives it: a head line, then a holding a line in three cells.
  const block = ['Ticker\tShares\tAverage cost'].concat(HOLDINGS.map(([t, n, c]) =>
    `${t}\t${n}\t${group(c.toFixed(2))}`)).join('\n');
  const done = await record(pageA, 'opening', { holdings: block, cash: '$24,500' }, '2-block');
  e.same('the form\'s date', done.date, TODAY);
  // Every row reversed (check 4), no transaction stands: the form opens on Opening again.
  e.same('the kind the form opened on, no row in force', done.opened, 'opening');
  // The head line is the block's line 1: the holdings are its lines 2 to 14.
  const pairs = [['date', TODAY], ['cash', '24500']].concat(HOLDINGS.map(([t, n, c], i) =>
    [`line ${i + 2}`, `${t} ${n} at ${c.toFixed(2)}`]));
  e.same('the confirmation\'s pairs', JSON.stringify(done.payload), JSON.stringify(pairs));
  e.same('the rows written', done.answer.rows.length, HOLDINGS.length + 1);
  await until(pageA, (n) => document.querySelectorAll('#screen tbody tr').length === n,
    HOLDINGS.length, 'the thirteen rows');
  await settle(pageA);
  const seen = await view(pageA);
  const book = await get('/api/portfolio');
  e.same('the table\'s rows', Object.keys(seen.rows).length, HOLDINGS.length);
  e.same('the bar\'s count', seen.count, HOLDINGS.length);
  e.same('the head\'s Cash', seen.facts.Cash?.figure, '$24,500');
  e.same('the head\'s Cost basis', seen.facts['Cost basis']?.figure, '$288,460');
  e.same('the route\'s cash', book.totals.cash, CASH);
  e.same('the route\'s count of rows in force', book.transactions, HOLDINGS.length + 1);
  e.same('the table\'s columns', seen.keys.join(' '), 'ticker name shares cost price dayChange ' +
    'costBasis marketValue gainValue gain weight fairValue designation agentStance');
  for (const [ticker, n, c] of HOLDINGS) {
    const row = seen.rows[ticker];
    const held = book.holdings.find((x) => x.ticker === ticker);
    if (!row || !held) { e.ok(`no row ${ticker}`, false); continue; }
    e.same(`${ticker} Shares`, row.cells.shares, shares(n));
    e.same(`${ticker} Avg cost`, row.cells.cost, money(c));
    e.same(`${ticker} Cost basis`, row.cells.costBasis, whole(n * c));
    e.same(`${ticker} route cost basis`, round(held.costBasis, 2), round(n * c, 2));
  }
  against(e, seen, shown(book), 'the page');
  await shot(pageA, '2-holdings');
  e.end();
  return `the confirmation's 15 pairs (the date, the cash, lines 2 to 14), 13 rows, "13 rows" ` +
    `in the bar, cash $24,500, cost basis $288,460, each row's shares, average cost and cost ` +
    `basis the mockup's`;
});

await check('3 a refused line names itself', async () => {
  const e = expect();
  const onScreen = await pageA.evaluate((t) => FairbandPage.rows().some((r) => r.ticker === t),
    OFF_SCREEN);
  screenRows = await pageA.evaluate(() => FairbandPage.rows().length);
  if (onScreen) {
    throw new Error(`${OFF_SCREEN} is on this store's Screen: the check needs a ticker off it`);
  }
  const before = await get('/api/portfolio/transactions');
  // A line of two parts: the page's own refusal, before a request.
  await pageA.click('#portfolio .app-pf__record');
  await pageA.selectOption('#app-pf-form-kind', 'opening');
  const sent = A.sent.posts;
  await pageA.fill('#app-pf-form-holdings', TWO_PARTS);
  await pageA.click('.app-pf-form__foot .fb-btn--primary');
  await pageA.waitForSelector('.app-pf-form__error');
  e.same('the sentence of a line of two parts', await pageA.textContent('.app-pf-form__error'),
    TWO_PARTS_SAYS);
  e.same('the requests sent for it', A.sent.posts - sent, 0);
  await shot(pageA, '3-two-parts');
  // A ticker not on the Screen: the server's refusal, all or none.
  await pageA.fill('#app-pf-form-holdings',
    `MSFT, 10, 400.00\nGOOG, 5, 150.00\n${OFF_SCREEN}, 5, 150.00`);
  await pageA.click('.app-pf-form__foot .fb-btn--primary');
  await pageA.waitForSelector('.app-pf-form__confirm');
  refusals++;
  const [answer] = await Promise.all([
    pageA.waitForResponse((r) => r.request().method() === 'POST', { timeout: 60000 }),
    pageA.click('.app-dialog .fb-dlg .fb-btn--primary'),
  ]);
  e.same('the server\'s answer', answer.status(), 400);
  await pageA.waitForSelector('.app-pf-form__error');
  e.same('the sentence of a ticker not on the Screen',
    await pageA.textContent('.app-pf-form__error'),
    `Not recorded: line 3: ${OFF_SCREEN} is not on Fairband's Screen.`);
  e.same('the form keeps what was typed', await pageA.inputValue('#app-pf-form-holdings'),
    `MSFT, 10, 400.00\nGOOG, 5, 150.00\n${OFF_SCREEN}, 5, 150.00`);
  await shot(pageA, '3-not-on-screen');
  await pageA.click('.app-pf-form__foot .fb-btn--quiet');
  await pageA.waitForSelector('.app-dialog', { state: 'detached' });
  const after = await get('/api/portfolio/transactions');
  e.same('the list\'s lines after both', after.lines.length, before.lines.length);
  e.end();
  return '"line 2: a line is a ticker, its shares and its average cost" (no request), ' +
    `"line 3: ${OFF_SCREEN} is not on Fairband's Screen" (400, nothing written)`;
});
await A.context.close();

// ------------------------------------------------------------------ each width and theme

// The box of `selector` against the window, in whole pixels.
function box(page, selector) {
  return page.evaluate((s) => {
    const r = document.querySelector(s).getBoundingClientRect();
    return { top: Math.floor(r.top), left: Math.floor(r.left), bottom: Math.ceil(r.bottom),
      right: Math.ceil(r.right), width: innerWidth, height: innerHeight };
  }, selector);
}
const inside = (b) => b.top >= 0 && b.left >= 0 && b.bottom <= b.height && b.right <= b.width;
const placed = (b) => `${b.left},${b.top} to ${b.right},${b.bottom} in ${b.width} x ${b.height}`;

// A line of the list as the page should draw it (11.2), from a line of the route or the tool.
function lineCells(l) {
  if (l.kind === 'split') {
    return [readable(l.date), '', l.ticker, `${l.words}: ${shares(l.before)} shares become ` +
      shares(l.after), ''];
  }
  return [readable(l.date), KINDS[l.kind] || l.kind, l.ticker || '—', shares(l.shares),
    entered(l.price), entered(l.fee), cents(l.cash), cents(l.realised), l.note || '',
    l.reversedOn ? 'reversed ' + readable(l.reversedOn) : 'Reverse'];
}

const widths = {};
for (const [width, theme] of LOOKS) {
  const look = `${width} ${theme}`;
  const name = `${width}-${theme}`;
  stage = look;
  let L;
  try {
    L = await open(width, theme, '#portfolio', look);
    await until(L.page, (n) => document.querySelectorAll('#screen tbody tr').length === n &&
      document.querySelectorAll('#portfolio .app-pf__fact').length === 6, HOLDINGS.length,
    'the head and the thirteen rows', 60000);
    await settle(L.page);
  } catch (err) {
    failed++;
    console.log(`FAIL ${look}: the page did not draw: ${err.message}`);
    continue;
  }
  const { page, quote } = L;
  await shot(page, `5-${name}-holdings`);

  await check(`6 the page shows the route's figures at ${look}`, async () => {
    const e = expect();
    const book = await get('/api/portfolio');
    const seen = await view(page);
    if (width === 1366 && theme === 'light') widths.seen = seen;
    against(e, seen, shown(book), look);
    e.end();
    return `${seen.order.length} rows in the route's order of weight, the six head figures, ` +
      `${seen.strip.length} parts of the strip`;
  });

  await check(`8 the header is one line with the finder at ${look}`, async () => {
    const m = await page.evaluate(() => {
      const r = (s) => document.querySelector(s).getBoundingClientRect();
      const finder = document.querySelector('.app-finder');
      const line = parseFloat(getComputedStyle(document.documentElement)
        .getPropertyValue('--header-height'));
      return {
        height: document.querySelector('.fb-hdr').offsetHeight, line,
        navOwn: r('.fb-hdr__nav').top >= r('.fb-hdr__lock').bottom - 1,
        finder: finder ? finder.getBoundingClientRect().width : 0,
        page: document.documentElement.scrollWidth > document.documentElement.clientWidth,
        frame: (() => {
          const main = document.querySelector('#screen .app-main');
          const table = document.querySelector('#screen .fb-table');
          return { client: main.clientWidth, scroll: main.scrollWidth,
            table: Math.round(table.getBoundingClientRect().width) };
        })(),
      };
    });
    widths[look] = m;
    if (!Number.isFinite(m.line) || m.line <= 0) {
      throw new Error('--header-height is not a number on the page\'s root, so the header\'s ' +
        'height has no line to be measured against');
    }
    if (m.navOwn || m.height >= 2 * m.line) {
      throw new Error(`the header is ${m.height}px high, its views on a line of their own`);
    }
    if (!(m.finder > 0)) throw new Error('the finder is not drawn');
    if (m.page) throw new Error('the page scrolls sideways');
    return `${m.height}px high, the finder ${Math.round(m.finder)}px; ` +
      `the table ${m.frame.table}px ` +
      `in a frame of ${m.frame.client}px` + (m.frame.scroll > m.frame.client
      ? ', which scrolls sideways; the page does not' : '');
  });

  await check(`5 a live price moves Market value, Weight, the head and the strip in one draw at ` +
    look, async () => {
    const e = expect();
    const book = await get('/api/portfolio');
    const held = book.holdings.find((x) => x.ticker === EX.ticker);
    const price = round(held.price * 1.1, 2);
    const want = shown(book, { [EX.ticker]: price });
    quote.answer = { live: true, at: new Date().toISOString(), day: TODAY, interval: 3600,
      prices: { [EX.ticker]: [price, round(price - held.price, 2)] } };
    // The first frame whose Price cell shows the new price, read whole in that frame.
    const frames = await page.evaluate((ticker) => new Promise((done) => {
      const read = () => {
        const keys = [...document.querySelectorAll('#screen thead th')].map((t) => t.dataset.key);
        const tr = [...document.querySelectorAll('#screen tbody tr')].find((x) =>
          x.querySelector('td.fb-screen__ticker a').textContent.trim() === ticker);
        const cell = (k) => tr.cells[keys.indexOf(k)].textContent.trim();
        const total = [...document.querySelectorAll('#portfolio .app-pf__fact')].find((f) =>
          f.querySelector('dt').textContent === 'Total value');
        const part = [...document.querySelectorAll('#portfolio .app-pf-strip > div')].find((d) =>
          d.title.startsWith(ticker + ':'));
        return { price: cell('price'), marketValue: cell('marketValue'), weight: cell('weight'),
          total: total.querySelector('dd').firstChild.textContent.trim(),
          part: part ? part.title : null, grow: part ? parseFloat(part.style.flexGrow) : null };
      };
      const first = read();
      const t0 = performance.now();
      let n = 0;
      const frame = () => {
        n++;
        const seen = read();
        if (seen.price !== first.price) return done({ first, seen, n });
        if (performance.now() - t0 > 15000) return done({ first, seen, n, late: true });
        requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
      FairbandPage.prices.ask();
    }), EX.ticker);
    if (frames.late) throw new Error('the price did not move within 15 s');
    const { seen } = frames;
    const x = want.held.find((h) => h.ticker === EX.ticker);
    const part = want.strip.find((p) => p.id === EX.ticker);
    e.same('the Price cell', round(number(seen.price), 2), price);
    e.same('Market value', seen.marketValue, whole(x.marketValue));
    e.same('Weight', seen.weight, pct(x.weight));
    e.same('the head\'s Total value', seen.total, whole(want.total));
    e.same('the strip\'s part', seen.part, part.title);
    e.ok(`the strip's width ${seen.grow} is not ${part.share}`, near(seen.grow, part.share));
    for (const k of ['marketValue', 'weight', 'total', 'part']) {
      e.ok(`${k} did not move`, seen[k] !== frames.first[k]);
    }
    await shot(page, `5-${name}-live`);
    quote.answer = NO_PRICES;
    e.end();
    return `${EX.ticker} at its price + 10%: its Market value, its Weight, the head's Total ` +
      `value and its part of the strip moved in the frame that moved its Price cell ` +
      `(frame ${frames.n} after the ask)`;
  });

  // The pointer on the largest part dims the others and marks its row (10.4), for the eye.
  stage = `${look} pictures`;
  try {
    const first = page.locator('#portfolio .app-pf-strip > div').first();
    await first.hover();
    await settle(page);
    await shot(page, `5-${name}-strip-pointer`);
    await page.mouse.move(2, 2);
    await settle(page);
  } catch (err) {
    console.log(`note: the picture of the strip's pointer at ${look} was not taken: ` +
      err.message);
  }

  // The writes ran once, at 1366 light (checks 1 to 4); at each look the form is driven to its
  // confirmation and cancelled with nothing sent, a block is refused, and the reversed rows read.
  await check(`1 the form and its confirmation stand whole in the window, and Cancel sends ` +
    `nothing, at ${look}`, async () => {
    const e = expect();
    const sent = L.sent.posts;
    await page.click('#portfolio .app-pf__record');
    await page.waitForSelector('.app-pf-form');
    e.same('the kind the form opened on, rows in force', await page.$eval('#app-pf-form-kind',
      (x) => x.value), 'buy');
    e.same('the date the form opened on', await page.$eval('#app-pf-form-date', (x) => x.value),
      TODAY);
    const fields = { ticker: EX.ticker, shares: '10', price: '400.00', fee: '1.00' };
    for (const [field, value] of Object.entries(fields)) {
      await page.fill('#app-pf-form-' + field, value);
    }
    await settle(page);
    const form = await box(page, '.app-pf-form');
    e.ok(`the form stands at ${placed(form)}, not whole in the window`, inside(form));
    await shot(page, `1-${name}-form`);
    await page.click('.app-pf-form__foot .fb-btn--primary');
    await page.waitForSelector('.app-pf-form__confirm .fb-dlg');
    await settle(page);
    const confirm = await box(page, '.app-pf-form__confirm .fb-dlg');
    e.ok(`the confirmation stands at ${placed(confirm)}, not whole in the window`,
      inside(confirm));
    const pairs = await page.$$eval('.app-pf-form__confirm .fb-payload dt', (dts) =>
      dts.map((dt) => [dt.textContent, dt.nextElementSibling.textContent]));
    e.same('the confirmation\'s pairs', JSON.stringify(pairs), JSON.stringify([['kind', 'buy'],
      ['ticker', EX.ticker], ['shares', '10'], ['price', '400.00'], ['fee', '1.00'],
      ['date', TODAY]]));
    await shot(page, `1-${name}-confirm`);
    // The confirmation's Cancel goes back to the form with what was typed; the form's closes it.
    await page.click('.app-dialog .fb-dlg .fb-btn--quiet');
    await page.waitForSelector('.app-pf-form');
    e.same('the ticker kept on the form', await page.inputValue('#app-pf-form-ticker'),
      EX.ticker);
    await page.click('.app-pf-form__foot .fb-btn--quiet');
    await page.waitForSelector('.app-dialog', { state: 'detached' });
    await page.waitForTimeout(300);
    e.same('the requests sent', L.sent.posts - sent, 0);
    e.end();
    return `opened on Buy and today; the form at ${placed(form)}, the confirmation at ` +
      `${placed(confirm)}, its six pairs the buy's; both Cancels, no request sent`;
  });

  await check(`3 a block whose line has two parts is refused before a request at ${look}`,
    async () => {
      const e = expect();
      const sent = L.sent.posts;
      await page.click('#portfolio .app-pf__record');
      await page.waitForSelector('.app-pf-form');
      await page.selectOption('#app-pf-form-kind', 'opening');
      await page.fill('#app-pf-form-holdings', TWO_PARTS);
      await page.click('.app-pf-form__foot .fb-btn--primary');
      await page.waitForSelector('.app-pf-form__error');
      e.same('the sentence', await page.textContent('.app-pf-form__error'), TWO_PARTS_SAYS);
      e.ok('the confirmation opened', !(await page.$('.app-pf-form__confirm')));
      await shot(page, `3-${name}-two-parts`);
      await page.click('.app-pf-form__foot .fb-btn--quiet');
      await page.waitForSelector('.app-dialog', { state: 'detached' });
      await page.waitForTimeout(300);
      e.same('the requests sent', L.sent.posts - sent, 0);
      e.end();
      return `"${TWO_PARTS_SAYS}", no confirmation, no request`;
    });

  await check(`4 the reversed rows are marked on the Transactions tab at ${look}`, async () => {
    const e = expect();
    await tab(page, 'Transactions');
    const seen = await view(page);
    // The colour of every cell of every reversed line, and of the ticker's link in it.
    const faint = await page.evaluate(() => {
      const probe = document.createElement('span');
      probe.style.color = 'var(--ink-faint)';
      document.body.appendChild(probe);
      const colour = getComputedStyle(probe).color;
      probe.remove();
      const ink = (el) => getComputedStyle(el).color;
      const rows = [...document.querySelectorAll('#portfolio .app-pf__list tbody tr[data-id]')];
      const marked = rows.filter((r) => r.matches('.app-pf__reversed'));
      const cells = marked.flatMap((r) => [...r.cells]);
      const links = marked.flatMap((r) => [...r.querySelectorAll('a')]);
      const standing = rows.find((r) => !r.matches('.app-pf__reversed'));
      return { faint: colour, cells: cells.length, links: links.length,
        other: cells.concat(links).map(ink).filter((c) => c !== colour),
        standing: standing && ink(standing.cells[0]) };
    });
    if (look === '1366 light') widths.list = seen;
    const on = 'reversed ' + readable(TODAY);
    const want = [ids.sell, ids.buy, ids.msft, ids.cash];
    const reversed = seen.lines.filter((l) => l.reversed);
    e.same('the lines marked reversed', reversed.map((l) => l.id).join(' '), want.join(' '));
    for (const l of reversed) {
      e.ok(`line ${l.id} reads ${JSON.stringify(l.cells[9])} or has a button`,
        l.cells[9] === on && !l.button);
    }
    const standing = seen.lines.filter((l) => !l.reversed);
    e.same('the lines in force', standing.length, HOLDINGS.length + 1);
    e.ok('a line in force has no Reverse', standing.every((l) => l.button &&
      l.cells[9] === 'Reverse'));
    e.same('the reversed lines\' cells', faint.cells, reversed.length * 10);
    e.same('the reversed lines\' cells and links not in the ink-faint', faint.other.join(' '), '');
    e.ok('a line in force is in the ink-faint too', faint.standing !== faint.faint);
    await shot(page, `4-${name}-transactions`);
    e.end();
    return `${reversed.length} lines read "${on}" with no button, each of their ${faint.cells} ` +
      `cells and ${faint.links} ticker links in the ink-faint; ${standing.length} in force ` +
      'carry Reverse';
  });
  await L.context.close();
}

// ------------------------------------------------------------------ the tool

// The tools `portfolio` and `portfolio_transactions` called over one stdio session: initialize,
// then a tools/call each. Gives their answers, by name.
async function tool() {
  const port = new URL(BASE).port || '80';
  const env = { ...process.env };
  delete env.FAIRBAND_FMP_KEY;
  const args = MCP_START ? ['run', 'python', MCP_START]
    : ['run', 'fairband', 'mcp', '--port', port];
  const child = spawn('uv', args, { cwd: ROOT, env, stdio: ['pipe', 'pipe', 'pipe'] });
  let buffer = '';
  let said = '';
  const waiting = new Map();
  child.stderr.on('data', (d) => { said = (said + d).slice(-2000); });
  child.stdout.on('data', (d) => {
    buffer += d;
    let at;
    while ((at = buffer.indexOf('\n')) >= 0) {
      const line = buffer.slice(0, at).trim();
      buffer = buffer.slice(at + 1);
      if (!line) continue;
      let m;
      try { m = JSON.parse(line); } catch { continue; }
      if (m.id != null && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
    }
  });
  const send = (m) => child.stdin.write(JSON.stringify(m) + '\n');
  const ask = (id, method, params) => new Promise((done, fail) => {
    const late = setTimeout(() => fail(new Error(`${method} had no answer in 90 s: ${said}`)),
      90000);
    waiting.set(id, (m) => { clearTimeout(late); done(m); });
    send({ jsonrpc: '2.0', id, method, params });
  });
  try {
    await ask(1, 'initialize', { protocolVersion: '2025-06-18', capabilities: {},
      clientInfo: { name: 'accept', version: '1' } });
    send({ jsonrpc: '2.0', method: 'notifications/initialized' });
    const answers = {};
    let id = 2;
    for (const name of ['portfolio', 'portfolio_transactions']) {
      const m = await ask(id++, 'tools/call', { name, arguments: {} });
      if (m.error || m.result.isError) {
        throw new Error(`${name}: ${JSON.stringify(m.error || m.result.content)}`);
      }
      const body = m.result.structuredContent ?? JSON.parse(m.result.content[0].text);
      const keys = Object.keys(body);
      answers[name] = keys.length === 1 && keys[0] === 'result' ? body.result : body;
    }
    return answers;
  } finally {
    child.stdin.end();
    const gone = new Promise((done) => child.once('exit', done));
    await Promise.race([gone, new Promise((done) => setTimeout(done, 5000))]);
    if (child.exitCode == null) child.kill();
  }
}

// Two answers the same, figure for figure: every key, a number to the last digits of a double.
function alike(a, b, at = 'answer') {
  if (typeof a === 'number' && typeof b === 'number') {
    return Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a)) ? [] : [`${at}: ${a} against ${b}`];
  }
  if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object') {
    return a === b ? [] : [`${at}: ${JSON.stringify(a)} against ${JSON.stringify(b)}`];
  }
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  return [...keys].flatMap((k) => alike(a[k], b[k], `${at}.${k}`));
}

// The tools are called once, after every look: no write runs after check 3, so the page of
// 1366 light, its table and its list, still shows what the store holds.
let tools = null;
await check('6 GET /api/portfolio and the tool portfolio answer the figures the page shows',
  async () => {
    const route = await get('/api/portfolio');
    tools = await tool();
    const answered = tools.portfolio;
    const wrong = alike(route, answered);
    if (wrong.length) {
      throw new Error('the tool and the route differ: ' + wrong.slice(0, 5).join('; '));
    }
    if (!widths.seen) throw new Error('no page of 1366 light to compare with');
    const e = expect();
    against(e, widths.seen, shown(answered), 'the tool against the page');
    e.end();
    return `${answered.holdings.length} holdings and the totals: the tool is the route figure ` +
      'for figure, and both are the page of 1366 light';
  });

await check('6 GET /api/portfolio/transactions and the tool portfolio_transactions answer the ' +
  'list the page shows', async () => {
  if (!tools) throw new Error('the tools were not called');
  const route = await get('/api/portfolio/transactions');
  const answered = tools.portfolio_transactions;
  const wrong = alike(route, answered);
  if (wrong.length) {
    throw new Error('the tool and the route differ: ' + wrong.slice(0, 5).join('; '));
  }
  if (!widths.list) throw new Error('no list of 1366 light to compare with');
  const e = expect();
  const page = widths.list.lines;
  e.same('the lines', page.length, answered.lines.length);
  answered.lines.forEach((l, i) => {
    const drawn = page[i] || { cells: [] };
    if (l.kind !== 'split') e.same(`line ${i + 1}'s row`, drawn.id, l.id);
    e.same(`line ${i + 1}'s cells`, drawn.cells.join(' | '), lineCells(l).join(' | '));
    e.same(`line ${i + 1}'s mark`, drawn.reversed, !!l.reversedOn);
  });
  e.end();
  const marked = answered.lines.filter((l) => l.reversedOn).length;
  return `${answered.lines.length} lines, ${marked} reversed: the tool is the route figure for ` +
    'figure, and its lines, in their order, are the cells of the list of 1366 light';
});

// ------------------------------------------------------------------ the Screen's columns

// Where each view's Columns menu ends, its own bottom and, scrolled to its last line, its reset's,
// against the visible bottom of the table's frame, which clips it, and the window; and whether
// the reset is what the browser finds under its middle, there: by view and size.
const reach = {};

await check('7 the Screen and a watchlist offer no portfolio column, and their saved columns stay',
  async () => {
    const e = expect();
    const { page, context } = await open(1366, 'light', '#screen', 'columns');
    await page.waitForSelector('#screen tbody tr');
    const saved = await page.evaluate(() => {
      const list = Fairband.DEFAULT_COLUMNS.filter((k) => k !== 'phase' && k !== 'mechanical');
      localStorage.setItem('fairband.columns', JSON.stringify(list));
      localStorage.setItem('fairband.columns.day', '1');
      return { list, columns: localStorage.getItem('fairband.columns') };
    });
    const all = await page.evaluate(() => Fairband.COLUMN_KEYS.length);
    await page.reload();
    await page.waitForSelector('#screen tbody tr');
    const columns = page.locator('#screen .fb-screen__bar button', { hasText: 'Columns' });
    const menu = async (where) => {
      await columns.click();
      await page.waitForSelector('#screen .fb-menu .fb-menu__row');
      const size = page.viewportSize();
      await shot(page, `7-${where}-${size.width}x${size.height}-columns`);
      const m = await page.evaluate(() => {
        const box = document.querySelector('#screen .fb-screen__cols > .fb-menu');
        const main = document.querySelector('#screen .app-main');
        const top = box.scrollTop;
        box.scrollTop = box.scrollHeight;
        const reset = box.querySelector('.fb-menu__reset');
        const r = reset.getBoundingClientRect();
        const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        box.scrollTop = top;
        const b = box.getBoundingClientRect();
        return {
          heads: [...box.querySelectorAll('.fb-menu__row span')].map((s) => s.textContent),
          reset: reset.textContent,
          keys: [...document.querySelectorAll('#screen thead th')].map((t) => t.dataset.key),
          reach: { top: Math.round(b.top), bottom: Math.round(b.bottom), end: Math.round(r.bottom),
            reached: hit === reset, window: innerHeight, size: innerWidth + ' x ' + innerHeight,
            frame: Math.round(main.getBoundingClientRect().top + main.clientTop +
            main.clientHeight) },
        };
      });
      reach[`${where} ${m.reach.size}`] = m.reach;
      await columns.click();
      return m;
    };
    const seven = Object.values(SEVEN);
    for (const where of ['screen', 'watchlists']) {
      if (where === 'watchlists') {
        await page.locator('.fb-hdr__view', { hasText: 'Watchlists' }).click();
        await until(page, () => location.hash.startsWith('#watchlists') &&
          document.querySelectorAll('#screen tbody tr').length > 0, null, 'a watchlist\'s rows');
        await settle(page);
      }
      const m = await menu(where);
      e.ok(`the ${where}' menu offers ${m.heads.filter((x) => seven.includes(x))}`,
        !m.heads.some((x) => seven.includes(x)));
      e.same(`the ${where}' menu's columns`, m.heads.length, all - seven.length);
      e.same(`the ${where}' reset`, m.reset, 'Reset to the default nine');
      e.same(`the ${where}' columns drawn`, m.keys.join(' '), saved.list.join(' '));
    }
    await page.locator('.fb-hdr__view', { hasText: 'Portfolio' }).click();
    await until(page, (n) => document.querySelectorAll('#screen tbody tr').length === n,
      HOLDINGS.length, 'the portfolio\'s rows');
    await settle(page);
    const m = await menu('portfolio');
    e.same('the portfolio\'s menu\'s columns', m.heads.length, all);
    e.same('the portfolio\'s reset', m.reset, 'Reset to the default fourteen');
    e.same('the portfolio\'s columns drawn', m.keys.length, 14);
    // A column turned off and the default brought back, under the portfolio's own key. The reset
    // is pressed as the owner presses it, the menu scrolled to it: the browser's click lands only
    // where the reset lies inside the table's frame (where it lies is check 7's next line).
    await columns.click();
    await page.locator('#screen .fb-menu .fb-menu__row')
      .filter({ has: page.locator('span', { hasText: /^Weight$/ }) }).locator('input').click();
    const off = await page.evaluate(() => [...document.querySelectorAll('#screen thead th')]
      .map((t) => t.dataset.key));
    e.ok('Weight is still drawn after it was turned off', !off.includes('weight'));
    await page.locator('#screen .fb-menu .fb-menu__reset').click();
    await settle(page);
    const back = await page.evaluate(() => [...document.querySelectorAll('#screen thead th')]
      .map((t) => t.dataset.key).join(' '));
    e.same('the portfolio\'s columns after the reset', back,
      await page.evaluate(() => Fairband.PORTFOLIO_COLUMNS.join(' ')));
    await columns.click();
    // The three menus again at 1920 x 1080: the portfolio's, the Screen's and a watchlist's.
    await page.setViewportSize({ width: 1920, height: 1080 });
    await settle(page);
    await menu('portfolio');
    await page.locator('.fb-hdr__view', { hasText: 'Screen' }).click();
    await page.waitForSelector('#screen tbody tr');
    await settle(page);
    await menu('screen');
    await page.locator('.fb-hdr__view', { hasText: 'Watchlists' }).click();
    await until(page, () => location.hash.startsWith('#watchlists') &&
      document.querySelectorAll('#screen tbody tr').length > 0, null, 'a watchlist\'s rows');
    await settle(page);
    await menu('watchlists');
    await page.setViewportSize({ width: 1366, height: 768 });
    await page.locator('.fb-hdr__view', { hasText: 'Screen' }).click();
    await page.waitForSelector('#screen tbody tr');
    await settle(page);
    const end = await page.evaluate(() => ({
      columns: localStorage.getItem('fairband.columns'),
      day: localStorage.getItem('fairband.columns.day'),
      portfolio: localStorage.getItem('fairband.portfolio.columns'),
      keys: [...document.querySelectorAll('#screen thead th')].map((t) => t.dataset.key),
    }));
    e.same('fairband.columns after the visit', end.columns, saved.columns);
    e.same('fairband.columns.day after the visit', end.day, '1');
    e.same('the Screen\'s columns drawn after the visit', end.keys.join(' '), saved.list.join(' '));
    e.ok('the portfolio\'s own key was not written', end.portfolio != null);
    await context.close();
    e.end();
    return `the Screen and a watchlist offer ${all - seven.length} columns and none of the ` +
      `seven; the portfolio offers ${all} and resets to fourteen; fairband.columns unchanged`;
  });

// 10.3: the portfolio's menu offers every column and its reset; the rows and the reset at its
// foot must stand inside the table's frame, which clips the menu, to be reached. So must the
// Screen's and a watchlist's, whose menus share the rule (spec 2026-11-04 9.4).
await check('7 the Columns menu of the Screen, a watchlist and the portfolio ends inside the ' +
  'table\'s frame', async () => {
  const say = ([where, r]) => `${where}: the menu opens at ${r.top}px and ends at ${r.bottom}px, ` +
    `its reset at ${r.end}px, the frame at ${r.frame}px` +
    (Math.max(r.bottom, r.end) > r.frame ? `, ${Math.max(r.bottom, r.end) - r.frame}px below it`
      : '') + (r.reached ? '' : ', the reset not under its own middle');
  const want = ['screen', 'watchlists', 'portfolio'].flatMap((where) =>
    ['1366 x 768', '1920 x 1080'].map((size) => `${where} ${size}`));
  const missing = want.filter((key) => !reach[key]);
  if (missing.length) throw new Error(`check 7 measured no menu at ${missing.join(', ')}`);
  const all = want.map((key) => [key, reach[key]]);
  const cut = all.filter(([, r]) => r.bottom > r.frame || r.end > r.frame || !r.reached);
  if (cut.length) {
    throw new Error(`a menu runs below the frame, so its last rows and its reset cannot be ` +
      `reached: ${all.map(say).join('; ')}`);
  }
  return all.map(say).join('; ');
});

// ------------------------------------------------------------------ the header's widths

await check('8 the header\'s breakpoints hold', async () => {
  const e = expect();
  const { page, context } = await open(1366, 'dark', '#portfolio', 'widths');
  await page.waitForSelector('#portfolio .app-pf__fact');
  const at = {};
  for (const width of [1920, 1366, 1180, 1179, 1060, 1059, 530, 529]) {
    await page.setViewportSize({ width, height: 800 });
    await settle(page);
    await page.waitForTimeout(100);
    at[width] = await page.evaluate(() => {
      const r = (s) => document.querySelector(s).getBoundingClientRect();
      const finder = document.querySelector('.app-finder');
      return {
        height: document.querySelector('.fb-hdr').offsetHeight,
        navOwn: r('.fb-hdr__nav').top >= r('.fb-hdr__lock').bottom - 1,
        finder: !!finder && finder.getBoundingClientRect().width > 0,
        wrap: getComputedStyle(document.querySelector('.fb-hdr__nav')).flexWrap,
        sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      };
    });
    if (width === 1059 || width === 529) await shot(page, `8-header-${width}`);
  }
  await context.close();
  for (const w of [1920, 1366, 1180]) e.ok(`at ${w} the header is not one line with the finder`,
    !at[w].navOwn && at[w].finder);
  e.ok('at 1179 the finder is drawn', !at[1179].finder && !at[1179].navOwn);
  e.ok('at 1060 the header is not one line', !at[1060].navOwn);
  e.ok('at 1059 the views are not on a line of their own', at[1059].navOwn);
  e.same('the views\' wrap at 530', at[530].wrap, 'nowrap');
  e.same('the views\' wrap at 529', at[529].wrap, 'wrap');
  for (const [w, m] of Object.entries(at)) e.ok(`the page scrolls sideways at ${w}`, !m.sideways);
  e.end();
  return Object.entries(at).sort((a, b) => b[0] - a[0]).map(([w, m]) =>
    `${w}: ${m.height}px${m.finder ? ', finder' : ''}${m.navOwn ? ', views below' : ''}` +
    (m.wrap === 'wrap' ? ', views wrap' : '')).join('; ');
});

// ------------------------------------------------------------------ the route's time

await check('9 the time of the portfolio\'s two reads, the second of two calls', async () => {
  const time = async (where) => {
    await get(where);
    const t0 = performance.now();
    await get(where);
    return ((performance.now() - t0) / 1000).toFixed(2);
  };
  return `GET /api/portfolio ${await time('/api/portfolio')} s, GET /api/portfolio/transactions ` +
    `${await time('/api/portfolio/transactions')} s, on a store whose Screen has ` +
    `${screenRows ?? 'an uncounted number of'} rows`;
});

stage = 'the end';
await check('the page raised no script error', async () => {
  if (errors.length) throw new Error(`${errors.length}: ${errors.slice(0, 5).join(' | ')}`);
});
await browser.close();
clearTimeout(stop);
console.log(`${failed ? failed + ' FAILED' : 'all passed'} in ` +
  `${Math.round((Date.now() - started) / 1000)} s`);
process.exit(failed ? 1 : 0);
