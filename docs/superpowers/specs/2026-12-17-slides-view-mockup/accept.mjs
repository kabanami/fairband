// The Slides view's acceptance (../2026-12-17-slides-view-design.md, 19, 3 and 4): the Research
// tab of a running server driven in the cached Chromium, with the scrollbars shown and under the
// reduced-motion setting, at 1366 x 700 and 1920 x 1040 and in both themes. For each report given
// it opens #company/<symbol>/research/<id>, presses Slides, saves a screenshot of the page and
// steps through the deck with Next; on each slide it measures the body against its room and the
// frame's content against its width, and saves a screenshot of the frame. Then it prints the
// slides to PDF in each theme, at 1366, and counts the pages, one a slide, each of the frame's
// size. Each check prints `PASS name` or `FAIL name: why`, and every script error is printed at
// the end; the run exits 1 on a failure. Throwaway code, not product code.
//
//   node accept.mjs <server URL> <out folder> <symbol>/<report id> [...] [--worst <answer.json>]
//
// With --worst, the first report given hosts the worst case: its deck read is answered in the
// browser, through the page's own route, from the file, with the report's own id, symbol, time
// and writer in the answer's report line, and the tab's read marks that report as having slides.
// Every other report given shows its own deck; give the host twice to check its own deck too. The
// file is the tests' synthetic worst-case answer, written from the working tree with
//   PYTHONPATH=tests uv run python -c "import json; from support.slides_answers import answer;
//   print(json.dumps(answer()))" > <answer.json>
//
// The server runs `fairband serve --no-schedule` on a copy of the store. The view writes nothing:
// a request other than a GET is stopped and counted as an error. The screenshots and the PDFs
// show real companies: the script refuses an out folder inside a git working tree, and it prints
// no text of a deck, only the slides' keys and the measures.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const USAGE = 'usage: node accept.mjs <server URL> <out folder> <symbol>/<report id> [...] ' +
  '[--worst <answer.json>]';
const given = process.argv.slice(2);
const at = given.indexOf('--worst');
const WORST_FILE = at >= 0 ? given[at + 1] : null;
const rest = at >= 0 ? given.slice(0, at).concat(given.slice(at + 2)) : given;
const [BASE_ARG, OUT, ...NAMED] = rest;
if (!BASE_ARG || !OUT || !NAMED.length || (at >= 0 && !WORST_FILE)) {
  console.log(USAGE);
  process.exit(2);
}
const BASE = BASE_ARG.replace(/\/+$/, '');

// The git working tree that holds `folder`, or null: the nearest existing folder on its path and
// every folder above it, looked at for a .git entry.
function workingTree(folder) {
  let d = path.resolve(folder);
  while (!fs.existsSync(d)) d = path.dirname(d);
  for (d = fs.realpathSync(d); ; d = path.dirname(d)) {
    if (fs.existsSync(path.join(d, '.git'))) return d;
    if (d === path.dirname(d)) return null;
  }
}
const tree = workingTree(OUT);
if (tree) {
  console.log(`FAIL out: ${path.resolve(OUT)} is inside the git working tree ${tree}. The ` +
    'screenshots and the PDFs show real companies and their figures: give a folder outside it.');
  process.exit(2);
}

// The reports, each { symbol, id, worst, label, file }; with --worst the first hosts the worst
// case.
const REPORTS = NAMED.map((name, i) => {
  const m = /^([A-Za-z0-9.-]+)\/(\d+)$/.exec(name);
  if (!m) {
    console.log(`not a report: ${name}\n${USAGE}`);
    process.exit(2);
  }
  const symbol = m[1].toUpperCase();
  const id = Number(m[2]);
  const worst = WORST_FILE != null && i === 0;
  return { symbol, id, worst, label: (worst ? 'worst on ' : '') + `${symbol}/${id}`,
    file: (worst ? 'worst-' : '') + `${symbol}-${id}` };
});
const WORST = WORST_FILE ? JSON.parse(fs.readFileSync(WORST_FILE, 'utf8')) : null;
if (WORST && !Array.isArray(WORST.slides)) {
  console.log(`${WORST_FILE} is no deck's answer: it has no slides`);
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });
// The report line's keys the worst case takes from the host report, so its foot names it.
const OWN = ['id', 'symbol', 'createdAt', 'principal', 'actor', 'client'];

