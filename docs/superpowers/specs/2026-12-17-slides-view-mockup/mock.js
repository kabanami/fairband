/* The mockup of the Research tab's Slides view: the page's own header, a company's head and the
   tabs for their place, and the view that works. Thirteen slides of one fixed frame, 1200 by 675,
   drawn at the size the window gives. Throwaway code. */
(function () {
  'use strict';

  var h = React.createElement;
  var F = window.Fairband;
  var D = window.MOCK;
  var T = D.fields;
  var W = 1200, H = 675;

  /* ------------------------------------------------------------------ figures */

  var NUM = /[+−-]?\$?\d+(?:,\d{3})*(?:\.\d+)?(?:%|x(?![a-z])| billion| million)?/g;

  /* The footnote of a figure the report cites, tried in the forms the report writes it in. */
  var ALIAS = D.aliases;
  function source(text) {
    var bare = ALIAS[text] || text.replace(/^\+/, '');
    var forms = [bare, bare + 'x', '−' + bare, bare.replace(/^−/, '')];
    for (var i = 0; i < forms.length; i++) if (D.sources[forms[i]]) return D.sources[forms[i]];
    return null;
  }

  /* A signed figure takes the colour of its direction. */
  function tone(text) {
    return /^[−-]/.test(text) ? ' sl-dir--down' : /^\+/.test(text) ? ' sl-dir--up' : '';
  }

  function figure(text, key) {
    return h('span', { key: key, className: 'sl-n' + tone(text), title: source(text) }, text);
  }

  /* A sentence with each of its figures set as a figure: an amount, a percentage or a multiple;
     a year or a count stays text. */
  function cited(text) {
    var out = [], last = 0, m;
    NUM.lastIndex = 0;
    while ((m = NUM.exec(text))) {
      if (!/[$%.]|x$|illion$/.test(m[0])) continue;
      if (m.index > last) out.push(text.slice(last, m.index));
      out.push(figure(m[0], m.index));
      last = m.index + m[0].length;
    }
    if (last < text.length) out.push(text.slice(last));
    return out;
  }

  function day(iso) { return F.formatDate(iso); }
  function pad(n) { return n < 10 ? '0' + n : String(n); }
  function percent(v, digits) { return (v * 100).toFixed(digits == null ? 1 : digits) + '%'; }
  function millions(v) { return '$' + Math.round(v).toLocaleString('en-US'); }

  function plus(v) { return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1); }
  function multiple(v) { return v.toFixed(1) + 'x'; }
  function dollars(v) { return '$' + Math.round(v); }

  /* A round figure shows no ".0": "9%", not "9.0%", and "$120", not "$120.00". One pass over a
     slide's text, the components' own text included. */
  function tidy(root) {
    var walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), node;
    while ((node = walk.nextNode())) {
      var text = node.nodeValue, short = text.replace(/(\d)\.0+(?!\d)/g, '$1');
      if (short !== text) node.nodeValue = short;
    }
  }

  /* The row that names a group of a table's rows: a band across the table, the group's own
     figures at its right. */
  function band(name, line, tone, cols) {
    return h('tr', { key: 'band ' + name, className: 'sl-t__band' },
      h('td', { colSpan: cols },
        h('div', { className: 'sl-band' },
          h('span', { className: 'sl-band__name' },
            tone ? h('i', { className: 'sl-band__key sl-band__key--' + tone }) : null, name),
          h('span', { className: 'sl-band__line' }, cited(line)))));
  }

  /* A section's head: the same band as the head of a table's group, with a key or a chip. */
  function sec(text, key, side) {
    return h('h3', { className: 'sl-h' },
      h('span', null, key ? h('i', { className: 'sl-band__key sl-band__key--' + key }) : null, text),
      side || null);
  }

  /* A name and its figure a line: the figure at the right, never beside another figure. */
  function pairs(items) {
    return h('ul', { className: 'sl-pairs' }, items.map(function (x, i) {
      return h('li', { key: i },
        h('span', null, x.label),
        h('b', { className: tone(x.figure), title: x.title || source(x.figure) }, x.figure));
    }));
  }

  function ol(items) {
    return h('ol', { className: 'sl-ol' }, items.map(function (t, i) {
      return h('li', { key: i }, h('span', null, cited(t)));
    }));
  }

  function stat(f, label, row, key) {
    return h('div', { key: key, className: 'sl-stat' + (row ? ' sl-stat--row' : '') },
      h('span', { className: 'sl-stat__f' + tone(f), title: source(f) }, f),
      h('span', { className: 'sl-stat__l' }, cited(label)));
  }

  function steps(n) {
    return h('span', { className: 'sl-steps', 'aria-hidden': 'true' }, [1, 2, 3].map(function (i) {
      return h('i', { key: i, className: i <= n ? 'on' : '' });
    }));
  }

  /* A table's row as a chart's points, fiscal years alone. */
  function series(table, row) {
    var t = D.tables[table];
    var out = [];
    t.columns.forEach(function (c, i) {
      var v = t.rows[row].cells[i];
      if (c.kind === 'fiscal' && v != null) out.push({ period: c.period, value: v });
    });
    return out;
  }
  function newest(table, row) {
    var cells = D.tables[table].rows[row].cells.filter(function (v) { return v != null; });
    return cells[cells.length - 1];
  }

  /* -------------------------------------------------------------------- charts */

  function trim(text) { return text.replace(/(\d)\.0+(?!\d)/g, '$1'); }
  function billions(v) { return trim((v / 1e9).toFixed(1)) + 'B'; }

  function useWidth(ref, fallback) {
    var st = React.useState(fallback);
    React.useEffect(function () {
      var el = ref.current;
      if (!el || typeof ResizeObserver === 'undefined') return;
      var ro = new ResizeObserver(function (entries) {
        var w = Math.round(entries[0].contentRect.width);
        if (w > 0) st[1](w);
      });
      ro.observe(el);
      return function () { ro.disconnect(); };
    }, []);
    return st[0];
  }

  function column(x, w, y, zero, r) {
    r = Math.min(r, w / 2, Math.abs(zero - y));
    return 'M' + x + ',' + zero + ' V' + (y + r) + ' Q' + x + ',' + y + ' ' + (x + r) + ',' + y +
      ' H' + (x + w - r) + ' Q' + (x + w) + ',' + y + ' ' + (x + w) + ',' + (y + r) + ' V' + zero + ' Z';
  }

  /* Bars with the figure on each bar, since a printed slide has no hover. A point's `line` is a
     second measure, a line over the bars: its own scale from zero, no axis, its figure on each
     point. A point's `note` prints in a row under the periods. The page's HistoryBars would take
     these as options; the mockup draws them itself. */
  function Bars(p) {
    var s = p.series, n = s.length, PH = p.height || 180;
    var wrap = React.useRef(null);
    var W = useWidth(wrap, 480);
    var L = p.rowLabel ? 122 : 4, R = W - 4, T = 22, B = T + PH;
    var H = B + 30 + (p.rows ? 26 : 0);
    var top = Math.max.apply(null, s.map(function (d) { return d.value; }));
    var Y = function (v) { return B - PH * v / top; };
    var slot = (R - L) / n, bw = Math.min(28, slot - 10);
    var X = function (i) { return L + slot * i + slot / 2; };
    var lined = s.some(function (d) { return d.line != null; });
    var ltop = lined ? 2 * Math.max.apply(null, s.map(function (d) { return d.line || 0; })) : 1;
    var LY = function (v) { return B - PH * v / ltop; };
    var path = lined ? s.map(function (d, i) { return X(i) + ',' + LY(d.line); }).join(' ') : '';
    var now = function (i) { return i === n - 1 ? ' sl-c__now' : ''; };
    return h('figure', { className: 'fb-c sl-c' },
      h('figcaption', { className: 'fb-c__head' },
        h('span', { className: 'fb-c__title heading' }, p.title),
        p.unit ? h('span', { className: 'fb-c__sub caption' }, p.unit) : null,
        h(F.BasisChip, { basis: 'mechanical', compact: true })),
      lined ? h('ul', { className: 'fb-c__legend' },
        h('li', null, h('span', { className: 'fb-c__key sl-c__key--bar' }),
          h('span', { className: 'label' }, p.name)),
        h('li', null, h('span', { className: 'fb-c__key sl-c__key--line' }),
          h('span', { className: 'label' }, p.lineName)))
        : p.room ? h('div', { className: 'fb-c__legend', 'aria-hidden': 'true' }, '\u00a0') : null,
      h('div', { className: 'fb-c__plot', ref: wrap },
        h('svg', {
          className: 'fb-c__svg', width: W, height: H, viewBox: '0 0 ' + W + ' ' + H, role: 'img',
          'aria-label': p.title + ', ' + n + ' periods'
        },
          h('line', { className: 'fb-c__axisline', x1: L, x2: R, y1: B, y2: B }),
          s.map(function (d, i) {
            return h('g', { key: d.period },
              h('path', { className: 'fb-c__bar', d: column(X(i) - bw / 2, bw, Y(d.value), B, 4) },
                d.tip ? h('title', null, d.tip) : null),
              h('text', { className: 'fb-c__capvalue' + now(i), x: X(i), y: Y(d.value) - 7 },
                p.format(d.value)));
          }),
          lined ? h('polyline', { className: 'sl-c__halo', points: path }) : null,
          lined ? h('polyline', { className: 'sl-c__line', points: path }) : null,
          lined ? s.map(function (d, i) {
            var text = trim(p.lineFormat(d.line)), w = text.length * 6.7 + 10, y = LY(d.line) - 27;
            return h('g', { key: 'p' + d.period },
              h('circle', { className: 'sl-c__dot', cx: X(i), cy: LY(d.line), r: 4 }),
              h('rect', { className: 'sl-c__chip', x: X(i) - w / 2, y: y, width: w, height: 17, rx: 3 }),
              h('text', { className: 'sl-c__chiptext' + now(i), x: X(i), y: y + 12.5 }, text));
          }) : null,
          h('g', { className: 'fb-c__xaxis' }, s.map(function (d, i) {
            return h('text', { key: d.period, className: 'fb-c__tick' + now(i), x: X(i), y: B + 16 },
              d.period);
          })),
          p.rowLabel ? h('line', { className: 'sl-c__rule', x1: 0, x2: R, y1: B + 25.5, y2: B + 25.5 }) : null,
          p.rowLabel ? h('text', { className: 'sl-c__rowlabel' }, p.rowLabel.map(function (t, k) {
            return h('tspan', { key: k, x: 0, y: B + 38 + k * 13 }, t);
          })) : null,
          p.rowLabel ? s.map(function (d, i) {
            return d.note ? h('text', {
              key: 'n' + d.period, className: 'sl-c__note' + tone(d.note), x: X(i), y: B + 45
            }, d.note) : null;
          }) : null)));
  }

  /* -------------------------------------------------------------------- slides */

  var PE_NOTE = 'The value a share over the analysts\' earnings a share for the next twelve months. ' +
    'Worked by Fairband from two figures of the report.';
  var TRAIL_NOTE = 'The trailing P/E times the value over the price. Worked by Fairband from ' +
    'figures of the report.';

  function call() {
    var c = T.call, v = D.value;
    return h('div', { className: 'sl-grid sl-call' },
      h('div', { className: 'sl-stack' },
        h('p', { className: 'sl-lead' }, cited(c.thesis)),
        h('div', { className: 'sl-call__lists' },
          h('div', { className: 'sl-tone--up' }, sec('Reasons for', 'up'), ol(c.for)),
          h('div', { className: 'sl-tone--down' }, sec('Main risks', 'down'), ol(c.risks)))),
      h('aside', { className: 'sl-side sl-stack' },
        sec('Reviewed value a share', null,
          h('span', { className: 'fb-stance fb-stance--' + D.report.stance + ' label' },
            D.report.stance)),
        h('p', { className: 'sl-call__value' },
          h('span', { className: 'sl-call__figure', title: source(dollars(v.reviewed)) }, dollars(v.reviewed)),
          h(F.BasisChip, { basis: 'reviewed' })),
        h(F.BandMeter, {
          low: v.fairLow, high: v.fairHigh, price: D.snapshot.price, fairValue: v.reviewed,
          buyLevel: v.buy, trimLevel: v.trim, showScale: false, hero: false,
          gap: (D.snapshot.price / v.reviewed).toFixed(2) + ' × the reviewed value'
        }),
        h('div', { style: { marginTop: 12 } }, pairs([
          { label: 'Buy at or below', figure: dollars(v.buy) },
          { label: 'Close to the value', figure: dollars(v.fairLow) + ' to ' + dollars(v.fairHigh), title: source(dollars(v.fairLow)) },
          { label: 'Forward P/E at the value', figure: multiple(v.reviewed / v.ntmEps), title: PE_NOTE },
          { label: 'Forward P/E at the price', figure: multiple(D.snapshot.price / v.ntmEps), title: source(multiple(D.snapshot.price / v.ntmEps)) }
        ])),
        h('p', { className: 'sl-s', style: { marginTop: 14 } }, cited(c.needs)),
        h('p', { className: 'sl-s sl-foots' },
          'Data ' + day(D.snapshot.dataDate) + '. Price ' + day(D.snapshot.priceDate) +
          '. Valid until ' + day(D.snapshot.validUntil) + ', the next earnings report.')));
  }

  function business() {
    var b = T.business;
    var total = 0;
    b.groups.forEach(function (g) { g.items.forEach(function (i) { total += i.revenue; }); });
    var parts = [], rows = [];
    b.groups.forEach(function (g) {
      rows.push(band(g.name, g.line, g.tone, 5));
      g.items.forEach(function (i) {
        var share = i.revenue / total;
        parts.push(h('div', {
          key: i.name, className: 'sl-strip__part sl-strip__part--' + g.tone,
          style: { flex: share + ' 1 0' }, title: i.name + ', ' + percent(share)
        }, share >= 0.1 ? h('span', null, i.name.replace(/ accounting| software and services/, '')) : null,
          share >= 0.05 ? h('b', null, percent(share)) : null));
        rows.push(h('tr', { key: i.name },
          h('td', { className: 'seg' }, i.name),
          h('td', { className: 'num' }, figure(millions(i.revenue).replace('$', ''))),
          h('td', { className: 'num' }, percent(share)),
          h('td', { className: 'num' }, figure(i.growth)),
          h('td', { className: 'sl-driver' }, i.driver)));
      });
    });
    return h('div', { className: 'sl-stack sl-business', style: { flex: 1 } },
      h('div', { className: 'sl-striphead' },
        h('p', { className: 'sl-label' }, b.year + ' revenue, ' + b.total),
        h('span', null, b.groups.map(function (g) {
          return h('span', { key: g.name, className: 'sl-key' },
            h('i', { className: 'sl-band__key sl-band__key--' + g.tone }), g.name);
        }))),
      h('div', { className: 'sl-strip' }, parts),
      h('table', { className: 'sl-t sl-t--grouped' },
        h('thead', null, h('tr', null,
          h('th', null, 'Product line'), h('th', { className: 'num' }, 'Revenue, $ million'),
          h('th', { className: 'num' }, 'Share'), h('th', { className: 'num' }, 'Growth in the year'),
          h('th', null, 'What drives it'))),
        h('tbody', null, rows)),
      b.note ? h('p', { className: 'sl-s sl-business__note' }, h('b', null, b.note.name), cited(b.note.text)) : null,
      h('div', { className: 'sl-stats sl-foots' }, b.facts.map(function (f, i) {
        return stat(f.figure, f.label, true, i);
      })));
  }

  var STRENGTH = { 1: 'Limited', 2: 'Moderate', 3: 'Strong' };

  function moat() {
    var m = T.moat;
    var cells = [];
    m.sources.forEach(function (s) {
      cells.push(h('div', { key: s.name + 'n', className: 'name' }, s.name));
      cells.push(h('div', { key: s.name + 's' }, steps(s.strength),
        h('span', { className: 'sl-word sl-word--' + s.strength }, STRENGTH[s.strength])));
      cells.push(h('div', { key: s.name + 't', className: 'text' }, cited(s.text)));
    });
    return h('div', { className: 'sl-grid sl-moat' },
      h('div', { className: 'sl-stack' },
        sec('The five sources of a moat'),
        h('div', { className: 'sl-sources' }, cells)),
      h('aside', { className: 'sl-side sl-stack' },
        sec('The rating', null,
          h('span', { className: 'sl-tier', role: 'img', 'aria-label': 'Narrow moat' },
            ['None', 'Narrow', 'Wide'].map(function (c) {
              return h('span', { key: c, className: c === D.moat ? 'on' : '' }, c);
            }))),
        h('p', { className: 'sl-s' }, cited(m.decision)),
        sec('What the rating sets in the value'),
        m.sets.map(function (s, i) { return stat(s.figure, s.label, true, i); }),
        h('div', { className: 'sl-end' },
          sec('Phase', null, h(F.PhaseBadge, { phase: D.phase, size: 'sm' })),
          h('p', { className: 'sl-s' }, cited(m.phase)))));
  }

  function financials() {
    var roic = D.tables.returns.rows.roic.cells, hurdle = D.tables.returns.rows.hurdle_rate.cells;
    var spread = D.tables.returns.columns.map(function (c, i) {
      return { period: c.period, roic: roic[i] * 100, wacc: hurdle[i] * 100 };
    });
    var margin = {};
    series('growth', 'operating_margin').forEach(function (d) { margin[d.period] = d.value; });
    var revenue = series('growth', 'revenue').map(function (d) {
      return {
        period: d.period, value: d.value, line: margin[d.period],
        tip: 'Fiscal ' + d.period + ': revenue ' + billions(d.value) + ', operating margin ' +
          percent(margin[d.period])
      };
    });
    var cash = series('cash_flow', 'free_cash_flow').map(function (d) {
      return { period: d.period, value: d.value, tip: 'Fiscal ' + d.period + ': ' + billions(d.value) };
    });
    var height = 236;
    return h('div', { className: 'sl-stack', style: { flex: 1 } },
      h('div', { className: 'sl-charts', style: { gridTemplateColumns: '1.3fr 1fr 1fr' } },
        h(Bars, {
          title: 'Revenue and operating margin', unit: 'USD', name: 'Revenue',
          lineName: 'Operating margin', series: revenue, height: height, format: billions,
          lineFormat: percent
        }),
        h(Bars, { title: 'Free cash flow', unit: 'USD', series: cash, height: height, format: billions, room: true }),
        h(F.SpreadChart, { title: 'ROIC', subtitle: 'against the hurdle rate', series: spread, hurdleLabel: 'Hurdle rate', height: height - 12 })),
      h('div', { className: 'sl-end' },
        sec('Cash and balance sheet, ' + D.statsLabel),
        h('div', { className: 'sl-stats' },
          stat(newest('cash_flow', 'fcf_to_net_income').toFixed(1) + 'x', 'free cash flow over net income', false, 1),
          stat(percent(newest('cash_flow', 'stock_compensation_to_revenue')), 'stock pay over revenue', false, 2),
          stat(newest('solvency', 'net_debt_to_ebitda').toFixed(1) + 'x', 'net debt over EBITDA', false, 3),
          stat(newest('solvency', 'interest_coverage').toFixed(1) + 'x', 'interest coverage', false, 4),
          stat(newest('quality', 'altman_z').toFixed(1), 'Altman Z″', false, 5),
          stat(String(newest('quality', 'piotroski_f')), 'Piotroski F, of 9', false, 6))));
  }

  var STEP = { 'Cut': 'down', 'Raised': 'up', 'Held': 'flat', 'First given': 'flat' };

  function moved(text) {
    return text ? h('span', { className: tone(text) }, text) : h('span', { className: 'sl-m' }, '—');
  }

  function quarter() {
    var q = T.quarter;
    var revenue = D.quarters.map(function (d) {
      return {
        period: d.period, value: d.revenue, line: d.margin,
        tip: d.label + ': revenue ' + billions(d.revenue) + ', operating margin ' + percent(d.margin)
      };
    });
    var eps = D.quarters.map(function (d) {
      return { period: d.period, value: d.eps, tip: d.label + ': $' + d.eps.toFixed(2) };
    });
    return h('div', { className: 'sl-stack sl-quarter', style: { flex: 1 } },
      h('div', { className: 'sl-charts', style: { gridTemplateColumns: '1.3fr 1fr', flex: 'none' } },
        h(Bars, {
          title: 'Revenue and operating margin', unit: 'by fiscal quarter, USD', name: 'Revenue',
          lineName: 'Operating margin', series: revenue, height: 140, format: billions,
          lineFormat: percent
        }),
        h(Bars, {
          title: 'EPS, reported', unit: 'by fiscal quarter, USD', series: eps, height: 140,
          format: function (v) { return v.toFixed(2); }, room: true
        })),
      h('div', { className: 'sl-end' },
        sec('The quarter against expectations', null, h('span', { className: 'sl-h__side' }, q.period)),
        h('table', { className: 'sl-t' },
          h('thead', null, h('tr', null, h('th', null, ''),
            h('th', { className: 'num' }, 'The quarter'), h('th', { className: 'num' }, 'A year before'),
            h('th', { className: 'num' }, 'Change'), h('th', { className: 'num' }, "Analysts' average"),
            h('th', { className: 'num' }, 'Surprise'))),
          h('tbody', null, q.rows.map(function (r) {
            return h('tr', { key: r.name },
              h('td', { className: 'strong' }, r.name),
              h('td', { className: 'num now' }, r.now), h('td', { className: 'num then' }, r.before),
              h('td', { className: 'num' }, moved(r.change)),
              h('td', { className: 'num then' }, r.estimate || h('span', { className: 'sl-m' }, '—')),
              h('td', { className: 'num' }, moved(r.surprise)));
          })))));
  }

  function outlook() {
    var o = T.outlook;
    var rows = [];
    o.groups.forEach(function (g) {
      rows.push(band(g.name, '', null, 4));
      g.rows.forEach(function (r) {
        rows.push(h('tr', { key: g.name + r.name },
          h('td', { className: 'seg' }, r.name),
          h('td', { className: 'num now' }, r.range),
          h('td', null, h('span', { className: 'sl-word sl-dir--' + STEP[r.step] }, r.step),
            r.note ? h('span', { className: 'sl-outlook__note' + tone(r.note) }, r.note) : null),
          h('td', { className: 'num' }, moved(r.against))));
      });
    });
    return h('div', { className: 'sl-grid sl-outlook' },
      h('div', { className: 'sl-stack' },
        sec("Management's outlook"),
        h('table', { className: 'sl-t sl-t--grouped' },
          h('thead', null, h('tr', null, h('th', null, ''),
            h('th', { className: 'num' }, 'The outlook now'), h('th', null, 'Against the earlier outlook'),
            h('th', { className: 'num' }, "Against the analysts' average"))),
          h('tbody', null, rows)),
        h('p', { className: 'sl-s sl-end' }, o.feeds)),
      h('aside', { className: 'sl-side sl-stack' },
        sec('The price on the next trading day'),
        h('div', { className: 'sl-move' },
          h('b', { className: tone(o.move), title: source(o.move) }, o.move)),
        h('p', { className: 'sl-s', style: { marginTop: 8 } }, o.moveNote),
        h('div', { className: 'sl-tone--up' }, sec('For', 'up'), ol(o.for)),
        h('div', { className: 'sl-tone--down' }, sec('Against', 'down'), ol(o.against))));
  }

  function segments() {
    var g = D.segments, f = T.segments;
    var rows = [];
    g.groups.forEach(function (d) {
      rows.push(band(d.name,
        millions(d.revenue) + ' million, ' + (d.growth < 0 ? 'down ' : 'up ') +
        Math.abs(d.growth).toFixed(1) + '%. Operating margin ' + d.margin.toFixed(1) +
        '%, against ' + d.marginBefore.toFixed(1) + '% a year before.' +
        ((f.bandNotes || {})[d.name] || ''), null, 7));
      d.rows.forEach(function (r) {
        var changed = f.changed[r.name];
        var dir = changed || r.shift == null ? 'flat'
          : r.word === 'Accelerating' ? 'up'
            : r.word === 'Decelerating' || r.word === 'Declining' ? 'down' : 'flat';
        rows.push(h('tr', { key: r.name },
          h('td', { className: 'seg' }, r.name),
          h('td', { className: 'num' }, millions(r.revenue).replace('$', '')),
          r.growth.map(function (v, i) {
            return h('td', {
              key: i, className: 'num ' + (i === r.growth.length - 1 ? 'now' : 'then')
            }, v == null ? '—' : plus(v) + '%');
          }),
          h('td', { className: 'num sl-dir--' + dir }, changed ? '—' : plus(r.shift)),
          h('td', null, h('span', { className: 'sl-word sl-dir--' + dir }, changed || r.word))));
      });
    });
    return h('div', { className: 'sl-stack sl-seg', style: { flex: 1 } },
      h('table', { className: 'sl-t sl-t--grouped' },
        h('thead', null,
          h('tr', { className: 'over' }, h('th', { colSpan: 2 }),
            h('th', { colSpan: 3, className: 'span' }, 'Revenue growth on the year before'),
            h('th', { colSpan: 2 })),
          h('tr', null, h('th', null, 'Segment'),
            h('th', { className: 'num' }, 'Revenue, ' + g.periods[g.periods.length - 1] + ', $ million'),
            g.periods.map(function (p) { return h('th', { key: p, className: 'num' }, p); }),
            h('th', { className: 'num' }, 'Change, points'),
            h('th', null, 'Growth is'))),
        h('tbody', null, rows)),
      h('div', { className: 'sl-notes sl-foots' }, f.notes.map(function (n) {
        return h('p', { key: n.name, className: 'sl-s' }, h('b', null, n.name), cited(n.text));
      })));
  }

  var POSITIONS = [
    { key: 'Accepted', tone: 'up', line: 'taken as true' },
    { key: 'Held open', tone: 'flat', line: 'open until the test' },
    { key: 'Rejected', tone: 'down', line: 'not taken as true' }
  ];

  function claims() {
    var c = T.claims;
    var rows = [];
    POSITIONS.forEach(function (p) {
      var mine = c.rows.filter(function (r) { return r.position === p.key; });
      if (!mine.length) return;
      rows.push(band(p.key, mine.length + (mine.length === 1 ? ' claim, ' : ' claims, ') + p.line, p.tone, 4));
      mine.forEach(function (r, i) {
        rows.push(h('tr', { key: p.key + i },
          h('td', { className: 'claim' }, r.claim),
          h('td', { className: 'shows' }, cited(r.shows)),
          h('td', { className: 'test' }, cited(r.test)),
          h('td', { className: 'pos' }, steps(r.evidence),
            h('span', { className: 'sl-word sl-word--' + r.evidence }, r.word))));
      });
    });
    return h('div', { className: 'sl-stack sl-claims', style: { flex: 1 } },
      h('blockquote', { className: 'sl-quote' }, '“' + c.frame + '”'),
      h('table', { className: 'sl-t sl-t--grouped' },
        h('thead', null, h('tr', null,
          h('th', null, 'Management says'), h('th', null, 'What the figures show'),
          h('th', null, 'The test'), h('th', null, 'The evidence'))),
        h('tbody', null, rows)));
  }

  function points(side) {
    var way = side === 'bull' ? 'up' : 'down';
    return function () {
      return h('div', { className: 'sl-points sl-tone--' + way }, T[side].points.map(function (p, i) {
        return h('section', { key: i, className: 'sl-point' },
          h('span', { className: 'sl-point__n' }, pad(i + 1)),
          h('div', null,
            h('h3', { className: 'sl-point__head' }, p.head),
            h('p', { className: 'sl-point__text' }, cited(p.text))),
          h('div', { className: 'sl-point__proof' }, p.proof.map(function (f, j) {
            return stat(f.figure, f.label, false, j);
          })));
      }));
    };
  }

  function thesis() {
    var t = T.thesis;
    var waits = [];
    t.waits.forEach(function (w) {
      var when = w.date.length === 10 ? day(w.date) : 'May ' + w.date.slice(0, 4);
      waits.push(h('div', { key: w.date + 'd', className: 'date' }, when));
      waits.push(h('div', { key: w.date + 'w' }, w.what));
    });
    return h('div', { className: 'sl-stack', style: { flex: 1 } },
      sec('How the thesis enters the value'),
      h('table', { className: 'sl-t sl-model' },
        h('thead', null, h('tr', null,
          h('th', null, 'The judgment'), h('th', null, 'What the model takes'),
          h('th', { colSpan: 2 }, 'The figure in the model'))),
        h('tbody', null, t.model.map(function (m, i) {
          return h('tr', { key: i },
            h('td', { className: 'strong' }, m.judgment),
            h('td', { className: 'takes' }, cited(m.takes)),
            h('td', { className: 'fig' },
              h('span', { className: 'sl-model__f' + tone(m.figure), title: source(m.figure) }, m.figure)),
            h('td', { className: 'lab' }, cited(m.label)));
        }))),
      h('div', { className: 'sl-thesis sl-end' },
        h('div', null,
          sec('What the view waits for'),
          h('div', { className: 'sl-waits' }, waits)),
        h('div', null,
          sec('What would change it'),
          h('div', { className: 'sl-waits' },
            h('div', { className: 'sl-word sl-dir--up' }, 'To buy'), h('div', null, cited(t.toBuy)),
            h('div', { className: 'sl-word sl-dir--down' }, 'Proved wrong'),
            h('div', null, cited(t.against))))));
  }

  function valuation() {
    var v = T.valuation, val = D.value, g = D.grid;
    var line = val.bridge[0];
    return h('div', { className: 'sl-grid sl-valuation' },
      h('div', { className: 'sl-stack' },
        sec('From the mechanical value to the reviewed value'),
        h('div', { className: 'sl-walk' },
          h('div', { className: 'sl-walk__step' },
            h('span', { className: 'sl-walk__f' }, '$' + Math.round(val.mechanical)),
            h('span', { className: 'sl-walk__l' }, 'mechanical value')),
          h('div', { className: 'sl-walk__step' },
            h('span', { className: 'sl-walk__f sl-dir--up' }, '+$' + Math.round(line.delta)),
            h('span', { className: 'sl-walk__l' }, 'one change: the ' + line.label)),
          h('div', { className: 'sl-walk__step' },
            h('span', { className: 'sl-walk__f' }, '$' + Math.round(val.reviewed)),
            h('span', { className: 'sl-walk__l' }, 'reviewed value'))),
        h('p', { className: 'sl-s', style: { margin: '8px 0 0' } }, cited(v.bridgeNote)),
        sec('Forward P/E'),
        h('div', { className: 'sl-stats sl-pe' },
          h('div', { className: 'sl-stat' },
            h('span', { className: 'sl-stat__f', title: PE_NOTE }, multiple(val.reviewed / val.ntmEps)),
            h('span', { className: 'sl-stat__l' }, 'at the value')),
          h('div', { className: 'sl-stat' },
            h('span', { className: 'sl-stat__f', title: PE_NOTE },
              multiple(val.fairLow / val.ntmEps) + ' to ' + multiple(val.fairHigh / val.ntmEps)),
            h('span', { className: 'sl-stat__l' }, 'across the band, ' + dollars(val.fairLow) + ' to ' + dollars(val.fairHigh))),
          h('div', { className: 'sl-stat' },
            h('span', { className: 'sl-stat__f', title: source(multiple(D.snapshot.price / val.ntmEps)) },
              multiple(D.snapshot.price / val.ntmEps)),
            h('span', { className: 'sl-stat__l' }, 'at the price'))),
        sec('The inputs of the value'),
        pairs(v.inputs.map(function (r) { return { label: r.name, figure: r.figure }; }))),
      h('aside', { className: 'sl-side sl-stack' },
        h(F.SensitivityGrid, {
          title: 'Value a share by assumption', rows: g.rowWords, cols: g.colWords,
          cells: g.cells.map(function (row) {
            return row.map(function (c) { return c == null ? null : Math.round(c); });
          }),
          price: D.snapshot.price, current: { row: g.current[0] - 1, col: g.current[1] - 1 },
          rowLabel: 'Growth after the forecast years, down', colLabel: 'return on new capital, across',
          basis: 'reviewed'
        }),
        h('p', { className: 'sl-s', style: { marginTop: 10 } }, cited(v.gridNote)),
        h('div', { className: 'sl-end' },
          sec('The value at another moat rating'),
          h('div', { className: 'sl-stats' }, v.moats.map(function (n, i) {
            return stat(n.figure, n.label, false, i);
          })))));
  }

  function price() {
    var p = T.price, v = D.value;
    var now = D.snapshot.price;
    var trailing = Number(p.trailing);
    var rows = [
      { name: 'A share', price: F.formatMoney(now), value: '$' + Math.round(v.reviewed),
        note: 'the price is ' + (now / v.reviewed).toFixed(2) + ' × the value' },
      { name: 'Forward P/E', price: multiple(now / v.ntmEps), value: multiple(v.reviewed / v.ntmEps),
        valueTitle: PE_NOTE, note: 'on $' + v.ntmEps.toFixed(2) + ' a share, next twelve months' },
      { name: 'Trailing P/E', price: multiple(trailing), value: multiple(trailing * v.reviewed / now),
        valueTitle: TRAIL_NOTE, note: 'ten-year average ' + multiple(D.pe.average) },
      { name: 'Earnings growth', price: p.needs, value: p.assumes,
        note: 'a year, after the analysts\' forecast years' }
    ];
    return h('div', { className: 'sl-stack sl-price', style: { flex: 1 } },
      h('div', { className: 'sl-charts', style: { gridTemplateColumns: '1fr 1fr' } },
        h(F.BandHistory, {
          title: 'Price against the band', subtitle: 'by quarter', series: D.band, height: 184
        }),
        h(F.MultipleHistory, {
          title: 'Trailing P/E', subtitle: 'against its ten-year average', series: D.pe.series,
          average: D.pe.average, averageLabel: '10-year average', height: 184
        })),
      h('div', { className: 'sl-grid sl-price__end sl-end' },
        h('div', { className: 'sl-stack' },
          sec('The price against the value'),
          h('table', { className: 'sl-t' },
            h('thead', null, h('tr', null, h('th', null, ''),
              h('th', { className: 'num' }, 'At the price'), h('th', { className: 'num' }, 'At the value'),
              h('th', null, ''))),
            h('tbody', null, rows.map(function (r) {
              return h('tr', { key: r.name },
                h('td', { className: 'strong' }, r.name),
                h('td', { className: 'num now' + tone(r.price) }, r.price),
                h('td', { className: 'num now' + tone(r.value), title: r.valueTitle }, r.value),
                h('td', { className: 'note' }, r.note));
            })))),
        h('div', { className: 'sl-stack' },
          sec('The past year'),
          pairs(p.year))));
  }

  function risks() {
    var r = T.risks;
    return h('div', { className: 'sl-grid sl-risks' },
      h('div', { className: 'sl-stack' },
        sec('The main risks', 'down'),
        r.risks.map(function (x) {
          return h('div', { key: x.head, className: 'sl-risk' },
            h('h4', null, x.head), h('p', null, x.text));
        })),
      h('aside', { className: 'sl-side sl-stack sl-kill' },
        sec('Kill criteria: the thesis is wrong if'),
        h('table', { className: 'sl-t' },
          h('thead', null, h('tr', null, h('th', null, 'The event'),
            h('th', { className: 'num' }, 'The line'), h('th', { className: 'num' }, 'Latest'),
            h('th', null, 'State'))),
          h('tbody', null, D.kill.slice().reverse().map(function (k) {
            var at = r.now[k.id] || {};
            return h('tr', { key: k.id },
              h('td', null, r.short[k.id] || k.text),
              h('td', { className: 'num then' }, at.line || h('span', { className: 'sl-m' }, '—')),
              h('td', { className: 'num now' }, h('span', null, at.now),
                h('div', { className: 'sl-s', style: { fontFamily: 'var(--font-sans)', fontWeight: 400 } }, at.nowLabel)),
              h('td', null, h('span', { className: 'sl-word sl-open' }, k.state)));
          })))));
  }

  var SLIDES = [
    { id: 'call', name: 'The call', title: T.call.title, draw: call },
    { id: 'business', name: 'The business', title: T.business.title, draw: business },
    { id: 'moat', name: 'Moat and phase', title: T.moat.title, draw: moat },
    { id: 'financials', name: 'Financial record', title: T.financials.title, draw: financials },
    { id: 'quarter', name: 'The last quarter', title: T.quarter.title, draw: quarter },
    { id: 'outlook', name: 'Outlook and reaction', title: T.outlook.title, draw: outlook },
    { id: 'segments', name: 'The quarter by segment', title: T.segments.title, draw: segments },
    { id: 'claims', name: "Management's claims", title: T.claims.title, draw: claims },
    { id: 'bull', name: 'The bull case', title: T.bull.title, draw: points('bull') },
    { id: 'bear', name: 'The bear case', title: T.bear.title, draw: points('bear') },
    { id: 'thesis', name: 'The thesis', title: T.thesis.title, draw: thesis },
    { id: 'valuation', name: 'Valuation', title: T.valuation.title, draw: valuation },
    { id: 'price', name: 'Price against value', title: T.price.title, draw: price },
    { id: 'risks', name: 'Risks and kill criteria', title: T.risks.title, draw: risks }
  ];

  function Slide(props) {
    var s = props.slide, n = props.n;
    var el = React.useRef(null);
    React.useLayoutEffect(function () {
      var node = el.current;
      tidy(node);
      var watch = new MutationObserver(function () { tidy(node); });
      watch.observe(node, { subtree: true, childList: true, characterData: true });
      return function () { watch.disconnect(); };
    }, [s.id]);
    return h('article', { className: 'sl', ref: el, style: { zoom: props.zoom }, 'aria-label': s.name },
      h('p', { className: 'sl-kicker' },
        h('span', { className: 'sl-kicker__n' }, pad(n)), s.name),
      h('h2', { className: 'sl-title' }, cited(s.title)),
      h('div', { className: 'sl-body' }, s.draw()),
      h('footer', { className: 'sl-foot' },
        h('span', { className: 'sl-foot__who' },
          h('span', { className: 'ticker' }, D.company.symbol),
          D.company.name + ' · report of ' + day(D.report.createdAt.slice(0, 10)) + ' · ' +
          D.report.actor),
        h('span', { className: 'sl-foot__n' }, n + ' / ' + SLIDES.length)));
  }

  /* ---------------------------------------------------------------- the place */

  var TABS = ['Overview', 'Financials', 'Estimates', 'Investor relations', 'Research', 'Valuation'];
  var VIEWS = ['Screen', 'Watchlists', 'Portfolio', 'Statistics', 'Methodology', 'Settings', 'Inbox']
    .map(function (v) { return { id: v, label: v }; });

  function head() {
    var c = D.company;
    return h('header', { className: 'app-company__head' },
      h('div', { className: 'app-company__id' },
        h('div', { className: 'app-company__names' },
          h('div', { className: 'app-company__line' },
            h('h1', { className: 'title app-company__name' }, c.name),
            h('span', { className: 'ticker' }, c.symbol),
            h(F.PhaseBadge, { phase: D.phase, size: 'sm' }),
            h('span', { className: 'label app-moat' }, 'NARROW MOAT')),
          h('p', { className: 'caption app-company__sub' },
            [c.exchange, c.sector, c.industry].join(' · ')))),
      h('div', { className: 'app-company__side' },
        h('div', { className: 'app-company__quote' },
          h('p', { className: 'figure-lg' }, F.formatMoney(D.snapshot.price)),
          h('p', { className: 'caption app-company__at' }, 'close ' + day(D.snapshot.priceDate))),
        h('div', { className: 'app-company__actions' },
          h(F.Button, null, 'Notes'), h(F.Button, null, 'Watchlists ▾'),
          h(F.Button, null, 'Request research ▾'))));
  }

  function App() {
    var st = React.useState({ at: 0, all: false, full: false, theme: 'dark' });
    var s = st[0];
    function set(patch) { st[1](Object.assign({}, s, patch)); }
    var size = React.useState({ w: 1200, h: 700 });
    var stage = React.useRef(null);

    React.useEffect(function () {
      document.documentElement.setAttribute('data-theme', s.theme);
    }, [s.theme]);

    React.useEffect(function () {
      function measure() {
        var el = stage.current;
        if (!el) return;
        var box = el.getBoundingClientRect();
        size[1]({ w: box.width, h: window.innerHeight - box.top - 16 - 40 });
      }
      measure();
      window.addEventListener('resize', measure);
      return function () { window.removeEventListener('resize', measure); };
    }, [s.all, s.full]);

    React.useEffect(function () {
      function key(e) {
        if (e.key === 'ArrowRight' || e.key === 'PageDown') go(1);
        else if (e.key === 'ArrowLeft' || e.key === 'PageUp') go(-1);
        else if (e.key === 'Escape' && s.full) set({ full: false });
      }
      window.addEventListener('keydown', key);
      return function () { window.removeEventListener('keydown', key); };
    });

    function go(step) {
      var next = Math.max(0, Math.min(SLIDES.length - 1, s.at + step));
      if (next !== s.at) set({ at: next, all: false });
    }

    /* The slide as large as the window gives, and never under four fifths of its frame where
       the width allows that: the page scrolls then. */
    var byWidth = size[0].w / W, byHeight = size[0].h / H;
    var zoom = Math.max(Math.min(byWidth, byHeight), Math.min(byWidth, 0.8));
    var perRow = size[0].w >= 1500 ? 3 : 2;
    var small = (size[0].w - 16 * (perRow - 1)) / perRow / W;

    function nav() {
      return h('div', { className: 'app-slides__nav' },
        h(F.Button, { size: 'sm', disabled: s.at === 0, onClick: function () { go(-1); } }, 'Previous'),
        h(F.Button, { size: 'sm', disabled: s.at === SLIDES.length - 1, onClick: function () { go(1); } }, 'Next'),
        h('p', { className: 'figure-sm app-slides__pos' }, (s.at + 1) + ' / ' + SLIDES.length),
        s.full ? h(F.Button, { size: 'sm', onClick: function () { set({ full: false }); } }, 'Close')
          : null);
    }

    var seg = function (label, on, click) {
      return h('button', { type: 'button', 'aria-pressed': on ? 'true' : 'false', onClick: click }, label);
    };

    if (s.full) {
      var fz = Math.min(window.innerWidth / W, (window.innerHeight - 56) / H) * 0.985;
      return h('div', { className: 'app-slides__full' },
        h(Slide, { slide: SLIDES[s.at], n: s.at + 1, zoom: fz }), nav());
    }

    return h(React.Fragment, null,
      h('div', { className: 'mock-ctl' },
        h('p', { className: 'caption mock-ctl__name' },
          'Mockup. The Slides view of the Research tab, on ' + D.company.symbol + '\'s report of ' +
          day(D.report.createdAt.slice(0, 10)) + '. ' +
          'This bar is not a part of the page.'),
        h('span', { className: 'mock-seg' },
          seg('One slide', !s.all, function () { set({ all: false }); }),
          seg('All slides', s.all, function () { set({ all: true }); })),
        h('span', { className: 'mock-seg' },
          seg('Dark', s.theme === 'dark', function () { set({ theme: 'dark' }); }),
          seg('Light', s.theme === 'light', function () { set({ theme: 'light' }); }))),
      h('main', { className: 'app-page' },
        h('div', { id: 'header' }, h(F.AppHeader, {
          views: VIEWS, view: 'Screen', engineRanAt: D.report.createdAt
        })),
        h('section', { id: 'company' },
          h('div', { className: 'app-company' },
            head(),
            h('nav', { className: 'app-company__tabs' },
              h('div', { className: 'app-company__tablist', role: 'tablist' },
                TABS.map(function (t) {
                  return h('button', {
                    key: t, type: 'button', role: 'tab', className: 'control app-company__tab',
                    'aria-selected': t === 'Research' ? 'true' : 'false'
                  }, t);
                }))),
            h('div', { className: 'app-research' },
              h('div', { className: 'app-research__top' },
                h('div', { className: 'app-research__bar' },
                  h('div', { className: 'app-research__views', role: 'tablist' },
                    ['Report', 'Slides', 'Records'].map(function (v) {
                      return h('button', {
                        key: v, type: 'button', role: 'tab',
                        className: 'control app-research__view',
                        'aria-selected': v === 'Slides' ? 'true' : 'false'
                      }, v, v === 'Records' ? ' ' : null,
                        v === 'Records' ? h('span', { className: 'figure-sm app-research__n' }, '87')
                          : null);
                    })),
                  h('div', { className: 'app-research__line' },
                    h('span', { className: 'fb-stance fb-stance--hold label' }, 'hold'),
                    h('span', { className: 'label app-research__mode' }, D.report.mode),
                    h('span', { className: 'figure-sm' }, 'revision ' + D.report.revision),
                    h('span', { className: 'caption' }, day(D.report.createdAt.slice(0, 10))),
                    h(F.PrincipalChip, { principal: D.report.principal, actor: D.report.actor }),
                    h('span', { className: 'caption' }, 'valid until ' + day(D.snapshot.validUntil))),
                  h('div', { className: 'app-research__actions' },
                    h(F.Button, { size: 'sm', onClick: function () { set({ full: true }); } },
                      'Full window'),
                    h(F.Button, {
                      size: 'sm',
                      onClick: function () { set({ all: true }); setTimeout(function () { window.print(); }, 150); }
                    }, 'Save as PDF')))),
              h('div', { className: 'app-slides' },
                h('nav', { className: 'app-research__list' },
                  h('div', { className: 'app-research__group' },
                    h('p', { className: 'label app-research__grouphead' }, 'SLIDES'),
                    h('ul', { className: 'app-research__links' }, SLIDES.map(function (x, i) {
                      return h('li', { key: x.id }, h('button', {
                        type: 'button',
                        className: 'control app-research__link' + (i === s.at && !s.all ? ' is-on' : ''),
                        onClick: function () { set({ at: i, all: false }); }
                      }, h('span', null, x.name),
                        h('span', { className: 'figure-sm app-research__n' }, String(i + 1))));
                    })))),
                h('div', { className: 'app-slides__stage', ref: stage },
                  s.all
                    ? h('div', { className: 'app-slides__all', style: { '--per-row': perRow } },
                      SLIDES.map(function (x, i) {
                        return h('button', {
                          key: x.id, type: 'button', title: x.name,
                          onClick: function () { set({ at: i, all: false }); }
                        }, h(Slide, { slide: x, n: i + 1, zoom: small }));
                      }))
                    : [h(Slide, { key: SLIDES[s.at].id, slide: SLIDES[s.at], n: s.at + 1, zoom: zoom }),
                      h(React.Fragment, { key: 'nav' }, nav())])))))));
  }

  window.MOCK_SLIDES = SLIDES.map(function (x) { return x.id; });
  ReactDOM.createRoot(document.getElementById('mock')).render(h(App));
})();
