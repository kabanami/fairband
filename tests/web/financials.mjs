// The company page's Financials tab driven in node (the Financials tab's design, 7.2 and 7.4;
// Review Focus 5), for tests/web/test_company_financials.py and
// tests/web/test_company_financials_chart.py: the bundle, app.js and the scripts named after it
// (company.js and company_financials.js, and the chart's, company_chart.js and
// company_financials_chart.js, where a test reads the picks) are loaded in the page's order, with
// a stub React whose useState keeps its state from one draw of the tab to the next, and a window
// whose localStorage is the driver's: none, as page.mjs has and as a browser that keeps nothing
// has; one whose every read and write throws, as a private window's may; or one holding the
// items given.
//
// The input, a JSON object on stdin: {"store": null | "throws" | {<key>: <value>, ...}, "steps"}.
// The steps, a list, each one object:
//   {"do": "stored"}                    storedScale() is read
//   {"do": "keep", "scale"}             keepScale(scale) is called
//   {"do": "mount", "answer"}           the tab opens on `answer`, drawn anew, its state new, as
//                                       when the reader opens the Financials tab, or comes back to
//                                       it from another tab; what the script keeps while the app
//                                       is open stays
//   {"do": "land", "answer"}            `answer` lands while the tab is drawn, which the page draws
//                                       as draw.financials gives it, keyed on its company: another
//                                       company's opens a new tab, its state new; the same
//                                       company's draws the tab again, its state kept
//   {"do": "press", "class", "text"}    the drawn tab's button of the class `class` whose text is
//                                       `text` is pressed, and the tab is drawn again
//   {"do": "row", "text", "key"?,       the drawn tab's row whose name is `text` is clicked, or,
//    "button"?}                         with `key`, takes that key while it has the focus, or,
//                                       with `button` true, while its button has it, the key
//                                       coming from the button; and the tab is drawn again
//   {"do": "add", "text"}               the button of the drawn tab's row whose name is `text`,
//                                       its + or its swatch, is clicked, and the tab is drawn
//                                       again
//   {"do": "drop", "pick"}              the chart's label of `pick` has its x pressed: the chart's
//                                       onDrop is called with it, and the tab is drawn again
// After each step the trace on stdout gains what it returned (storedScale's unit), whether it
// threw, the store's items (null for none or one that throws), the drawn tab's view: the
// sub-tab selected, the unit and the period pressed, null for a switch not drawn; the picks the
// tab hands its chart (null where the chart's place holds nothing); the names of the rows on the
// chart; whether a key step's event had its default prevented; and whether an add step's click
// was stopped at its button.
//
//   node financials.mjs <bundle.js> <app.js> <script.js> ...  < input.json  > trace.json
import { readFileSync } from 'node:fs';

const [bundle, app, ...scripts] = process.argv.slice(2).map((path) => readFileSync(path, 'utf8'));
const input = JSON.parse(readFileSync(0, 'utf8'));

let cells = []; // the drawn tab's state, one cell a useState, in the order it calls them
let next = 0; // the cell the next useState reads in this draw
const React = {
  Fragment: Symbol('Fragment'),
  createElement(type, given, ...children) {
    return { type, props: Object.assign({}, given, { children }) };
  },
  forwardRef(render) { return (given) => render(given, null); },
  memo(component) { return component; },
  useState(initial) {
    const at = next++;
    if (!(at in cells)) cells[at] = initial;
    return [cells[at], (value) => { cells[at] = value; }];
  },
  useRef(current) { return { current }; },
  useEffect() {},
};
const ReactDOM = { createRoot() { return { render() {} }; } };
const document = {
  body: { appendChild(node) { return node; } },
  createElement() { return {}; },
  getElementById() { return {}; },
  addEventListener() {},
};
const fetch = () => new Promise(() => {});
// A frame passes in no time: what app.js asks of the next frame, the end of the loading bar's
// count two frames after a read lands, runs at once.
const window = {
  React, ReactDOM, document, fetch, addEventListener() {}, requestAnimationFrame(run) { run(); },
};

