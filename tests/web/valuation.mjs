// The company page's Valuation tab driven in node (spec 2026-12-05 valuation tab, 6.4 and 6.6),
// for tests/web/test_company_valuation.py and tests/web/test_company_valuation_steps.py, built as
// tests/web/moat.mjs is: the bundle, app.js, company.js, company_valuation.js and
// company_valuation_steps.js are loaded in the page's order with a stub React whose
// trees the driver expands, each component called with its props as page.mjs does, a stub
// ReactDOM, a fetch of the driver's own, answered only when a step answers it, and timers the
// driver holds until a step advances its clock. The page's own reads are not made here: a step
// hands the tab its answer as the page does once its read lands (draw.valuation), and the
// page's reload, FairbandPage.onShow.company, is a counter, and so are the Screen's reload of
// its rows, FairbandPage.reload, and the drawer's of its company, FairbandPage.reloadDetail, which
// keeps the tickers it was handed; FairbandPage.company names the page's ticker on the Valuation
// tab, and the detail the page hands the tab with its answer, read under the same ticker, names it
// as its result's symbol: the first answer's symbol until a step names another. The page's redraw
// draws the tab again on the answer last handed to it, as the page does on every render. The
// page's hook of leaving the company, FairbandPage.onLeave.company, is company.js's own.
//
// The steps, a JSON list on stdin, each one object:
//   {"do": "open", "answer", "detail"?}  the page draws the tab on `answer`, a new read each time,
//                                         with `detail` where given, the page's ticker its
//                                         result's symbol (a linked ticker's, whose answers name
//                                         the main ticker), else the detail it holds, the first
//                                         open's of the answer's own symbol
//   {"do": "type", "tag", "text"}         the row's field of `tag` comes to hold `text`; a tag
//                                         `reason:<tag>` names the row's reason field
//   {"do": "blur", "tag"}                 the row's field loses focus
//   {"do": "enter", "tag"}                Enter is pressed in the row's field
//   {"do": "choose", "tag", "value"}      the row's select is set to `value`
//   {"do": "wait", "ms"}                  the clock moves on `ms`: each timer due fires, in order
//   {"do": "press", "what"}               `save`, `discard`, `reset:<tag>` (the row's Reset),
//                                         `reason:<tag>` (the row's Add a reason), `more` (the
//                                         line of the rare rows) or `years` (the formulas panel's
//                                         link, Hide the years or Show the years) is pressed
//   {"do": "year", "year", "how"?}        the formulas panel's year is picked: a choice in its
//                                         select, or with `how` "row" a click on the year's row
//                                         of the table
//   {"do": "answer", "status", "body", "last"?}  the oldest request out lands, the newest where
//                                         `last` is true, answered `status` with `body`
//   {"do": "leave", "symbol", "main"?}    the page opens another ticker, `symbol`, on this tab:
//                                         it runs its hook of leaving as the read starts, then
//                                         draws the tab on the answer last handed to it, its
//                                         symbol `main` where given (another ticker of the same
//                                         company, its main ticker), else `symbol`, with a detail
//                                         of `symbol`
//   {"do": "away"}                        the page leaves the company, for another company on any
//                                         tab or for another view: it runs its hook of leaving
//                                         and, while the other company's read is out, draws the
//                                         tab, faded, on the answer it holds
//   {"do": "tab"}                         the page draws the tab again on the answer it holds, as
//                                         on coming back from another of the company's tabs
// After each step and the work it sets off, the trace on stdout gains: the requests the step
// made (each its method, path and JSON body), the requests still out, the times the page's
// reload ran, the times the Screen's reload ran and the tickers the drawer's reload was handed;
// each row drawn, by tag: its reason field's placeholder and text (null where none
// is open), its field's text, its "Set by" text, the sentence under it (null for none), whether
// its field has the accent (is-changed), whether it has Reset and whether its field is off; the
// lines above the rows, the rare rows' line (null for none);
// the headline figure, the refusal in its place, the state's words and whether the figures wait
// (is-waiting); the line under the bridge (null for none); whether Save and Discard are off; the
// sentence above the buttons and whether it is in the caution colour; the formulas panel, null
// for none: the year its select holds (null for a panel with no years, which has no select),
// the years of the rows marked picked, the labels of its yearly lines (Year n), those lines'
// words in order, the steps' sentences in order, whether the table is drawn, its link's words
// and whether the panels wait (is-waiting); the Warnings panel's
// words, null for none; and the tab's state (FairbandPage.companyPage.valuation) as JSON.
//
//   node valuation.mjs <bundle.js> <app.js> <company.js> <company_valuation.js>
//     <company_valuation_steps.js> [<a route's words, company_valuation_revenue.js>]
//     < steps.json  > trace.json
import { readFileSync } from 'node:fs';

