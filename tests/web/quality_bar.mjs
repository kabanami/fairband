// The Quality column's bar driven in node, for tests/web/test_quality_column.py: the bundle is
// loaded with a stub React whose hooks keep their state between draws and run an effect after a
// draw whose dependencies changed, its cleanup first, as React does, and a window that keeps the
// listeners added to it with their options and has an inner size of 1366 by 768. QualityBar is
// drawn with the props on stdin, then each step runs and the bar is drawn again:
//   {"do": "enter", "rect"}   the pointer enters the bar, whose box in the window is `rect`
//   {"do": "leave"}           the pointer leaves the bar
//   {"do": "scroll"}          a scroll anywhere: each scroll listener of the window runs
//   {"do": "unmount"}         the bar leaves the page: its effects' cleanups run
// After the first draw and each step the trace on stdout gains the place of the tooltip the bar
// draws, null for none, and the window's scroll listeners, each its options.
//
//   node quality_bar.mjs <bundle.js>  < {"props", "steps"}  > trace.json
import { readFileSync } from 'node:fs';

const bundle = readFileSync(process.argv[2], 'utf8');
const { props, steps } = JSON.parse(readFileSync(0, 'utf8'));

const states = [];
const effects = [];
let stateAt = 0;
let effectAt = 0;
const pending = [];
const React = {
  Fragment: Symbol('Fragment'),
  createElement(type, given, ...children) {
    return { type, props: Object.assign({}, given, { children }) };
  },
  cloneElement(element, given) { return { type: element.type, props: Object.assign({}, element.props, given) }; },
  forwardRef(render) { return (given) => render(given, null); },
  memo(component) { return component; },
  useState(initial) {
    const at = stateAt++;
    if (!(at in states)) states[at] = initial;
    return [states[at], (value) => { states[at] = value; }];
  },
  useRef(current) { return { current }; },
  useEffect(run, deps) {
    const at = effectAt++;
    const held = effects[at];
    if (held && deps && deps.every((d, i) => d === held.deps[i])) return;
    pending.push(() => {
      if (held && held.cleanup) held.cleanup();
      effects[at] = { deps, cleanup: run() };
    });
  },
};
const listeners = [];
const window = {
  React, innerWidth: 1366, innerHeight: 768,
  addEventListener(type, listener, options) { listeners.push({ type, listener, options }); },
  removeEventListener(type, listener, options) {
    const capture = typeof options === 'object' ? !!options.capture : !!options;
    const at = listeners.findIndex((l) => l.type === type && l.listener === listener &&
      !!(l.options && l.options.capture) === capture);
    if (at !== -1) listeners.splice(at, 1);
  },
};
new Function('window', 'React', bundle)(window, React);

let drawn = null;
function draw() {
  stateAt = 0;
  effectAt = 0;
  drawn = window.Fairband.QualityBar(props);
  while (pending.length) pending.shift()();
}
function observed() {
  const tip = drawn.props.children.find((c) => c && c.type === window.Fairband.QualityTip);
  return {
    place: tip ? tip.props.at : null,
    scroll: listeners.filter((l) => l.type === 'scroll').map((l) => l.options),
  };
}

const trace = [];
draw();
trace.push(observed());
for (const step of steps) {
  if (step.do === 'enter') {
    drawn.props.onMouseEnter({ currentTarget: { getBoundingClientRect: () => step.rect } });
  } else if (step.do === 'leave') {
    drawn.props.onMouseLeave({});
  } else if (step.do === 'scroll') {
    listeners.filter((l) => l.type === 'scroll').forEach((l) => l.listener({}));
  } else if (step.do === 'unmount') {
    effects.forEach((e) => { if (e && e.cleanup) e.cleanup(); });
    trace.push({ place: null, scroll: listeners.filter((l) => l.type === 'scroll').map((l) => l.options) });
    continue;
  }
  draw();
  trace.push(observed());
}
process.stdout.write(JSON.stringify(trace));
