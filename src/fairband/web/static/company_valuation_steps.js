/* The Valuation tab's formulas panel and Warnings panel (spec 2026-12-05 valuation tab, 5.10,
   6.4 and 6.5), loaded after company_valuation.js, whose tab draws them in its left column under
   the Inputs panel.
   "How the value is calculated", for a mature route that values: each step of the route's
   arithmetic, its title, a sentence where it needs one, then pairs of lines, FORMULA in words and
   NUMBERS (or YEAR n) with the company's numbers and the result in bold; one year picked, whose
   numbers each yearly step shows, by the select above the steps, the keyboard's way, or by a
   click on the year's row of the table, a second way; the table of the years, which the head's
   link closes and opens; a last line on rounding. "Warnings": each flag of the result shown, its
   word and its sentence.
   The script formats and never computes: each number it prints is a field of the answer's steps
   record (engine/steps.py), written as the tab writes its figures (company_valuation.js, figure;
   companyPage.money and percent), and a step's result is the record's figure. Its arithmetic is
   the words' alone: a year's neighbour ("revenue growth of year 5", "years 1 to 9"), the year the
   fade reaches the long-term growth (3 + the fade years) and the spread in points. It holds no
   name of an input: a formula names an input by the answer's row (`inputs`), and no flag's
   words. The words of each case are true of the record they are drawn on: the analysts' years
   and the fade's are the record's labels; a step with no fade, a hold of 0, one return in every
   year, a line of returns that rises, a return that is null, the charge off and the Wide moat's
   rule each have their own (the controller's rulings on Task 10). A currency's code never
   breaks from its digits. No symbol of the method stands in a line.
   The panel's frame is every route's (spec 2026-12-07 valuation tab part 2, 6): the two mature
   routes' words are this script's; another route's words a second script registers in
   `valuationRoutes`, built with the line helpers this script shares (`valuationLines`), and the
   frame draws them in the same head, select, table and last line. A record of a route with no
   words draws no panel, and a record with no years no select, no table and no link. */