const [bundle, app, ...scripts] = process.argv.slice(2)
  .map((path) => readFileSync(path, 'utf8'));
const steps = JSON.parse(readFileSync(0, 'utf8'));
const later = globalThis.setTimeout; // the driver's own wait for the work a step sets off

const React = {
  Fragment: Symbol('Fragment'),
  createElement(type, given, ...children) {
    return { type, props: Object.assign({}, given, { children }) };
  },
  cloneElement(element, given, ...children) {
    const props = Object.assign({}, element.props, given);
    if (children.length) props.children = children;
    return { type: element.type, props };
  },
  forwardRef(render) { return (given) => render(given, null); },
  memo(component) { return component; },
  useState(initial) { return [initial, () => {}]; },
  useRef(current) { return { current }; },
  useEffect() {},
  useLayoutEffect() {},
};
const ReactDOM = { createRoot() { return { render() {} }; } };
const document = {
  body: { appendChild(node) { return node; } },
  createElement() { return {}; },
  getElementById() { return { hidden: false, classList: { toggle() {} } }; },
  addEventListener() {},
};

let inFlight = []; // the requests not yet answered, oldest first: { method, url, resolve }
let fetched = []; // the requests the current step made
const fetch = (url, init) => new Promise((resolve) => {
  const method = (init && init.method) || 'GET';
  const body = init && init.body !== undefined ? JSON.parse(init.body) : null;
  fetched.push([method, url, body]);
  inFlight.push({ method, url, resolve });
});

// The page's timers, each held until the clock reaches it: { id, run, at }.
let now = 0;
let timerIds = 0;
const timers = [];
const clock = {
  setTimeout(run, ms) {
    timers.push({ id: ++timerIds, run, at: now + (ms || 0) });
    return timerIds;
  },
  clearTimeout(id) {
    const at = timers.findIndex((timer) => timer.id === id);
    if (at !== -1) timers.splice(at, 1);
  },
};

// A frame passes in no time: what app.js asks of the next frame, the end of the loading bar's
// count two frames after a read lands, runs at once.
const window = {
  React, ReactDOM, document, fetch, addEventListener() {}, requestAnimationFrame(run) { run(); },
};
new Function('window', 'React', bundle)(window, React);
new Function('window', 'React', 'ReactDOM', 'Fairband', 'document', 'fetch', app)(
  window, React, ReactDOM, window.Fairband, document, fetch);
const P = window.FairbandPage;
P.onShow = P.onShow || {};
P.onLeave = P.onLeave || {};
for (const script of scripts) {
  new Function('window', 'React', 'ReactDOM', 'Fairband', 'FairbandPage', 'document', 'fetch',
    'setTimeout', 'clearTimeout', script)(
    window, React, ReactDOM, window.Fairband, P, document, fetch, clock.setTimeout,
    clock.clearTimeout);
}
inFlight = []; fetched = []; // the screen's and the lists' own reads, unanswered, are no step's

let reloads = 0;
P.onShow.company = () => { reloads += 1; };
let screens = 0;
P.reload = () => { screens += 1; };
const details = [];
P.reloadDetail = (symbol) => { details.push(symbol); };
P.company = { symbol: 'CRVN', tab: 'valuation', id: null };
let answer = null; // the answer the page last handed the tab
let detail = null;

/* The page on the ticker of `held`, the detail it hands the tab. */
function onTicker(held) {
  detail = held;
  P.company = Object.assign({}, P.company, { symbol: held.result.symbol });
}
const C = P.companyPage;
C.redraw = () => {}; // the trace draws the tab after each step, as the page's render would

