/* The look in a browser of part 2 of the automatic refresh, the data (spec 2026-11-27 automatic
   refresh, 4.5 and 4.6 points 15 and 16; its plan's Task 8, Step 3): the branch's page on an
   empty scratch database, served with --no-schedule and no FMP key, so no vendor call is possible.
   In both themes, under the reduced-motion setting, with the scrollbars shown, at 1,600 and
   1,366px wide. Each check prints ok or FAIL; the script exits 1 on any FAIL. Each state is saved
   as a screenshot in the folder given, which must lie outside the repository.

     node look_data.mjs <screenshots folder>

   The server is the branch's on the scratch database, at LOOK_BASE (http://127.0.0.1:8497); the
   script refuses the live server's port, 8470. The Settings block's saves go to the scratch
   server's schedule.json, and each pass puts the two values of the full refresh back. The
   Screen's run is the server's own answer, none, and then a full run alive that the scheduler
   started, answered here in place of GET /api/refresh/current, and that run's end. LOOK_ONLY
   names the parts to run, by commas (settings, screen); both without it. */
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

const BASE = process.env.LOOK_BASE || 'http://127.0.0.1:8497';
/* The look writes the Settings block's values: never on the live server. */
if (new URL(BASE).port === '8470') {
  console.error('look_data.mjs runs on a scratch server, never on the live one at port 8470');
  process.exit(2);
}
const OUT = process.argv[2];
if (!OUT) {
  console.error('usage: node look_data.mjs <screenshots folder>');
  process.exit(2);
}
fs.mkdirSync(OUT, { recursive: true });

const HIGH = 800;
const COMBOS = [['dark', 1600], ['light', 1600], ['dark', 1366], ['light', 1366]];
/* The Screen's two sentences where it holds no snapshot (spec 4.6 point 15), word for word. */
const FIRST_PULL = 'Fairband is downloading the data of every company. The first download takes ' +
  'about 20 to 30 minutes on FMP\'s Ultimate plan and about 70 on Premium. The Screen fills ' +
  'when it ends.';
const NO_SNAPSHOT = 'No snapshots yet. Run a refresh.';
/* The block's four rows as the page should draw them (spec 4.5): label, unit, default, range. */
const ROWS = [
  { name: 'automatic', label: 'Automatic updates', unit: '', meta: 'default on', range: null },
  { name: 'price_seconds', label: 'Seconds between price updates', unit: ' seconds',
    meta: 'default 10', range: '5 to 300' },
  { name: 'full_days', label: 'Days between full refreshes', unit: ' days', meta: 'default 7',
    range: '1 to 30' },
  { name: 'full_time', label: 'Time of day of the full refresh', unit: '', meta: 'default 02:00',
    range: '00:00 to 23:59' }
];
/* Each new row's save, a value it refuses, and the server's sentence for it. */
const NEW = [
  { name: 'full_days', saved: '14', held: 14, wrong: '31', fallback: 7,
    sentence: 'full_days: must be a whole number from 1 to 30' },
  { name: 'full_time', saved: '03:30', held: '03:30', wrong: '25:00', fallback: '02:00',
    sentence: 'full_time: must be a time as HH:MM, from 00:00 to 23:59' }
];
/* A full run alive that the scheduler started, as GET /api/refresh/current answers it, and the
   answer once it has ended cancelled with no company valued. */
const ALIVE = { refresh: { id: 1, kind: 'full', symbols: null, stage: 'fetch', done: 120,
  failed: 0, remaining: 1438, current: 'AAA', automatic: true } };
const ENDED_RUN = { id: 1, kind: 'full', symbols: null, status: 'cancelled', stage: 'fetch',
  startedAt: '2026-12-01T02:00:05+00:00', finishedAt: '2026-12-01T02:09:41+00:00',
  message: null, calibration: null };
const ENDED = { refresh: null, last: ENDED_RUN, shown: ENDED_RUN, error: null,
  recent: [{ id: 1, kind: 'full', symbols: null, status: 'cancelled' }] };

const failures = [];
let passed = 0;
function check(name, ok, detail) {
  const said = detail === undefined ? '' : ' :: ' + (typeof detail === 'string' ? detail
    : JSON.stringify(detail));
  console.log((ok ? 'ok    ' : 'FAIL  ') + name + said);
  if (ok) passed += 1;
  else failures.push(name);
}
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const browser = await chromium.launch({
  executablePath: CHROME, args: ['--no-sandbox'], ignoreDefaultArgs: ['--hide-scrollbars']
});

/* A page in its own context, the theme and the window given, under the reduced-motion setting,
   with the console's errors and the page's throws collected. The browser writes a console error
   for each answer of 400 or more; those of the refused saves this look makes on purpose
   (PUT /api/schedule) are counted apart, in `refused`, and are no error of the page. */