// Width, height and theme; the PDF is printed at the first look of each theme.
const LOOKS = [[1366, 700, 'light'], [1366, 700, 'dark'], [1920, 1040, 'light'],
  [1920, 1040, 'dark']];
const FRAME = '1200x675'; // the frame in CSS px, and the size of each page of the print
const STEP_MS = 30000;
const READ_MS = 90000; // a read of the tab or of a deck on a store of 15 GB
const RUN_MS = 40 * 60 * 1000;

let stage = 'the start';
let failed = 0;
const errors = [];
const started = Date.now();
const stop = setTimeout(() => {
  console.log(`FAIL run: the run passed ${RUN_MS / 60000} minutes at ${stage}`);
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

const settle = (page) => page.evaluate(() => new Promise((done) =>
  requestAnimationFrame(() => requestAnimationFrame(() => done()))));

// `fn` waited for in the page, else an error that says what did not come.
async function until(page, fn, arg, what, ms = STEP_MS) {
  try {
    await page.waitForFunction(fn, arg, { timeout: ms });
  } catch (e) {
    throw new Error(`${what} did not come within ${ms / 1000} s`);
  }
}

// A page of report `r` at `look`, in a context of its own: every request but a GET stopped and
// counted as an error; the script errors, the console's errors but a failed load's, every answer
// of 400 or above but a logo's 404 (a company with no logo), and every GET that failed but one
// aborted by the context's close, gathered. The tab's read is kept (seen.research); for the
// worst case it marks the host as having slides, and its deck read is answered from the file.
async function open(r, look) {
  const [width, height, theme] = look;
  const name = `${r.label} ${width} ${theme}`;
  const context = await browser.newContext({
    viewport: { width, height }, colorScheme: theme, reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  page.setDefaultTimeout(STEP_MS);
  page.setDefaultNavigationTimeout(READ_MS);
  page.on('pageerror', (e) => errors.push(`${name}: ${String(e)}`));
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) {
      errors.push(`${name}: ${m.text()}`);
    }
  });
  page.on('response', (a) => {
    if (a.status() < 400) return;
    const where = new URL(a.url()).pathname;
    if (a.status() === 404 && /^\/api\/companies\/[^/]+\/logo$/.test(where)) return;
    errors.push(`${name}: ${a.request().method()} ${where} answered ${a.status()}`);
  });
  page.on('requestfailed', (q) => {
    // a GET stopped by the context's close or a navigation fails as aborted: no error
    if (q.method() === 'GET' && q.failure()?.errorText !== 'net::ERR_ABORTED') {
      errors.push(`${name}: GET ${new URL(q.url()).pathname} failed: ${q.failure()?.errorText}`);
    }
  });
  const seen = { research: null };
  await page.route('**/*', async (route) => {
    const req = route.request();
    const where = new URL(req.url()).pathname;
    if (req.method() !== 'GET') {
      errors.push(`${name}: the page asked ${req.method()} ${where}, which was stopped`);
      return route.abort();
    }
    if (/^\/api\/companies\/[^/]+\/page\/research$/.test(where)) {
      const got = await route.fetch({ timeout: READ_MS });
      if (!got.ok()) return route.fulfill({ response: got });
      const body = await got.json();
      if (r.worst && body.report && body.report.id === r.id) {
        body.reports = body.reports.map((x) => (x.id === r.id ? { ...x, hasSlides: true } : x));
      }
      seen.research = body;
      return route.fulfill({ response: got, json: body });
    }
    if (r.worst && where === `/api/reports/${r.id}/slides`) {
      const line = seen.research && seen.research.report;
      const report = { ...WORST.report };
      if (line) for (const k of OWN) if (k in line) report[k] = line[k];
      return route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify({ ...WORST, report }) });
    }
    return route.continue();
  });
  return { page, context, seen, name };
}