function drawn(node) {
  if (Array.isArray(node)) return node.map(drawn);
  if (node === null || typeof node !== 'object' || !node.props) return node;
  if (typeof node.type === 'function') return drawn(node.type(node.props));
  var children = drawn(node.props.children);
  return { type: node.type, props: Object.assign({}, node.props, { children: children }) };
}

function* elements(tree) {
  if (Array.isArray(tree)) { for (const child of tree) yield* elements(child); return; }
  if (tree && typeof tree === 'object' && tree.props) {
    yield tree;
    yield* elements(tree.props.children);
  }
}

function textOf(tree) {
  if (Array.isArray(tree)) return tree.map(textOf).join('');
  if (tree && typeof tree === 'object' && tree.props) return textOf(tree.props.children);
  return tree === null || tree === undefined || tree === false ? '' : String(tree);
}

function classed(tree, name) {
  return [...elements(tree)]
    .filter((e) => String(e.props.className || '').split(' ').includes(name));
}

function tab() { return answer ? drawn(C.draw.valuation(answer, detail)) : null; }

function rowOf(tree, tag) {
  return classed(tree, 'app-valuation__row').find((e) => e.props.title === tag);
}

function fieldOf(tree, tag) {
  if (tag.startsWith('reason:')) {
    const row = rowOf(tree, tag.slice(7));
    return classed(row, 'app-valuation__reason')[0];
  }
  return [...elements(rowOf(tree, tag))].find((e) => e.type === 'input' || e.type === 'select');
}

function button(tree, test) {
  return [...elements(tree)].find((e) => e.type === 'button' && test(e));
}

/* The year of a row of the table of the years: its first cell's words. */
function yearOf(row) {
  return Number(textOf([...elements(row)].find((e) => e.type === 'td')));
}

/* The formulas panel as the trace reads it, null for none. */
function formulasOf(tree) {
  const [panel] = tree ? classed(tree, 'app-valuation__formulas') : [];
  if (!panel) return null;
  const select = [...elements(panel)].find((e) => e.type === 'select');
  const lines = classed(panel, 'app-valuation__line')
    .map((line) => [textOf(classed(line, 'app-valuation__linelabel')),
      textOf(classed(line, 'app-valuation__numbers'))])
    .filter(([label]) => label.startsWith('Year '));
  const [how] = classed(tree, 'app-valuation__how');
  return {
    year: select ? select.props.value : null,
    picked: classed(panel, 'is-picked').map(yearOf),
    labels: [...new Set(lines.map(([label]) => label))],
    numbers: lines.map(([, words]) => words),
    said: classed(panel, 'app-valuation__steptext').map(textOf),
    table: classed(panel, 'app-valuation__years').length > 0,
    toggle: textOf(classed(panel, 'app-valuation__toggle')),
    waiting: String(how.props.className).split(' ').includes('is-waiting'),
  };
}

/* The Warnings panel's words, each flag's, null for none. */
function warningsOf(tree) {
  const [panel] = tree ? classed(tree, 'app-valuation__warnings') : [];
  if (!panel) return null;
  return [...elements(panel)].filter((e) => e.type === 'li')
    .map((li) => textOf([...elements(li)].find((e) => e.type === 'p')));
}