async function open(scheme, width) {
  const context = await browser.newContext({
    colorScheme: scheme, reducedMotion: 'reduce', viewport: { width, height: HIGH }
  });
  const page = await context.newPage();
  const errors = [];
  const refused = [];
  page.on('pageerror', (e) => errors.push('throw: ' + e.message));
  page.on('console', (m) => {
    if (m.type() !== 'error') return;
    const where = m.location().url || '';
    if (/^Failed to load resource: .* 400 /.test(m.text()) && where.endsWith('/api/schedule')) {
      refused.push(m.text());
    } else {
      errors.push(m.text() + (where ? ' @ ' + where : ''));
    }
  });
  return { page, context, errors, refused };
}

async function held() {
  return (await (await fetch(BASE + '/api/schedule')).json()).fields
    .reduce((o, f) => Object.assign(o, { [f.name]: f.value }), {});
}

/* ------------------------------------------------------------------ the Settings block */

/* Each row as drawn: label, unit, default, range, the control's kind and its value, Reset, and
   a refused save's sentence; and the right edges of the three fields and their unit slots. */
function block(page) {
  return page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll('section.app-automatic [data-automatic]'))
      .map((r) => {
        const input = r.querySelector('input');
        const text = (cls) => { const e = r.querySelector(cls); return e ? e.textContent : null; };
        return {
          name: r.getAttribute('data-automatic'), label: text('.app-set__label'),
          unit: text('.app-set__unit'), meta: text('.app-set__meta'),
          range: text('.app-set__range'),
          type: input.type, mode: input.inputMode,
          value: input.type === 'checkbox' ? input.checked : input.value,
          reset: !!r.querySelector('.app-set__reset'), error: text('.app-set__error')
        };
      });
    const edges = ['price_seconds', 'full_days', 'full_time'].map((name) => {
      const field = document.getElementById('automatic-' + name).getBoundingClientRect();
      const unit = document.querySelector('[data-automatic="' + name + '"] .app-set__unit')
        .getBoundingClientRect();
      return { name, field: field.right, unit: unit.right };
    });
    return { rows, edges };
  });
}

/* The Settings view loaded, or loaded again (`again`): a reload of the page, not a second goto
   of the same address, which the browser takes as a move within the page. */
async function settingsPage(page, again) {
  if (again) await page.reload();
  else await page.goto(BASE + '/#settings');
  await page.waitForSelector('section.app-automatic [data-automatic="full_time"] input');
}

async function settings(scheme, width) {
  const tag = scheme + '-' + width;
  const { page, context, errors, refused: deliberate } = await open(scheme, width);
  await settingsPage(page, false);
  const first = await block(page);
  const names = first.rows.map((r) => r.name);
  check(tag + ': the block draws four rows in the file\'s order with their labels',
    names.join() === ROWS.map((r) => r.name).join() &&
    ROWS.every((want, i) => first.rows[i].label === want.label), first.rows.map((r) => r.label));
  check(tag + ': each row has its unit', ROWS.every((want, i) => first.rows[i].unit === want.unit),
    first.rows.map((r) => r.unit));
  check(tag + ': each row shows its default', ROWS.every((want, i) => first.rows[i].meta ===
    want.meta), first.rows.map((r) => r.meta));
  check(tag + ': each row shows its range', ROWS.every((want, i) => first.rows[i].range ===
    want.range), first.rows.map((r) => r.range));
  check(tag + ': the two new rows hold their defaults, a number field and a text field',
    first.rows[2].value === '7' && first.rows[2].mode === 'numeric' &&
    first.rows[3].value === '02:00' && first.rows[3].type === 'text' &&
    first.rows[3].mode === '' && !first.rows[2].reset && !first.rows[3].reset,
    first.rows.slice(2));
  const rights = first.edges.map((e) => e.field);
  check(tag + ': the time field\'s right edge lines up with the number fields\'',
    Math.max(...rights) - Math.min(...rights) < 0.5, first.edges);
  await page.locator('section.app-automatic').screenshot({ path: path.join(OUT,
    tag + '-settings.png') });

  const put = (name) => page.waitForResponse((r) => r.url().endsWith('/api/schedule') &&
    r.request().method() === 'PUT' && name in JSON.parse(r.request().postData()).changes);
  for (const row of NEW) {
    const field = '#automatic-' + row.name;
    let done = put(row.name);
    await page.fill(field, row.saved);
    await page.press(field, 'Enter');
    await done;
    await settingsPage(page, true);
    const after = (await block(page)).rows.find((r) => r.name === row.name);
    check(tag + ': ' + row.name + ' ' + row.saved + ' is saved, shown after a reload',
      after.value === row.saved && after.reset && (await held())[row.name] === row.held, after);

    done = put(row.name);
    await page.fill(field, row.wrong);
    await page.press(field, 'Tab');
    const answer = await done;
    const detail = (await answer.json()).detail;
    await wait(300);
    const refused = (await block(page)).rows;
    const mine = refused.find((r) => r.name === row.name);
    const others = refused.filter((r) => r.name !== row.name).map((r) => r.error);
    check(tag + ': ' + row.name + ' ' + row.wrong + ' is refused with the server\'s sentence ' +
      'on its row alone', answer.status() === 400 && detail === row.sentence &&
      mine.error === detail && mine.value === row.saved && others.every((e) => e === null) &&
      (await held())[row.name] === row.held, { status: answer.status(), detail, mine, others });
    await page.locator('section.app-automatic').screenshot({ path: path.join(OUT,
      tag + '-settings-' + row.name + '-refused.png') });
  }

  for (const row of NEW) {
    const done = put(row.name);
    await page.click('[data-automatic="' + row.name + '"] .app-set__reset');
    await done;
  }
  await wait(300);
  const back = await held();
  check(tag + ': Reset puts both defaults back', back.full_days === 7 && back.full_time ===
    '02:00', back);
  check(tag + ': the Settings page writes no console error but the two refused saves\' 400s',
    errors.length === 0 && deliberate.length === NEW.length, { errors, deliberate });
  await context.close();
}