// The view's state: the frame shown, its body against its room and its width against its own,
// in CSS px of the frame; the count under it; whether Next is off.
function measure(page) {
  return page.evaluate(() => {
    const frames = [...document.querySelectorAll('.app-slides__frame')];
    const sl = document.querySelector('.app-slides__frame.is-on');
    const body = sl.querySelector('.app-slides__body');
    const next = [...document.querySelectorAll('.app-slides__nav button')]
      .find((b) => b.textContent.trim() === 'Next');
    return {
      index: frames.indexOf(sl), key: sl.dataset.slide,
      need: body.scrollHeight, room: body.clientHeight,
      wide: sl.scrollWidth, width: sl.clientWidth,
      zoom: Number(getComputedStyle(sl).zoom) || 1,
      count: document.querySelector('.app-slides__count').textContent.trim(),
      nextOff: next ? next.disabled : null,
    };
  });
}

// The pages of a PDF Chromium printed, in order: each page's size in CSS px, from its MediaBox.
function pages(file) {
  const text = fs.readFileSync(file, 'latin1');
  const objs = {};
  for (const m of text.matchAll(/(\d+) 0 obj([\s\S]*?)endobj/g)) objs[m[1]] = m[2];
  const root = Object.values(objs).find((o) => /\/Type\s*\/Pages/.test(o) && !/\/Parent/.test(o));
  if (!root) throw new Error('the PDF has no page tree this script can read');
  const out = [];
  const walk = (o, box) => {
    const own = o.match(/\/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]/);
    const b = own || box;
    if (/\/Type\s*\/Pages/.test(o)) {
      const kids = o.match(/\/Kids\s*\[([^\]]*)\]/)[1].match(/(\d+) 0 R/g)
        .map((k) => k.split(' ')[0]);
      for (const k of kids) walk(objs[k], b);
    } else {
      out.push(`${(Number(b[3]) / 0.75).toFixed(0)}x${(Number(b[4]) / 0.75).toFixed(0)}`);
    }
  };
  walk(root, null);
  return out;
}

const two = (n) => String(n).padStart(2, '0');

// ================================================================== the run

console.log(`accept.mjs on ${BASE}, ${REPORTS.map((r) => r.label).join(', ')}; out in ` +
  path.resolve(OUT));

