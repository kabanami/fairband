/* The company page's Research tab, its Slides view (spec 2026-12-17 slides view, 9, 10, 12, 13
   and 14), loaded after company_research_records.js, whose tab calls it as it draws: the report
   shown as its slides, the deck an agent wrote, read from GET /api/reports/{id}/slides once a
   report, each figure it draws given by the read. It writes nothing and computes no figure; it
   formats only a figure's all-zero decimals away (tidy: 9.0% as 9%, $291.00 as $291; $12.50 and
   1.20x stay), and a figure of the server's as the page writes one.

   The view: the list at the left, in the place of the Report view's section list, the slides'
   names and numbers, the one shown marked, and under them the reports on file as the Report
   view's list draws them (FairbandPage.research.files); at the right every slide's frame, each in
   the tree on every draw, 1200 by 675 CSS px drawn at that size and scaled whole, so a slide's
   lines break the same at every width; under them Previous, Next, the slide's number of all and
   the switch One slide | All slides. One slide shows the frame marked; All slides every frame,
   one under the other, the switch above them; Full window the marked frame alone over the page,
   as large as the window holds, with Close, and Esc leaves it. A frame: its number and its name
   over its title, the agent's statement; its body, which the map `slides` draws by the slide's
   key, a key with no function drawing the title alone; and its foot, the report's ticker, the
   company's name, the day of the report and its writer, what the figures are in where the tab
   says (FairbandPage.currencyLine), and the slide's number of all. The numbers are the read's:
   a slide the document leaves out is not in the read, and the numbers close up.

   A body: the agent's fields in the places of the mockup the founder judged, its heads as bands,
   the server's figures (slide.server) and the business's shares (slide.shares) where the read
   has them, a part with nothing to show left out. Each quantity of a field of words, as the
   number check reads it (cited), and each figure or range field stands in a figure's span, its
   hover its footnote from the read's notes, keyed by the field's path; no footnote mark stands
   on a slide. A figure with a sign takes its direction's colour (signed).

   The scale: the frames' zoom, set on the view's root as --zoom before the browser paints and
   again as the window or the panel changes size, the panel's width over the frame's, made
   smaller where the window is lower than the frame at that size and its steps under it, never
   under four fifths where the width allows four fifths, the page scrolling then (the mockup's
   rule); in Full window the largest the window holds with the steps under the frame. Print
   draws every frame at its own size, one a page (index.html), so it needs no listener: Save as
   PDF is the browser's print.

   The keys: the left and right arrows move a slide while the view is drawn and the focus is in
   no field, Esc leaves Full window; one listener on the document, added once the view is drawn
   and taken away with it.

   What the tab and the tests use, on FairbandPage.researchSlides: deck(report, entry), the deck
   of `report` from a cache by report id, read once, and the page drawn again when it lands:
   { none: true } where the report's revision `entry` has no deck, as it is read where the server
   says it has none, { loading: true } while the read is out, { error } with the server's
   sentence, or { body }, the read's answer; actions(act), the bar's two buttons in this view,
   Full window and Save as PDF, reading the slides' state from act.slidesState and changing it
   with act.slides(next); draw(answer, detail, state, act), the view, the slides' state `state`
   { at, all, full }, act.currency the line of what the figures are in; slide(slide, deck, foot,
   on), one frame, marked where it is `on`; slides, the bodies by key, (slide, deck) -> element;
   tidy(text); cited(path, words, notes), a field of words with its figures; and NONE, the
   sentence of a report with no deck. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  var C = P.companyPage;

  var W = 1200; /* the frame's width, CSS px */
  var H = 675; /* its height */
  var BODY = 1112; /* a slide's body's width: the frame's less its padding */
  var FLOOR = 0.8; /* the least scale where the width allows it: the page scrolls under it */
  var STEPS = 56; /* the room under a frame for its steps and the page's foot */
  var NONE = 'This report has no slides. An agent writes the slides when it writes a report.';
  var READING = 'Reading the slides.';
  var DECKS = {}; /* each report's deck by its id: { loading } | { none } | { error } | { body } */
  var slides = {}; /* each slide's body by its key, (slide, deck) -> element */

  /* -------------------------------------------------------------------------------- figures */

  /* `text` with each figure's all-zero decimals taken off: 9.0% is 9%, $291.00 is $291, and a
     figure with any other decimal keeps it ($12.50, 1.20x, 10.05). */
  function tidy(text) {
    return String(text).replace(/(\d)\.0+(?!\d)/g, '$1');
  }

  function two(n) { return n < 10 ? '0' + n : String(n); }

  /* The number check's reading of the quantities of a field of words (reports/check.py,
     quantities), by which the read keys a quantity's footnote: a number led by a currency's sign,
     the letters of a currency before it or not; a decimal in a one-letter scale; a number with a
     percentage, a multiple, a scale word, points or years after it; else a number of two digits
     or more that is no year, or a decimal. A link, a date, a day beside a month's name and a
     list's number at a line's start are no quantity, nor is a number after "section" or "item". */
  var SIGNS = '$€£¥';
  var NUMBER = '\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|\\d+(?:\\.\\d+)?';
  var UNIT_WORDS = [
    'thousand', 'million', 'billion', 'trillion', 'percentage points?', 'basis points?',
    'percent', 'per cent', 'years?', 'bps', 'bp', 'bn', 'mn', 'mm', 'pp', 'tn'
  ].map(function (words) { /* in any case, a space any white space */
    return words.replace(/[a-z]/g, function (c) { return '[' + c + c.toUpperCase() + ']'; })
      .replace(/ /g, '\\s+');
  }).join('|');
  var UNIT_AFTER = '(?:\\s?%|\\s?[x×](?![A-Za-z0-9])|X(?![A-Za-z0-9])|\\s?(?:' + UNIT_WORDS +
    ')\\b)';
  var MONTH = '(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?' +
    '|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?![a-z])';
  var QUANTITY = new RegExp('(?<![\\w.,/' + SIGNS + '])(?<![A-Za-z]-)\\(?[−-]?(?:' +
    '(?:[A-Z]{1,3})?[' + SIGNS + ']\\s?[−-]?(?:' + NUMBER + ')(?:[A-Za-z]+|' + UNIT_AFTER + ')?' +
    '|(?:\\d{1,3}(?:,\\d{3})+|\\d+)\\.\\d+[mbktMBKT](?![A-Za-z0-9])' +
    '|(?:' + NUMBER + ')' + UNIT_AFTER + '?' +
    ')\\)?(?!\\w)(?![.,]\\d)(?!-[A-Z]\\b)', 'g');
  var CARRIES_A_UNIT = new RegExp('\\d' + UNIT_AFTER + '\\)?$');
  var NOT_QUANTITIES = new RegExp('https?://\\S+|\\b\\d{4}-\\d{2}-\\d{2}\\b' +
    '|^\\s*\\d{1,2}[.)][^\\S\\r\\n]' +
    '|(?<![\\d.,' + SIGNS + '])(?<![' + SIGNS + ']\\s)\\b\\d{1,2}\\s+' + MONTH +
    '|' + MONTH + '\\.?\\s+\\d{1,2}\\b(?![.,]\\d|' + UNIT_AFTER + ')', 'gm');
  var SECTION_NUMBER = /(?:\bsections?|§|\bitems?)\s*$/i;

  /* The quantities of `text`, each { at, text } as written, in order (above). */
  function quantities(text) {
    var blanked = text.replace(NOT_QUANTITIES, function (m) { return ' '.repeat(m.length); });
    var found = [];
    var m;
    QUANTITY.lastIndex = 0;
    while ((m = QUANTITY.exec(blanked)) !== null) {
      var token = m[0];
      var core = token.replace(/^[()]+|[()]+$/g, '');
      var digits = core.replace(/^[−-]+/, '').replace(/,/g, '');
      var year = /^\d+$/.test(core) && Number(core) >= 1990 && Number(core) <= 2099;
      if (/[$€£¥]/.test(token) || CARRIES_A_UNIT.test(token) ||
        (!SECTION_NUMBER.test(blanked.slice(0, m.index)) &&
          (core.indexOf('.') >= 0 || (digits.length >= 2 && !year)))) {
        found.push({ at: m.index, text: token });
      }
    }
    return found;
  }

  /* The class of a figure's direction: up for one that opens with +, down for one that opens with
     a minus sign or a hyphen, none for any other. */
  function signed(text) {
    var t = String(text);
    return /^\+/.test(t) ? 'app-slides__dir--up' : /^[−-]/.test(t) ? 'app-slides__dir--down' : '';
  }

  function tone(text) {
    var dir = signed(text);
    return dir ? ' ' + dir : '';
  }

  /* `words`, the field of words at `path`, with each quantity in a span.figure, tidied, its sign's
     colour on it, a + before it in the span too, and its hover the footnote `notes` hold under
     the path and the quantity as written, where there is one. */
  function cited(path, words, notes) {
    var text = String(words);
    var own = (notes && notes[path]) || {};
    var out = [];
    var last = 0;
    quantities(text).forEach(function (q, i) {
      var plus = q.at > last && text.charAt(q.at - 1) === '+' ? '+' : '';
      var start = q.at - plus.length;
      if (start > last) out.push(text.slice(last, start));
      out.push(h('span', {
        key: i, className: 'figure app-slides__num' + tone(plus + q.text),
        title: Object.prototype.hasOwnProperty.call(own, q.text) ? own[q.text] : undefined
      }, plus + tidy(q.text)));
      last = q.at + q.text.length;
    });
    if (last < text.length) out.push(text.slice(last));
    return out;
  }

  /* Every footnote `notes` hold under `path`, one a line, in the order of their figures, each
     once; none where it holds none. */
  function footnotes(path, notes) {
    var own = (notes && notes[path]) || {};
    var lines = [];
    Object.keys(own).forEach(function (k) { if (lines.indexOf(own[k]) < 0) lines.push(own[k]); });
    return lines.length ? lines.join('\n') : undefined;
  }

  /* A figure or a range field at `path`, whole: tidied, its sign's colour on it, its hover every
     footnote under its path; in a span of the class `className`, the inline figure's when none. */
  function figure(path, text, notes, className) {
    return h('span', {
      className: (className || 'app-slides__num') + tone(text), title: footnotes(path, notes)
    }, tidy(text));
  }

  /* A figure of the server's, as the page's formats write it, tidied: a price a share, a
     multiple, a fraction as a percentage. */
  function money(v) { return tidy(F.formatMoney(v)); }
  function multiple(v) { return tidy(C.multiple(v)); }
  function percent(v) { return tidy(F.formatPercent(v)); }

  /* The scales of a bar's figure, largest first: the least amount each draws and its letter. */
  var SCALES = [[1e12, 'T'], [1e9, 'B'], [1e6, 'M'], [1e3, 'K'], [1, '']];

  /* `n`, an amount in its scale, at three figures, with no zero at the end of its decimals: 8.7,
     not 8.70, and 4, not 4.00; a zero of the whole part stays (520, 100, 1.05). */
  function three(n) {
    var shown = n.toFixed(n >= 100 ? 0 : n >= 10 ? 1 : 2);
    return shown.indexOf('.') < 0 ? shown : shown.replace(/0+$/, '').replace(/\.$/, '');
  }

  /* An amount on a chart's bar: three figures in its scale, trillions, billions, millions or
     thousands, no needless zero (8.7B, 4B), with the minus sign; the chart's head names the
     currency. The scale is one up where the amount rounded at it reaches a thousand, as
     company.js's `big` carries: 999.6 million is 1B, not 1000M. `big` itself writes 21.40B and
     no thousands, so the bar keeps its three figures. */
  function compact(v) {
    var a = Math.abs(v);
    var i = 0;
    while (i < SCALES.length - 1 && a < SCALES[i][0]) i++;
    while (i > 0 && Number(three(a / SCALES[i][0])) >= 1000) i--;
    var shown = three(a / SCALES[i][0]) + SCALES[i][1];
    return tidy((v < 0 && /[1-9]/.test(shown) ? '−' : '') + shown);
  }

  function dash() { return h('span', { className: 'app-slides__dash' }, '—'); }

  /* ---------------------------------------------------------------------------------- the read */

  /* The deck of `report`, whose revision in the tab's list is `entry` (module comment). */
  function deck(report, entry) {
    if (!entry || !entry.hasSlides) return { none: true };
    if (!Object.prototype.hasOwnProperty.call(DECKS, report.id)) {
      DECKS[report.id] = { loading: true };
      read(report.id);
    }
    return DECKS[report.id];
  }

  /* The read of report `id`'s deck with the page's request header; what it gives kept under the
     id, and the page drawn again. A 404 whose body says the report has no slides is a deck of
     none; any other refusal the server's sentence; a read that fails, or an answer that cannot
     be read, the error's words, so the view never waits on a read that ended. */
  function read(id) {
    fetch('/api/reports/' + encodeURIComponent(id) + '/slides', {
      headers: { 'X-Fairband-Request': '1' }
    }).then(function (response) {
      if (response.ok) return response.json().then(function (body) { return { body: body }; });
      return response.json().catch(function () { return null; }).then(function (body) {
        var detail = body ? body.detail : null;
        if (response.status === 404 && detail && detail.reason === 'no slides') {
          return { none: true };
        }
        return {
          error: typeof detail === 'string' ? detail : 'the server answered ' + response.status
        };
      });
    }).catch(function (err) {
      return { error: err && err.message ? err.message : String(err) };
    }).then(function (got) {
      DECKS[id] = got;
      C.redraw();
    });
  }

  /* The revision of the tab's report in its list of reports on file; null where it is not
     there. */
  function entryOf(answer) {
    var id = answer.report.id;
    return answer.reports.filter(function (r) { return r.id === id; })[0] || null;
  }

  /* ---------------------------------------------------------------------------------- the bar */

  /* The bar's right side in this view: Full window, which sets the slides' state's full, and
     Save as PDF, the browser's print. */
  function actions(act) {
    return [
      h(F.Button, {
        key: 'full', size: 'sm', className: 'app-slides__window',
        onClick: function () { act.slides(Object.assign({}, act.slidesState, { full: true })); }
      }, 'Full window'),
      h(F.Button, {
        key: 'print', size: 'sm', className: 'app-slides__print',
        onClick: function () { window.print(); }
      }, 'Save as PDF')
    ];
  }

  /* --------------------------------------------------------------------------------- the view */

  /* The view on the tab's `answer` and the company's `detail` (module comment): one sentence
     while the deck is read, where it failed and where the report has none, else the list, the
     frames and the steps. */
  function draw(answer, detail, state, act) {
    var got = deck(answer.report, entryOf(answer));
    if (got.none) return h('p', { className: 'body app-slides__none' }, NONE);
    if (got.loading) return h('p', { className: 'body app-slides__wait' }, READING);
    if (got.error) {
      return h('p', { className: 'body app-refusal app-slides__error' },
        'The slides did not load: ' + String(got.error).replace(/\.$/, '') + '.');
    }
    var body = got.body;
    var count = body.slides.length;
    var at = Math.max(0, Math.min(state.at, count - 1));
    var foot = footOf(body, detail, act, count);
    var set = function (patch) { act.slides(Object.assign({}, state, patch)); };
    return h('div', {
      className: 'app-slides' + (state.all ? ' app-slides--all' : '') +
        (state.full ? ' app-slides--full' : '')
    },
      list(answer, body.slides, state.all ? -1 : at, set),
      h('div', { className: 'app-slides__main' },
        body.slides.map(function (s, i) { return slide(s, body, foot, i === at); }),
        steps(at, count, state, set)),
      h(Keys, { at: at, count: count, full: state.full, all: state.all, set: set }));
  }

  /* What a frame's foot says: the report's ticker; the company's name, the day of the report
     and its writer; what the figures are in; and the count of the slides. */
  function footOf(body, detail, act, total) {
    var report = body.report;
    var company = detail && detail.company ? detail.company.name : null;
    var words = [company, 'report of ' + C.day(P.localIso(report.createdAt)),
      report.actor || report.principal].filter(Boolean).join(' · ');
    return { symbol: report.symbol, words: words, currency: act.currency || '', total: total };
  }

  /* The list: the slides' names and numbers, the one at `on` marked, a press showing it alone;
     under them the reports on file. */
  function list(answer, all, on, set) {
    return h('nav', { className: 'app-research__list app-slides__list', 'aria-label': 'The slides' },
      h('div', { className: 'app-research__group' },
        h('p', { className: 'label app-research__grouphead' }, 'Slides'),
        h('ul', { className: 'app-research__links' }, all.map(function (s, i) {
          return h('li', { key: s.key }, h('button', {
            type: 'button',
            className: 'control app-research__link app-slides__link' + (i === on ? ' is-on' : ''),
            'aria-current': i === on ? 'true' : null,
            onClick: function () { set({ at: i, all: false }); }
          }, h('span', null, s.name),
            h('span', { className: 'figure-sm app-research__n' }, String(s.n))));
        }))),
      P.research.files(answer));
  }

  /* One frame (module comment), marked where it is `on`, its title a field of words (cited). */
  function slide(s, body, foot, on) {
    var drawn = Object.prototype.hasOwnProperty.call(slides, s.key) ? slides[s.key](s, body)
      : null;
    return h('section', {
      key: s.key, className: 'app-slides__frame' + (on ? ' is-on' : ''), 'data-slide': s.key,
      'aria-label': s.name
    },
      h('p', { className: 'app-slides__eyebrow' },
        h('span', { className: 'app-slides__n' }, two(s.n)), ' ', s.name),
      h('h2', { className: 'app-slides__title' }, cited(s.key + '.title', s.fields.title,
        body.notes)),
      h('div', { className: 'app-slides__body' }, drawn),
      h('p', { className: 'app-slides__foot' },
        h('span', { className: 'app-slides__who' },
          h('span', { className: 'ticker' }, foot.symbol), ' ', foot.words),
        foot.currency ? h('span', { className: 'app-slides__currency' }, foot.currency) : null,
        h('span', { className: 'app-slides__number' }, s.n + ' / ' + foot.total)));
  }

  /* Previous and Next, each off at its end, the slide's number of all, and the switch One
     slide | All slides; in Full window Close in the switch's place. */
  function steps(at, count, state, set) {
    return h('div', { className: 'app-slides__nav' },
      h(F.Button, {
        size: 'sm', disabled: at === 0, onClick: function () { set({ at: at - 1, all: false }); }
      }, 'Previous'),
      h(F.Button, {
        size: 'sm', disabled: at === count - 1,
        onClick: function () { set({ at: at + 1, all: false }); }
      }, 'Next'),
      h('span', { className: 'figure-sm app-slides__count' }, (at + 1) + ' / ' + count),
      state.full
        ? h(F.Button, { size: 'sm', onClick: function () { set({ full: false }); } }, 'Close')
        : h('div', {
          className: 'app-slides__switch', role: 'group', 'aria-label': 'How many slides show'
        }, mode('One slide', !state.all, function () { set({ all: false }); }),
          mode('All slides', state.all, function () { set({ all: true }); })));
  }

  function mode(words, on, press) {
    return h('button', {
      type: 'button', className: 'control app-slides__mode', 'aria-pressed': on ? 'true' : 'false',
      onClick: press
    }, words);
  }

  /* ------------------------------------------------------------------- the keys and the scale */

  /* Whether `target` takes typing: a field, a list to choose from or editable text. */
  function typing(target) {
    return !!target && (target.isContentEditable === true ||
      /^(INPUT|TEXTAREA|SELECT)$/.test(String(target.tagName)));
  }

  /* The top of `el` from the top of the window with every box above it scrolled to its start. */
  function top(el) {
    var y = el.getBoundingClientRect().top;
    for (var up = el.parentElement; up; up = up.parentElement) y += up.scrollTop;
    return y;
  }

  /* The frames' scale in the view `root` (module comment). */
  function scale(root, full) {
    if (full) return Math.min(window.innerWidth / W, (window.innerHeight - STEPS) / H) * 0.985;
    var main = root.querySelector('.app-slides__main');
    var byWidth = main.clientWidth / W;
    var byHeight = (window.innerHeight - top(main) - STEPS) / H;
    return Math.max(Math.min(byWidth, byHeight), Math.min(byWidth, FLOOR));
  }

  /* What the view does beside drawing: the keys' one listener, and the frames' scale set before
     the browser paints and again as the window or the panel changes size. Draws nothing. */
  function Keys(props) {
    var latest = React.useRef(props);
    latest.current = props;
    React.useEffect(function () {
      function key(e) {
        var p = latest.current;
        if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || typing(e.target)) return;
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
          var next = p.at + (e.key === 'ArrowRight' ? 1 : -1);
          if (next < 0 || next >= p.count) return;
          e.preventDefault();
          p.set({ at: next, all: false });
        } else if (e.key === 'Escape' && p.full) {
          p.set({ full: false });
        }
      }
      document.addEventListener('keydown', key);
      return function () { document.removeEventListener('keydown', key); };
    }, []);
    React.useLayoutEffect(function () {
      var root = document.querySelector('.app-slides');
      if (!root) return undefined;
      var full = props.full;
      function fit() { root.style.setProperty('--zoom', String(scale(root, full))); }
      fit();
      window.addEventListener('resize', fit);
      var watch = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(fit);
      if (watch) watch.observe(root.querySelector('.app-slides__main'));
      return function () {
        window.removeEventListener('resize', fit);
        if (watch) watch.disconnect();
      };
    }, [props.full, props.all]);
    return null;
  }

  /* ---------------------------------------------------------------------------- the builders */

  /* A head as a band: `words` in capitals on the sunken ground, as wide as its block; with a
     `tone`, a key of its colour before them (up, down or flat; a group of The business slide's,
     group-1 to group-3); with a `side`, a text or an element at its right. */
  function band(words, tone, side) {
    return h('div', { className: 'app-slides__band' + (tone ? ' app-slides__band--' + tone : '') },
      h('span', { className: 'app-slides__band-name' },
        tone ? h('i', { className: 'app-slides__band-key', 'aria-hidden': 'true' }) : null, words),
      side == null ? null : h('span', { className: 'app-slides__band-side' }, side));
  }

  /* The texts of the list field at `path`, numbered. */
  function numbered(path, items, notes) {
    return h('ol', { className: 'app-slides__ol' }, items.map(function (t, i) {
      return h('li', { key: i }, h('span', null, cited(path + '[' + i + ']', t, notes)));
    }));
  }

  /* A figure over its label, or beside it in a `row`. */
  function stat(key, shown, label, row) {
    return h('div', { key: key, className: 'app-slides__stat' + (row ? ' app-slides__stat--row' : '') },
      shown, h('span', { className: 'app-slides__stat-label' }, label));
  }

  /* The list field of facts at `path`, each a figure and its label, a fact a row. */
  function facts(path, items, notes) {
    return items.map(function (x, i) {
      var at = path + '[' + i + ']';
      return stat(i, figure(at + '.figure', x.figure, notes, 'app-slides__figure'),
        cited(at + '.label', x.label, notes), true);
    });
  }

  /* A name and its figure a line, each [label, figure]; a pair with no figure left out. */
  function pairs(rows) {
    var shown = rows.filter(function (r) { return r[1] != null; });
    if (!shown.length) return null;
    return h('ul', { className: 'app-slides__pairs' }, shown.map(function (r) {
      return h('li', { key: r[0], className: 'app-slides__pair' },
        h('span', { className: 'app-slides__label' }, r[0]),
        h('span', { className: 'app-slides__figure' }, r[1]));
    }));
  }

  /* A table's head, `columns` each [words, figure], a figure's column at the right. */
  function head(columns) {
    return h('thead', null, h('tr', null, columns.map(function (c, i) {
      return h('th', { key: i, className: 'app-slides__th' + (c[1] ? ' app-slides__fig' : '') },
        c[0]);
    })));
  }

  /* A cell of a figure at the right, or a dash where there is none. */
  function cell(key, shown, className) {
    return h('td', { key: key, className: 'app-slides__fig' + (className ? ' ' + className : '') },
      shown == null ? dash() : shown);
  }

  /* -------------------------------------------------------------------------------- the bodies */

  /* 1. The call: the thesis and the three reasons for and the three main risks at the left; at
     the right the value a share under its head and the stance, the meter on the value, its
     levels and the price, the levels and the forward P/E at the value and at the price, what the
     price needs, and the three days. On a refused snapshot the refusal's sentence in the value's
     place and no meter, level or multiple, the price in the days' line. */
  function call(slide, deck) {
    var f = slide.fields;
    var s = slide.server || {};
    var notes = deck.notes;
    var levels = s.levels || {};
    var pe = s.peForward || {};
    var drawn = s.value != null && s.price != null && levels.fairLow != null &&
      levels.fairHigh != null;
    return h('div', { className: 'app-slides__cols app-slides__call' },
      h('div', { className: 'app-slides__stack' },
        h('p', { className: 'app-slides__lead' }, cited('call.thesis', f.thesis, notes)),
        h('div', { className: 'app-slides__lists' },
          h('div', { className: 'app-slides__tone--up' }, band('Reasons for', 'up'),
            numbered('call.reasons_for', f.reasons_for, notes)),
          h('div', { className: 'app-slides__tone--down' }, band('Main risks', 'down'),
            numbered('call.main_risks', f.main_risks, notes)))),
      h('aside', { className: 'app-slides__side app-slides__stack' },
        band(valueName(s) + ' a share', null, h('span', {
          className: 'fb-stance fb-stance--' + deck.report.stance + ' label'
        }, deck.report.stance)),
        s.value == null
          ? (s.refusal ? h('p', { className: 'app-slides__refusal' }, s.refusal) : null)
          : h('p', { className: 'app-slides__value' },
            h('span', { className: 'app-slides__value-figure' }, money(s.value)),
            h(F.BasisChip, { basis: s.basis })),
        drawn ? h('div', { className: 'app-slides__meter' }, h(F.BandMeter, {
          low: levels.fairLow, high: levels.fairHigh, price: s.price, fairValue: s.value,
          buyLevel: levels.buy, trimLevel: levels.trim, showScale: false, hero: false,
          tidy: true,
          gap: P.gapText(s.priceToValue, 'the ' + valueName(s).toLowerCase())
        })) : null,
        pairs([
          ['Buy at or below', levels.buy == null ? null : money(levels.buy)],
          ['Close to the value', levels.fairLow == null || levels.fairHigh == null ? null
            : money(levels.fairLow) + ' to ' + money(levels.fairHigh)],
          ['Forward P/E at the value', pe.atValue == null ? null : multiple(pe.atValue)],
          ['Forward P/E at the price', pe.atPrice == null ? null : multiple(pe.atPrice)]
        ]),
        f.needs ? h('p', { className: 'app-slides__small app-slides__needs' },
          cited('call.needs', f.needs, notes)) : null,
        h('p', { className: 'app-slides__small app-slides__foots' }, days(s, !drawn))));
  }

  /* The value's name: the reviewed or the mechanical value, the secondary valuation. */
  function valueName(s) {
    if (s.note === 'secondary valuation') return 'Secondary valuation';
    return s.basis === 'reviewed' ? 'Reviewed value' : s.basis ? 'Mechanical value' : 'Value';
  }

  /* The days of the call's figures: the data's, the price's, with the price where no meter
     draws it, a figure in mono, and the end of the value's validity. */
  function days(s, priced) {
    var said = s.dataDate ? [['Data ' + C.day(s.dataDate) + '.']] : [];
    if (s.priceDate) {
      said.push(priced && s.price != null ? [
        'Price ', h('span', { className: 'figure app-slides__num' }, money(s.price)),
        ', ' + C.day(s.priceDate) + '.'
      ] : ['Price ' + C.day(s.priceDate) + '.']);
    }
    if (s.validUntil) said.push(['Valid until ' + C.day(s.validUntil) + '.']);
    return said.reduce(function (all, part, k) { return all.concat(k ? [' '] : [], part); }, []);
  }

  /* 2. The business: the year's revenue as a strip of its lines, each the server's share of the
     total wide, by group; the table of the lines by group, each group's band with its revenue,
     the server's share and its line; the note; the facts. A line whose share the server could
     not read has no part in the strip and a dash in the table. */
  function business(slide, deck) {
    var f = slide.fields;
    var notes = deck.notes;
    var shared = (slide.shares && slide.shares.groups) || [];
    var parts = [];
    var rows = [];
    f.groups.forEach(function (g, i) {
      var at = 'business.groups[' + i + ']';
      var own = shared[i] || {};
      var key = 'group-' + (i + 1);
      rows.push(h('tr', { key: key, className: 'app-slides__group' },
        h('td', { colSpan: 5 }, band(g.name, key, h(React.Fragment, null,
          figure(at + '.revenue', g.revenue, notes),
          own.share == null ? null : ', ',
          own.share == null ? null : h('span', { className: 'app-slides__num' }, percent(own.share)),
          own.share == null ? null : ' of revenue',
          g.line ? ' · ' : null, g.line ? cited(at + '.line', g.line, notes) : null)))));
      g.items.forEach(function (line, j) {
        var path = at + '.items[' + j + ']';
        var share = own.items ? own.items[j] : null;
        if (share != null && share > 0) parts.push(strip(i, j, line.name, share));
        rows.push(h('tr', { key: i + '.' + j, className: 'app-slides__tr' },
          h('td', { className: 'app-slides__name' }, line.name),
          cell('revenue', figure(path + '.revenue', line.revenue, notes)),
          cell('share', share == null ? null : percent(share)),
          cell('growth', figure(path + '.growth', line.growth, notes)),
          h('td', { className: 'app-slides__driver' }, cited(path + '.driver', line.driver, notes))));
      });
    });
    var told = f.facts || [];
    return h('div', { className: 'app-slides__stack app-slides__business' },
      h('div', { className: 'app-slides__striphead' },
        h('p', { className: 'app-slides__caption' }, cited('business.period', f.period, notes),
          ' revenue, ', figure('business.total', f.total, notes)),
        h('span', { className: 'app-slides__keys' }, f.groups.map(function (g, i) {
          return h('span', { key: i, className: 'app-slides__key app-slides__key--' + (i + 1) },
            h('i', { 'aria-hidden': 'true' }), g.name);
        }))),
      parts.length ? h('div', { className: 'app-slides__strip' }, parts) : null,
      h('table', { className: 'app-slides__table app-slides__table--grouped' },
        head([['Product line'], ['Revenue', true], ['Share', true], ['Growth in the year', true],
          ['What drives it']]),
        h('tbody', null, rows)),
      f.note ? h('p', { className: 'app-slides__small app-slides__note' },
        h('b', null, f.note.name), cited('business.note.text', f.note.text, notes)) : null,
      told.length ? h('div', { className: 'app-slides__stats app-slides__foots' },
        facts('business.facts', told, notes)) : null);
  }

  /* A line's part of the strip, its share of the total wide: its share and its name, each shown
     where it fits whole (index.html), and both in its hover. */
  function strip(i, j, name, share) {
    return h('div', {
      key: i + '.' + j, className: 'app-slides__strip-part app-slides__strip-part--' + (i + 1),
      style: { flexBasis: share * 100 + '%' }, title: name + ', ' + percent(share)
    }, h('i', { 'aria-hidden': 'true' }), h('b', null, percent(share)), h('span', null, name));
  }

  /* The five sources of a moat in the report template's order, each with its name. */
  var SOURCES = [
    ['brand', 'Brand'], ['switching_costs', 'Switching costs'],
    ['network_effect', 'Network effect'], ['cost_advantages', 'Cost advantages'],
    ['efficient_scale', 'Efficient scale']
  ];
  var STRENGTH = { 1: 'Limited', 2: 'Moderate', 3: 'Strong' };

  /* 3. Moat and phase: the five sources, the strongest first and equal ones in the template's
     order, each with its strength in three steps and its word, and its sentence; at the right the
     rating, the report's class marked, and its decision, the figures it sets in the value, and
     the phase with its badge and its sentence. */
  function moat(slide, deck) {
    var f = slide.fields;
    var s = slide.server || {};
    var notes = deck.notes;
    var order = SOURCES.map(function (src, i) { return { key: src[0], name: src[1], i: i }; })
      .sort(function (a, b) {
        return f.sources[b.key].strength - f.sources[a.key].strength || a.i - b.i;
      });
    var sets = f.sets || [];
    return h('div', { className: 'app-slides__cols app-slides__moat' },
      h('div', { className: 'app-slides__stack' },
        band('The five sources of a moat'),
        h('div', { className: 'app-slides__sources' }, order.map(function (src) {
          var own = f.sources[src.key];
          return h('div', { key: src.key, className: 'app-slides__source' },
            h('div', { className: 'app-slides__source-name' }, src.name),
            h('div', { className: 'app-slides__source-strength' }, notches(own.strength),
              h('span', {
                className: 'app-slides__word app-slides__word--' + own.strength
              }, STRENGTH[own.strength])),
            h('div', { className: 'app-slides__source-text' },
              cited('moat.sources.' + src.key + '.text', own.text, notes)));
        }))),
      h('aside', { className: 'app-slides__side app-slides__stack' },
        band('The rating', null, s.moat ? tier(s.moat) : null),
        h('p', { className: 'app-slides__small' }, cited('moat.decision', f.decision, notes)),
        sets.length ? band('What the rating sets in the value') : null,
        sets.length ? h('div', { className: 'app-slides__sets' }, facts('moat.sets', sets, notes))
          : null,
        h('div', { className: 'app-slides__end' },
          band('Phase', null, s.phase == null ? null
            : h('span', { className: 'app-slides__phase' },
              h(F.PhaseBadge, { phase: s.phase, size: 'sm' }))),
          h('p', { className: 'app-slides__small' }, cited('moat.phase', f.phase, notes)))));
  }

  /* A strength of 1 to 3 as three notches, as many of them on. */
  function notches(n) {
    return h('span', { className: 'app-slides__notches', 'aria-hidden': 'true' },
      [1, 2, 3].map(function (i) { return h('i', { key: i, className: i <= n ? 'is-on' : null }); }));
  }

  /* The three moat classes, the report's marked. */
  function tier(on) {
    return h('span', { className: 'app-slides__tier', role: 'img', 'aria-label': on + ' moat' },
      ['None', 'Narrow', 'Wide'].map(function (c) {
        return h('span', { key: c, className: c === on ? 'is-on' : null }, c);
      }));
  }

  var CHART = 214; /* a chart's plot on the Financial record slide, CSS px */
  var QUARTER_CHART = 116; /* on The last quarter's */

  /* A chart of money's bars, a figure on each, the operating margin as a line over them where a
     point has one; its plot `height` less the 30 px the chart adds under a line below zero. */
  function bars(title, unit, series, height, width, extra) {
    var lined = series.some(function (p) { return p.line != null; });
    var under = lined && series.some(function (p) { return p.line != null && p.line < 0; }) &&
      !series.some(function (p) { return p.value < 0; });
    return h(F.HistoryBars, Object.assign({
      title: title, unit: unit, series: series, values: true, format: compact,
      height: under ? height - 30 : height, width: width
    }, lined ? {
      name: 'Revenue', lineName: 'Operating margin', lineFormat: percent
    } : null, extra));
  }

  /* Charts side by side, each [chart, its share of the width]; none where none has a series. */
  function charts(drawn) {
    var shown = drawn.filter(function (c) { return c[0]; });
    if (!shown.length) return null;
    return h('div', {
      className: 'app-slides__charts',
      style: { gridTemplateColumns: shown.map(function (c) { return c[1] + 'fr'; }).join(' ') }
    }, shown.map(function (c, i) {
      return h('div', { key: i, className: 'app-slides__chart' }, c[0]);
    }));
  }

  /* The width of each of `shares` charts side by side in the body, 28 px apart, by its share. */
  function widths(shares) {
    var all = shares.reduce(function (a, b) { return a + b; }, 0);
    return shares.map(function (s) { return Math.floor((BODY - 28 * (shares.length - 1)) * s / all); });
  }

  /* 4. Financial record: by fiscal year, revenue as bars with the operating margin as a line,
     free cash flow as bars and the ROIC against the hurdle rate, each chart left out where the
     read has no figure for it; under them the six figures of the newest year, each left out
     where the read has none. */
  function financials(slide) {
    var s = slide.server || {};
    var years = s.years || [];
    var unit = s.currency || 'USD';
    var revenue = years.filter(function (y) { return y.revenue != null; }).map(function (y) {
      return {
        period: y.period, label: 'Fiscal ' + y.period, value: y.revenue,
        line: y.operatingMargin == null ? undefined : y.operatingMargin
      };
    });
    var cash = years.filter(function (y) { return y.freeCashFlow != null; }).map(function (y) {
      return { period: y.period, label: 'Fiscal ' + y.period, value: y.freeCashFlow };
    });
    var spread = years.filter(function (y) { return y.roic != null && y.hurdle != null; })
      .map(function (y) { return { period: y.period, roic: y.roic * 100, wacc: y.hurdle * 100 }; });
    var shares = [revenue.length ? 1.3 : 0, cash.length ? 1 : 0, spread.length ? 1 : 0];
    var wide = widths(shares.filter(Boolean));
    var at = 0;
    var next = function () { return wide[at++]; };
    var drawn = [
      [revenue.length ? bars('Revenue and operating margin', unit, revenue, CHART, next()) : null,
        1.3],
      [cash.length ? bars('Free cash flow', unit, cash, CHART, next()) : null, 1],
      [spread.length ? h(F.SpreadChart, {
        title: 'ROIC', subtitle: 'against the hurdle rate', series: spread,
        hurdleLabel: 'Hurdle rate', height: CHART - 22, width: next(), tidy: true
      }) : null, 1]
    ];
    var st = s.stats || {};
    var figures = [
      ['fcfToNetIncome', 'free cash flow over net income', multiple],
      ['stockPayToRevenue', 'stock pay over revenue', percent],
      ['netDebtToEbitda', 'net debt over EBITDA', multiple],
      ['interestCoverage', 'interest coverage', multiple],
      ['altmanZ', 'Altman Z″', function (v) { return tidy(C.decimal(v, 1)); }],
      ['piotroskiF', 'Piotroski F, of 9', String]
    ].filter(function (x) { return st[x[0]] != null; });
    return h('div', { className: 'app-slides__stack app-slides__financials' },
      charts(drawn),
      figures.length ? h('div', { className: 'app-slides__end' },
        band('Cash and balance sheet, fiscal ' + st.period),
        h('div', { className: 'app-slides__stats' }, figures.map(function (x) {
          return stat(x[0], h('span', { className: 'app-slides__figure' }, x[2](st[x[0]])), x[1]);
        }))) : null);
  }

  /* The words of the stored periods under a quarter's chart: half-years where the company
     reports twice a year (spec 9). */
  function by(quarters) {
    return quarters.length && /^H/.test(quarters[0].period) ? 'half-year' : 'quarter';
  }

  /* 5. The last quarter: by quarter, up to eight, revenue as bars with the operating margin as a
     line and reported EPS as bars, each left out where the read has no figure for it; under them
     the quarter against expectations, the period in the band's side, a row a figure, each change
     and surprise in its direction's colour. */
  function quarter(slide, deck) {
    var f = slide.fields;
    var s = slide.server || {};
    var notes = deck.notes;
    var quarters = s.quarters || [];
    var per = by(quarters);
    var unit = 'by fiscal ' + per + ', ' + (s.currency || 'USD');
    var revenue = quarters.filter(function (q) { return q.revenue != null; }).map(function (q) {
      return {
        period: q.period, label: q.label, value: q.revenue,
        line: q.operatingMargin == null ? undefined : q.operatingMargin
      };
    });
    var eps = quarters.filter(function (q) { return q.eps != null; }).map(function (q) {
      return { period: q.period, label: q.label, value: q.eps };
    });
    var wide = widths([revenue.length ? 1.3 : 0, eps.length ? 1 : 0].filter(Boolean));
    var drawn = [
      [revenue.length ? bars('Revenue and operating margin', unit, revenue, QUARTER_CHART, wide[0],
        { by: per }) : null, 1.3],
      [eps.length ? bars('EPS, reported', unit, eps, QUARTER_CHART, wide[wide.length - 1], {
        by: per, format: function (v) { return tidy(C.decimal(v, 2)); }
      }) : null, 1]
    ];
    return h('div', { className: 'app-slides__stack app-slides__quarter' },
      charts(drawn),
      h('div', { className: 'app-slides__end' },
        band('The quarter against expectations', null, cited('quarter.period', f.period, notes)),
        h('table', { className: 'app-slides__table' },
          head([[''], ['The quarter', true], ['A year before', true], ['Change', true],
            ['Analysts\' average', true], ['Surprise', true]]),
          h('tbody', null, f.rows.map(function (r, i) {
            var at = 'quarter.rows[' + i + ']';
            var given = function (name, className) {
              return r[name] == null ? cell(name, null, className)
                : cell(name, figure(at + '.' + name, r[name], notes), className);
            };
            return h('tr', { key: i, className: 'app-slides__tr' },
              h('td', { className: 'app-slides__name' }, r.name),
              given('now', 'app-slides__now'), given('before', 'app-slides__then'),
              given('change'), given('estimate', 'app-slides__then'), given('surprise'));
          })))));
  }

  /* An outlook's step in its direction's colour: up for raised, down for cut, none else. */
  var STEP = { Raised: 'app-slides__dir--up', Cut: 'app-slides__dir--down' };

  /* 6. Outlook and reaction: management's outlook by group, each row its range now, its step
     against the earlier outlook with a note, and its figure against the analysts' average; what
     the outlook feeds in the value; at the right the price's move on the next trading day and its
     sentence, and the points for and against, each left out where the document gives none. */
  function outlook(slide, deck) {
    var f = slide.fields;
    var notes = deck.notes;
    var rows = [];
    f.groups.forEach(function (g, i) {
      var at = 'outlook.groups[' + i + ']';
      rows.push(h('tr', { key: 'g' + i, className: 'app-slides__group' },
        h('td', { colSpan: 4 }, band(g.name))));
      g.rows.forEach(function (r, j) {
        var path = at + '.rows[' + j + ']';
        rows.push(h('tr', { key: i + '.' + j, className: 'app-slides__tr' },
          h('td', { className: 'app-slides__name' }, r.name),
          cell('range', figure(path + '.range', r.range, notes, 'app-slides__range'),
            'app-slides__now'),
          h('td', { className: 'app-slides__steptd' },
            h('span', { className: 'app-slides__word app-slides__step' + (STEP[r.step] ? ' ' +
              STEP[r.step] : '') }, r.step),
            r.note ? h('span', { className: 'app-slides__outlook-note' },
              cited(path + '.note', r.note, notes)) : null),
          cell('against', r.against == null ? null
            : figure(path + '.against', r.against, notes))));
      });
    });
    var positives = f.positives || [];
    var negatives = f.negatives || [];
    return h('div', { className: 'app-slides__cols app-slides__outlook' },
      h('div', { className: 'app-slides__stack' },
        band('Management\'s outlook'),
        h('table', { className: 'app-slides__table app-slides__table--grouped' },
          head([[''], ['The outlook now', true], ['Against the earlier outlook'],
            ['Against the analysts\' average', true]]),
          h('tbody', null, rows)),
        f.feeds ? h('p', { className: 'app-slides__small app-slides__end' },
          cited('outlook.feeds', f.feeds, notes)) : null),
      h('aside', { className: 'app-slides__side app-slides__stack' },
        band('The price on the next trading day'),
        h('p', { className: 'app-slides__move' },
          figure('outlook.move', f.move, notes, 'app-slides__move-figure')),
        h('p', { className: 'app-slides__small' }, cited('outlook.move_note', f.move_note, notes)),
        positives.length ? h('div', { className: 'app-slides__tone--up' }, band('For', 'up'),
          numbered('outlook.positives', positives, notes)) : null,
        negatives.length ? h('div', { className: 'app-slides__tone--down' },
          band('Against', 'down'), numbered('outlook.negatives', negatives, notes)) : null));
  }

  slides.call = call;
  slides.business = business;
  slides.moat = moat;
  slides.financials = financials;
  slides.quarter = quarter;
  slides.outlook = outlook;

  P.researchSlides = {
    deck: deck, actions: actions, draw: draw, slide: slide, slides: slides, tidy: tidy,
    cited: cited, compact: compact, NONE: NONE
  };
})();
