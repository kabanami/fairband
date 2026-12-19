// The Automatic updates block driven in node (spec 2026-11-27 automatic refresh, 4.5), for
// tests/web/test_automatic_page.py: the bundle, app.js and automatic.js are loaded as
// tests/web/page.mjs loads them, with a stub React and the few browser objects app.js touches,
// and with a fetch of the driver's own, which a step answers, oldest first, so the steps say
// exactly when each read and save lands. FairbandPage.prices is a stub that counts its asks.
//
// The block is drawn from FairbandPage.automatic.section and its controls are used through the
// handlers that tree holds, as the reader uses them. The steps, a JSON list on stdin, each one
// object:
//   {"do": "load"}                        the Settings view opens (FairbandPage.automatic.load)
//   {"do": "answer", "status", "body"}    the oldest fetch in flight answers
//   {"do": "fail", "message"}             the oldest fetch in flight fails, as on the network
//   {"do": "tick", "name", "checked"}     the field's box is ticked or unticked
//   {"do": "type", "name", "text"}        the field's text becomes `text`
//   {"do": "leave", "name"}               the field is left
//   {"do": "enter", "name"}               Enter is pressed in the field
//   {"do": "reset", "name"}               the field's Reset is pressed
// After each step and the work it sets off, the trace on stdout gains what the step fetched (each
// request's method, path and JSON body), the fetches still in flight, the prices' asks so far, the
// control focused last, and each row the block draws, by name: what its control shows (the box's
// tick or the field's text), its aria-invalid, its refusal's sentence and whether Reset stands.
//
//   node automatic.mjs <bundle.js> <app.js> <automatic.js>  < steps.json  > trace.json
import { readFileSync } from 'node:fs';

const [bundle, app, automatic] = [process.argv[2], process.argv[3], process.argv[4]].map(
  (path) => readFileSync(path, 'utf8'));
const steps = JSON.parse(readFileSync(0, 'utf8'));

const React = {
  Fragment: Symbol('Fragment'),
  createElement(type, given, ...children) {
    return { type, props: Object.assign({}, given, { children }) };
  },
  forwardRef(render) { return (given) => render(given, null); },
  memo(component) { return component; },
  useState(initial) { return [initial, () => {}]; },
  useRef(current) { return { current }; },
  useEffect() {},
};
const ReactDOM = { createRoot() { return { render() {} }; } };
let focused = null; // the id of the control focused last
const document = {
  body: { appendChild(node) { return node; } },
  createElement() { return {}; },
  getElementById(id) { return { focus() { focused = id; } }; },
  addEventListener() {},
};

let inFlight = []; // the fetches not yet answered, oldest first: { resolve, reject }
let fetched = []; // the requests the current step made
const fetch = (url, init) => new Promise((resolve, reject) => {
  const body = init && init.body !== undefined ? JSON.parse(init.body) : null;
  fetched.push([(init && init.method) || 'GET', url, body]);
  inFlight.push({ resolve, reject });
});

// A frame passes in no time: what app.js asks of the next frame, the end of the loading bar's
// count two frames after a read lands, runs at once.
const window = {
  React, ReactDOM, document, fetch, addEventListener() {}, requestAnimationFrame(run) { run(); },
};
new Function('window', 'React', bundle)(window, React);
new Function('window', 'React', 'ReactDOM', 'Fairband', 'document', 'fetch', app)(
  window, React, ReactDOM, window.Fairband, document, fetch);
const P = window.FairbandPage;
let asks = 0;
P.prices = { ask() { asks += 1; } };
new Function('window', 'React', 'ReactDOM', 'Fairband', 'FairbandPage', 'document', 'fetch',
  automatic)(window, React, ReactDOM, window.Fairband, P, document, fetch);
inFlight = []; fetched = []; // the screen's own load, which no step answers

const redraw = () => {};

// The elements of a tree as created, not drawn: a component's element is kept, not called.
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
  return [...elements(tree)].filter(
    (e) => String(e.props.className || '').split(' ').includes(name));
}

// The row of the field `name` as the block draws it now.
function rowOf(name) {
  const row = classed(P.automatic.section(redraw), 'app-set__row')
    .find((e) => e.props['data-automatic'] === name);
  if (!row) throw new Error('no row ' + name);
  return row;
}

function control(name) {
  return [...elements(rowOf(name))].find((e) => e.type === 'input');
}

function answered(step) {
  const call = inFlight.shift();
  if (!call) throw new Error('no fetch in flight to answer');
  if (step.do === 'fail') { call.reject(new Error(step.message)); return; }
  const body = step.body;
  call.resolve({
    ok: step.status >= 200 && step.status < 300,
    status: step.status,
    json: () => (body === undefined ? Promise.reject(new Error('not JSON'))
      : Promise.resolve(body)),
  });
}

// Each row the block draws, by name; none before the form has loaded.
function drawn() {
  const rows = {};
  for (const row of classed(P.automatic.section(redraw), 'app-set__row')) {
    const input = [...elements(row)].find((e) => e.type === 'input');
    const [error] = classed(row, 'app-set__error');
    rows[row.props['data-automatic']] = {
      shows: input.props.type === 'checkbox' ? input.props.checked : input.props.value,
      invalid: input.props['aria-invalid'],
      error: error ? textOf(error) : null,
      reset: classed(row, 'app-set__reset').length > 0,
    };
  }
  return rows;
}

const trace = [];
for (const step of steps) {
  fetched = [];
  const field = step.name ? control(step.name).props : null;
  if (step.do === 'load') P.automatic.load(redraw);
  else if (step.do === 'answer' || step.do === 'fail') answered(step);
  else if (step.do === 'tick') field.onChange({ target: { checked: step.checked } });
  else if (step.do === 'type') field.onChange({ target: { value: step.text } });
  else if (step.do === 'leave') field.onBlur();
  else if (step.do === 'enter') field.onKeyDown({ key: 'Enter' });
  else if (step.do === 'reset') classed(rowOf(step.name), 'app-set__reset')[0].props.onClick();
  else throw new Error('no step ' + step.do);
  await new Promise((done) => setTimeout(done, 0));
  trace.push({ do: step.do, fetched, inFlight: inFlight.length, asks, focused, rows: drawn() });
}
process.stdout.write(JSON.stringify(trace));