for (const r of REPORTS) {
  const printed = new Set();
  for (const look of LOOKS) {
    const [width, height, theme] = look;
    const tag = `${r.file}-${width}-${theme}`;
    stage = `${r.label} ${width} ${theme}`;
    let L;
    let count = 0;
    let opened = false;
    await check(`${r.label} ${width} ${theme}: the Slides view opens`, async () => {
      L = await open(r, look);
      const { page, seen } = L;
      await page.goto(`${BASE}/#company/${encodeURIComponent(r.symbol)}/research/${r.id}`);
      await until(page, () => !!document.querySelector('.app-research__view'), null,
        'the Research tab', READ_MS);
      const shown = seen.research && seen.research.report;
      if (!shown || shown.id !== r.id) {
        throw new Error(`the tab shows report ${shown ? shown.id : 'none'}, not ${r.id}`);
      }
      await page.locator('.app-research__view', { hasText: /^Slides$/ }).click();
      await until(page, () => !!document.querySelector(
        '.app-slides__frame.is-on, .app-slides__none, .app-slides__error'), null,
      'the deck', READ_MS);
      const none = await page.$('.app-slides__none, .app-slides__error');
      if (none) throw new Error(`the view says "${(await none.textContent()).trim()}"`);
      await page.evaluate(() => document.fonts.ready.then(() => true));
      await settle(page);
      await page.screenshot({ path: path.join(OUT, `${tag}-00-page.png`) });
      const m = await measure(page);
      count = await page.$$eval('.app-slides__frame', (f) => f.length);
      const dark = await page.evaluate(() => matchMedia('(prefers-color-scheme: dark)').matches);
      if (dark !== (theme === 'dark')) throw new Error(`the page is not in the ${theme} theme`);
      if (m.index !== 0 || m.count !== `1 / ${count}`) {
        throw new Error(`it opened on slide ${m.index + 1}, the count "${m.count}"`);
      }
      opened = true;
      return `${count} slides, the frame at zoom ${m.zoom.toFixed(3)}`;
    });
    if (!opened) {
      if (L) await L.context.close();
      continue;
    }
    const { page } = L;
    const keys = await page.$$eval('.app-slides__frame', (f) => f.map((x) => x.dataset.slide));
    for (let i = 0; i < count; i++) {
      await check(`${r.label} ${width} ${theme} ${two(i + 1)}/${count} ${keys[i]}`, async () => {
        const wrong = [];
        const m = await measure(page);
        if (m.index !== i) wrong.push(`slide ${m.index + 1} is shown, not ${i + 1}`);
        if (m.count !== `${i + 1} / ${count}`) wrong.push(`the count reads "${m.count}"`);
        if (m.need > m.room + 1) wrong.push(`the body needs ${m.need} px of its room of ${m.room}`);
        if (m.wide > m.width + 1) wrong.push(`the frame is ${m.wide} px wide of its ${m.width}`);
        if (i === count - 1 && m.nextOff !== true) wrong.push('Next is not off on the last slide');
        await page.locator('.app-slides__frame.is-on').screenshot({
          path: path.join(OUT, `${tag}-${two(i + 1)}-${m.key}.png`),
        });
        if (wrong.length) throw new Error(wrong.join('; '));
        return `the body fits its room of ${m.room} px; the frame's content its width of ` +
          `${m.width} px`;
      });
      if (i === count - 1) break;
      try {
        await page.locator('.app-slides__nav button', { hasText: /^Next$/ }).click();
        await until(page, (want) => {
          const c = document.querySelector('.app-slides__count');
          return c && c.textContent.trim() === want;
        }, `${i + 2} / ${count}`, `slide ${i + 2} after Next`);
        await settle(page);
      } catch (e) {
        failed++;
        console.log(`FAIL ${r.label} ${width} ${theme}: Next from slide ${i + 1}: ${e.message}`);
        break;
      }
    }
    if (!printed.has(theme)) {
      printed.add(theme);
      await check(`${r.label} ${theme}: Save as PDF gives one page a slide`, async () => {
        const file = path.join(OUT, `${r.file}-${theme}.pdf`);
        await page.pdf({ path: file, preferCSSPageSize: true, printBackground: true });
        const sizes = pages(file);
        const wrong = [];
        if (sizes.length !== count) wrong.push(`${sizes.length} pages for ${count} slides`);
        const other = sizes.map((s, i) => [i + 1, s]).filter(([, s]) => s !== FRAME);
        if (other.length) {
          wrong.push('pages not of the frame\'s size: ' +
            other.map(([i, s]) => `${i} ${s}`).join(', '));
        }
        if (wrong.length) throw new Error(wrong.join('; '));
        return `${sizes.length} pages, each ${FRAME}, from the page of ${width} px`;
      });
    }
    await L.context.close();
  }
}

stage = 'the end';
await check('the pages raised no script error', async () => {
  if (errors.length) {
    throw new Error(`${errors.length}:\n` + errors.map((e) => '  ' + e).join('\n'));
  }
});
await browser.close();
clearTimeout(stop);
console.log(`${failed ? failed + ' FAILED' : 'all passed'} in ` +
  `${Math.round((Date.now() - started) / 1000)} s`);
process.exit(failed ? 1 : 0);
