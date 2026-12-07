/* The words of the Valuation tab's formulas panel for the routes on revenue (spec 2026-12-07
   valuation tab part 2, 5.3 to 5.6 and 6), loaded after company_valuation_steps.js, whose frame
   draws them: the head, the select of the year, the table under the list and the last line on
   rounding are the frame's, and this script registers each route's title, list and table in
   `valuationRoutes`, built with the frame's line helpers (`valuationLines`).
   The revenue-growth route, for High Growth and Young Growth (method 5a.2 to 5a.9): ten steps
   from the revenue of year 1 to the value a share, then the table of the years. A result refused
   because its value is not above zero shows the same steps and one sentence after the last (the
   design's D2).
   The Decline route (method 6a.2 to 6a.7): eleven steps from the run-off's revenue to the
   going-concern value, the floor of the net current assets, the chance of distress and the value
   a share, then the table of the years with the capital each releases; a refused value as on the
   revenue-growth route.
   The Start-up route (method 6b.2 to 6b.4), "What the price needs" under a line on why a
   Start-up has no value: eight steps from what the price pays for the business to the revenue
   it needs in year 10, the ramp at that revenue, its value and the cash beside it, then the table
   of the ramp's years; where the price needs no revenue, or Fairband cannot work one out, no
   years: what the price pays, one sentence on why, and the cash beside it (5.5).
   The pieces the routes share come first: the revenue of year 1 and of each year, a year's growth
   from step 1 or the analysts, the analysts' years in words, the tax after the losses carried
   forward, the terminal return by the moat's rule, the reinvestment, the free cash flow and its
   value today, the years after the last and their value today, the value of the business, the
   share count in figures and in words, the value in US dollars, the sentence of a refused value
   and the table. Then one section a route, then the registrations.
   As part 1's words do, the script formats and never computes: each number it prints is a field
   of the answer's steps record (engine/steps_revenue.py), and a step's result is the record's
   figure. It chooses words by a field's sign or by comparing two fields, and its own arithmetic
   is the words': a year's neighbour, the last year a straight line reads. A negative figure
   after an operator, or before × or ÷, stands in brackets (5.6); an input is named by the
   answer's row (`inputs`); no symbol of the method stands in a line. */
