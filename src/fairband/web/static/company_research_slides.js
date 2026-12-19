/* The company page's Research tab, its Slides view (spec 2026-12-17 slides view, 9, 10, 12, 13
   and 14), loaded after company_research_records.js, whose tab calls it as it draws: the report
   shown as its slides, the deck an agent wrote, read from GET /api/reports/{id}/slides once a
   report, each figure it draws given by the read. It writes nothing and computes no figure; it
   formats only a figure's all-zero decimals away (tidy: 9.0% as 9%, $291.00 as $291; $12.50 and
   1.20x stay), a range's two ends as one (tidyEnds: $7.00 to $9.00 as $7 to $9, $12.00 to $12.50
   kept), and a figure of the server's as the page writes one.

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
   tidy(text); tidyEnds(low, high), a range's two ends; cited(path, words, notes), a field of
   words with its figures; compact(v), an amount as a chart's bar writes it; and NONE, the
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

  /* A decimal with a digit other than zero, which tidy keeps. */
  var DECIMALS = /\d\.\d*[1-9]/;

  /* The two ends of a range, each a figure as written or formatted, tidied as one: each end's
     all-zero decimals taken off where neither end has another decimal ($7.00 to $9.00 as $7 to
     $9), and both kept as they are where either has ($12.00 to $12.50, $12 to $12.50), so a range
     reads evenly; the page adds no decimal. [low, high]. */
  function tidyEnds(low, high) {
    var a = String(low);
    var b = String(high);
    return DECIMALS.test(a) || DECIMALS.test(b) ? [a, b] : [tidy(a), tidy(b)];
  }

  /* A figure or a range field's text, a range's ends tidied as one. */
  function tidyField(text) {
    var ends = String(text).split(' to ');
    return ends.length === 2 ? tidyEnds(ends[0], ends[1]).join(' to ') : tidy(text);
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

  /* A character after which a + before a quantity of words is no sign: a letter, a digit, a
     point, a comma, a slash or a currency's sign (R&D+12.5%, 3+6.25%), as the number check reads
     it (reports/slides.py, _NO_SIGN_AFTER). */
  var NO_SIGN_AFTER = /[A-Za-z0-9_.,\/$€£¥]/;

  /* What stands between a range's two quantities in words: " to ", and a currency's code before
     the second or not (EUR 5.00 to EUR 5.25 million); a currency's sign is its quantity's own. */
  var TO = /^ to (?:[A-Z]{3} )?$/;

  /* What a quantity of words is in, for a range's two ends: its currency's sign, and its
     points', percentage's or multiple's sign, a scale word aside. A range of one unit writes it on
     each end or on the second alone, as a range field may (reports/slides.py, _range), so a first
     end in none pairs with a second in any: 31.0 to 43.5%, $1.70 to $1.80 billion. */
  function unit(quantity) {
    var money = (/[$€£¥]/.exec(quantity) || [''])[0];
    return money + (/points?\b|\bpp\b|\bbps?\b/i.test(quantity) ? 'points'
      : /%|per\s*cent/i.test(quantity) ? '%' : /\d\s?[x×X]\)?$/.test(quantity) ? 'x' : '');
  }

  /* `words`, the field of words at `path`, with each quantity in a span.figure, tidied, its sign's
     colour on it, the + written directly before it in the span too where that + is its sign, as
     the number check reads it, and its hover the footnote `notes` hold under the path and the
     quantity as the check reads it, that + included, where there is one. Two quantities of one
     unit, on each end or on the second alone (unit), joined by " to " are a range, tidied as one
     (tidyEnds); only what a span shows changes, never the key its hover and its colour are found
     by. */
  function cited(path, words, notes) {
    var text = String(words);
    var own = (notes && notes[path]) || {};
    var found = quantities(text);
    var plus = [];
    var last = 0;
    found.forEach(function (q, i) {
      plus[i] = q.at > last && text.charAt(q.at - 1) === '+' &&
        !NO_SIGN_AFTER.test(text.charAt(q.at - 2)) ? '+' : '';
      last = q.at + q.text.length;
    });
    var shown = found.map(function (q) { return tidy(q.text); });
    for (var i = 0; i + 1 < found.length; i++) {
      var a = found[i];
      var b = found[i + 1];
      var first = unit(a.text);
      if (TO.test(text.slice(a.at + a.text.length, b.at - plus[i + 1].length)) &&
        (first === '' || first === unit(b.text))) {
        var ends = tidyEnds(a.text, b.text);
        shown[i] = ends[0];
        shown[++i] = ends[1];
      }
    }
    var out = [];
    last = 0;
    found.forEach(function (q, i) {
      var start = q.at - plus[i].length;
      var key = plus[i] + q.text;
      if (start > last) out.push(text.slice(last, start));
      out.push(h('span', {
        key: i, className: 'figure app-slides__num' + tone(key),
        title: Object.prototype.hasOwnProperty.call(own, key) ? own[key] : undefined
      }, plus[i] + shown[i]));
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

  /* A figure or a range field at `path`, whole: tidied, a range's two ends as one, its sign's
     colour on it, its hover every footnote under its path; in a span of the class `className`,
     the inline figure's when none. */
  function figure(path, text, notes, className) {
    return h('span', {
      className: (className || 'app-slides__num') + tone(text), title: footnotes(path, notes)
    }, tidyField(text));
  }

  /* A figure of the server's, as the page's formats write it, tidied: a price a share, a
     multiple, a fraction as a percentage; and two prices or two multiples of the server's drawn
     as a range, [low, high], both formatted and then tidied as one. */
  function money(v) { return tidy(F.formatMoney(v)); }
  function multiple(v) { return tidy(C.multiple(v)); }
  function percent(v) { return tidy(F.formatPercent(v)); }
  function moneyEnds(low, high) { return tidyEnds(F.formatMoney(low), F.formatMoney(high)); }
  function multipleEnds(low, high) { return tidyEnds(C.multiple(low), C.multiple(high)); }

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
     be read, the error's words, so the view never waits on a read that ended. The loading bar
     counts the read (FairbandPage.reading). */
  function read(id) {
    P.reading(fetch('/api/reports/' + encodeURIComponent(id) + '/slides', {
      headers: { 'X-Fairband-Request': '1' }
    })).then(function (response) {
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
    if (got.loading) return h('p', { className: 'body app-slides__reading' }, READING);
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

  /* A table's head, `columns` each [words, figure], a figure's column at the right; under a row
     `above` where one is given. */
  function head(columns, above) {
    return h('thead', null, above || null, h('tr', null, columns.map(function (c, i) {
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
            : moneyEnds(levels.fairLow, levels.fairHigh).join(' to ')],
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
     not read has no part in the strip and a dash in the table, and a line the document gives no
     growth a dash in its growth's cell. */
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
          cell('growth', line.growth == null ? null
            : figure(path + '.growth', line.growth, notes)),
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
        head([['Product line'], ['Revenue', true], ['Share', true], ['Year on year', true],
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

  /* A line's word on the quarter by segment in its direction's colour, on the word and on its
     change: up for Accelerating, down for Decelerating and Declining; none for Steady, which keeps
     a word's muted ink, and its change too (index.html). */
  var GROWTH_IS = {
    Accelerating: 'app-slides__dir--up', Decelerating: 'app-slides__dir--down',
    Declining: 'app-slides__dir--down'
  };

  /* The quarter by segment (spec 2026-12-19 slides segments, 6), after The last quarter: the
     table the server stored with the deck, by group, under a head of the newest quarter's revenue
     in millions of its currency, each quarter's growth on the year before under one head, the
     change in points and the word. A group's band: its name and at its right what the table holds
     of its revenue and its margin (sideOf). A line's row: its name; its revenue, whole millions,
     or tenths where the table's largest revenue is under 100 million; each quarter's growth with
     its sign, the oldest first, the newest heavier; the change with its sign and the word, in the
     word's tone; for a line marked changed no change and "Line changed" in the word's place. A
     line's revenue and growths and a group's revenue name their source in a hover; a group's
     growth, its margins and a line's change have none. A figure the table does not hold is a
     dash. Under the table the notes, each its name in bold over its text. */
  function segments(slide, deck) {
    var s = slide.server || {};
    var quarters = s.quarters || [];
    var groups = s.groups || [];
    var told = slide.fields.notes || [];
    var code = s.currency && s.currency !== 'USD' ? s.currency : null;
    var largest = 0;
    groups.forEach(function (g) {
      if (g.revenue && g.revenue.now != null) largest = Math.max(largest, g.revenue.now);
      g.lines.forEach(function (l) {
        if (l.revenue != null) largest = Math.max(largest, l.revenue);
      });
    });
    var millions = function (v) { return tidy(C.decimal(v / 1e6, largest < 100e6 ? 1 : 0)); };
    var rows = [];
    groups.forEach(function (g, i) {
      rows.push(h('tr', { key: 'g' + i, className: 'app-slides__group' },
        h('td', { colSpan: quarters.length + 4 }, band(g.name, null, sideOf(g, code, millions)))));
      g.lines.forEach(function (l, j) {
        var tone = GROWTH_IS[l.word];
        rows.push(h('tr', { key: i + '.' + j, className: 'app-slides__tr' },
          h('td', { className: 'app-slides__name' }, l.name),
          cell('revenue', l.revenue == null ? null
            : sourced('revenue', millions(l.revenue), l.revenueSource)),
          quarters.map(function (q, k) {
            var v = l.growth[k];
            return cell(k, v == null ? null : sourced(k, signedPercent(v), l.sources[k]),
              k === quarters.length - 1 ? 'app-slides__now' : 'app-slides__then');
          }),
          cell('change', l.changed || l.change == null ? null : h('span', {
            className: 'app-slides__num' + (tone ? ' ' + tone : '')
          }, tidy(C.signed(C.decimal(Math.abs(l.change), 1), l.change))), 'app-slides__shift'),
          h('td', null, l.changed ? h('span', { className: 'app-slides__word' }, 'Line changed')
            : l.word ? h('span', { className: 'app-slides__word' + (tone ? ' ' + tone : '') },
              l.word) : dash())));
      });
    });
    var newest = quarters.length ? quarters[quarters.length - 1].tick : '';
    var over = h('tr', null, h('th', { colSpan: 2 }),
      h('th', { colSpan: quarters.length, className: 'app-slides__over' },
        'Revenue growth on the year before'),
      h('th', { colSpan: 2 }));
    return h('div', { className: 'app-slides__stack app-slides__segments' },
      h('table', { className: 'app-slides__table app-slides__table--grouped' },
        head([['Segment'], ['Revenue, ' + newest + ', ' + (code || '$') + ' million', true]]
          .concat(quarters.map(function (q) { return [q.tick, true]; }),
            [['Change, points', true], ['Growth is']]), over),
        h('tbody', null, rows)),
      told.length ? h('div', { className: 'app-slides__notes app-slides__foots' },
        told.map(function (n, i) {
          var at = 'segments.notes[' + i + ']';
          return h('p', { key: i, className: 'app-slides__small' },
            h('b', null, cited(at + '.name', n.name, deck.notes)),
            cited(at + '.text', n.text, deck.notes));
        })) : null);
  }

  /* A fraction as a percentage to one decimal with its sign, tidied, by the slides' one percent
     formatter, as a band writes it: +9%, −1.2%. */
  function signedPercent(v) { return C.signed(percent(Math.abs(v)), v); }

  /* A figure of the server's whose hover names its source, where it has one. */
  function sourced(key, shown, source) {
    return h('span', { key: key, className: 'app-slides__num', title: source || undefined }, shown);
  }

  /* The right side of a group's band on the quarter by segment: its revenue in millions of its
     currency, its hover its source, "up" or "down" and its growth; then its margin, by name, now
     and against the margin a year before; each part left out where the table has none, and no
     side where it has neither. */
  function sideOf(g, code, millions) {
    var r = g.revenue || {};
    var m = g.margin || {};
    var said = [];
    if (r.now != null) {
      said.push(sourced('revenue', (code ? code + ' ' : '$') + millions(r.now), r.source),
        ' million');
      var growth = r.growth != null ? percent(Math.abs(r.growth)) : null;
      // A growth that shows as 0% claims no direction: flat, with no figure.
      if (growth === '0%') said.push(', flat');
      else if (growth != null) {
        said.push(r.growth < 0 ? ', down ' : ', up ', sourced('growth', growth));
      }
      said.push('.');
    }
    if (m.now != null) {
      said.push((said.length ? ' ' : '') + m.name + ' ', sourced('margin', percent(m.now)));
      if (m.ago != null) said.push(', against ', sourced('ago', percent(m.ago)), ' a year before');
      said.push('.');
    }
    return said.length ? h(React.Fragment, null, said) : null;
  }

  /* An outlook's step in its direction's colour: up for raised, down for cut, none else. */
  var STEP = { Raised: 'app-slides__dir--up', Cut: 'app-slides__dir--down' };

  /* 6. Outlook and reaction: management's outlook by group, each row its range now, its step
     against the earlier outlook with "was" and that outlook where the row gives it, and its gap to
     the analysts' average, a column left out where no row gives one; what the outlook feeds in the
     value; at the right the price's move on the next trading day and its sentence, and the points
     for and against, each left out where the document gives none, the points at the top where it
     gives no move; the table across the slide where the right has nothing. */
  function outlook(slide, deck) {
    var f = slide.fields;
    var notes = deck.notes;
    var gaps = f.groups.some(function (g) {
      return g.rows.some(function (r) { return r.against != null; });
    });
    var rows = [];
    f.groups.forEach(function (g, i) {
      var at = 'outlook.groups[' + i + ']';
      rows.push(h('tr', { key: 'g' + i, className: 'app-slides__group' },
        h('td', { colSpan: gaps ? 4 : 3 }, band(g.name))));
      g.rows.forEach(function (r, j) {
        var path = at + '.rows[' + j + ']';
        rows.push(h('tr', { key: i + '.' + j, className: 'app-slides__tr' },
          h('td', { className: 'app-slides__name' }, r.name),
          cell('range', figure(path + '.range', r.range, notes, 'app-slides__range'),
            'app-slides__now'),
          h('td', { className: 'app-slides__steptd' },
            h('span', { className: 'app-slides__word app-slides__step' + (STEP[r.step] ? ' ' +
              STEP[r.step] : '') }, r.step),
            r.before == null ? null : h('span', { className: 'app-slides__outlook-before' },
              'was ', figure(path + '.before', r.before, notes))),
          gaps ? cell('against', r.against == null ? null
            : figure(path + '.against', r.against, notes)) : null));
      });
    });
    var positives = f.positives || [];
    var negatives = f.negatives || [];
    var moved = f.move != null;
    var side = moved || positives.length || negatives.length;
    return h('div', {
      className: 'app-slides__cols app-slides__outlook' + (side ? '' : ' app-slides__cols--one')
    },
      h('div', { className: 'app-slides__stack' },
        band('Management\'s outlook'),
        h('table', { className: 'app-slides__table app-slides__table--grouped' },
          head([[''], ['The outlook now', true], ['Against the earlier outlook']].concat(gaps
            ? [['Against the analysts\' average', true]] : [])),
          h('tbody', null, rows)),
        f.feeds ? h('p', { className: 'app-slides__small app-slides__end' },
          cited('outlook.feeds', f.feeds, notes)) : null),
      side ? h('aside', { className: 'app-slides__side app-slides__stack' },
        moved ? band('The price on the next trading day') : null,
        moved ? h('p', { className: 'app-slides__move' },
          figure('outlook.move', f.move, notes, 'app-slides__move-figure')) : null,
        moved ? h('p', { className: 'app-slides__small' },
          cited('outlook.move_note', f.move_note, notes)) : null,
        positives.length ? h('div', { className: 'app-slides__tone--up' }, band('For', 'up'),
          numbered('outlook.positives', positives, notes)) : null,
        negatives.length ? h('div', { className: 'app-slides__tone--down' },
          band('Against', 'down'), numbered('outlook.negatives', negatives, notes)) : null)
        : null);
  }

  /* The server's part of the deck's slide of `key`, the call's for the price and the levels; an
     empty one where the read has none. */
  function part(deck, key) {
    var found = deck.slides.filter(function (s) { return s.key === key; })[0];
    return (found && found.server) || {};
  }

  /* The report's positions on a claim in the slide's order, each with its band's tone and what
     it means; the strength of the evidence in words. */
  var POSITIONS = [
    ['Accepted', 'up', 'taken as true'],
    ['Held open', 'flat', 'open until the test'],
    ['Rejected', 'down', 'not taken as true']
  ];
  var EVIDENCE = { 1: 'Possible', 2: 'Plausible', 3: 'Probable' };

  /* 7. Management's claims: management's frame in its own words, where the document gives it;
     the claims by the report's position, Accepted, Held open and Rejected in that order, each
     group's band with its count and what the position means, a position with no claim left out;
     a row a claim, what the figures show, the test, and the strength of the evidence in three
     steps with its word. */
  function claims(slide, deck) {
    var f = slide.fields;
    var notes = deck.notes;
    var rows = [];
    POSITIONS.forEach(function (p) {
      var mine = [];
      f.rows.forEach(function (r, i) { if (r.position === p[0]) mine.push(i); });
      if (!mine.length) return;
      rows.push(h('tr', { key: p[0], className: 'app-slides__group' },
        h('td', { colSpan: 4 }, band(p[0], p[1],
          mine.length + (mine.length === 1 ? ' claim, ' : ' claims, ') + p[2]))));
      mine.forEach(function (i) {
        var r = f.rows[i];
        var at = 'claims.rows[' + i + ']';
        rows.push(h('tr', { key: i, className: 'app-slides__tr' },
          h('td', { className: 'app-slides__claim' }, cited(at + '.claim', r.claim, notes)),
          h('td', { className: 'app-slides__shows' }, cited(at + '.shows', r.shows, notes)),
          h('td', { className: 'app-slides__test' }, cited(at + '.test', r.test, notes)),
          h('td', { className: 'app-slides__evidence' }, notches(r.strength), h('span', {
            className: 'app-slides__word app-slides__strength-word app-slides__word--' + r.strength
          }, EVIDENCE[r.strength]))));
      });
    });
    return h('div', { className: 'app-slides__stack app-slides__claims' },
      f.frame ? h('blockquote', { className: 'app-slides__frame-quote' },
        '“', cited('claims.frame', f.frame, notes), '”') : null,
      h('table', { className: 'app-slides__table app-slides__table--grouped' },
        head([['Management says'], ['What the figures show'], ['The test'], ['The evidence']]),
        h('tbody', null, rows)));
  }

  /* 8 and 9. The bull case and the bear case, `side`: a point a row, its number in the case's
     colour, its head and its sentence or two, and its proof, each figure or range over its
     label. */
  function points(side) {
    return function (slide, deck) {
      var notes = deck.notes;
      return h('div', {
        className: 'app-slides__points app-slides__tone--' + (side === 'bull' ? 'up' : 'down')
      }, slide.fields.points.map(function (p, i) {
        var at = side + '.points[' + i + ']';
        return h('section', { key: i, className: 'app-slides__point' },
          h('span', { className: 'app-slides__point-n' }, two(i + 1)),
          h('div', null,
            h('h3', { className: 'app-slides__point-head' }, cited(at + '.head', p.head, notes)),
            h('p', { className: 'app-slides__point-text' }, cited(at + '.text', p.text, notes))),
          h('div', { className: 'app-slides__proofs' }, (p.proof || []).map(function (x, j) {
            var path = at + '.proof[' + j + ']';
            return h('div', { key: j, className: 'app-slides__stat app-slides__proof' },
              figure(path + '.figure', x.figure, notes, 'app-slides__figure'),
              h('span', { className: 'app-slides__stat-label' },
                cited(path + '.label', x.label, notes)));
          })));
      }));
    };
  }

  /* A wait's date in words: a day, 25 Feb 2027, or a month, Feb 2027. */
  function when(date) {
    return date.length > 7 ? C.day(date) : C.day(date + '-01').replace(/^\d+ /, '');
  }

  /* 10. The thesis: how it enters the value, a row a judgment with what the model takes from it
     and the figure it puts in the model with its label; under them what the view waits for, each
     event with its day or its month, left out where the document gives none, and what would
     change the view, to buy and proved wrong, in their colours, to buy left out where the
     document gives none. */
  function thesis(slide, deck) {
    var f = slide.fields;
    var notes = deck.notes;
    var waits = f.waits || [];
    var ends = [
      waits.length ? h('div', { key: 'waits' }, band('What the view waits for'),
        waits.map(function (w, i) {
          return h('div', { key: i, className: 'app-slides__wait' },
            h('span', { className: 'app-slides__when' }, when(w.date)),
            h('span', null, cited('thesis.waits[' + i + '].what', w.what, notes)));
        })) : null,
      h('div', { key: 'change' }, band('What would change it'),
        f.to_buy ? h('div', { className: 'app-slides__if' },
          h('span', { className: 'app-slides__word app-slides__dir--up' }, 'To buy'),
          h('span', null, cited('thesis.to_buy', f.to_buy, notes))) : null,
        h('div', { className: 'app-slides__if' },
          h('span', { className: 'app-slides__word app-slides__dir--down' }, 'Proved wrong'),
          h('span', null, cited('thesis.proved_wrong', f.proved_wrong, notes))))
    ].filter(Boolean);
    return h('div', { className: 'app-slides__stack app-slides__thesis' },
      band('How the thesis enters the value'),
      h('table', { className: 'app-slides__table app-slides__model' },
        h('thead', null, h('tr', null,
          h('th', { className: 'app-slides__th' }, 'The judgment'),
          h('th', { className: 'app-slides__th' }, 'What the model takes'),
          h('th', { className: 'app-slides__th app-slides__fig', colSpan: 2 },
            'The figure in the model'))),
        h('tbody', null, f.model.map(function (m, i) {
          var at = 'thesis.model[' + i + ']';
          return h('tr', { key: i, className: 'app-slides__tr' },
            h('td', { className: 'app-slides__name' }, cited(at + '.judgment', m.judgment, notes)),
            h('td', { className: 'app-slides__takes' }, cited(at + '.takes', m.takes, notes)),
            h('td', { className: 'app-slides__fig' },
              figure(at + '.figure', m.figure, notes, 'app-slides__model-figure')),
            h('td', { className: 'app-slides__model-label' },
              cited(at + '.label', m.label, notes)));
        }))),
      h('div', {
        className: 'app-slides__cols app-slides__end app-slides__waits',
        style: { gridTemplateColumns: ends.length > 1 ? '1fr 1fr' : '1fr' }
      }, ends));
  }

  /* A figure, a range of two figures or none of the server's: the multiples at the value, at the
     fair band's two ends and at the price. */
  function multiples(low, high) {
    return low == null || high == null ? null : multipleEnds(low, high).join(' to ');
  }

  /* 11. Valuation: at the left the walk from the mechanical value to the reviewed value, a step a
     line of the review's bridge, each change signed, and its note; the forward P/E at the value,
     across the fair band and at the price; the inputs of the value by name and figure. At the
     right the sensitivity grid the report cites and its note, and the value at another moat
     rating. The bridge with its note, the multiples and the grid with its note are left out where
     the read has none, the moat ratings where the document gives none; a column with nothing
     left out, and a part at a column's foot stands at its top where nothing stands over it. */
  function valuation(slide, deck) {
    var f = slide.fields;
    var s = slide.server || {};
    var notes = deck.notes;
    var call = part(deck, 'call');
    var levels = call.levels || {};
    var pe = s.peForward || {};
    var fair = levels.fairLow == null || levels.fairHigh == null ? null
      : moneyEnds(levels.fairLow, levels.fairHigh);
    var bridge = s.bridge;
    var walked = bridge && bridge.mechanicalValue != null && bridge.reviewedValue != null;
    var grid = s.grid;
    var moats = f.moats || [];
    var lines = walked ? bridge.lines : [];
    var walk = lines.length === 1 && lines[0].label.length <= WALKED;
    var drawn = !walked ? null : walk ? h('div', { className: 'app-slides__bridge' },
      step('mechanical', money(bridge.mechanicalValue), 'mechanical value'),
      step('change', change(lines[0]), 'one change: ' + lines[0].label),
      step('reviewed', money(bridge.reviewedValue), 'reviewed value'))
      : h('div', { className: 'app-slides__bridge app-slides__bridge--compact' },
        h('div', { className: 'app-slides__bridge-head' },
          ends(money(bridge.mechanicalValue), 'mechanical value'),
          ends(money(bridge.reviewedValue), 'reviewed value')),
        lines.length ? changes(lines) : null);
    var stats = [
      pe.atValue == null ? null : stat('value', h('span', { className: 'app-slides__figure' },
        multiple(pe.atValue)), 'at the value'),
      multiples(pe.atFairLow, pe.atFairHigh) == null ? null : stat('band',
        h('span', { className: 'app-slides__figure' }, multiples(pe.atFairLow, pe.atFairHigh)),
        fair == null ? 'across the band' : h(React.Fragment, null, 'across the band, ',
          h('span', { className: 'app-slides__num' }, fair[0]), ' to ',
          h('span', { className: 'app-slides__num' }, fair[1]))),
      pe.atPrice == null ? null : stat('price', h('span', { className: 'app-slides__figure' },
        multiple(pe.atPrice)), 'at the price')
    ].filter(Boolean);
    var left = h('div', {
      className: 'app-slides__stack' + (walked && !walk ? ' app-slides__stack--compact' : '')
    },
      walked ? band('From the mechanical value to the reviewed value') : null,
      drawn,
      walked && f.bridge_note ? h('p', { className: 'app-slides__small app-slides__walk-note' },
        cited('valuation.bridge_note', f.bridge_note, notes)) : null,
      stats.length ? band('Forward P/E') : null,
      stats.length ? h('div', { className: 'app-slides__stats app-slides__pe' }, stats) : null,
      band('The inputs of the value'),
      h('ul', { className: 'app-slides__pairs' }, f.inputs.map(function (x, i) {
        var at = 'valuation.inputs[' + i + ']';
        return h('li', { key: i, className: 'app-slides__pair app-slides__input' },
          h('span', { className: 'app-slides__label' }, cited(at + '.name', x.name, notes)),
          figure(at + '.figure', x.figure, notes, 'app-slides__figure'));
      })));
    var rated = moats.length ? h('div', { className: grid ? 'app-slides__end' : null },
      band('The value at another moat rating'),
      h('div', { className: 'app-slides__stats' }, moats.map(function (x, i) {
        var at = 'valuation.moats[' + i + ']';
        return stat(i, figure(at + '.figure', x.figure, notes, 'app-slides__figure'),
          cited(at + '.label', x.label, notes));
      }))) : null;
    var right = grid || rated ? h('aside', { className: 'app-slides__side app-slides__stack' },
      grid ? h('div', { className: 'app-slides__grid' }, h(F.SensitivityGrid, {
        title: 'Value a share by assumption', rows: grid.rowWords.map(tidy),
        cols: grid.colWords.map(tidy), cells: grid.cells, price: call.price,
        current: grid.current ? { row: grid.current[0] - 1, col: grid.current[1] - 1 } : undefined,
        rowLabel: upper(grid.rowLabel) + ', down', colLabel: grid.colLabel + ', across',
        basis: deck.report.reviewId == null ? 'mechanical' : 'reviewed', tidy: true
      })) : null,
      grid && f.grid_note ? h('p', { className: 'app-slides__small app-slides__grid-note' },
        cited('valuation.grid_note', f.grid_note, notes)) : null,
      rated) : null;
    return h('div', { className: 'app-slides__cols app-slides__valuation' + (right ? '' : ' app-slides__cols--one') },
      left, right);
  }

  /* A step of the walk: its figure, its change's colour on a signed one, over its words. */
  function step(key, shown, words) {
    return h('div', { key: key, className: 'app-slides__walk-step' },
      shown == null ? dash() : h('span', { className: 'app-slides__walk-figure' + tone(shown) }, shown),
      h('span', { className: 'app-slides__walk-label' }, words));
  }

  /* The most characters of the label of a bridge's one change that the walk draws on one line,
     with values of nine characters and a change of ten; a bridge of one change with a longer label,
     and one of none or of two or more, takes the compact form. */
  var WALKED = 20;

  /* A value of the compact bridge: its figure, its words beside it on the same line. */
  function ends(shown, words) {
    return h('div', { key: words, className: 'app-slides__bridge-value' },
      h('span', { className: 'app-slides__walk-figure' }, shown),
      h('span', { className: 'app-slides__walk-label' }, words));
  }

  /* A bridge line's change a share, signed; none where the line holds none. */
  function change(line) {
    return line.delta == null ? null : (line.delta > 0 ? '+' : '') + money(line.delta);
  }

  /* The changes of a compact bridge, under its two values: a list in two columns across the left
     column, down the first and then the second, in the bridge's order, each change its signed
     figure in its colour and its label, on one line. The list is one grid, the figures of a column
     in one track and its labels in the next, so they line up, each label's track at least as wide
     as its longest label. */
  function changes(lines) {
    var rows = Math.ceil(lines.length / 2);
    return h('div', { key: 'changes', className: 'app-slides__changes' }, lines.map(function (line, i) {
      var at = { gridRow: i % rows + 1 };
      var first = i < rows ? 1 : 4;
      var shown = change(line);
      return h('div', { key: i, className: 'app-slides__change' },
        h('span', {
          className: 'app-slides__change-figure' + (shown == null ? '' : tone(shown)),
          style: Object.assign({ gridColumn: first }, at)
        }, shown == null ? dash() : shown),
        h('span', {
          className: 'app-slides__change-label', style: Object.assign({ gridColumn: first + 1 }, at)
        }, line.label));
    }));
  }

  function upper(words) { return words.charAt(0).toUpperCase() + words.slice(1); }

  var PRICE_CHART = 168; /* the plot of each chart on Price against value, CSS px */
  /* The room the trailing P/E's chart leaves at its right: the bundle writes the average's label,
     "10-year average", 34px past the right end of its svg, and the chart takes the width of its
     box, so the box keeps this much of its column and the label ends inside it. */
  var AVERAGE_ROOM = 40;

  /* 12. Price against value: the price against the band by quarter and the trailing P/E against
     its ten-year average, each left out where the read has no band or no P/E; under them the
     price against the value, a row a share, the forward P/E and the trailing P/E, each at the
     price and at the value, a row with neither left out and a missing figure a dash, and the
     growth the price needs against what the value assumes where the document gives them, of
     earnings or of revenue as its `growth_of` names; and the past year's figures. Where no chart
     is drawn the table stands at the top. */
  function price(slide, deck) {
    var f = slide.fields;
    var s = slide.server || {};
    var notes = deck.notes;
    var call = part(deck, 'call');
    var quarters = s.band || [];
    var banded = quarters.some(function (q) { return q.fairLow != null && q.fairHigh != null; });
    var pe = s.pe;
    var lined = !!pe && pe.points.some(function (p) { return p.value != null; });
    var wide = widths([banded ? 1 : 0, lined ? 1 : 0].filter(Boolean));
    var drawn = [
      [banded ? h(F.BandHistory, {
        title: 'Price against the band', subtitle: 'by quarter', series: quarters,
        basis: 'mechanical', height: PRICE_CHART, width: wide[0], tidy: true
      }) : null, 1],
      [lined ? h('div', { style: { paddingRight: AVERAGE_ROOM } }, h(F.MultipleHistory, {
        title: 'Trailing P/E', subtitle: 'against its ten-year average', series: pe.points,
        average: pe.average == null ? undefined : pe.average, averageLabel: '10-year average',
        basis: 'mechanical', height: PRICE_CHART, width: wide[wide.length - 1] - AVERAGE_ROOM,
        tidy: true
      })) : null, 1]
    ];
    /* the price over the value as the meter writes it, "0.83 × the value", its figure in mono */
    var gap = call.priceToValue == null ? null : tidy(P.gapText(call.priceToValue, 'the value'));
    var by = gap == null ? -1 : gap.indexOf(' × ');
    var said = {
      'A share': gap == null ? null : h(React.Fragment, null, 'the price is ',
        h('span', { className: 'app-slides__num' }, gap.slice(0, by)), gap.slice(by)),
      'Forward P/E': 'on the analysts\' earnings of the next twelve months',
      'Trailing P/E': pe && pe.average != null ? h(React.Fragment, null, 'ten-year average ',
        h('span', { className: 'app-slides__num' }, multiple(pe.average))) : null
    };
    var shown = { 'A share': money, 'Forward P/E': multiple, 'Trailing P/E': multiple };
    var rows = (s.table || []).filter(function (r) {
      return r.atPrice != null || r.atValue != null;
    }).map(function (r) {
      var write = shown[r.name] || String;
      return row(r.name, r.atPrice == null ? null : write(r.atPrice),
        r.atValue == null ? null : write(r.atValue), said[r.name]);
    });
    if (f.needs != null && f.assumes != null) {
      var grows = f.growth_of === 'revenue' ? 'Revenue growth' : 'Earnings growth';
      rows.push(row(grows, figure('price.needs', f.needs, notes),
        figure('price.assumes', f.assumes, notes), 'a year, after the analysts\' forecast years'));
    }
    var year = f.year || [];
    var charted = charts(drawn);
    return h('div', { className: 'app-slides__stack app-slides__price' },
      charted,
      h('div', {
        className: 'app-slides__cols app-slides__price-end' + (charted ? ' app-slides__end' : '') +
          (year.length ? '' : ' app-slides__cols--one')
      },
        rows.length ? h('div', { className: 'app-slides__stack' },
          band('The price against the value'),
          h('table', { className: 'app-slides__table' },
            head([[''], ['At the price', true], ['At the value', true], ['']]),
            h('tbody', null, rows))) : null,
        year.length ? h('div', { className: 'app-slides__stack' },
          band('The past year'),
          h('ul', { className: 'app-slides__pairs' }, year.map(function (x, i) {
            var at = 'price.year[' + i + ']';
            return h('li', { key: i, className: 'app-slides__pair' },
              h('span', { className: 'app-slides__label' }, cited(at + '.label', x.label, notes)),
              figure(at + '.figure', x.figure, notes, 'app-slides__figure'));
          }))) : null));
  }

  /* A row of the price against the value: its name, its figure at the price and at the value,
     each a dash where there is none, and its note. */
  function row(name, atPrice, atValue, note) {
    return h('tr', { key: name, className: 'app-slides__tr' },
      h('td', { className: 'app-slides__name app-slides__row-name' }, name),
      cell('price', atPrice, 'app-slides__now'), cell('value', atValue, 'app-slides__now'),
      h('td', { className: 'app-slides__row-note' }, note || null));
  }

  /* A kill criterion's line, its threshold as the page writes a figure of its unit, with its
     currency; none where it holds none. */
  function line(k) {
    var v = k.threshold;
    if (v == null) return null;
    var m = { value: v, currency: k.currency || 'USD' };
    switch (k.unit) {
      case 'percent': return percent(v);
      case 'currency': return tidy(C.big(m));
      case 'per-share': case 'price': return tidy(C.money(m));
      case 'multiple': return multiple(v);
      case 'years': return tidy(C.decimal(v, 1)) + ' years';
      case 'score': return tidy(C.decimal(v, 2));
      case 'count': return C.count(v);
      default: return tidy(String(v));
    }
  }

  /* The rows of kill criteria the risks slide holds, reports/slides.py's KILL_ROWS. */
  var KILL_ROWS = 6;

  /* 13. Risks and kill criteria: at the left the main risks, each a head and a sentence; at the
     right the report's kill criteria, the oldest first, each its event, the document's short form
     where it gives one, else the criterion's own text, its line, its latest reading with its words
     where the document gives one, and its state; the criteria left out, and the risks then the
     slide's width, where the report has none. A report with more criteria than the slide's rows
     shows the ones the document names, as the check asks (the oldest rows, where it names none). */
  function risks(slide, deck) {
    var f = slide.fields;
    var s = slide.server || {};
    var notes = deck.notes;
    var given = {};
    (f.criteria || []).forEach(function (c, i) {
      if (!Object.prototype.hasOwnProperty.call(given, c.id)) given[c.id] = i;
    });
    var all = (s.criteria || []).slice().sort(function (a, b) { return a.id - b.id; });
    var named = all.filter(function (k) { return given[k.id] != null; });
    var criteria = all.length <= KILL_ROWS ? all
      : (named.length ? named : all).slice(0, KILL_ROWS);
    var kill = criteria.length ? h('aside', { className: 'app-slides__side app-slides__stack' },
      band('Kill criteria: the thesis is wrong if'),
      h('table', { className: 'app-slides__table app-slides__kill' },
        head([['The event'], ['The line', true], ['Latest', true], ['State']]),
        h('tbody', null, criteria.map(function (k) {
          var i = given[k.id];
          var own = i == null ? {} : f.criteria[i];
          var at = 'risks.criteria[' + i + ']';
          var threshold = line(k);
          return h('tr', { key: k.id, className: 'app-slides__tr' },
            h('td', null, own.event ? cited(at + '.event', own.event, notes)
              : cited(null, k.text, null)),
            cell('line', threshold == null ? null : h('span', { className: 'app-slides__num' },
              threshold), 'app-slides__then'),
            cell('latest', own.latest == null ? null : h(React.Fragment, null,
              figure(at + '.latest', own.latest, notes, 'app-slides__latest'),
              own.latest_label ? h('span', { className: 'app-slides__latest-label' },
                cited(at + '.latest_label', own.latest_label, notes)) : null), 'app-slides__now'),
            h('td', null, h('span', { className: 'app-slides__word app-slides__state' }, k.state)));
        })))) : null;
    return h('div', { className: 'app-slides__cols app-slides__risks' + (kill ? '' : ' app-slides__cols--one') },
      h('div', { className: 'app-slides__stack' },
        band('The main risks', 'down'),
        f.risks.map(function (r, i) {
          var at = 'risks.risks[' + i + ']';
          return h('div', { key: i, className: 'app-slides__risk' },
            h('h4', null, cited(at + '.head', r.head, notes)),
            h('p', null, cited(at + '.text', r.text, notes)));
        })),
      kill);
  }

  slides.call = call;
  slides.business = business;
  slides.moat = moat;
  slides.financials = financials;
  slides.quarter = quarter;
  slides.segments = segments;
  slides.outlook = outlook;
  slides.claims = claims;
  slides.bull = points('bull');
  slides.bear = points('bear');
  slides.thesis = thesis;
  slides.valuation = valuation;
  slides.price = price;
  slides.risks = risks;

  P.researchSlides = {
    deck: deck, actions: actions, draw: draw, slide: slide, slides: slides, tidy: tidy,
    tidyEnds: tidyEnds, cited: cited, compact: compact, NONE: NONE
  };
})();