(function () {
  'use strict';

  var h = React.createElement;
  var P = FairbandPage;
  var C = P.companyPage;

  var GROWTH = 'mature-growth';
  var STABLE = 'mature-stable';
  var TITLE = 'How the value is calculated';
  var ROUNDED = 'The page rounds each figure it shows. The calculation uses the figures in full.';
  var KEEPS = 'The company keeps the part of the earnings that pays for the next year’s revenue ' +
    'growth. The revenue growth takes the path of step 2 from its own year-3 figure. The owners ' +
    'get the rest.';
  var KEEPS_STABLE = 'The company keeps the part of the earnings that pays for the next year’s ' +
    'growth. The owners get the rest.';
  var NO_RETURN = 'No return applies: growth needs no new capital.';

  /* --------------------------------------------------------------------------- the words */

  /* The names of `inputs`, the answer's rows, by tag, as a formula says them: lower case but a
     name that opens on an abbreviation (NTM earnings a share). */
  function namesOf(inputs) {
    var names = {};
    (inputs || []).forEach(function (r) { names[r.tag] = r.name; });
    return function (tag) {
      var name = names[tag] || tag;
      return /^.[A-Z]/.test(name) ? name : name.charAt(0).toLowerCase() + name.slice(1);
    };
  }

  /* A figure that rounds to zero, with no minus sign: the text loses its leading minus where it
     holds no digit but 0, so "−$0.0M" reads "$0.0M". The words beside it still go by the
     field's sign. */
  function unsigned(text) {
    return /^[−-]/.test(text) && !/[1-9]/.test(text) ? text.slice(1) : text;
  }

  /* The record's formats: a percent, money a share in the reporting currency, a total and a
     share count in millions, as the Inputs panel writes them, US dollars a share, the exchange
     rate and the multiple. A currency's code holds to its digits (the tab's unbroken); a figure
     that rounds to zero has no minus (unsigned). */
  function formatsOf(steps) {
    var code = steps.currency;
    var unbroken = C.valuationUnbroken;
    return {
      pct: function (x) { return unsigned(C.percent(x)); },
      each: function (x) { return unsigned(unbroken(C.money({ value: x, currency: code }))); },
      total: function (x) { return unsigned(unbroken(C.valuationFigure(x, code))); },
      shares: function (x) { return unsigned(C.valuationFigure(x, 'shares')); },
      usd: function (x) { return unsigned(unbroken(C.money({ value: x, currency: 'USD' }))); },
      rate: function (x) { return unsigned(P.inputFigure(x, code + ' per USD')); },
      times: function (x) { return unsigned(C.decimal(x, 2)); }
    };
  }

  /* The Wide moat's spread in points, a setting the record holds: "4 points". */
  function points(spread) {
    var p = C.decimal(spread * 100, 1).replace(/\.0$/, '');
    return p + (p === '1' ? ' point' : ' points');
  }

  /* A run of years in words: "Year 4", "Years 4 and 5", "Years 4 to 8". */
  function span(first, last) {
    if (first === last) return 'Year ' + first;
    return 'Years ' + first + (last === first + 1 ? ' and ' : ' to ') + last;
  }

  /* A figure in brackets where it starts with a minus, as a negative figure stands after an
     operator (spec 2026-12-07 valuation tab part 2, 5.6): "20.0% − (−9.0%)". The page's formats
     write the minus sign; a hyphen is taken as one too. */
  function par(text) { return /^[−-]/.test(text) ? '(' + text + ')' : text; }

  /* ---------------------------------------------------------------------------- the lines */

  /* A line: its label in caption, upper case by its class, and its words; a result after " = "
     in its own element, which the styles set in ink at weight 600. */
  function line(kind, label, words, result) {
    return h('p', { className: 'app-valuation__line' },
      h('span', { className: 'caption app-valuation__linelabel' }, label),
      h('span', { className: 'figure-sm app-valuation__' + kind },
        result == null ? words : [words + ' = ', h('b', { key: 'result' }, result)]));
  }

  function formula(words) { return line('formula', 'Formula', words); }

  /* A numbers line labelled `label`, Numbers or Year n, from `parts`, [words, result]. */
  function numbers(label, parts) { return line('numbers', label, parts[0], parts[1]); }

  function said(words) { return h('p', { className: 'caption app-valuation__steptext' }, words); }

  function step(n, title, lines) {
    return h.apply(null, ['div', { key: n, className: 'app-valuation__step' },
      h('p', { className: 'body app-valuation__steptitle' }, n + '. ' + title)]
      .concat(lines.filter(function (l) { return l !== null; })));
  }

  /* ---------------------------------------------------------------------------- the steps */

  /* Mature Growth's year 1 (5.10, 1): the analysts' NTM EPS less the stock pay where any, the
     one-time item and the mid-cycle correction, or a guided figure less the correction alone,
     on the diluted shares. */
  function growthYear1(c) {
    var one = c.s.year1;
    var f = c.f;
    var n = c.name;
    var diluted = f.shares(c.s.dilutedShares);
    if (one.guided !== null) {
      return [
        formula('(guided ' + n('earnings.ntm') + ' − ' + n('earnings.cycle_gap') + ') × ' +
          n('shares.diluted')),
        numbers('Numbers', ['(' + f.each(one.guided) + ' − ' + f.each(one.cycleGap) + ') × ' +
          diluted, f.total(one.earnings)])
      ];
    }
    var pay = one.stockPay !== 0;
    var terms = [n('earnings.ntm')].concat(pay ? ['stock pay a share'] : [],
      ['one-time item', n('earnings.cycle_gap')]);
    var figures = [one.ntmEps].concat(pay ? [one.stockPay] : [], [one.oneTime, one.cycleGap]);
    return [
      formula('(' + terms.join(' − ') + ') × ' + n('shares.diluted')),
      numbers('Numbers', ['(' + figures.map(f.each).join(' − ') + ') × ' + diluted,
        f.total(one.earnings)])
    ];
  }

  /* Mature Stable's earnings (5.10, 1), in the route's order, each stage's figure: the trailing
     net income less the one-time items; scaled to the median margin where the flag fires; less
     the mid-cycle correction where there is one. */
  function stableYear1(c) {
    var one = c.s.year1;
    var f = c.f;
    var n = c.name;
    var diluted = f.shares(c.s.dilutedShares);
    var lines = [
      formula('trailing net income − one-time items a share × ' + n('shares.diluted')),
      numbers('Numbers', [f.total(one.netIncome) + ' − ' + f.each(one.oneTime) + ' × ' + diluted,
        f.total(one.afterOneTime)])
    ];
    if (one.marginScaled) {
      lines.push(formula('× median margin ÷ trailing margin'),
        numbers('Numbers', [f.total(one.afterOneTime) + ' × ' + f.pct(one.medianMargin) + ' ÷ ' +
          f.pct(one.ttmMargin), f.total(one.afterMargin)]));
    }
    if (one.cycleGap !== 0) {
      lines.push(formula('− ' + n('earnings.cycle_gap') + ' × ' + n('shares.diluted')),
        numbers('Numbers', [f.total(one.afterMargin) + ' − ' + f.each(one.cycleGap) + ' × ' +
          diluted, f.total(one.earnings)]));
    }
    return lines;
  }

  /* The picked year's earnings growth by its source in the record. */
  function grownBy(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var belief = c.name('growth.belief');
    if (y.year === 1) return ['Year 1 is the first year. It has no growth.'];
    if (y.growthSource === 'analysts') {
      return [f.pct(y.growth) + ', the earnings growth of year ' + y.year + ' in the inputs'];
    }
    if (y.growthSource === 'stand-in') {
      return [f.pct(y.growth) + ', the ' + belief + ': the analysts give no growth for year ' +
        y.year];
    }
    if (y.growthSource === 'fade') {
      return [f.pct(s.longTermGrowth) + ' + (' + f.pct(s.years[2].growth) + ' − ' +
        f.pct(s.longTermGrowth) + ') × (' + (3 + s.fadeYears) + ' − ' + y.year + ') ÷ ' +
        s.fadeYears, f.pct(y.growth)];
    }
    return [f.pct(y.growth) + ', the ' + belief];
  }

  /* The sentence that opens Mature Growth's step 2, on the record's labels of years 2 and 3, the
     only years the analysts give: each takes their growth, or the long-term growth stands in
     where they give none (the engine labels these two years "analysts" or "stand-in" alone). */
  function opening(c) {
    var belief = c.name('growth.belief');
    var two = c.s.years[1].growthSource === 'analysts';
    var three = c.s.years[2].growthSource === 'analysts';
    if (two && three) return 'Years 2 and 3 take the analysts’ growth.';
    if (!two && !three) {
      return 'The analysts give no growth for years 2 and 3, which grow at the ' + belief + '.';
    }
    var none = 'The analysts give no growth for year ' + (two ? 3 : 2) + ', which grows at the ' +
      belief + '.';
    var takes = 'Year ' + (two ? 2 : 3) + ' takes the analysts’ growth.';
    return two ? takes + ' ' + none : none + ' ' + takes;
  }

  /* Mature Growth's earnings growth (5.10, 2): the analysts' two years or the long-term growth
     standing in, the fade's years as the record labels them, the later years where the runway
     holds any. With no year that fades, no fade's formula; on a runway the fade outlasts, the
     year it would reach the long-term growth. */
  function growthPath(c) {
    var s = c.s;
    var belief = c.name('growth.belief');
    var fades = s.years.filter(function (y) { return y.growthSource === 'fade'; });
    var later = s.years.some(function (y) { return y.growthSource === 'long-term'; });
    var reach = 3 + s.fadeYears;
    var words = [opening(c)];
    if (fades.length) {
      var first = fades[0].year;
      var last = fades[fades.length - 1].year;
      var fall = span(first, last) + (first === last ? ' falls' : ' fall') +
        ' in equal steps from the growth of year 3 ';
      words.push(last === reach ? fall + 'to the ' + belief + '.'
        : fall + 'toward the ' + belief + ', which the fade reaches in year ' + reach + '.');
    }
    if (later) words.push('The later years grow at the ' + belief + '.');
    return [
      said(words.join(' ')),
      fades.length ? formula(belief + ' + (growth of year 3 − ' + belief + ') × (' + reach +
        ' − year) ÷ ' + s.fadeYears) : null,
      numbers(c.label, grownBy(c))
    ];
  }

  /* Each year's earnings (5.10, 3). */
  function earnings(c) {
    var y = c.yr;
    var f = c.f;
    var prev = c.s.years[y.year - 2];
    return [
      formula('earnings of the year before × (1 + earnings growth)'),
      numbers(c.label, y.year === 1 ? [f.total(y.earnings) + ', from step 1']
        : [f.total(prev.earnings) + ' × (1 + ' + f.pct(y.growth) + ')', f.total(y.earnings)])
    ];
  }

  /* The terminal return by the moat's rule (method 4.7). On a Narrow moat or none, the hurdle
     rate: one sentence. On a Wide moat, the return the rule reads (the record's wideBasis), at
     least the hurdle rate and at most the hurdle rate plus the record's spread: under the floor
     the measure below the hurdle rate, which the runway does not take; with the charge off, the
     cap; with too few years of returns, the hurdle rate. */
  function terminal(c) {
    var s = c.s;
    var f = c.f;
    var hurdle = c.name('rate.required_return');
    if (s.moat !== 'Wide') {
      return [said((s.moat === 'None' ? 'With no moat' : 'On a ' + s.moat + ' moat') +
        ' the terminal return is the ' + hurdle + ', ' + f.pct(s.terminalReturn) + '.')];
    }
    var most = 'the ' + hurdle + ' + ' + points(s.wideSpread);
    if (s.wideBasis === null) {
      if (s.chargeOff) {
        return [
          said('The company’s new capital earned no usable return, so the terminal return is ' +
            'the most the moat’s rule allows.'),
          formula('terminal return, Wide moat = ' + most),
          numbers('Numbers', [f.pct(s.hurdleRate) + ' + ' + f.pct(s.wideSpread),
            f.pct(s.terminalReturn)])
        ];
      }
      return [said('The company has too few years of returns on capital for the moat’s rule, ' +
        'so the terminal return is the ' + hurdle + ', ' + f.pct(s.terminalReturn) + '.')];
    }
    var ret = c.name('return.runway');
    var floored = s.runwayReturn !== null && s.wideBasis !== s.runwayReturn;
    return [
      floored ? said('The ' + ret + ' measured ' + f.pct(s.wideBasis) + ', below the ' + hurdle +
        ', so the runway years take the ' + hurdle + '.') : null,
      formula('terminal return, Wide moat = the ' + ret + (floored ? ' as measured' : '') +
        ', at least the ' + hurdle + ', at most ' + most),
      numbers('Numbers', [f.pct(s.wideBasis) + ', at least ' + f.pct(s.hurdleRate) +
        ', at most ' + f.pct(s.hurdleRate) + ' + ' + f.pct(s.wideSpread),
        f.pct(s.terminalReturn)])
    ];
  }

  /* The picked year's return: none where it is null, the runway return through the hold, the
     straight line after it. */
  function returnOf(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var hold = s.holdYears;
    if (y.returnOnCapital === null) return [NO_RETURN];
    if (y.year <= hold) return [f.pct(s.runwayReturn) + ': the return holds through year ' + hold];
    return [f.pct(s.runwayReturn) + ' + (' + f.pct(s.terminalReturn) + ' − ' +
      f.pct(s.runwayReturn) + ') × (' + y.year + ' − ' + hold + ') ÷ (' + s.runway + ' − ' +
      hold + ')', f.pct(y.returnOnCapital)];
  }

  /* The way the line of the returns runs, from year 1's return to the last year's, the terminal
     return: "rises" where the last is above the first, as under a runway return below the hurdle
     rate; "falls" otherwise. A null return is an infinite one. */
  function way(all) {
    var first = all[0] === null ? Infinity : all[0];
    var last = all[all.length - 1] === null ? Infinity : all[all.length - 1];
    return last > first ? 'rises' : 'falls';
  }

  /* Each year's return on new capital (5.10, 4): one figure in every year, or held through the
     hold and falling or rising in a straight line to the terminal return, from year 1 with no
     hold; the terminal return by the moat's rule; the line and the picked year's figure. */
  function returns(c) {
    var s = c.s;
    var f = c.f;
    var all = s.years.map(function (y) { return y.returnOnCapital; });
    var one = all[0] !== null && all.every(function (x) { return x === all[0]; });
    var first;
    if (one) {
      first = 'The return is ' + f.pct(all[0]) + ' in every year.';
    } else if (s.holdYears > 0) {
      first = 'The return holds at the input’s ' + f.pct(s.runwayReturn) + ' while the next ' +
        'year’s growth is above the ' + c.name('growth.belief') + ': through year ' +
        s.holdYears + '. Then it ' + way(all) + ' in a straight line to the terminal return in ' +
        'year ' + s.runway + '.';
    } else {
      first = 'The return ' + way(all) + ' in a straight line from year 1 to the terminal ' +
        'return in year ' + s.runway + '.';
    }
    var lines = [said(first)].concat(terminal(c));
    if (!one) {
      lines.push(formula('return + (terminal return − return) × (year − ' + s.holdYears +
        ') ÷ (' + s.runway + ' − ' + s.holdYears + ')'), numbers(c.label, returnOf(c)));
    }
    return lines;
  }

  /* The growth the picked year pays for, the next year's, by its source in the record. */
  function paidFor(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var next = y.year + 1;
    if (y.paidSource === 'terminal') {
      return [f.pct(y.paidGrowth) + ', the ' + c.name('rate.terminal_growth') +
        (y.year === s.runway ? ': year ' + next + ' is after the runway' : '')];
    }
    if (y.paidSource === 'analysts') {
      return [f.pct(y.paidGrowth) + ', the revenue growth of year ' + next + ' in the inputs'];
    }
    if (y.paidSource === 'stand-in') {
      return [f.pct(y.paidGrowth) + ', the earnings growth of year ' + next +
        ': the analysts give no usable revenue growth for it'];
    }
    if (y.paidSource === 'fade') {
      return [f.pct(s.longTermGrowth) + ' + (' + f.pct(s.years[1].paidGrowth) + ' − ' +
        f.pct(s.longTermGrowth) + ') × (' + (3 + s.fadeYears) + ' − ' + next + ') ÷ ' +
        s.fadeYears, f.pct(y.paidGrowth)];
    }
    return [f.pct(y.paidGrowth) + ', the ' + c.name('growth.belief')];
  }

  /* The share of the picked year's earnings kept: none with the charge off before the last
     year, none where no return applies, else the growth paid for over the return. */
  function keptOf(c) {
    var y = c.yr;
    var f = c.f;
    if (c.s.chargeOff && y.year < c.s.runway) {
      return [f.pct(y.kept) + ': the company keeps nothing in year ' + y.year + '.'];
    }
    if (y.returnOnCapital === null) {
      return [f.pct(y.kept) + ': no return applies, growth needs no new capital.'];
    }
    return [f.pct(y.paidGrowth) + ' ÷ ' + f.pct(y.returnOnCapital), f.pct(y.kept)];
  }

  /* Each year's cash to owners (5.10, 5): the growth the year pays for, the share kept for it
     and the cash; the owners' payment where the cash is below zero. Mature Stable's growth is
     the terminal growth, which its earnings grow at, not a revenue growth. */
  function cash(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var growth = s.route === STABLE ? 'growth' : 'revenue growth';
    var first = s.chargeOff
      ? 'The company keeps nothing in years 1 to ' + (s.runway - 1) + ': its new capital earned ' +
        'no usable return. Year ' + s.runway + ' pays for the ' + c.name('rate.terminal_growth') +
        '.'
      : s.route === STABLE ? KEEPS_STABLE : KEEPS;
    return [
      said(first),
      formula(growth + ' of year ' + (y.year + 1)),
      numbers(c.label, paidFor(c)),
      formula('kept for growth = ' + growth + ' of the next year ÷ ' + c.name('return.runway')),
      numbers(c.label, keptOf(c)),
      formula('cash to owners = earnings × (1 − kept for growth)'),
      numbers(c.label, [f.total(y.earnings) + ' × (1 − ' + f.pct(y.kept) + ')', f.total(y.cash)]),
      y.cash < 0 ? said('The growth of year ' + (y.year + 1) + ' costs more than year ' + y.year +
        ' earns. The owners pay the difference.') : null
    ];
  }

  /* Each year's cash today (5.10, 6). */
  function today(c) {
    var y = c.yr;
    var f = c.f;
    return [
      formula('cash to owners ÷ (1 + ' + c.name('rate.required_return') + ') ^ year'),
      numbers(c.label, [f.total(y.cash) + ' ÷ (1 + ' + f.pct(c.s.hurdleRate) + ') ^ ' + y.year,
        f.total(y.valueToday)])
    ];
  }

  /* The years after the runway (5.10, 7): the multiple and its value today. */
  function after(c) {
    var s = c.s;
    var f = c.f;
    var growth = c.name('rate.terminal_growth');
    var hurdle = c.name('rate.required_return');
    var g = f.pct(s.terminalGrowth);
    var r = f.pct(s.hurdleRate);
    var last = s.years[s.years.length - 1];
    return [
      formula('multiple = (1 + ' + growth + ') × (1 − ' + growth + ' ÷ terminal return) ÷ (' +
        hurdle + ' − ' + growth + ')'),
      numbers('Numbers', ['(1 + ' + g + ') × (1 − ' + g + ' ÷ ' + f.pct(s.terminalReturn) +
        ') ÷ (' + r + ' − ' + g + ')', f.times(s.terminalMultiple)]),
      formula('value today = earnings of year ' + s.runway + ' × multiple ÷ (1 + ' + hurdle +
        ') ^ ' + s.runway),
      numbers('Numbers', [f.total(last.earnings) + ' × ' + f.times(s.terminalMultiple) +
        ' ÷ (1 + ' + r + ') ^ ' + s.runway, f.total(s.terminalToday)])
    ];
  }

  /* The value a share (5.10, 8), in the reporting currency; then in US dollars for a company in
     another; Mature Stable's no-growth value. */
  function share(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    var count = '(' + f.shares(s.dilutedShares) + ' + ' + f.shares(s.committedShares) + ')';
    var lines = [
      formula('(value today of the ' + s.runway + ' years + value today after the runway) ÷ (' +
        n('shares.diluted') + ' + ' + n('shares.committed') + ') + ' + n('value.outside')),
      numbers('Numbers', ['(' + f.total(s.yearsToday) + ' + ' + f.total(s.terminalToday) +
        ') ÷ ' + count + ' + ' + f.each(s.outside), f.each(s.valueInCurrency)])
    ];
    if (s.currency !== 'USD') {
      lines.push(formula('value a share in US dollars = value a share ÷ exchange rate'),
        numbers('Numbers', [f.each(s.valueInCurrency) + ' ÷ ' + f.rate(s.fxRate),
          f.usd(s.value)]));
    }
    if (s.noGrowthValue !== null) {
      lines.push(formula('no-growth value a share = earnings ÷ ' + n('rate.required_return') +
        ' ÷ shares'),
        numbers('Numbers', [f.total(s.year1.earnings) + ' ÷ ' + f.pct(s.hurdleRate) + ' ÷ ' +
          count, f.each(s.noGrowthValue)]));
    }
    return lines;
  }

  /* ---------------------------------------------------------------------------- the table */

  /* The table of the years (5.10): a row a year, the picked one marked, a click on it picking
     it; the years after the runway; the total. */
  function years(c, pick) {
    var s = c.s;
    var f = c.f;
    var heads = ['Year', 'Earnings growth', 'Earnings',
      s.route === STABLE ? 'Growth, next year' : 'Revenue growth, next year',
      'Return on new capital', 'Kept for growth', 'Cash to owners', 'Value today'];
    var cell = function (words) { return h('td', { className: 'figure-sm' }, words); };
    var rows = s.years.map(function (y) {
      return h.apply(null, ['tr', {
        key: y.year, className: 'is-year' + (y.year === c.y ? ' is-picked' : ''),
        onClick: function () { pick(y.year); }
      }].concat([
        String(y.year), y.growth === null ? '—' : f.pct(y.growth), f.total(y.earnings),
        f.pct(y.paidGrowth), y.returnOnCapital === null ? '—' : f.pct(y.returnOnCapital),
        f.pct(y.kept), f.total(y.cash), f.total(y.valueToday)
      ].map(cell)));
    });
    rows.push(
      h('tr', { key: 'after', className: 'is-terminal' },
        h('td', { className: 'caption', colSpan: 6 },
          'After year ' + s.runway + ', × ' + f.times(s.terminalMultiple)),
        cell(f.total(s.terminalValue)), cell(f.total(s.terminalToday))),
      h('tr', { key: 'sum', className: 'is-sum' },
        h('td', { className: 'caption', colSpan: 7 }, 'Total'),
        h('td', { className: 'figure' }, f.total(s.total))));
    return h('div', { className: 'app-valuation__scroll' },
      h('table', { className: 'app-valuation__years' },
        h('thead', null, h.apply(null, ['tr', null].concat(heads.map(function (words) {
          return h('th', { className: 'caption' }, words);
        })))),
        h('tbody', null, rows)));
  }

  /* -------------------------------------------------------------------- the routes' words */

  /* The two mature routes' words (5.10): the panel's title, the eight steps, Mature Stable's
     earnings and growth its own, and the table of the years. They stand outside the registry,
     which holds the routes a second script adds, and the frame draws them as it draws those. */
  function matureWords(c, pick) {
    var stable = c.s.route === STABLE;
    return {
      title: TITLE,
      lines: [
        stable ? step(1, 'Earnings', stableYear1(c))
          : step(1, 'Earnings of year 1', growthYear1(c)),
        step(2, 'Earnings growth of each year', stable
          ? [said('Year 1 is the earnings as they are. Every later year grows at the ' +
            c.name('rate.terminal_growth') + '.')]
          : growthPath(c)),
        step(3, 'Earnings of each year', earnings(c)),
        step(4, 'Return on new capital of each year', returns(c)),
        step(5, 'Cash to owners of each year', cash(c)),
        step(6, 'Value today of each year’s cash', today(c)),
        step(7, 'Value of the years after the runway', after(c)),
        step(8, 'Value a share', share(c))
      ],
      table: years(c, pick)
    };
  }

  /* The routes a second script adds (spec 2026-12-07 valuation tab part 2, 6), by the record's
     route: `routes['<route>'] = function (c, pick) { return { title, lines, table }; }`. `c` is
     the context the frame builds: `s` the record, `y` the picked year, `yr` that year's record
     or null without years, `f` the formats, `name` the names, `label` "Year n"; `pick(year)`
     picks a year, for the rows of the route's table. The answer's `title` heads the panel, its
     `lines`, the steps and sentences `step` and `said` give, make the list in order, and its
     `table` is the table of the years, or null. */
  var routes = {};

  /* The words of `route`: the mature routes' own, a registered route's, or null where the page
     has none. A name the registry holds of its own alone, not one every object answers to
     ("constructor"). */
  function wordsOf(route) {
    if (route === GROWTH || route === STABLE) return matureWords;
    return Object.prototype.hasOwnProperty.call(routes, route) ? routes[route] : null;
  }

  /* --------------------------------------------------------------------------- the panels */

  /* The formulas panel (6.4) of `steps`, the answer's record, null without one or for a route
     the page has no words for, with `year` picked, the last year where the runway is shorter,
     and the table `open`; `pick(year)` picks a year, and sends nothing; `inputs`, the answer's
     rows, name the inputs. The frame is every route's: the route's title in the head, the
     select of the year above its list, the table of the years under it, which the head's link
     closes and opens, and the last line on rounding. A record with no years, a Start-up's whose
     price needs no revenue (spec 2026-12-07 valuation tab part 2, 6), has no select, no table
     and no link, and its words read year 1 with no year's record; the tab's picked year stays as
     it is. The head's link writes the tab's state, as the rare rows' line does. */
  function valuationSteps(steps, year, open, pick, inputs) {
    var words = steps ? wordsOf(steps.route) : null;
    if (!words) return null;
    var has = steps.years.length > 0;
    var at = has ? Math.min(Math.max(year, 1), steps.years.length) : 1;
    var c = {
      s: steps, y: at, yr: has ? steps.years[at - 1] : null, f: formatsOf(steps),
      name: namesOf(inputs), label: 'Year ' + at
    };
    var drawn = words(c, pick);
    var choice = has ? h('select', {
      className: 'app-valuation__field app-valuation__year', value: at,
      'aria-label': 'Year of the numbers',
      onChange: function (ev) { pick(Number(ev.target.value)); }
    }, steps.years.map(function (y) {
      return h('option', { key: y.year, value: y.year }, y.year);
    })) : null;
    var toggle = has ? h('button', {
      type: 'button', className: 'caption app-valuation__link app-valuation__toggle',
      'aria-expanded': open ? 'true' : 'false',
      onClick: function () { C.valuation.open = !C.valuation.open; C.redraw(); }
    }, open ? 'Hide the years' : 'Show the years') : null;
    return C.panel(drawn.title, toggle,
      h('div', { className: 'app-valuation__calc' },
        has ? h('p', { className: 'caption app-valuation__pick' },
          'Each formula shows the numbers of year', choice,
          open ? 'Click a year in the table to change it.' : null) : null,
        h.apply(null, ['div', { className: 'app-valuation__list' }].concat(drawn.lines)),
        has && open ? drawn.table || null : null,
        h('p', { className: 'caption app-valuation__rounded' }, ROUNDED)),
      'app-valuation__formulas');
  }

  /* The Warnings panel (6.5): each flag of the result shown, its word and its sentence, as the
     answer gives them; null with none. */
  function valuationWarnings(flags) {
    if (!flags || !flags.length) return null;
    return C.panel('Warnings', null,
      h('ul', { className: 'app-valuation__flags' }, flags.map(function (flag) {
        return h('li', { key: flag.code },
          h('p', { className: 'body' }, flag.word), h('p', { className: 'caption' }, flag.sentence));
      })), 'app-valuation__warnings');
  }

  C.valuationSteps = valuationSteps;
  C.valuationWarnings = valuationWarnings;
  C.valuationLines = {
    namesOf: namesOf, formatsOf: formatsOf, points: points, span: span, formula: formula,
    numbers: numbers, said: said, step: step, par: par
  };
  C.valuationRoutes = routes;
})();
