/* The mockup's own script: the real ScreenTable on real rows, with invented price moves. */
(function () {
  'use strict';
  var h = React.createElement;
  var F = Fairband;
  var ROWS = window.MOCK_ROWS;
  var LAST = window.MOCK_LAST;
  var MARK_MS = 1300;
  var VARIANTS = [
    { id: 'a', label: 'A · No colour', note: 'As approved on 23 Nov: grey tint, grey arrow. The Day figure has its sign and no colour.' },
    { id: 'b', label: 'B · Colour on Day and arrow', note: 'Teal for up, terracotta for down, on the Day figure and on the arrow. The tint stays grey.' },
    { id: 'c', label: 'C · Colour on the tint too', note: 'As B, and the price cell’s tint takes the colour of the move.' },
    { id: 'd', label: 'D · Price in colour too', note: 'As C, and the price itself takes the colour of the day: teal when it is up on the day, terracotta when it is down. The tint and the arrow show the last move, so a price that is down on the day and ticks up is terracotta on a teal tint.' }
  ];
  var SPEEDS = [{ id: 5, label: '5 s' }, { id: 60, label: '60 s, as built' }, { id: 0, label: 'Off' }];

  var state = {
    rows: ROWS,
    sort: { column: 'ticker', direction: 'asc' },
    columns: ['ticker', 'name', 'phase', 'band', 'mechanical', 'reviewed', 'price', 'dayChange',
      'designation', 'agentStance'],
    variant: 'c',
    apart: 'none',
    meter: 'num',
    beside: 'number',
    theme: null,
    speed: 5,
    pricesAt: new Date(),
    timer: null,
    unmark: null
  };


  /* The Price vs value cell as a meter with the band's word or price ÷ value beside it, no
     colour. Null for the chip of today. The scale is indicative: each band has a share of its
     own, the value is the centre, and a price beyond 3 times the value stands at the end. */
  var METERS = [
    { id: 'chip', label: 'Chip, as today', note: '' },
    { id: 'dial', label: 'Dial and number', note: 'Dial: the darker part at the top is the fair band. The needle points left for a price below the value and right for one above it.' },
    { id: 'num', label: 'Number only', note: 'Number only: price ÷ value, with no mark.' },
    { id: 'numbold', label: 'Number, bold', note: 'The number is bold where the price is under the company’s buy level.' },
    { id: 'numword', label: 'Number and word', note: 'The band’s word, Well below, stands before the number where the price is under the company’s buy level. No other row has a word.' },
    { id: 'numdot', label: 'Number and dot', note: 'A dot stands before the number where the price is under the company’s buy level.' }
  ];
  var APART = [
    { id: 'none', label: 'Nothing', note: '' },
    { id: 'rule', label: 'A rule before it', note: 'A thin rule stands before the Price column. It parts Fairband’s values, at its left, from the market’s figures: the price, the day’s change and price ÷ value.' },
    { id: 'bold', label: 'Bold', note: 'The price is bold. The values keep their weight.' },
    { id: 'ground', label: 'A darker ground', note: 'The three market columns, the price, the day’s change and price ÷ value, stand on a slightly darker ground.' }
  ];
  var BESIDE = [{ id: 'word', label: 'The word' }, { id: 'number', label: 'The number' }];
  var WORDS = { 'well-below': 'Well below', below: 'Below', near: 'Near', above: 'Above', 'well-above': 'Well above' };

  function pos(ratio, e) {
    var stops = [[0.25, 4], [e[0], 24], [e[1], 40], [1, 50], [e[2], 60], [e[3], 76], [3, 96]];
    if (ratio <= stops[0][0]) return 3;
    for (var i = 1; i < stops.length; i++) {
      if (ratio <= stops[i][0]) {
        var a = stops[i - 1], b = stops[i];
        return a[1] + (ratio - a[0]) / (b[0] - a[0]) * (b[1] - a[1]);
      }
    }
    return 97;
  }
  function n(x) { return Math.round(x * 100) / 100; }

  function needleSvg(ratio, e) {
    var W = 84, H = 18, top = 6.5, th = 5;
    var x = pos(ratio, e) / 100 * W;
    var s = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true">';
    s += '<rect class="m-track" x="0" y="' + top + '" width="' + W + '" height="' + th + '" rx="2.5"/>';
    s += '<rect class="m-band" x="' + n(0.40 * W) + '" y="' + top + '" width="' + n(0.20 * W) + '" height="' + th + '"/>';
    s += '<rect class="m-gap" x="' + n(0.24 * W - 1) + '" y="' + (top - 1) + '" width="2" height="' + (th + 2) + '"/>';
    s += '<rect class="m-gap" x="' + n(0.76 * W - 1) + '" y="' + (top - 1) + '" width="2" height="' + (th + 2) + '"/>';
    s += '<rect class="m-ring" x="' + n(x - 3.5) + '" y="0" width="7" height="' + H + '" rx="3.5"/>';
    s += '<rect class="m-mark" x="' + n(x - 1.5) + '" y="1" width="3" height="' + (H - 2) + '" rx="1.5"/>';
    return s + '</svg>';
  }

  function dialSvg(ratio, e) {
    var W = 40, H = 23, cx = 20, cy = 20, R = 16, sw = 5;
    function pt(p, r) {
      var a = Math.PI * (1 - p / 100);
      return n(cx + r * Math.cos(a)) + ' ' + n(cy - r * Math.sin(a));
    }
    function arc(from, to, cls) {
      return '<path class="' + cls + '" stroke-width="' + sw + '" d="M ' + pt(from, R) + ' A ' + R + ' ' + R +
        ' 0 0 1 ' + pt(to, R) + '"/>';
    }
    var p = pos(ratio, e);
    var s = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true">';
    s += arc(0, 21.4, 's-track') + arc(26.6, 73.4, 's-track') + arc(78.6, 100, 's-track') + arc(40, 60, 's-band');
    s += '<path class="s-ring" stroke-width="6" stroke-linecap="round" d="M ' + cx + ' ' + cy + ' L ' + pt(p, R + 1.5) + '"/>';
    s += '<path class="s-mark" stroke-width="2.4" stroke-linecap="round" d="M ' + cx + ' ' + cy + ' L ' + pt(p, R + 1.5) + '"/>';
    s += '<circle class="m-mark" cx="' + cx + '" cy="' + cy + '" r="3"/>';
    return s + '</svg>';
  }

  function meterCell(r) {
    if (state.meter === 'chip') return null;
    var word = WORDS[r.designation];
    var v = r.fairValue;
    if (!word || !(v > 0) || r.price == null) {
      return h('td', null, h('span', { className: 'fb-screen__none' }, '—'));
    }
    var ratio = r.price / v;
    var e = r.buyLevel == null || r.trimLevel == null || r.fairLow == null || r.fairHigh == null
      ? [0.7, 0.9, 1.1, 1.35] : [r.buyLevel / v, r.fairLow / v, r.fairHigh / v, r.trimLevel / v];
    var figure = ratio.toFixed(2) + '×';
    var title = word + ' · ' + ratio.toFixed(2) + ' × value';
    if (state.meter.indexOf('num') === 0) {
      var under = ratio < e[0];
      var mark = !under ? null
        : state.meter === 'numword' ? h('span', { className: 'mock-under-word' }, word)
        : state.meter === 'numdot' ? h('span', { className: 'mock-under-dot', 'aria-hidden': 'true' })
        : null;
      return h('td', {
        className: 'fb-num figure mock-pvv-num' + (under && state.meter === 'numbold' ? ' is-under' : ''),
        title: (under ? 'Under the buy level \u00b7 ' : '') + title
      }, mark, figure);
    }
    var svg = state.meter === 'dial' ? dialSvg(ratio, e) : needleSvg(ratio, e);
    var beside = state.beside === 'number'
      ? '<span class="pvv__num figure">' + figure + '</span>'
      : '<span class="pvv__word">' + word + '</span>';
    return h('td', { className: 'mock-pvv', title: title },
      h('span', { className: 'pvv', role: 'img', 'aria-label': title,
        dangerouslySetInnerHTML: { __html: svg + beside } }));
  }

  function gaussian() {
    var u = 0, v = 0;
    while (u === 0) u = Math.random();
    while (v === 0) v = Math.random();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }

  function wordAt(price, r) {
    if (r.designation == null || !(r.fairValue > 0) || r.buyLevel == null) return r.designation;
    if (price < r.buyLevel) return 'well-below';
    if (price < r.fairLow) return 'below';
    if (price <= r.fairHigh) return 'near';
    if (price < r.trimLevel) return 'above';
    return 'well-above';
  }

  function plain(r) {
    if (!r.changed && !r.priceMove) return r;
    var n = Object.assign({}, r);
    delete n.changed;
    delete n.priceMove;
    return n;
  }

  /* One update: most prices move a little, some do not trade, and `shock` moves one row a lot. */
  function update(shock) {
    state.rows = state.rows.map(function (r) {
      var base = plain(r);
      if (base.price == null) return base;
      var step = Math.random() < 0.2 ? 0 : gaussian() * 0.0022;
      if (shock && base.ticker === shock.ticker) step = shock.step;
      var price = Math.max(0.01, Math.round(base.price * (1 + step) * 100) / 100);
      if (price === base.price) return base;
      var n = Object.assign({}, base, {
        price: price,
        changed: { price: true },
        priceMove: price > base.price ? 1 : -1
      });
      if (base.previousClose) n.dayChange = (price / base.previousClose - 1) * 100;
      if (base.fairValue > 0) n.priceToValue = price / base.fairValue;
      n.designation = wordAt(price, base);
      return n;
    });
    state.pricesAt = new Date();
    render();
    clearTimeout(state.unmark);
    state.unmark = setTimeout(function () {
      state.rows = state.rows.map(plain);
      render();
    }, MARK_MS);
  }

  function schedule() {
    clearInterval(state.timer);
    state.timer = state.speed ? setInterval(function () { update(null); }, state.speed * 1000) : null;
  }

  function keyOf(r, column) {
    if (column === 'designation' || column === 'band') return r.priceToValue;
    if (column === 'agentStance') return r.agentStance;
    return r[column];
  }

  function sorted() {
    var s = state.sort;
    var sign = s.direction === 'asc' ? 1 : -1;
    return state.rows.slice().sort(function (x, y) {
      var a = keyOf(x, s.column), b = keyOf(y, s.column);
      if (a == null && b == null) return x.ticker < y.ticker ? -1 : 1;
      if (a == null) return 1;
      if (b == null) return -1;
      if (a < b) return -sign;
      if (a > b) return sign;
      return x.ticker < y.ticker ? -1 : 1;
    });
  }

  function sortBy(column) {
    var s = state.sort;
    state.sort = s.column === column
      ? { column: column, direction: s.direction === 'asc' ? 'desc' : 'asc' }
      : { column: column, direction: 'asc' };
    render();
  }

  function two(n) { return n < 10 ? '0' + n : String(n); }
  function clock(d) { return two(d.getHours()) + ':' + two(d.getMinutes()); }
  function localIso(iso) {
    var d = new Date(iso);
    return d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()) + 'T' +
      two(d.getHours()) + ':' + two(d.getMinutes());
  }

  function pick(list, current, onPick) {
    return list.map(function (o) {
      return h('button', {
        key: String(o.id), type: 'button',
        className: 'mock-pick' + (o.id === current ? ' is-on' : ''),
        'aria-pressed': o.id === current ? 'true' : 'false',
        onClick: function () { onPick(o.id); }
      }, o.label);
    });
  }

  function shock() {
    var open = sorted().filter(function (r) { return r.price != null && r.designation != null; });
    var target = open.filter(function (r) { return r.designation === 'near' || r.designation === 'below'; })[0] || open[0];
    if (target) update({ ticker: target.ticker, step: -0.065 });
  }

  function controls() {
    var v = VARIANTS.filter(function (x) { return x.id === state.variant; })[0];
    var m = METERS.filter(function (x) { return x.id === state.meter; })[0];
    var ap = APART.filter(function (x) { return x.id === state.apart; })[0];
    return h('div', { className: 'mock-ctl' },
      h('div', { className: 'mock-ctl__row' },
        h('span', { className: 'mock-ctl__name' }, 'MOCKUP'),
        h('span', { className: 'mock-ctl__group' }, pick(VARIANTS, state.variant, function (id) {
          state.variant = id; render();
        })),
        h('span', { className: 'mock-ctl__group' },
          h('span', { className: 'mock-ctl__label' }, 'Price vs value'),
          pick(METERS, state.meter, function (id) { state.meter = id; render(); })),
        h('span', { className: 'mock-ctl__group' },
          h('span', { className: 'mock-ctl__label' }, 'The price stands apart by'),
          pick(APART, state.apart, function (id) { state.apart = id; render(); })),
        h('span', { className: 'mock-ctl__group' },
          h('span', { className: 'mock-ctl__label' }, 'Update every'),
          pick(SPEEDS, state.speed, function (id) { state.speed = id; schedule(); render(); })),
        h('span', { className: 'mock-ctl__group' },
          h('button', { type: 'button', className: 'mock-pick', onClick: function () { update(null); } }, 'Update now'),
          h('button', { type: 'button', className: 'mock-pick', onClick: shock }, 'One price falls 6.5%')),
        h('span', { className: 'mock-ctl__group' },
          h('span', { className: 'mock-ctl__label' }, 'Theme'),
          pick([{ id: 'dark', label: 'Dark' }, { id: 'light', label: 'Light' }], state.theme, function (id) {
            state.theme = id; document.documentElement.setAttribute('data-theme', id); render();
          }))),
      h('div', { className: 'mock-ctl__note' }, v.note),
      m.note ? h('div', { className: 'mock-ctl__note' }, m.note + ' The buy level is 0.80, 0.70 or 0.60 times the value, by the moat class. Hold the pointer on a cell to read the band’s word.') : null,
      ap.note ? h('div', { className: 'mock-ctl__note' }, ap.note) : null,
      h('div', { className: 'mock-ctl__note' },
        'The rows are real companies at their last stored prices; every move here is invented.'));
  }

  function header() {
    return h(F.AppHeader, {
      views: [{ id: 'screen', label: 'Screen' }, { id: 'watchlists', label: 'Watchlists' },
        { id: 'statistics', label: 'Statistics' }, { id: 'methodology', label: 'Methodology' },
        { id: 'settings', label: 'Settings' }, { id: 'inbox', label: 'Inbox', count: 0 }],
      view: 'screen',
      onViewChange: function () {},
      engineRanAt: LAST && LAST.finishedAt ? localIso(LAST.finishedAt) : null,
      children: [h('div', { key: 'actions', className: 'app-actions' },
        h(F.Button, { key: 'full', variant: 'primary', size: 'sm', 'aria-label': 'Refresh all' },
          'Refresh all'))]
    });
  }

  function status() {
    var c = LAST && LAST.calibration;
    var finished = LAST && LAST.finishedAt ? localIso(LAST.finishedAt) : null;
    var line = [
      h('span', { key: 'p', title: 'Quotes run up to 15 minutes behind the market.' },
        'prices ' + clock(state.pricesAt)),
      ' · ', (LAST ? LAST.kind + ' ' + LAST.status + ' ' : ''),
      finished ? h('time', { key: 'when', dateTime: finished }, F.formatDate(finished)) : null,
      c && c.repriced != null ? ' · ' + c.repriced.toLocaleString('en-US') + ' of ' +
        c.total.toLocaleString('en-US') + ' repriced' : null
    ];
    return h('div', { className: 'app-bar' },
      h('div', null, h.apply(null, ['div', { className: 'caption app-status', role: 'status' }].concat(line))));
  }

  function table() {
    return h('div', { className: 'app-layout' },
      h('div', { className: 'app-main' },
        h(F.ScreenTable, {
          rows: sorted(),
          total: ROWS.length,
          columns: state.columns,
          onColumnsChange: function (columns) { state.columns = columns; render(); },
          sort: state.sort,
          onSort: sortBy,
          watchlists: [],
          chooser: true
        })));
  }

  var roots = {
    ctl: ReactDOM.createRoot(document.getElementById('mock-ctl')),
    header: ReactDOM.createRoot(document.getElementById('header')),
    bar: ReactDOM.createRoot(document.getElementById('controls')),
    screen: ReactDOM.createRoot(document.getElementById('screen'))
  };

  function render() {
    document.body.className = 'mock-' + state.variant + (state.meter.indexOf('num') === 0 ? ' mock-numeric' : '') + ' mock-apart-' + state.apart;
    roots.ctl.render(controls());
    roots.header.render(header());
    roots.bar.render(status());
    roots.screen.render(table());
  }

  window.MOCK = { update: update, shock: shock, state: state, render: render, meterCell: meterCell };
  render();
  schedule();
})();