/* -------------------------------------------------------------------------- the Screen */

/* The Screen as drawn: its sentence, its tables, the status line's run bar and where it stands,
   the panels that fade, the refresh layer, and the body's children that are inert. */
function screenState(page) {
  return page.evaluate(() => {
    const note = document.querySelector('#screen p.app-note');
    const bar = document.querySelector('#controls .app-status .fb-run__track');
    const box = (e) => (e ? e.getBoundingClientRect().toJSON() : null);
    return {
      note: note ? note.textContent : null,
      tables: document.querySelectorAll('#screen table').length,
      bar: bar ? { box: box(bar), label: bar.getAttribute('aria-label') } : null,
      noteBox: box(note),
      faded: Array.from(document.querySelectorAll('.is-recomputing')).map((e) => e.id),
      layer: !!document.querySelector('.app-layer.is-on'),
      inert: Array.from(document.body.children).filter((e) => e.inert)
        .map((e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '')),
      status: (document.querySelector('#controls .app-status') || {}).textContent || null
    };
  });
}

async function noteReads(page, words) {
  try {
    await page.waitForFunction((words) => {
      const note = document.querySelector('#screen p.app-note');
      return note && note.textContent === words;
    }, words, { timeout: 10000 });
  } catch (e) { /* the check that follows says what stands */ }
}

async function screen(scheme, width) {
  const tag = scheme + '-' + width;
  const plain = await open(scheme, width);
  await plain.page.goto(BASE + '/');
  await noteReads(plain.page, NO_SNAPSHOT);
  const empty = await screenState(plain.page);
  check(tag + ': the empty store\'s Screen draws "' + NO_SNAPSHOT + '" and no table',
    empty.note === NO_SNAPSHOT && empty.tables === 0 && empty.bar === null, empty);
  await plain.page.screenshot({ path: path.join(OUT, tag + '-screen-empty.png') });
  check(tag + ': the empty Screen writes no console error', plain.errors.length === 0,
    plain.errors);
  await plain.context.close();

  const stub = await open(scheme, width);
  let answer = ALIVE;
  await stub.page.route('**/api/refresh/current', (r) => r.fulfill({ json: answer }));
  await stub.page.goto(BASE + '/');
  await noteReads(stub.page, FIRST_PULL);
  await wait(500);
  const pull = await screenState(stub.page);
  check(tag + ': under the scheduler\'s full run the Screen draws the first pull\'s sentence, ' +
    'word for word, and no table', pull.note === FIRST_PULL && pull.tables === 0, pull.note);
  check(tag + ': the status line draws the run bar above the sentence',
    pull.bar !== null && pull.bar.box.width > 0 && pull.noteBox !== null &&
    pull.bar.box.bottom <= pull.noteBox.top, { bar: pull.bar, note: pull.noteBox });
  check(tag + ': nothing is faded and no layer lies over the page',
    pull.faded.length === 0 && !pull.layer && pull.inert.length === 0,
    { faded: pull.faded, layer: pull.layer, inert: pull.inert });
  await stub.page.screenshot({ path: path.join(OUT, tag + '-screen-first-pull.png') });

  answer = ENDED;
  await noteReads(stub.page, NO_SNAPSHOT);
  const ended = await screenState(stub.page);
  check(tag + ': a first pull that ends with no snapshot ends on the old sentence, no bar',
    ended.note === NO_SNAPSHOT && ended.tables === 0 && ended.bar === null,
    { note: ended.note, status: ended.status });
  check(tag + ': the Screen under the first pull writes no console error',
    stub.errors.length === 0, stub.errors);
  await stub.context.close();
}

const PARTS = { settings, screen };
const ONLY = process.env.LOOK_ONLY ? process.env.LOOK_ONLY.split(',') : Object.keys(PARTS);
const before = await held();
if (before.full_days !== 7 || before.full_time !== '02:00') {
  console.error('the scratch schedule.json holds other values than the defaults: ' +
    JSON.stringify(before));
  process.exit(2);
}
for (const [scheme, width] of COMBOS) {
  for (const part of ONLY) await PARTS[part](scheme, width);
}
await browser.close();
console.log('passed ' + passed + ', failed ' + failures.length);
process.exit(failures.length ? 1 : 0);
