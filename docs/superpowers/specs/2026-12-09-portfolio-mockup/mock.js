/* The mockup's own script: the real ScreenTable on real rows, with invented shares, costs and cash. */
(function () {
  'use strict';
  var h = React.createElement;
  var F = Fairband;
  var CASH = window.MOCK_CASH;
  var ROWS = window.MOCK_ROWS.map(function (r) {
    var row = Object.assign({}, r);
    row.costBasis = r.shares * r.cost;
    row.marketValue = r.shares * r.price;
    row.gainValue = row.marketValue - row.costBasis;
    row.gain = row.gainValue / row.costBasis;
    return row;
  });
  function sum(f) { return ROWS.reduce(function (s, r) { return s + f(r); }, 0); }
  var HOLDINGS = sum(function (r) { return r.marketValue; });
  var TOTAL = HOLDINGS + CASH;
  var COST = sum(function (r) { return r.costBasis; });
  var DAY = sum(function (r) {
    return r.dayChange == null ? 0 : r.marketValue - r.marketValue / (1 + r.dayChange / 100);
  });
  ROWS.forEach(function (r) { r.weight = r.marketValue / TOTAL; });

  F.COLUMN_HELP.shares = 'The shares you hold, from your trades.';
  F.COLUMN_HELP.cost = 'Your average cost a share.';
  F.COLUMN_HELP.costBasis = 'What you paid for the shares you hold: shares times your average cost.';
  F.COLUMN_HELP.marketValue = 'Shares times the price.';
  F.COLUMN_HELP.gainValue = 'Market value less cost basis. Dividends are not counted.';
  F.COLUMN_HELP.gain = 'The gain as a share of the cost basis. Dividends are not counted.';
  F.COLUMN_HELP.weight = 'Market value as a share of the portfolio, cash included.';

  var state = {
    sort: { column: 'weight', direction: 'desc' },
    columns: ['ticker', 'name', 'shares', 'cost', 'price', 'dayChange', 'costBasis', 'marketValue',
      'gainValue', 'gain', 'weight', 'fairValue', 'designation', 'agentStance'],
    theme: null,
    hover: null,
    panel: null
  };

  function usd0(v) { return '$' + Math.round(v).toLocaleString('en-US'); }
  function signedUsd(v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + usd0(Math.abs(v)); }
  function signedPct(v, dp) {
    var shown = Math.abs(v * 100).toFixed(dp);
    return (Number(shown) === 0 ? '' : v > 0 ? '+' : '−') + shown + '%';
  }
  function pct1(v) { return (v * 100).toFixed(1) + '%'; }

  /* The parts of the strip: the holdings, largest first, then cash. */
  function parts() {
    var list = ROWS.slice().sort(function (a, b) { return b.marketValue - a.marketValue; })
      .map(function (r) { return { id: r.ticker, name: r.ticker, value: r.marketValue, cash: false, gain: r.gain }; });
    list.push({ id: 'cash', name: 'Cash', value: CASH, cash: true });
    list.forEach(function (p) { p.share = p.value / TOTAL; });
    return list;
  }

  function setHover(id) {
    if (state.hover === id) return;
    state.hover = id;
    render();
  }

  /* The strip: one line; a holding at a gain or at breakeven in the cool arm's strongest step, one
     at a loss in the warm arm's, cash in the de-emphasis grey. A part
     of 5.5% or more shows its ticker and its share, one of 3% or more its ticker, a smaller one
     nothing; the hover names every part. */
  function strip() {
    var hover = state.hover;
    return h('div', { className: 'pf-strip', role: 'img', 'aria-label': 'The portfolio by holding, cash included' },
      parts().map(function (p) {
        var wide = p.share >= 0.055, some = p.share >= 0.03;
        return h('div', {
          key: p.id, title: p.name + ' ' + usd0(p.value) + ' ' + pct1(p.share) +
            (p.cash ? '' : ' \u00b7 gain ' + signedPct(p.gain, 1)),
          className: 'pf-seg' + (p.cash ? ' pf-seg--cash' : p.gain < 0 ? ' pf-seg--loss' : '') + (some ? '' : ' pf-seg--bare') +
            (hover && hover !== p.id ? ' is-dim' : ''),
          style: { flex: p.share + ' 1 0' },
          onMouseEnter: function () { setHover(p.id); },
          onMouseLeave: function () { setHover(null); }
        }, some ? p.name : null, wide ? h('span', { className: 'pf-seg__p' }, pct1(p.share)) : null);
      }));
  }

  function fact(label, main, sub, tone) {
    return h('div', { key: label, className: 'pf__fact' },
      h('dt', { className: 'label' }, label),
      h('dd', { className: 'figure' + (tone ? ' pf__' + tone : '') }, main,
        sub ? h('span', { className: 'pf__sub' }, sub) : null));
  }

  function head() {
    var dayShare = DAY / (TOTAL - DAY);
    var dayTone = Math.abs(dayShare * 100).toFixed(2) === '0.00' ? null : DAY > 0 ? 'up' : 'down';
    var gain = HOLDINGS - COST;
    return h('div', null,
      h('div', { className: 'pf' },
        h('dl', { className: 'pf__facts' },
          h('div', { key: 'total', className: 'pf__fact' },
            h('dt', { className: 'label' }, 'Total value'),
            h('dd', { className: 'figure-lg' }, usd0(TOTAL))),
          fact('Holdings', usd0(HOLDINGS), pct1(HOLDINGS / TOTAL)),
          fact('Cash', usd0(CASH), pct1(CASH / TOTAL)),
          fact('Day', signedUsd(DAY), signedPct(dayShare, 2), dayTone),
          fact('Cost basis', usd0(COST)),
          fact('Gain', signedUsd(gain), signedPct(gain / COST, 1))),
        h('div', { className: 'pf__actions' },
          h(F.Button, { variant: 'primary', size: 'sm', onClick: function () { open('trade'); } }, 'Record a trade'),
          h(F.Button, { size: 'sm', onClick: function () { open('trades'); } }, 'Trades'))),
      strip());
  }

  /* The two buttons: a second script, if the page holds one, draws what they open. */
  function open(panel) {
    state.panel = state.panel === panel ? null : panel;
    render();
    if (window.MOCK_PANELS) {
      window.MOCK_PANELS.draw(state.panel, function () { state.panel = null; render(); window.MOCK_PANELS.draw(null); });
    }
  }

  function keyOf(r, column) {
    if (column === 'designation') return r.priceToValue;
    if (column === 'ticker') return null;
    var v = r[column];
    return typeof v === 'string' ? v.toLowerCase() : v;
  }
  function sorted() {
    var s = state.sort;
    var sign = s.direction === 'asc' ? 1 : -1;
    return ROWS.slice().sort(function (x, y) {
      var a = keyOf(x, s.column), b = keyOf(y, s.column);
      if (a == null && b == null) return (x.ticker < y.ticker ? -1 : 1) * (s.column === 'ticker' ? sign : 1);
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

  function header() {
    return h(F.AppHeader, {
      views: [{ id: 'screen', label: 'Screen' }, { id: 'watchlists', label: 'Watchlists' },
        { id: 'portfolio', label: 'Portfolio' },
        { id: 'statistics', label: 'Statistics' }, { id: 'methodology', label: 'Methodology' },
        { id: 'settings', label: 'Settings' }, { id: 'inbox', label: 'Inbox', count: 0 }],
      view: 'portfolio',
      onViewChange: function () {}
    });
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

  function controls() {
    return h('div', { className: 'mock-ctl' },
      h('div', { className: 'mock-ctl__row' },
        h('span', { className: 'mock-ctl__name' }, 'MOCKUP'),
        h('span', { className: 'mock-ctl__group' },
          h('span', { className: 'mock-ctl__label' }, 'Theme'),
          pick([{ id: 'dark', label: 'Dark' }, { id: 'light', label: 'Light' }], state.theme, function (id) {
            state.theme = id; document.documentElement.setAttribute('data-theme', id); render();
          }))),
      h('div', { className: 'mock-ctl__note' },
        'Version 6: a holding at a gain or at breakeven is teal, a holding at a loss is terracotta, cash is grey. RELX, NVO and BA stand at a loss here. The pointer on a part names its gain.'),
      h('div', { className: 'mock-ctl__note' },
        'The companies, prices, values and stances are your Screen’s rows of ' + F.formatDate(window.MOCK_TODAY) +
        '. The shares, the costs, the cash and the trades are invented. BA has no Fairband value today: its row keeps its price and the figures of your position.'));
  }

  var roots = {
    ctl: ReactDOM.createRoot(document.getElementById('mock-ctl')),
    header: ReactDOM.createRoot(document.getElementById('header')),
    head: ReactDOM.createRoot(document.getElementById('portfolio')),
    screen: ReactDOM.createRoot(document.getElementById('screen'))
  };

  function tickerOf(tr) {
    var cell = tr && tr.querySelector('td.fb-screen__ticker');
    var node = cell && cell.childNodes[0];
    return node ? (node.nodeValue || node.textContent || '').trim() : null;
  }
  function markRow() {
    var trs = document.querySelectorAll('#screen tbody tr');
    for (var i = 0; i < trs.length; i++) {
      trs[i].classList.toggle('mock-row-on', !!state.hover && tickerOf(trs[i]) === state.hover);
    }
  }

  function render() {
    roots.ctl.render(controls());
    roots.header.render(header());
    roots.head.render(head());
    roots.screen.render(table());
    window.requestAnimationFrame(markRow);
  }

  var screen = document.getElementById('screen');
  screen.addEventListener('mouseover', function (e) {
    var tr = e.target.closest && e.target.closest('tbody tr');
    if (tr) setHover(tickerOf(tr));
  });
  screen.addEventListener('mouseleave', function () { setHover(null); });

  render();
  window.MOCK = { state: state, render: render, open: open, rows: ROWS, cash: CASH };
})();