(function () {
  'use strict';

  var h = React.createElement;
  var P = FairbandPage;
  var C = P.companyPage;
  var L = C.valuationLines;
  var formula = L.formula;
  var numbers = L.numbers;
  var said = L.said;
  var step = L.step;
  var par = L.par;
  var span = L.span;

  var TITLE = 'How the value is calculated';
  var NOT_ABOVE_ZERO = 'The value is not above zero, so Fairband gives no value for this company.';
  var LOSSES = 'A year with a loss pays no tax. The loss is carried forward and comes off later ' +
    'profits before they are taxed.';
  var RAMP = 'The loss of the last twelve months is larger than the revenue. So the operating ' +
    'profit moves in money, in a straight line from ';

  /* ----------------------------------------------------------------------- the shared words */

  /* A sales to capital in a numbers line, to two decimals with its x, as the Inputs panel writes
     the input: 2.50x. A sentence writes the figure alone (the formats' `times`). */
  function multiple(x) { return P.inputFigure(x, 'multiple'); }

  /* A run of years in lower case, as a formula opens on it: "years 6 to 10", "year 10". */
  function yearsOf(first, last) { return span(first, last).toLowerCase(); }

  /* Years in words with their verb: a run as span gives it ("Years 2 to 4", "Years 2 and 3",
     "Year 2"); years that are no run joined by "and" ("Years 2 and 4"); `one` the verb for one
     year and `more` for more. */
  function yearsWith(years, one, more) {
    var first = years[0];
    var last = years[years.length - 1];
    var run = last - first === years.length - 1;
    var words = run ? span(first, last)
      : 'Years ' + years.slice(0, -1).join(', ') + ' and ' + last;
    return words + ' ' + (years.length === 1 ? one : more);
  }

  /* The years from 2 to `upTo` that take the analysts' growth and those that hold the year
     before's, in sentences, by each year's source in the record: the years that take it first;
     then each run of held years, one year holding the growth of the year before, a run of more
     the growth of the year before the run. */
  function analystsYears(c, upTo) {
    var years = c.s.years.slice(1, upTo);
    var taken = years.filter(function (y) { return y.growthSource === 'analysts'; })
      .map(function (y) { return y.year; });
    var held = years.filter(function (y) { return y.growthSource === 'held'; })
      .map(function (y) { return y.year; });
    var words = taken.length ? [yearsWith(taken, 'takes', 'take') + ' the analysts’ growth.'] : [];
    var runs = [];
    held.forEach(function (year) {
      var run = runs[runs.length - 1];
      if (run && run[run.length - 1] === year - 1) run.push(year);
      else runs.push([year]);
    });
    runs.forEach(function (run) {
      var first = run[0];
      words.push(run.length === 1
        ? 'The analysts give no growth for year ' + first + ', which holds the growth of the ' +
          'year before.'
        : 'The analysts give no growth for ' + yearsOf(first, run[run.length - 1]) +
          ', which hold the growth of year ' + (first - 1) + '.');
    });
    return words;
  }

  /* The picked year's revenue growth where step 1 or the analysts give it (5.3, 2; 5.4, 2): year
     1's from step 1; a year 2 or 3 the analysts give, the input's; a later year they give, on
     the run-off, their growth of that year; a year the analysts give none, the year before's.
     Null for a year of another source, whose line is the route's. */
  function givenGrowth(c) {
    var y = c.yr;
    var f = c.f;
    if (y.growthSource === 'first') return [f.pct(y.growth) + ', from step 1'];
    if (y.growthSource === 'analysts') {
      return [f.pct(y.growth) + (y.year <= 3
        ? ', the revenue growth of year ' + y.year + ' in the inputs'
        : ', the analysts’ growth of year ' + y.year)];
    }
    if (y.growthSource === 'held') {
      return [f.pct(y.growth) + ', the growth of year ' + (y.year - 1) + ': the analysts give no ' +
        'growth for year ' + y.year];
    }
    return null;
  }

  /* The revenue of year 1 (5.3, 1): the NTM revenue of the inputs, and its growth over the
     revenue of the last twelve months. */
  function yearOne(c) {
    var s = c.s;
    var f = c.f;
    var ntm = c.name('revenue.ntm');
    return [
      said('Year 1 is the next twelve months.'),
      formula(ntm),
      numbers('Numbers', [f.total(s.ntmRevenue) + ', the ' + ntm + ' in the inputs']),
      formula('growth of year 1 = ' + ntm + ' ÷ revenue of the last twelve months − 1'),
      numbers('Numbers', [f.total(s.ntmRevenue) + ' ÷ ' + par(f.total(s.revenue0)) + ' − 1',
        f.pct(s.years[0].growth)])
    ];
  }

  /* The picked year's revenue (5.3, 3): year 1's from step 1, a later year's the year before's
     grown at its growth. */
  function revenueOf(c) {
    var y = c.yr;
    var f = c.f;
    var before = c.s.years[y.year - 2];
    return [
      formula('revenue of the year before × (1 + revenue growth)'),
      numbers(c.label, y.year === 1 ? [f.total(y.revenue) + ', from step 1']
        : [f.total(before.revenue) + ' × (1 + ' + par(f.pct(y.growth)) + ')',
          f.total(y.revenue)])
    ];
  }

  /* The picked year's tax and profit after tax (method 5a.6): where a year of the record has a
     loss, the sentence on the loss carried forward and the formula with it; a loss year pays no
     tax; a later year's tax is on its operating profit less the loss it uses, the record's
     figure, so the page takes no minimum of two figures (5.6, 3). */
  function taxed(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var losses = s.years.some(function (x) { return x.ebit < 0; });
    var tax;
    if (y.ebit < 0) {
      tax = [f.total(y.tax) + ': year ' + y.year + ' makes a loss'];
    } else if (losses) {
      tax = ['(' + f.total(y.ebit) + ' − ' + par(f.total(y.lossUsed)) + ') × ' +
        par(f.pct(s.taxRate)), f.total(y.tax)];
    } else {
      tax = [par(f.total(y.ebit)) + ' × ' + par(f.pct(s.taxRate)), f.total(y.tax)];
    }
    return [
      losses ? said(LOSSES) : null,
      formula(losses ? 'tax = (operating profit − losses carried forward) × tax rate'
        : 'tax = operating profit × tax rate'),
      numbers(c.label, tax),
      formula('profit after tax = operating profit − tax'),
      numbers(c.label, [f.total(y.ebit) + ' − ' + par(f.total(y.tax)), f.total(y.nopat)])
    ];
  }

  /* The terminal return by the moat's rule (method 4.7, 5a.7): on a Narrow moat or none, the
     hurdle rate, one sentence; on a Wide moat, the return on new capital at the target margin,
     held at least the hurdle rate and at most the hurdle rate plus the record's spread.
     `s2cName` names the sales to capital the return reads. */
  function terminalOf(c, s2cName) {
    var s = c.s;
    var f = c.f;
    var hurdle = c.name('rate.required_return');
    if (s.moat !== 'Wide') {
      return [said((s.moat === 'None' ? 'With no moat' : 'On a ' + s.moat + ' moat') +
        ' the terminal return is the ' + hurdle + ', ' + f.pct(s.terminalReturn) + '.')];
    }
    return [
      formula('return on new capital at the target margin = ' + c.name('margin.target') +
        ' × (1 − tax rate) × ' + s2cName),
      numbers('Numbers', [par(f.pct(s.targetMargin)) + ' × (1 − ' + par(f.pct(s.taxRate)) +
        ') × ' + multiple(s.salesToCapital), f.pct(s.returnOnNewCapital)]),
      formula('terminal return, Wide moat = that return, at least the ' + hurdle +
        ', at most the ' + hurdle + ' + ' + L.points(s.wideSpread)),
      numbers('Numbers', [f.pct(s.returnOnNewCapital) + ', at least ' + f.pct(s.hurdleRate) +
        ', at most ' + f.pct(s.hurdleRate) + ' + ' + par(f.pct(s.wideSpread)),
        f.pct(s.terminalReturn)])
    ];
  }

  /* Each year's reinvestment (5.3, 6): `opening`, the sentence on what the company pays for, and
     the last year's terminal growth; the terminal return; years 1 to the one before the last pay
     for the revenue the next year adds at the sales to capital, `s2cName`, nil before a fall, and
     the picked year's line where it is one of them; the last year pays for the terminal growth
     on its profit after tax at the full tax rate, its own line. */
  function reinvested(c, s2cName, opening) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var last = s.years[s.years.length - 1];
    var n = last.year;
    var growth = c.name('rate.terminal_growth');
    var next = s.years[y.year];
    var lines = [said(opening + ' Year ' + n + ' pays for the ' + growth + ' at the terminal ' +
      'return.')].concat(terminalOf(c, s2cName));
    lines.push(formula(yearsOf(1, n - 1) + ': (revenue of the next year − revenue) ÷ ' + s2cName));
    if (y.year < n) {
      lines.push(numbers(c.label, next.revenue <= y.revenue
        ? [f.total(y.reinvestment) + ': the revenue of year ' + next.year + ' is not higher']
        : ['(' + f.total(next.revenue) + ' − ' + f.total(y.revenue) + ') ÷ ' +
          multiple(s.salesToCapital), f.total(y.reinvestment)]));
    }
    lines.push(formula('year ' + n + ': profit after tax of year ' + n + ' at the full tax rate × ' +
      growth + ' ÷ terminal return'),
      numbers('Year ' + n, [par(f.total(s.terminalNopat)) + ' × ' + par(f.pct(s.terminalGrowth)) +
        ' ÷ ' + par(f.pct(s.terminalReturn)), f.total(last.reinvestment)]));
    return lines;
  }

  /* The picked year's free cash flow and its value today (5.3, 7): `words` and `figures` are
     what comes off the profit after tax, and what goes on, in words and in the year's figures;
     a year below zero says that the value counts the shortfall. */
  function flow(c, words, figures) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    return [
      formula('free cash flow = profit after tax ' + words),
      numbers(c.label, [f.total(y.nopat) + ' ' + figures, f.total(y.fcff)]),
      y.fcff < 0 ? said('Year ' + y.year + ' spends more than it earns. The value counts the ' +
        'shortfall.') : null,
      formula('value today = free cash flow ÷ (1 + ' + c.name('rate.required_return') + ') ^ year'),
      numbers(c.label, [par(f.total(y.fcff)) + ' ÷ (1 + ' + f.pct(s.hurdleRate) + ') ^ ' + y.year,
        f.total(y.valueToday)])
    ];
  }

  /* Why the years after the last read a profit after tax that is not the last year's own
     (method 5a.6): a last year with no operating profit above zero pays no tax; a last year
     that uses a loss carried into it pays less than the full tax rate, which the years after it
     pay; else nothing to say. */
  function fullRate(c) {
    var s = c.s;
    var f = c.f;
    var last = s.years[s.years.length - 1];
    var n = last.year;
    if (last.ebit <= 0) {
      return said('Year ' + n + ' makes no profit, so it pays no tax: ' + f.total(s.terminalNopat) +
        '.');
    }
    if (last.lossUsed > 0) {
      return said('Losses carried forward still lower the tax of year ' + n + '. The years after ' +
        'it pay the full tax rate: ' + f.total(last.ebit) + ' × (1 − ' + par(f.pct(s.taxRate)) +
        ') = ' + f.total(s.terminalNopat) + '.');
    }
    return null;
  }

  /* The value today of the years after the last (5.3, 8; 5.4, 7): their value, discounted over
     the last year's. */
  function afterToday(c) {
    var s = c.s;
    var f = c.f;
    var n = s.years[s.years.length - 1].year;
    var hurdle = c.name('rate.required_return');
    var r = f.pct(s.hurdleRate);
    return [
      formula('value today = that value ÷ (1 + ' + hurdle + ') ^ ' + n),
      numbers('Numbers', [par(f.total(s.terminalValue)) + ' ÷ (1 + ' + r + ') ^ ' + n,
        f.total(s.terminalToday)])
    ];
  }

  /* The value of the years after the last, which grow at the terminal growth (5.3, 8): the
     sentence on the last year's tax, the value, and its value today. */
  function afterGrowth(c) {
    var s = c.s;
    var f = c.f;
    var n = s.years[s.years.length - 1].year;
    var growth = c.name('rate.terminal_growth');
    var hurdle = c.name('rate.required_return');
    var g = par(f.pct(s.terminalGrowth));
    var r = f.pct(s.hurdleRate);
    return [
      fullRate(c),
      formula('profit after tax of year ' + n + ' at the full tax rate × (1 + ' + growth +
        ') × (1 − ' + growth + ' ÷ terminal return) ÷ (' + hurdle + ' − ' + growth + ')'),
      numbers('Numbers', [par(f.total(s.terminalNopat)) + ' × (1 + ' + g + ') × (1 − ' + g + ' ÷ ' +
        par(f.pct(s.terminalReturn)) + ') ÷ (' + r + ' − ' + g + ')', f.total(s.terminalValue)])
    ].concat(afterToday(c));
  }

  /* The value of the business (5.3, 9): the years' value today and the value today of the years
     after the last. */
  function business(c) {
    var s = c.s;
    var f = c.f;
    var n = s.years[s.years.length - 1].year;
    return [
      formula('value of the business = value today of the ' + n + ' years + value today after ' +
        'year ' + n),
      numbers('Numbers', [f.total(s.yearsToday) + ' + ' + par(f.total(s.terminalToday)),
        f.total(s.firmValue)])
    ];
  }

  /* The share count a value is divided by, both figures (5.6, 1): "(100M + 0M)". */
  function count(c) {
    return '(' + c.f.shares(c.s.dilutedShares) + ' + ' + c.f.shares(c.s.committedShares) + ')';
  }

  /* The same count in a formula, by the inputs' names (5.6, 1): "(diluted shares + committed
     shares)". */
  function countNames(c) {
    return '(' + c.name('shares.diluted') + ' + ' + c.name('shares.committed') + ')';
  }

  /* The value a share in US dollars, for a company in another currency: the value a share over
     the record's rate; none for a company in US dollars. */
  function inDollars(c) {
    var s = c.s;
    var f = c.f;
    if (s.currency === 'USD') return [];
    return [
      formula('value a share in US dollars = value a share ÷ exchange rate'),
      numbers('Numbers', [par(f.each(s.valueInCurrency)) + ' ÷ ' + f.rate(s.fxRate),
        f.usd(s.value)])
    ];
  }

  /* The one sentence after the last step of a result refused because its value is not above
     zero (the design's D2); null for a record that is valued. */
  function refusedLine(s) { return s.valued ? null : said(NOT_ABOVE_ZERO); }

  /* The table of the years (5.3, 6.4): a row a year with `columns`, each [its head, the year's
     field, the format], the picked row marked and a click on a row picking its year; the row of
     the years after the last, the terminal value and its value today under the last two
     columns, the free cash flow and the value today; and the sum, `total`, the value of the
     business. */
  function table(c, pick, columns, total) {
    var s = c.s;
    var f = c.f;
    var cell = function (words) { return h('td', { className: 'figure-sm' }, words); };
    var rows = s.years.map(function (y) {
      return h.apply(null, ['tr', {
        key: y.year, className: 'is-year' + (y.year === c.y ? ' is-picked' : ''),
        onClick: function () { pick(y.year); }
      }].concat([String(y.year)].concat(columns.map(function (column) {
        return f[column[2]](y[column[1]]);
      })).map(cell)));
    });
    rows.push(
      h('tr', { key: 'after', className: 'is-terminal' },
        h('td', { className: 'caption', colSpan: columns.length - 1 }, 'After year ' + s.runway),
        cell(f.total(s.terminalValue)), cell(f.total(s.terminalToday))),
      h('tr', { key: 'sum', className: 'is-sum' },
        h('td', { className: 'caption', colSpan: columns.length }, total),
        h('td', { className: 'figure' }, f.total(s.firmValue))));
    return h('div', { className: 'app-valuation__scroll' },
      h('table', { className: 'app-valuation__years' },
        h('thead', null, h.apply(null, ['tr', null].concat([['Year']].concat(columns)
          .map(function (column) { return h('th', { className: 'caption' }, column[0]); })))),
        h('tbody', null, rows)));
  }

  /* ------------------------------------------------------------- the revenue-growth route */

  var GROWTH_COLUMNS = [
    ['Revenue growth', 'growth', 'pct'], ['Revenue', 'revenue', 'total'],
    ['Operating margin', 'margin', 'pct'], ['Operating profit', 'ebit', 'total'],
    ['Profit after tax', 'nopat', 'total'], ['Reinvestment', 'reinvestment', 'total'],
    ['Free cash flow', 'fcff', 'total'], ['Value today', 'valueToday', 'total']
  ];

  /* Where the years after year 3 hold their growth from, a clause of step 2's sentence: the
     growth of year 3; Fairband's cap for the company's size, with the cap and year 3's growth;
     or nothing for the owner's or an agent's figure, which the inputs show. */
  function heldFrom(c) {
    var s = c.s;
    var f = c.f;
    if (s.holdSource === 'year-3') return ', which is the growth of year 3';
    if (s.holdSource === 'cap') {
      return ', which Fairband caps at ' + f.pct(s.cap) + ' for a company of this size: the ' +
        'growth of year 3 is ' + f.pct(s.years[2].growth);
    }
    return '';
  }

  /* The years after the hold in words: they fall to the terminal growth from a growth held above
     it, rise from one below it, and grow at it from one equal to it; one year after the hold
     grows at it whatever the growth held, the fade's formula giving the last year the terminal
     growth exactly. */
  function faded(c) {
    var s = c.s;
    var growth = c.name('rate.terminal_growth');
    var first = s.holdYears + 1;
    var to = ' in equal steps to the ' + growth + ' in year ' + s.runway + '.';
    if (first === s.runway) return span(first, s.runway) + ' grows at the ' + growth + '.';
    if (s.heldRate > s.terminalGrowth) return span(first, s.runway) + ' fall' + to;
    if (s.heldRate < s.terminalGrowth) return span(first, s.runway) + ' rise' + to;
    return span(first, s.runway) + ' grow at the ' + growth + '.';
  }

  /* The picked year's revenue growth by its source in the record: step 1's or the analysts'
     (givenGrowth), the growth held, or the fade's arithmetic. */
  function grownBy(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var given = givenGrowth(c);
    if (given) return given;
    if (y.growthSource === 'hold') {
      return [f.pct(y.growth) + ', the ' + c.name('path.hold') + ' in the inputs'];
    }
    return [f.pct(s.terminalGrowth) + ' + (' + f.pct(s.heldRate) + ' − ' +
      par(f.pct(s.terminalGrowth)) + ') × (' + s.runway + ' − ' + y.year + ') ÷ ' + s.fadeYears,
      f.pct(y.growth)];
  }

  /* Each year's revenue growth (5.3, 2): one sentence of three parts, the analysts' years 2 and
     3, where the years of the hold take their growth from and the fade; with no year of the hold,
     under 3 high-growth years, where the growth the fade's formula reads comes from after the
     fade, unless the inputs show it; the fade's formula; the picked year's line. */
  function revenueGrowth(c) {
    var s = c.s;
    var hold = c.name('path.hold');
    var growth = c.name('rate.terminal_growth');
    var words = analystsYears(c, 3);
    if (s.holdYears >= 4) {
      words.push(span(4, s.holdYears) + (s.holdYears === 4 ? ' grows' : ' grow') + ' at the ' +
        hold + heldFrom(c) + '.');
    }
    words.push(faded(c));
    if (s.holdYears < 4 && heldFrom(c)) {
      words.push('The formula below reads the ' + hold + heldFrom(c) + '.');
    }
    return [
      said(words.join(' ')),
      formula(yearsOf(s.holdYears + 1, s.runway) + ': ' + growth + ' + (' + hold + ' − ' + growth +
        ') × (' + s.runway + ' − year) ÷ ' + s.fadeYears),
      numbers(c.label, grownBy(c))
    ];
  }

  /* Each year's operating margin (5.3, 4; method 5a.4): a straight line from the margin of the
     last twelve months to the target margin in the convergence year, which a later year keeps,
     so its line reads the convergence year. */
  function margin(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var target = c.name('margin.target');
    var at = s.convergenceYear;
    return [
      said('The margin moves in a straight line from the margin of the last twelve months, ' +
        f.pct(s.marginStart) + ', to the ' + target + ' in year ' + at + '.' +
        (at < s.runway ? ' Later years keep the ' + target + '.' : '')),
      formula('trailing margin + (' + target + ' − trailing margin) × year ÷ ' + at),
      numbers(c.label, [f.pct(s.marginStart) + ' + (' + f.pct(s.targetMargin) + ' − ' +
        par(f.pct(s.marginStart)) + ') × ' + Math.min(y.year, at) + ' ÷ ' + at, f.pct(y.margin)])
    ];
  }

  /* Each year's operating profit on the dollar ramp (5.3; method 5a.4), a loss of the last
     twelve months larger than the revenue: a straight line in money from that loss to the target
     margin's share of the revenue of the year the ramp ends, the convergence year or the last
     year, over the convergence year; with a convergence year before the last year, the target
     margin on each later year's revenue; then the margin, operating profit over revenue. */
  function ramp(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var target = c.name('margin.target');
    var at = s.convergenceYear;
    var end = s.rampYear;
    var start = f.total(s.operatingIncome0);
    var lines = [
      said(RAMP + start + ' to the ' + target + '’s share of the revenue of year ' + end + '.'),
      formula('operating profit = trailing operating profit + (' + target + ' × revenue of year ' +
        end + ' − trailing operating profit) × year ÷ ' + at)
    ];
    if (y.year <= at) {
      lines.push(numbers(c.label, [start + ' + (' + par(f.pct(s.targetMargin)) + ' × ' +
        f.total(s.years[end - 1].revenue) + ' − ' + par(start) + ') × ' + y.year + ' ÷ ' + at,
        f.total(y.ebit)]));
    }
    if (at < s.runway) {
      lines.push(formula(yearsOf(at + 1, s.runway) + ': ' + target + ' × revenue'));
    }
    if (y.year > at) {
      lines.push(numbers(c.label, [par(f.pct(s.targetMargin)) + ' × ' + f.total(y.revenue),
        f.total(y.ebit)]));
    }
    return lines.concat([
      formula('operating margin = operating profit ÷ revenue'),
      numbers(c.label, [par(f.total(y.ebit)) + ' ÷ ' + f.total(y.revenue), f.pct(y.margin)])
    ]);
  }

  /* Each year's operating profit, revenue × margin, then its tax (5.3, 5); on the dollar ramp,
     whose step 4 gives the operating profit, the tax alone. */
  function profit(c) {
    var y = c.yr;
    var f = c.f;
    if (c.s.ramp === 'dollars') return taxed(c);
    return [
      formula('operating profit = revenue × operating margin'),
      numbers(c.label, [f.total(y.revenue) + ' × ' + par(f.pct(y.margin)), f.total(y.ebit)])
    ].concat(taxed(c));
  }

  /* The value of the business and the owners' part (5.3, 9): less the debt and the minority
     interest, plus the cash. */
  function ownersPart(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return business(c).concat([
      formula('owners’ part = value of the business − ' + n('balance.debt') + ' − ' +
        n('balance.minority') + ' + ' + n('balance.cash')),
      numbers('Numbers', [f.total(s.firmValue) + ' − ' + par(f.total(s.debt)) + ' − ' +
        par(f.total(s.minority)) + ' + ' + par(f.total(s.cash)), f.total(s.equity)])
    ]);
  }

  /* The value a share (5.3, 10): the owners' part over the diluted and the committed shares,
     plus the value outside the business; in US dollars for a company in another currency; the
     sentence of a value not above zero. */
  function revenueShare(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return [
      formula('owners’ part ÷ ' + countNames(c) + ' + ' + n('value.outside')),
      numbers('Numbers', [par(f.total(s.equity)) + ' ÷ ' + count(c) + ' + ' +
        par(f.each(s.outside)), f.each(s.valueInCurrency)])
    ].concat(inDollars(c), [refusedLine(s)]);
  }

  /* The revenue-growth route's ten steps (5.3); on the dollar ramp steps 4 and 5 are the
     operating profit with the margin, and the tax. */
  function revenueList(c) {
    var s = c.s;
    var dollars = s.ramp === 'dollars';
    var s2c = c.name('capital.sales_to_capital');
    var n = s.years[s.years.length - 1].year;
    return [
      step(1, 'Revenue of year 1', yearOne(c)),
      step(2, 'Revenue growth of each year', revenueGrowth(c)),
      step(3, 'Revenue of each year', revenueOf(c)),
      dollars ? step(4, 'Operating profit and margin of each year', ramp(c))
        : step(4, 'Operating margin of each year', margin(c)),
      step(5, dollars ? 'Tax of each year' : 'Operating profit and tax of each year', profit(c)),
      step(6, 'Reinvestment of each year', reinvested(c, s2c, 'The company pays for the revenue ' +
        'the next year adds, at the ' + s2c + ' in the inputs: ' + c.f.times(s.salesToCapital) +
        ' of revenue for each 1 of new capital.')),
      step(7, 'Free cash flow of each year, and its value today',
        flow(c, '− reinvestment', '− ' + par(c.f.total(c.yr.reinvestment)))),
      step(8, 'Value of the years after year ' + n, afterGrowth(c)),
      step(9, 'Value of the business, and the owners’ part', ownersPart(c)),
      step(10, 'Value a share', revenueShare(c))
    ];
  }

  /* ---------------------------------------------------------------- the Decline route */

  var DECLINE_COLUMNS = [
    ['Revenue growth', 'growth', 'pct'], ['Revenue', 'revenue', 'total'],
    ['Operating profit', 'ebit', 'total'], ['Profit after tax', 'nopat', 'total'],
    ['Reinvestment', 'reinvestment', 'total'], ['Capital released', 'release', 'total'],
    ['Free cash flow', 'fcff', 'total'], ['Value today', 'valueToday', 'total']
  ];

  /* A share of the capital or of the business, as the run-off's recovery and the distress sale's
     part: a percent with no decimal where its one decimal is zero, 60%, as the method writes
     them. */
  function part(c, x) { return c.f.pct(x).replace(/\.0%$/, '%'); }

  /* A chance of distress: to two decimals under 1% and above zero, 0.07%, which one decimal would
     round far off or write as nil; to one, any other, 5.0%. */
  function chanceOf(x) { return C.percent(x, x > 0 && x < 0.01 ? 2 : 1); }

  /* The revenue of year 1 on the run-off (5.4, 1): the NTM revenue as on the revenue-growth
     route; with no usable consensus, the revenue of the last twelve months shrunk at the decline
     rate (method 6a.2), or kept where the decline rate is zero. */
  function declineYearOne(c) {
    var s = c.s;
    var f = c.f;
    var rate = c.name('decline.rate');
    if (s.ntmRevenue !== null) return yearOne(c);
    return [
      said('The analysts give no usable revenue. ' + (s.declineRate === 0
        ? 'The ' + rate + ' is ' + f.pct(s.declineRate) + ', so year 1 keeps the revenue of the ' +
          'last twelve months.'
        : 'Year 1 shrinks at the ' + rate + ' from the revenue of the last twelve months.')),
      formula('revenue of the last twelve months × (1 + ' + rate + ')'),
      numbers('Numbers', [f.total(s.revenue0) + ' × (1 + ' + par(f.pct(s.declineRate)) + ')',
        f.total(s.years[0].revenue)])
    ];
  }

  /* The picked year's revenue growth on the run-off by its source in the record: step 1's or the
     analysts' (givenGrowth); the decline rate on the trend; the fade's arithmetic, the decline
     rate in equal steps from the year after the analysts' last to zero in the last year. */
  function declineGrownBy(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var given = givenGrowth(c);
    if (given) return given;
    if (y.growthSource === 'trend') return [f.pct(y.growth) + ', the ' + c.name('decline.rate')];
    return [par(f.pct(s.declineRate)) + ' × (' + n + ' − ' + y.year + ') ÷ (' + n + ' − ' +
      s.consensusYears + ')', f.pct(y.growth)];
  }

  /* Each year's revenue growth on the run-off (5.4, 2; method 6a.2): one sentence of two parts,
     the years before the fade, on the trend or the analysts', and the decline rate's fade, a
     decline rate of zero, the analysts reaching the last year, or their reaching the year before
     it, which leaves one year to fade, at zero by the fade's formula; on the trend at a decline
     rate of zero, one part, every year's revenue staying as it is; the fade's formula, absent
     where no year fades; the picked year's line. */
  function declineGrowth(c) {
    var s = c.s;
    var f = c.f;
    var n = s.runway;
    var k = s.consensusYears;
    var rate = c.name('decline.rate');
    var trend = s.ntmRevenue === null;
    var words = trend ? [span(1, k) + ' shrink at the ' + rate + '.'] : analystsYears(c, k);
    if (trend && s.declineRate === 0) {
      words = ['The ' + rate + ' is ' + f.pct(s.declineRate) + ', so the revenue stays as it is ' +
        'in every year.'];
    } else if (k >= n) {
      words.push('The analysts reach year ' + n + ', so no year takes the ' + rate + '.');
    } else if (s.declineRate === 0) {
      words.push('The ' + rate + ' is ' + f.pct(s.declineRate) + ', so the revenue stays as it ' +
        'is from year ' + (k + 1) + '.');
    } else if (k === n - 1) {
      words.push('Year ' + n + ' neither grows nor shrinks.');
    } else {
      words.push('From year ' + (k + 1) + ' the ' + rate + ', ' + f.pct(s.declineRate) +
        ', fades in equal steps to zero in year ' + n + '.');
    }
    return [
      said(words.join(' ')),
      k < n ? formula(yearsOf(k + 1, n) + ': ' + rate + ' × (' + n + ' − year) ÷ (' + n + ' − ' +
        k + ')') : null,
      numbers(c.label, declineGrownBy(c))
    ];
  }

  /* Each year's operating profit and tax on the run-off (5.4, 4; method 6a.3): one margin in
     every year, the median of the fiscal years of the last five that have one on file, at least
     three (route_decline._margin), or the margin of the last twelve months; revenue × margin;
     then the tax. */
  function declineProfit(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var basis = s.marginBasis === 'trailing' ? 'the margin of the last twelve months'
      : s.marginYears < 5 ? 'the median of the ' + s.marginYears + ' fiscal years, of the last ' +
        'five, that have a margin on file'
        : 'the median of the last ' + s.marginYears + ' fiscal years';
    return [
      said('The operating margin is the same in every year: ' + f.pct(s.margin) + ', ' + basis +
        '.'),
      formula('operating profit = revenue × operating margin'),
      numbers(c.label, [f.total(y.revenue) + ' × ' + par(f.pct(s.margin)), f.total(y.ebit)])
    ].concat(taxed(c));
  }

  /* The capital the picked year releases and reinvests (5.4, 5; method 6a.4): a fall in revenue
     from the year before, the last twelve months for year 1, releases the capital it no longer
     needs at the record's recovery; a rise pays for the added revenue; each line says nil and
     why where its revenue does not move its way. */
  function capital(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var s2c = c.name('capital.sales_to_capital');
    var before = y.year === 1 ? s.revenue0 : s.years[y.year - 2].revenue;
    var back = part(c, s.recovery);
    return [
      said('A year whose revenue falls needs less capital, and the company gets back ' + back +
        ' of it. A year whose revenue grows pays for the added revenue.'),
      formula('capital released = (revenue of the year before − revenue) ÷ ' + s2c + ' × ' + back),
      numbers(c.label, y.revenue < before
        ? ['(' + f.total(before) + ' − ' + f.total(y.revenue) + ') ÷ ' +
          multiple(s.salesToCapital) + ' × ' + back, f.total(y.release)]
        : [f.total(y.release) + ': the revenue of year ' + y.year + ' does not fall']),
      formula('reinvestment = (revenue − revenue of the year before) ÷ ' + s2c),
      numbers(c.label, y.revenue > before
        ? ['(' + f.total(y.revenue) + ' − ' + f.total(before) + ') ÷ ' +
          multiple(s.salesToCapital), f.total(y.reinvestment)]
        : [f.total(y.reinvestment) + ': the revenue of year ' + y.year + ' does not grow'])
    ];
  }

  /* The value of the years after the last on the run-off (5.4, 7; method 6a.5): the business
     neither grows nor shrinks, so the last year's profit after tax at the full tax rate, over
     the hurdle rate; the sentence on that year's tax; and its value today. */
  function afterFlat(c) {
    var s = c.s;
    var f = c.f;
    var n = s.runway;
    var hurdle = c.name('rate.required_return');
    return [
      said('After year ' + n + ' the business neither grows nor shrinks.'),
      fullRate(c),
      formula('profit after tax of year ' + n + ' at the full tax rate ÷ ' + hurdle),
      numbers('Numbers', [par(f.total(s.terminalNopat)) + ' ÷ ' + f.pct(s.hurdleRate),
        f.total(s.terminalValue)])
    ].concat(afterToday(c));
  }

  /* The value as a going concern (5.4, 8): the value of the business, then less the debt and the
     minority interest, plus the cash, over the diluted and the committed shares. */
  function goingConcern(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return business(c).concat([
      formula('going-concern value a share = (value of the business − ' + n('balance.debt') +
        ' − ' + n('balance.minority') + ' + ' + n('balance.cash') + ') ÷ ' + countNames(c)),
      numbers('Numbers', ['(' + f.total(s.firmValue) + ' − ' + par(f.total(s.debt)) + ' − ' +
        par(f.total(s.minority)) + ' + ' + par(f.total(s.cash)) + ') ÷ ' + count(c),
        f.each(s.goingConcern)])
    ]);
  }

  /* The floor, the net current assets a share (5.4, 9; method 6a.6): none without the newest
     balance sheet's figures; else the current assets less every liability and the minority
     interest, over the share count, and whether it applies, above zero and above the
     going-concern value, by the record's word. */
  function floorOf(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    if (s.floor === null) {
      return [said('The newest balance sheet does not give the net current assets, so no floor ' +
        'applies.')];
    }
    var verdict = s.floorApplies
      ? 'The floor is above the going-concern value, so the value takes the floor, ' +
        f.each(s.floored) + '.'
      : s.floor <= 0 ? 'The floor is not above zero, so it does not apply.'
        : 'The floor is not above the going-concern value, so it does not apply.';
    return [
      said('What the owners would keep if the company sold its current assets and paid every ' +
        'liability.'),
      formula('floor a share = (current assets − total liabilities − ' + n('balance.minority') +
        ') ÷ ' + countNames(c)),
      numbers('Numbers', ['(' + f.total(s.currentAssets) + ' − ' +
        par(f.total(s.totalLiabilities)) + ' − ' + par(f.total(s.minority)) + ') ÷ ' + count(c),
        f.each(s.floor)]),
      said(verdict)
    ];
  }

  /* The chance of distress (5.4, 10; method 6a.7): with no rating, one sentence with the record's
     note and no chance charged; with no net debt, a chance of nil; else the interest cover and
     the rating it gives, an operating profit not above zero rated D whatever the cover; then,
     wherever a chance is charged, the value a share in a distress sale, which the line marks
     where it stops at zero. */
  function distress(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    if (s.chance === null) {
      return [said('Fairband cannot rate the company’s debt (' + s.ratingNote + '), so it ' +
        'charges no chance of distress.')];
    }
    var lines = s.ratingNote === 'no net debt'
      ? [said('The cash covers the debt, so the chance of distress is ' + chanceOf(s.chance) + '.')]
      : [
        formula('interest cover = revenue of the last twelve months × operating margin ÷ ' +
          'interest expense of the last twelve months'),
        numbers('Numbers', [f.total(s.revenue0) + ' × ' + par(f.pct(s.margin)) + ' ÷ ' +
          par(f.total(s.interest)), f.times(s.coverage)]),
        said((s.ratingEbit <= 0 ? 'An operating profit that is not above zero'
          : 'A cover of ' + f.times(s.coverage)) + ' rates ' + s.rating + ': a ' +
          chanceOf(s.chance) + ' chance of distress in ten years.')
      ];
    var sale = part(c, s.distressFraction);
    return lines.concat([
      formula('value a share in a distress sale = (' + sale + ' × value of the business + ' +
        n('balance.cash') + ' − ' + n('balance.debt') + ' − ' + n('balance.minority') + ') ÷ ' +
        countNames(c) + ', not below zero'),
      numbers('Numbers', ['(' + sale + ' × ' + par(f.total(s.firmValue)) + ' + ' +
        par(f.total(s.cash)) + ' − ' + par(f.total(s.debt)) + ' − ' + par(f.total(s.minority)) +
        ') ÷ ' + count(c) + (s.distress === 0 ? ', not below zero' : ''), f.each(s.distress)])
    ]);
  }

  /* The value a share on the run-off (5.4, 11; method 6a.7): the value before distress, the
     going-concern value or the floor where it applies, weighted by the chance of distress
     against the distress-sale value, with no weighting where no chance is charged, plus the
     value outside the business; in US dollars for a company in another currency; the sentence of
     a value not above zero. */
  function declineShare(c) {
    var s = c.s;
    var f = c.f;
    var outside = c.name('value.outside');
    var before = f.each(s.floored);
    var p = s.chance === null ? null : chanceOf(s.chance);
    var lines = p === null
      ? [
        formula('value before distress + ' + outside),
        numbers('Numbers', [before + ' + ' + par(f.each(s.outside)), f.each(s.valueInCurrency)])
      ]
      : [
        formula('value before distress × (1 − chance of distress) + distress-sale value × ' +
          'chance of distress + ' + outside),
        numbers('Numbers', [par(before) + ' × (1 − ' + p + ') + ' + par(f.each(s.distress)) +
          ' × ' + p + ' + ' + par(f.each(s.outside)), f.each(s.valueInCurrency)])
      ];
    return [said('The value before distress is ' + (s.floorApplies ? 'the floor'
      : 'the going-concern value') + ', ' + before + '.')]
      .concat(lines, inDollars(c), [refusedLine(s)]);
  }

  /* The Decline route's eleven steps (5.4). */
  function declineList(c) {
    var y = c.yr;
    var f = c.f;
    return [
      step(1, 'Revenue of year 1', declineYearOne(c)),
      step(2, 'Revenue growth of each year', declineGrowth(c)),
      step(3, 'Revenue of each year', revenueOf(c)),
      step(4, 'Operating profit and tax of each year', declineProfit(c)),
      step(5, 'Capital released and reinvested in each year', capital(c)),
      step(6, 'Free cash flow of each year, and its value today',
        flow(c, '− reinvestment + capital released', '− ' + par(f.total(y.reinvestment)) + ' + ' +
          par(f.total(y.release)))),
      step(7, 'Value of the years after year ' + c.s.runway, afterFlat(c)),
      step(8, 'Value as a going concern', goingConcern(c)),
      step(9, 'The floor: net current assets', floorOf(c)),
      step(10, 'The chance of distress', distress(c)),
      step(11, 'Value a share', declineShare(c))
    ];
  }

  /* ---------------------------------------------------------------- the Start-up route */

  var NEEDS_TITLE = 'What the price needs';
  var START_COLUMNS = [
    ['Revenue', 'revenue', 'total'], ['Operating profit', 'ebit', 'total'],
    ['Profit after tax', 'nopat', 'total'], ['Reinvestment', 'reinvestment', 'total'],
    ['Free cash flow', 'fcff', 'total'], ['Value today', 'valueToday', 'total']
  ];

  /* The line before step 1, in every case (5.5): why a Start-up has no value, and what the
     steps show instead. */
  function noValue(c) {
    return said('Fairband gives no value for a Start-up: its revenue history is too short for a ' +
      'forecast. These steps show the revenue the company needs in year ' + c.s.runway +
      ' for today’s price to equal the value of the business.');
  }

  /* What the price pays for the business (5.5, 1; method 6b.2): the market cap plus the debt and
     the minority interest, less the cash, the record's figure, below zero where the net cash
     covers the price. */
  function pays(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return [
      formula('market cap + ' + n('balance.debt') + ' + ' + n('balance.minority') + ' − ' +
        n('balance.cash')),
      numbers('Numbers', [f.total(s.marketCap) + ' + ' + par(f.total(s.debt)) + ' + ' +
        par(f.total(s.minority)) + ' − ' + par(f.total(s.cash)), f.total(s.pricePays)])
    ];
  }

  /* The revenue the price needs in year 10, and each year's on the straight line to it (5.5, 2;
     method 6b.2): from the revenue of the last twelve months, or from zero where none is on
     file, which the sentence says. */
  function needed(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var from = s.revenue0OnFile ? 'the revenue of the last twelve months, ' + f.total(s.revenue0) +
      '.' : 'zero: no revenue of the last twelve months is on file.';
    return [
      said('Fairband searches for the revenue of year ' + n + ' at which the business is worth ' +
        'the amount of step 1. Every step below runs at that revenue. The revenue moves in a ' +
        'straight line to it from ' + from),
      numbers('Year ' + n, ['revenue needed', f.total(s.requiredRevenue)]),
      formula('trailing revenue + (revenue of year ' + n + ' − trailing revenue) × year ÷ ' + n),
      numbers(c.label, [f.total(s.revenue0) + ' + (' + f.total(s.requiredRevenue) + ' − ' +
        par(f.total(s.revenue0)) + ') × ' + y.year + ' ÷ ' + n, f.total(y.revenue)])
    ];
  }

  /* Where the ramp's operating profit starts, the record's source (method 6b.2), a clause of
     step 3's sentence: the last twelve months' figure, the last fiscal year's where those give
     none, or zero where neither is on file. `share` is the clause's end, the target margin's
     share of the last year's revenue. */
  function startOf(c, share) {
    var s = c.s;
    var start = c.f.total(s.operatingIncome0);
    if (s.operatingIncomeSource === 'trailing') {
      return 'the operating profit of the last twelve months, ' + start + ', to ' + share + '.';
    }
    if (s.operatingIncomeSource === 'fiscal-year') {
      return 'the operating profit of the last fiscal year, ' + start + ', to ' + share +
        ': the last twelve months give none.';
    }
    return 'zero to ' + share + ': no operating profit is on file.';
  }

  /* Each year's operating profit on the ramp, then its tax (5.5, 3; method 6b.2): a straight
     line in money from the starting operating profit to the target margin's share of the revenue
     of the last year, the revenue needed. */
  function startProfit(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var target = c.name('margin.target');
    var start = f.total(s.operatingIncome0);
    return [
      said('The operating profit moves in a straight line from ' +
        startOf(c, 'the ' + target + '’s share of the revenue of year ' + n)),
      formula('starting operating profit + (' + target + ' × revenue of year ' + n +
        ' − starting operating profit) × year ÷ ' + n),
      numbers(c.label, [start + ' + (' + par(f.pct(s.targetMargin)) + ' × ' +
        f.total(s.requiredRevenue) + ' − ' + par(start) + ') × ' + y.year + ' ÷ ' + n,
        f.total(y.ebit)])
    ].concat(taxed(c));
  }

  /* The burn of the last twelve months and the years the cash covers it, by the record's state
     (5.5, 8; method 6b.4): burned and covered; burned with no cash figure, so no cover; not
     burning; or no cash flow on file, so no burn. */
  function burned(c) {
    var s = c.s;
    if (s.burnState === 'not burning') {
      return said('The company did not burn cash in the last twelve months.');
    }
    if (s.burnState === 'unknown') {
      return said('The cash flow of the last twelve months is not on file, so no burn is shown.');
    }
    return said('The company burned ' + c.f.total(s.burn) + ' in the last twelve months. ' +
      (s.burnCoverYears === null ? 'No cash figure is on file, so no cover is given.'
        : 'Its cash covers ' + C.decimal(s.burnCoverYears, 1) + ' years of that.'));
  }

  /* The cash beside the price (5.5, 8; method 6b.4): the net cash a share, the cash less the
     debt and the minority interest over the diluted and the committed shares, with the sentence
     on a cash figure not on file; then the burn. It reads no year, so a panel with no years draws
     it as one with years does. */
  function beside(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return [
      formula('net cash a share = (' + n('balance.cash') + ' − ' + n('balance.debt') + ' − ' +
        n('balance.minority') + ') ÷ ' + countNames(c)),
      numbers('Numbers', ['(' + f.total(s.cash) + ' − ' + par(f.total(s.debt)) + ' − ' +
        par(f.total(s.minority)) + ') ÷ ' + count(c), f.each(s.netCashPerShare)]),
      s.cashKnown ? null : said('No cash figure is on file, so the cash counts as zero.'),
      burned(c)
    ];
  }

  /* Why the price needs no revenue, or why Fairband cannot work one out, by the record's needs
     (5.5): the net cash covering the price, whatever reason the route also gives, since the
     price needs no revenue whatever the ramp's inputs; the business worth the price with no
     revenue in the last year; or the route's reason. */
  function noRevenue(c) {
    var s = c.s;
    if (s.needs === 'net-cash') {
      return said('The net cash covers the price, so the price needs no revenue.');
    }
    if (s.needs === 'nothing') {
      return said('The business is worth this amount or more with no revenue in year ' +
        s.runway + ', so the price needs no revenue.');
    }
    return said('Fairband cannot work out the revenue the price needs: ' + s.reason + '.');
  }

  /* The Start-up route's list (5.5): the line before step 1, then, where the price needs a
     revenue, the eight steps at that revenue; else, with no years, what the price pays where the
     market cap is on file, the sentence on why it needs no revenue or none is found, and the cash
     beside it, each step numbered in the order shown. */
  function startList(c) {
    var s = c.s;
    var y = c.yr;
    var n = s.runway;
    if (s.needs !== 'revenue') {
      var paid = s.pricePays !== null;
      return [
        noValue(c),
        paid ? step(1, 'What the price pays for the business', pays(c)) : null,
        noRevenue(c),
        step(paid ? 2 : 1, 'The cash beside it', beside(c))
      ];
    }
    var s2c = 'sales to capital';
    return [
      noValue(c),
      step(1, 'What the price pays for the business', pays(c)),
      step(2, 'Revenue needed in year ' + n, needed(c)),
      step(3, 'Operating profit and tax of each year', startProfit(c)),
      step(4, 'Reinvestment of each year', reinvested(c, s2c, 'The company pays for the revenue ' +
        'the next year adds, at the mature peers’ ' + s2c + ': ' + c.f.times(s.salesToCapital) +
        ' of revenue for each 1 of new capital.')),
      step(5, 'Free cash flow of each year, and its value today',
        flow(c, '− reinvestment', '− ' + par(c.f.total(y.reinvestment)))),
      step(6, 'Value of the years after year ' + n, afterGrowth(c)),
      step(7, 'Value of the business at that revenue', business(c).concat([
        said('This is the amount of step 1, so the search of step 2 ends at this revenue.')])),
      step(8, 'The cash beside it', beside(c))
    ];
  }

  /* ------------------------------------------------------------------ the registrations */

  /* The revenue-growth route's panel: its title, its ten steps and the table of its years. */
  C.valuationRoutes['revenue-growth'] = function (c, pick) {
    return {
      title: TITLE,
      lines: revenueList(c),
      table: table(c, pick, GROWTH_COLUMNS, 'Value of the business')
    };
  };

  /* The Decline route's panel: its title, its eleven steps and the table of its years, the
     capital released beside the reinvestment. */
  C.valuationRoutes.decline = function (c, pick) {
    return {
      title: TITLE,
      lines: declineList(c),
      table: table(c, pick, DECLINE_COLUMNS, 'Value of the business')
    };
  };

  /* The Start-up route's panel: its title, what the price needs, its list and, where the price
     needs a revenue, the table of the ramp's years at it; none with no years. */
  C.valuationRoutes['start-up'] = function (c, pick) {
    return {
      title: NEEDS_TITLE,
      lines: startList(c),
      table: c.s.years.length ? table(c, pick, START_COLUMNS,
        'Value of the business at that revenue') : null
    };
  };
})();