let items = null; // the store's items, where it keeps any
if (input.store === 'throws') {
  const denied = () => { throw new Error('the store is not available'); };
  window.localStorage = { getItem: denied, setItem: denied };
} else if (input.store) {
  items = Object.assign({}, input.store);
  window.localStorage = {
    getItem(key) { return key in items ? items[key] : null; },
    setItem(key, value) { items[key] = String(value); },
  };
}

new Function('window', 'React', bundle)(window, React);
new Function('window', 'React', 'ReactDOM', 'Fairband', 'document', 'fetch', app)(
  window, React, ReactDOM, window.Fairband, document, fetch);
window.FairbandPage.onShow = window.FairbandPage.onShow || {};
window.FairbandPage.onLeave = window.FairbandPage.onLeave || {};
for (const script of scripts) {
  new Function('window', 'React', 'ReactDOM', 'Fairband', 'FairbandPage', 'document', 'fetch',
    script)(window, React, ReactDOM, window.Fairband, window.FairbandPage, document, fetch);
}
const T = window.FairbandPage.companyFinancials;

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

let props = null; // the drawn tab's props
let tree = null; // what it last drew
function draw() {
  next = 0;
  tree = T.Financials(props);
}

// The text of the button of the class `name` that is on, null where none is drawn.
function on(name, attribute) {
  const [found] = classed(tree, name).filter((e) => e.props[attribute] === 'true');
  return found ? textOf(found) : null;
}

// The rows of the drawn tab's tables that hold a line: each a tr with a th of its name first.
function rows() {
  return [...elements(tree)].filter((e) => e.type === 'tr' && e.props.onClick);
}

// A row's name: the last child of its first cell, after the row's button.
function nameOf(row) {
  const kids = [].concat(row.props.children[0].props.children);
  return textOf(kids[kids.length - 1]);
}

// The picks the tab hands its chart, null where the chart's place holds nothing.
function chartOf() {
  const [place] = classed(tree, 'app-fin__chart');
  const [chart] = [...elements(place.props.children)].filter((e) => e.props.picks);
  return chart || null;
}

function picks() {
  const chart = chartOf();
  return chart ? chart.props.picks : null;
}

const trace = [];
for (const step of input.steps) {
  let result = null;
  let threw = false;
  let prevented = false;
  let stopped = false;
  try {
    if (step.do === 'stored') result = T.storedScale();
    else if (step.do === 'keep') T.keepScale(step.scale);
    else if (step.do === 'mount' || step.do === 'land') {
      const drawn = window.FairbandPage.companyPage.draw.financials(step.answer);
      if (step.do === 'mount' || !props || drawn.props.key !== props.key) cells = [];
      props = drawn.props;
      draw();
    } else if (step.do === 'press') {
      const [button] = classed(tree, step.class).filter((e) => textOf(e) === step.text);
      button.props.onClick({});
      draw();
    } else if (step.do === 'row') {
      const [row] = rows().filter((e) => nameOf(e) === step.text);
      const own = {}; // the row, the event's currentTarget
      const event = {
        key: step.key, target: step.button ? {} : own, currentTarget: own,
        preventDefault() { prevented = true; },
      };
      if (step.key) row.props.onKeyDown(event);
      else row.props.onClick({});
      draw();
    } else if (step.do === 'add') {
      const [row] = rows().filter((e) => nameOf(e) === step.text);
      const [button] = classed(row, 'app-fin__add');
      button.props.onClick({ stopPropagation() { stopped = true; } });
      draw();
    } else if (step.do === 'drop') {
      chartOf().props.onDrop(step.pick);
      draw();
    } else throw new Error('no step ' + step.do);
  } catch (error) {
    threw = true;
  }
  trace.push({
    do: step.do,
    result,
    threw,
    prevented,
    stopped,
    store: items && Object.assign({}, items),
    view: tree && {
      tab: on('app-fin__tab', 'aria-selected'),
      unit: classed(tree, 'app-fin__scale').length ? on('app-fin__scale', 'aria-pressed') : null,
      period: classed(tree, 'app-fin__period').length ? on('app-fin__period', 'aria-pressed')
        : null,
    },
    picks: tree && picks(),
    on: tree && rows().filter((e) => String(e.props.className || '').split(' ').includes('is-on'))
      .map(nameOf),
  });
}
process.stdout.write(JSON.stringify(trace));
