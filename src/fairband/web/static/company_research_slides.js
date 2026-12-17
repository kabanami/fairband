/* The company page's Research tab, its Slides view (spec 2026-12-17 slides view, 9, 12 and 13),
   loaded after company_research_records.js, whose tab calls it as it draws: the report shown as
   its slides, the deck an agent wrote, read from GET /api/reports/{id}/slides once a report, each
   figure it draws given by the read. It writes nothing and computes no figure; it formats only a
   figure's all-zero decimals away (tidy: 9.0% as 9%, $291.00 as $291; $12.50 and 1.20x stay).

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
   tidy(text); and NONE, the sentence of a report with no deck. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  var C = P.companyPage;

  var W = 1200; /* the frame's width, CSS px */
  var H = 675; /* its height */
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

  /* One frame (module comment), marked where it is `on`. */
  function slide(s, body, foot, on) {
    var drawn = Object.prototype.hasOwnProperty.call(slides, s.key) ? slides[s.key](s, body)
      : null;
    return h('section', {
      key: s.key, className: 'app-slides__frame' + (on ? ' is-on' : ''), 'data-slide': s.key,
      'aria-label': s.name
    },
      h('p', { className: 'app-slides__eyebrow' },
        h('span', { className: 'app-slides__n' }, two(s.n)), ' ', s.name),
      h('h2', { className: 'app-slides__title' }, tidy(s.fields.title)),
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

  P.researchSlides = {
    deck: deck, actions: actions, draw: draw, slide: slide, slides: slides, tidy: tidy,
    NONE: NONE
  };
})();