function seen() {
  const tree = tab();
  const rows = {};
  for (const row of tree ? classed(tree, 'app-valuation__row') : []) {
    const field = [...elements(row)].find((e) => e.type === 'input' || e.type === 'select');
    const [who] = classed(row, 'app-valuation__who');
    const [sentence] = classed(row, 'app-valuation__refusal');
    const [reason] = classed(row, 'app-valuation__reason');
    rows[row.props.title] = {
      reason: reason ? [reason.props.placeholder, reason.props.value] : null,
      field: field.props.value,
      setBy: textOf(who),
      sentence: sentence ? textOf(sentence) : null,
      accent: String(row.props.className).split(' ').includes('is-changed'),
      reset: !!button(row, (e) => textOf(e) === 'Reset'),
      off: !!field.props.disabled,
    };
  }
  const one = (name) => {
    const [found] = tree ? classed(tree, name) : [];
    return found ? textOf(found) : null;
  };
  const [hero] = tree ? classed(tree, 'app-valuation__hero') : [];
  const [figure] = hero ? classed(hero, 'figure-lg') : [];
  const [status] = tree ? classed(tree, 'app-valuation__status') : [];
  const save = tree && button(tree, (e) => textOf(e) === 'Save as the reviewed value');
  const discard = tree && button(tree, (e) => textOf(e) === 'Discard changes');
  return {
    fetched,
    out: inFlight.map((f) => [f.method, f.url]),
    reloads,
    screens,
    details: details.slice(),
    rows,
    ended: one('app-valuation__ended'),
    leftOut: one('app-valuation__leftout'),
    more: one('app-valuation__more'),
    headline: figure ? textOf(figure) : null,
    refusal: hero ? (classed(hero, 'app-refusal').map(textOf)[0] || null) : null,
    state: one('app-valuation__state'),
    waiting: tree ? classed(tree, 'is-waiting').length > 0 : false,
    held: one('app-valuation__held'),
    save: save ? !!save.props.disabled : null,
    discard: discard ? !!discard.props.disabled : null,
    status: status ? textOf(status) : null,
    caution: status ? String(status.props.className).split(' ').includes('is-refused') : null,
    formulas: formulasOf(tree),
    warnings: warningsOf(tree),
    valuation: JSON.parse(JSON.stringify(C.valuation)),
  };
}

const trace = [];
for (const step of steps) {
  fetched = [];
  const tree = tab();
  if (step.do === 'open') {
    answer = step.answer;
    if (step.detail) onTicker(step.detail);
    else if (!detail) onTicker({ result: { symbol: answer.symbol } });
    tab();
  } else if (step.do === 'type') {
    fieldOf(tree, step.tag).props.onChange({ target: { value: step.text } });
  } else if (step.do === 'blur') {
    fieldOf(tree, step.tag).props.onBlur({ target: {} });
  } else if (step.do === 'enter') {
    fieldOf(tree, step.tag).props.onKeyDown({ key: 'Enter', preventDefault() {} });
  } else if (step.do === 'choose') {
    fieldOf(tree, step.tag).props.onChange({ target: { value: step.value } });
  } else if (step.do === 'wait') {
    now += step.ms;
    for (;;) {
      const due = timers.filter((timer) => timer.at <= now).sort((a, b) => a.at - b.at)[0];
      if (!due) break;
      timers.splice(timers.indexOf(due), 1);
      due.run();
    }
  } else if (step.do === 'press') {
    const [what, tag] = step.what.split(':');
    const where = tag ? rowOf(tree, step.what.slice(what.length + 1)) : tree;
    const words = { save: 'Save as the reviewed value', discard: 'Discard changes',
      reset: 'Reset', reason: 'Add a reason' };
    const pressed = what === 'more'
      ? classed(tree, 'app-valuation__more').map((e) => button(e, () => true))[0]
      : what === 'years' ? classed(tree, 'app-valuation__toggle')[0]
        : button(where, (e) => textOf(e) === words[what]);
    pressed.props.onClick({ preventDefault() {} });
  } else if (step.do === 'year') {
    const [panel] = classed(tree, 'app-valuation__formulas');
    if (step.how === 'row') {
      classed(panel, 'is-year').find((row) => yearOf(row) === step.year).props.onClick({});
    } else {
      const select = [...elements(panel)].find((e) => e.type === 'select');
      select.props.onChange({ target: { value: String(step.year) } });
    }
  } else if (step.do === 'answer') {
    const found = step.last ? inFlight[inFlight.length - 1] : inFlight[0];
    if (found) {
      inFlight.splice(inFlight.indexOf(found), 1);
      const status = step.status || 200;
      found.resolve({ ok: status < 400, status, json: () => Promise.resolve(step.body) });
    }
  } else if (step.do === 'leave') {
    if (P.onLeave.company) P.onLeave.company();
    onTicker({ result: Object.assign({}, detail.result, { symbol: step.symbol }) });
    answer = Object.assign({}, answer, { symbol: step.main || step.symbol });
    tab();
  } else if (step.do === 'away') {
    if (P.onLeave.company) P.onLeave.company();
  } else if (step.do !== 'tab') {
    throw new Error('no step ' + step.do);
  }
  await new Promise((done) => later(done, 0));
  trace.push(seen());
}
process.stdout.write(JSON.stringify(trace));
