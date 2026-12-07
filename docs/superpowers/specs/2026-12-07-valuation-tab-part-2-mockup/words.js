/* THROWAWAY: the words of the formulas panel of the three routes on revenue, as the mockup
   drew them. Not product code: no test holds it. To run the mockup, put this file's body
   before the comment "the panels" of company_valuation_steps.js in a scratch copy of main at
   9fedb0a, and see README.md for the line that calls it.

     THROWAWAY: part 2's mockup that works. The formulas panel of the other three routes: the
     revenue-growth route (High Growth, Young Growth), the Decline route and the Start-up route.
     Not product code. */

  /* A negative figure in brackets where it follows an operator. */
  function par(text) { return /^[−-]/.test(text) ? '(' + text + ')' : text; }

  function moatOf(inputs) {
    var row = (inputs || []).filter(function (r) { return r.tag === 'moat'; })[0];
    return row ? row.inForce : null;
  }

  function multipleOf(x) { return P.inputFigure(x, 'multiple'); }

  /* Operating profit to profit after tax: the tax after the losses the forecast carries. */
  function taxed(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var losses = s.years.some(function (x) { return x.ebit < 0 || x.carried > 0; });
    var lines = [];
    if (losses) {
      lines.push(said('A year with a loss pays no tax. The loss is carried forward and comes off ' +
        'later profits before they are taxed.'));
    }
    lines.push(formula(losses ? 'tax = (operating profit − losses carried forward) × tax rate'
      : 'tax = operating profit × tax rate'));
    if (y.ebit < 0) {
      lines.push(numbers(c.label, [f.total(0) + ': year ' + y.year + ' makes a loss']));
    } else if (losses) {
      lines.push(numbers(c.label, ['(' + f.total(y.ebit) + ' − ' +
        f.total(Math.min(y.carried, y.ebit)) + ') × ' + f.pct(s.taxRate), f.total(y.tax)]));
    } else {
      lines.push(numbers(c.label, [f.total(y.ebit) + ' × ' + f.pct(s.taxRate), f.total(y.tax)]));
    }
    lines.push(formula('profit after tax = operating profit − tax'),
      numbers(c.label, [f.total(y.ebit) + ' − ' + f.total(y.tax), f.total(y.nopat)]));
    return lines;
  }

  /* The terminal return by the moat's rule on these routes: the hurdle rate, or on a Wide moat
     the return on new capital at the target margin inside the rule's two limits. */
  function terminalOf(c, s2cName) {
    var s = c.s;
    var f = c.f;
    var hurdle = c.name('rate.required_return');
    var moat = s.moat || c.moat;
    if (moat !== 'Wide') {
      return [said((moat === 'None' ? 'With no moat' : 'On a ' + moat + ' moat') +
        ' the terminal return is the ' + hurdle + ', ' + f.pct(s.terminalReturn) + '.')];
    }
    return [
      formula('return on new capital at the target margin = ' + c.name('margin.target') +
        ' × (1 − tax rate) × ' + s2cName),
      numbers('Numbers', [f.pct(s.targetMargin) + ' × (1 − ' + f.pct(s.taxRate) + ') × ' +
        multipleOf(s.salesToCapital), f.pct(s.returnOnNewCapital)]),
      formula('terminal return, Wide moat = that return, at least the ' + hurdle +
        ', at most the ' + hurdle + ' + ' + points(s.wideSpread)),
      numbers('Numbers', [f.pct(s.returnOnNewCapital) + ', at least ' + f.pct(s.hurdleRate) +
        ', at most ' + f.pct(s.hurdleRate) + ' + ' + f.pct(s.wideSpread), f.pct(s.terminalReturn)])
    ];
  }

  /* The reinvestment that pays for the next year's added revenue; the last year pays for the
     terminal growth at the terminal return. */
  function reinvested(c, s2cName, opening) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var growth = c.name('rate.terminal_growth');
    var last = s.years[n - 1];
    var lines = [said(opening + ' Year ' + n + ' pays for the ' + growth +
      ' at the terminal return.')].concat(terminalOf(c, s2cName));
    lines.push(formula('years 1 to ' + (n - 1) + ': (revenue of the next year − revenue) ÷ ' +
      s2cName));
    if (y.year < n) {
      var next = s.years[y.year];
      lines.push(numbers(c.label, next.revenue <= y.revenue
        ? [f.total(0) + ': the revenue of year ' + next.year + ' is not higher']
        : ['(' + f.total(next.revenue) + ' − ' + f.total(y.revenue) + ') ÷ ' +
          multipleOf(s.salesToCapital), f.total(y.reinvestment)]));
    }
    lines.push(formula('year ' + n + ': profit after tax of year ' + n + ' at the full tax rate × ' +
      growth + ' ÷ terminal return'),
      numbers('Year ' + n, [f.total(s.terminalNopat) + ' × ' + f.pct(s.terminalGrowth) + ' ÷ ' +
        f.pct(s.terminalReturn), f.total(last.reinvestment)]));
    return lines;
  }

  /* A year's free cash flow from `terms`, the words and the figures after the profit after tax,
     and its value today. */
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

  /* Why the profit after tax the years after the last one read is not the last year's own. */
  function fullRate(c) {
    var s = c.s;
    var n = s.runway;
    var last = s.years[n - 1];
    if (s.terminalNopat <= 0) {
      return said('Year ' + n + ' makes a loss, and a loss pays no tax: ' +
        c.f.total(s.terminalNopat) + '.');
    }
    if (Math.abs(last.nopat - s.terminalNopat) > 0.5) {
      return said('Losses carried forward still lower the tax of year ' + n + '. The years ' +
        'after it pay the full tax rate: ' + c.f.total(last.ebit) + ' × (1 − ' +
        c.f.pct(s.taxRate) + ') = ' + c.f.total(s.terminalNopat) + '.');
    }
    return null;
  }

  /* The value of the years after the last one, with growth, and its value today. */
  function afterGrowth(c) {
    var s = c.s;
    var f = c.f;
    var n = s.runway;
    var growth = c.name('rate.terminal_growth');
    var hurdle = c.name('rate.required_return');
    var g = f.pct(s.terminalGrowth);
    var r = f.pct(s.hurdleRate);
    return [
      fullRate(c),
      formula('profit after tax of year ' + n + ' at the full tax rate × (1 + ' + growth +
        ') × (1 − ' + growth + ' ÷ terminal return) ÷ (' + hurdle + ' − ' + growth + ')'),
      numbers('Numbers', [f.total(s.terminalNopat) + ' × (1 + ' + g + ') × (1 − ' + g + ' ÷ ' +
        f.pct(s.terminalReturn) + ') ÷ (' + r + ' − ' + g + ')', f.total(s.terminalValue)]),
      formula('value today = that value ÷ (1 + ' + hurdle + ') ^ ' + n),
      numbers('Numbers', [f.total(s.terminalValue) + ' ÷ (1 + ' + r + ') ^ ' + n,
        f.total(s.terminalToday)])
    ];
  }

  function business(c) {
    var s = c.s;
    var f = c.f;
    var n = s.runway;
    return [
      formula('value of the business = value today of the ' + n + ' years + value today after ' +
        'year ' + n),
      numbers('Numbers', [par(f.total(s.yearsToday)) + ' + ' + f.total(s.terminalToday),
        f.total(s.firmValue)])
    ];
  }

  function count(c) {
    return '(' + c.f.shares(c.s.dilutedShares) + ' + ' + c.f.shares(c.s.committedShares) + ')';
  }

  function inDollars(c) {
    var s = c.s;
    var f = c.f;
    return s.currency === 'USD' ? [] : [
      formula('value a share in US dollars = value a share ÷ exchange rate'),
      numbers('Numbers', [f.each(s.valueInCurrency) + ' ÷ ' + f.rate(s.fxRate), f.usd(s.value)])
    ];
  }

  function refusedLine(s) {
    return s.valued ? null : said('The value is not above zero, so Fairband gives no value for ' +
      'this company. Change an input to see what would give one.');
  }

  /* The opening sentence of the revenue path's years 2 and 3. */
  function analystsYears(c, upTo) {
    var s = c.s;
    var held = s.years.slice(1, 3).filter(function (y) { return y.growthSource === 'held'; });
    var words = [];
    if (held.length === 2) {
      words.push('The analysts give no growth for years 2 and 3, which hold the growth of year 1.');
    } else if (held.length === 1) {
      words.push('The analysts give no growth for year ' + held[0].year +
        ', which holds the growth of the year before.');
    }
    if (held.length < 2) {
      var taken = s.years.slice(1, upTo).filter(function (y) {
        return y.growthSource === 'analysts';
      });
      words.unshift(span(taken[0].year, taken[taken.length - 1].year) +
        (taken.length === 1 ? ' takes' : ' take') + ' the analysts’ growth.');
    }
    return words;
  }

  function yearOne(c) {
    var s = c.s;
    var f = c.f;
    var ntm = c.name('revenue.ntm');
    return [
      said('Year 1 is the next twelve months.'),
      formula(ntm),
      numbers('Numbers', [f.total(s.ntmRevenue) + ', the ' + ntm + ' in the inputs']),
      formula('growth of year 1 = ' + ntm + ' ÷ revenue of the last twelve months − 1'),
      numbers('Numbers', [f.total(s.ntmRevenue) + ' ÷ ' + f.total(s.revenue0) + ' − 1',
        f.pct(s.years[0].growth)])
    ];
  }

  function revenueOf(c) {
    var y = c.yr;
    var f = c.f;
    var prev = c.s.years[y.year - 2];
    return [
      formula('revenue of the year before × (1 + revenue growth)'),
      numbers(c.label, y.year === 1 ? [f.total(y.revenue) + ', from step 1']
        : [f.total(prev.revenue) + ' × (1 + ' + par(f.pct(y.growth)) + ')', f.total(y.revenue)])
    ];
  }

  /* ------------------------------------------------------------- the revenue-growth route */

  function revenueGrowth(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var hold = c.name('path.hold');
    var growth = c.name('rate.terminal_growth');
    var words = analystsYears(c, 3);
    var source = s.holdSource === 'cap'
      ? ', which Fairband caps at ' + f.pct(s.cap) + ' for a company of this size: the growth ' +
        'of year 3 is ' + f.pct(s.years[2].growth)
      : s.holdSource === 'year-3' ? ', which is the growth of year 3' : '';
    words.push(span(4, s.holdYears) + (s.holdYears === 4 ? ' grows' : ' grow') + ' at the ' +
      hold + source + '.');
    words.push(span(s.holdYears + 1, n) + (s.heldRate < s.terminalGrowth ? ' rise' : ' fall') +
      ' in equal steps to the ' + growth + ' in year ' + n + '.');
    var by;
    if (y.growthSource === 'first') by = [f.pct(y.growth) + ', from step 1'];
    else if (y.growthSource === 'analysts') {
      by = [f.pct(y.growth) + ', the revenue growth of year ' + y.year + ' in the inputs'];
    } else if (y.growthSource === 'held') {
      by = [f.pct(y.growth) + ', the growth of year ' + (y.year - 1) +
        ': the analysts give no growth for year ' + y.year];
    } else if (y.growthSource === 'hold') {
      by = [f.pct(y.growth) + ', the ' + hold + ' in the inputs'];
    } else {
      by = [f.pct(s.terminalGrowth) + ' + (' + f.pct(s.heldRate) + ' − ' +
        f.pct(s.terminalGrowth) + ') × (' + n + ' − ' + y.year + ') ÷ ' + s.fadeYears,
        f.pct(y.growth)];
    }
    return [
      said(words.join(' ')),
      formula('years ' + (s.holdYears + 1) + ' to ' + n + ': ' + growth + ' + (' + hold + ' − ' +
        growth + ') × (' + n + ' − year) ÷ ' + s.fadeYears),
      numbers(c.label, by)
    ];
  }

  function marginOf(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var target = c.name('margin.target');
    var at = s.convergenceYear;
    if (s.ramp === 'dollars') {
      return [
        said('The loss of the last twelve months is larger than the revenue. So the operating ' +
          'profit moves in money, in a straight line from ' + f.total(s.operatingIncome0) +
          ' to the ' + target + '’s share of the revenue of year ' + at + '.'),
        formula('operating profit = trailing operating profit + (' + target +
          ' × revenue of year ' + at + ' − trailing operating profit) × year ÷ ' + at),
        numbers(c.label, y.year > at
          ? [f.pct(s.targetMargin) + ' × ' + f.total(y.revenue) + ': year ' + y.year +
            ' is after year ' + at, f.total(y.ebit)]
          : [f.total(s.operatingIncome0) + ' + (' + f.pct(s.targetMargin) + ' × ' +
            f.total(s.years[Math.min(at, s.runway) - 1].revenue) + ' − ' +
            par(f.total(s.operatingIncome0)) + ') × ' + y.year + ' ÷ ' + at, f.total(y.ebit)]),
        formula('operating margin = operating profit ÷ revenue'),
        numbers(c.label, [par(f.total(y.ebit)) + ' ÷ ' + f.total(y.revenue), f.pct(y.margin)])
      ];
    }
    return [
      said('The margin moves in a straight line from the margin of the last twelve months, ' +
        f.pct(s.marginStart) + ', to the ' + target + ' in year ' + at + '.' +
        (at < s.runway ? ' Later years keep the ' + target + '.' : '')),
      formula('trailing margin + (' + target + ' − trailing margin) × year ÷ ' + at),
      numbers(c.label, [f.pct(s.marginStart) + ' + (' + f.pct(s.targetMargin) + ' − ' +
        par(f.pct(s.marginStart)) + ') × ' + Math.min(y.year, at) + ' ÷ ' + at, f.pct(y.margin)])
    ];
  }

  function profit(c) {
    var y = c.yr;
    var f = c.f;
    if (c.s.ramp === 'dollars') return taxed(c);
    return [
      formula('operating profit = revenue × operating margin'),
      numbers(c.label, [f.total(y.revenue) + ' × ' + par(f.pct(y.margin)), f.total(y.ebit)])
    ].concat(taxed(c));
  }

  function ownersPart(c) {
    var s = c.s;
    var f = c.f;
    return business(c).concat([
      formula('owners’ part = value of the business − ' + c.name('balance.debt') + ' − ' +
        c.name('balance.minority') + ' + ' + c.name('balance.cash')),
      numbers('Numbers', [par(f.total(s.firmValue)) + ' − ' + f.total(s.debt) + ' − ' +
        f.total(s.minority) + ' + ' + f.total(s.cash), f.total(s.equity)])
    ]);
  }

  function revenueShare(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return [
      formula('owners’ part ÷ (' + n('shares.diluted') + ' + ' + n('shares.committed') + ') + ' +
        n('value.outside')),
      numbers('Numbers', [par(f.total(s.equity)) + ' ÷ ' + count(c) + ' + ' + f.each(s.outside),
        f.each(s.valueInCurrency)])
    ].concat(inDollars(c), [refusedLine(s)]);
  }

  function revenueList(c) {
    var s2c = c.name('capital.sales_to_capital');
    var n = c.s.runway;
    return [
      step(1, 'Revenue of year 1', yearOne(c)),
      step(2, 'Revenue growth of each year', revenueGrowth(c)),
      step(3, 'Revenue of each year', revenueOf(c)),
      step(4, c.s.ramp === 'dollars' ? 'Operating profit and margin of each year'
        : 'Operating margin of each year', marginOf(c)),
      step(5, c.s.ramp === 'dollars' ? 'Tax of each year'
        : 'Operating profit and tax of each year', profit(c)),
      step(6, 'Reinvestment of each year', reinvested(c, s2c,
        'The company pays for the revenue the next year adds, at the ' + s2c + ' in the ' +
        'inputs: ' + multipleOf(c.s.salesToCapital).replace('x', '') + ' of revenue for each 1 ' +
        'of new capital.')),
      step(7, 'Free cash flow of each year, and its value today',
        flow(c, '− reinvestment', '− ' + c.f.total(c.yr.reinvestment))),
      step(8, 'Value of the years after year ' + n, afterGrowth(c)),
      step(9, 'Value of the business, and the owners’ part', ownersPart(c)),
      step(10, 'Value a share', revenueShare(c))
    ];
  }

  /* ---------------------------------------------------------------------- the Decline route */

  function declineYearOne(c) {
    var s = c.s;
    var f = c.f;
    if (!s.onTrend) return yearOne(c);
    return [
      said('The analysts give no usable revenue. Year 1 shrinks at the ' +
        c.name('decline.rate') + ' from the revenue of the last twelve months.'),
      formula('revenue of the last twelve months × (1 + ' + c.name('decline.rate') + ')'),
      numbers('Numbers', [f.total(s.revenue0) + ' × (1 + ' + par(f.pct(s.declineRate)) + ')',
        f.total(s.years[0].revenue)])
    ];
  }

  function declineGrowth(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var k = s.consensusYears;
    var rate = c.name('decline.rate');
    var words = s.onTrend ? ['Years 1 to 3 shrink at the ' + rate + '.'] : analystsYears(c, k);
    words.push(k < n
      ? 'From year ' + (k + 1) + ' the ' + rate + ', ' + f.pct(s.declineRate) +
        ', fades in equal steps to zero in year ' + n + '.'
      : 'The analysts reach year ' + n + ', so no year takes the ' + rate + '.');
    var by;
    if (y.growthSource === 'first') by = [f.pct(y.growth) + ', from step 1'];
    else if (y.growthSource === 'trend') by = [f.pct(y.growth) + ', the ' + rate];
    else if (y.growthSource === 'analysts') {
      by = [f.pct(y.growth) + (y.year <= 3
        ? ', the revenue growth of year ' + y.year + ' in the inputs'
        : ', the analysts’ growth of year ' + y.year)];
    } else if (y.growthSource === 'held') {
      by = [f.pct(y.growth) + ', the growth of year ' + (y.year - 1) +
        ': the analysts give no growth for year ' + y.year];
    } else {
      by = [f.pct(s.declineRate) + ' × (' + n + ' − ' + y.year + ') ÷ (' + n + ' − ' + k + ')',
        f.pct(y.growth)];
    }
    return [
      said(words.join(' ')),
      k < n ? formula('years ' + (k + 1) + ' to ' + n + ': ' + rate + ' × (' + n +
        ' − year) ÷ (' + n + ' − ' + k + ')') : null,
      numbers(c.label, by)
    ];
  }

  function declineProfit(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var basis = s.marginUsed === 'median'
      ? 'the median of the last ' + s.marginYears + ' fiscal years'
      : 'the margin of the last twelve months';
    return [
      said('The operating margin is the same in every year: ' + f.pct(s.margin) + ', ' + basis +
        '.'),
      formula('operating profit = revenue × operating margin'),
      numbers(c.label, [f.total(y.revenue) + ' × ' + par(f.pct(s.margin)), f.total(y.ebit)])
    ].concat(taxed(c));
  }

  function capital(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var s2c = c.name('capital.sales_to_capital');
    var prev = y.year === 1 ? s.revenue0 : s.years[y.year - 2].revenue;
    var ratio = multipleOf(s.salesToCapital);
    var falls = y.revenue < prev;
    var grows = y.revenue > prev;
    return [
      said('A year whose revenue falls needs less capital, and the company gets back ' +
        f.pct(s.recovery).replace('.0%', '%') + ' of it. A year whose revenue grows pays for ' +
        'the added revenue.'),
      formula('capital released = (revenue of the year before − revenue) ÷ ' + s2c + ' × ' +
        f.pct(s.recovery).replace('.0%', '%')),
      numbers(c.label, falls
        ? ['(' + f.total(prev) + ' − ' + f.total(y.revenue) + ') ÷ ' + ratio + ' × ' +
          f.pct(s.recovery).replace('.0%', '%'), f.total(y.release)]
        : [f.total(0) + ': the revenue of year ' + y.year + ' does not fall']),
      formula('reinvestment = (revenue − revenue of the year before) ÷ ' + s2c),
      numbers(c.label, grows
        ? ['(' + f.total(y.revenue) + ' − ' + f.total(prev) + ') ÷ ' + ratio,
          f.total(y.reinvestment)]
        : [f.total(0) + ': the revenue of year ' + y.year + ' does not grow'])
    ];
  }

  function afterFlat(c) {
    var s = c.s;
    var f = c.f;
    var n = s.runway;
    var hurdle = c.name('rate.required_return');
    var r = f.pct(s.hurdleRate);
    return [
      said('After year ' + n + ' the business neither grows nor shrinks.'),
      fullRate(c),
      formula('profit after tax of year ' + n + ' at the full tax rate ÷ ' + hurdle),
      numbers('Numbers', [f.total(s.terminalNopat) + ' ÷ ' + r, f.total(s.terminalValue)]),
      formula('value today = that value ÷ (1 + ' + hurdle + ') ^ ' + n),
      numbers('Numbers', [f.total(s.terminalValue) + ' ÷ (1 + ' + r + ') ^ ' + n,
        f.total(s.terminalToday)])
    ];
  }

  function goingConcern(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    return business(c).concat([
      formula('going-concern value a share = (value of the business − ' + n('balance.debt') +
        ' − ' + n('balance.minority') + ' + ' + n('balance.cash') + ') ÷ (' +
        n('shares.diluted') + ' + ' + n('shares.committed') + ')'),
      numbers('Numbers', ['(' + f.total(s.firmValue) + ' − ' + f.total(s.debt) + ' − ' +
        f.total(s.minority) + ' + ' + f.total(s.cash) + ') ÷ ' + count(c),
        f.each(s.goingConcern)])
    ]);
  }

  function floorOf(c) {
    var s = c.s;
    var f = c.f;
    if (s.floor === null || s.ncav === null) {
      return [said('The newest balance sheet does not give the net current assets, so no floor ' +
        'applies.')];
    }
    var verdict = s.floorApplies
      ? 'The floor is above the going-concern value, so the value takes the floor, ' +
        f.each(s.floored) + '.'
      : s.floor <= 0 ? 'The floor is not above zero, so it does not apply.'
        : 'The floor is below the going-concern value, so it does not apply.';
    return [
      said('What the owners would keep if the company sold its current assets and paid every ' +
        'liability.'),
      formula('floor a share = (current assets − total liabilities − ' +
        c.name('balance.minority') + ') ÷ shares'),
      numbers('Numbers', ['(' + (s.currentAssets == null || s.totalLiabilities == null
        ? f.total(s.ncav) : f.total(s.currentAssets) + ' − ' + f.total(s.totalLiabilities)) +
        ' − ' + f.total(s.minority) + ') ÷ ' + f.shares(s.shares), f.each(s.floor)]),
      said(verdict)
    ];
  }

  function chance(x) { return C.percent(x, x !== 0 && x < 0.01 ? 2 : 1); }

  function distress(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    var lines = [];
    if (s.pi === null) {
      lines.push(said('Fairband cannot rate the company’s debt (' + s.ratingNote +
        '), so it charges no chance of distress.'));
      return lines;
    }
    if (s.ratingNote === 'no net debt') {
      lines.push(said('The cash covers the debt, so the chance of distress is ' + chance(0) + '.'));
    } else {
      lines.push(
        formula('interest cover = revenue of the last twelve months × operating margin ÷ ' +
          'interest paid in the last twelve months'),
        numbers('Numbers', [f.total(s.revenue0) + ' × ' + par(f.pct(s.margin)) + ' ÷ ' +
          f.total(s.interest), f.times(s.coverage)]),
        said((s.ratingEbit <= 0 ? 'An operating profit that is not above zero'
          : 'A cover of ' + f.times(s.coverage)) + ' rates ' + s.rating + ': a ' + chance(s.pi) +
          ' chance of distress in ten years.'));
    }
    var part = f.pct(s.distressFraction).replace('.0%', '%');
    lines.push(
      formula('value a share in a distress sale = (' + part + ' × value of the business + ' +
        n('balance.cash') + ' − ' + n('balance.debt') + ' − ' + n('balance.minority') +
        ') ÷ shares, not below zero'),
      numbers('Numbers', ['(' + part + ' × ' + f.total(s.firmValue) + ' + ' + f.total(s.cash) +
        ' − ' + f.total(s.debt) + ' − ' + f.total(s.minority) + ') ÷ ' + f.shares(s.shares),
        f.each(s.distress)]));
    return lines;
  }

  function declineShare(c) {
    var s = c.s;
    var f = c.f;
    var outside = c.name('value.outside');
    var lines;
    if (s.pi === null) {
      lines = [
        formula('value before distress + ' + outside),
        numbers('Numbers', [f.each(s.floored) + ' + ' + f.each(s.outside),
          f.each(s.valueInCurrency)])
      ];
    } else {
      lines = [
        formula('value before distress × (1 − chance of distress) + distress-sale value × ' +
          'chance of distress + ' + outside),
        numbers('Numbers', [par(f.each(s.floored)) + ' × (1 − ' + chance(s.pi) + ') + ' +
          f.each(s.distress) + ' × ' + chance(s.pi) + ' + ' + f.each(s.outside),
          f.each(s.valueInCurrency)])
      ];
    }
    return [said('The value before distress is the going-concern value, or the floor where it ' +
      'applies: ' + f.each(s.floored) + '.')].concat(lines, inDollars(c), [refusedLine(s)]);
  }

  function declineList(c) {
    var n = c.s.runway;
    return [
      step(1, 'Revenue of year 1', declineYearOne(c)),
      step(2, 'Revenue growth of each year', declineGrowth(c)),
      step(3, 'Revenue of each year', revenueOf(c)),
      step(4, 'Operating profit and tax of each year', declineProfit(c)),
      step(5, 'Capital released and reinvested in each year', capital(c)),
      step(6, 'Free cash flow of each year, and its value today',
        flow(c, '− reinvestment + capital released', '− ' + c.f.total(c.yr.reinvestment) + ' + ' +
          c.f.total(c.yr.release))),
      step(7, 'Value of the years after year ' + n, afterFlat(c)),
      step(8, 'Value as a going concern', goingConcern(c)),
      step(9, 'The floor: net current assets', floorOf(c)),
      step(10, 'The chance of distress', distress(c)),
      step(11, 'Value a share', declineShare(c))
    ];
  }

  /* --------------------------------------------------------------------- the Start-up route */

  var NEEDS = 'Fairband gives no value for a Start-up. These steps show the revenue the company ' +
    'needs in year 10 for today’s price to equal the value of the business.';

  function pays(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    var lines = [
      formula('market cap + ' + n('balance.debt') + ' + ' + n('balance.minority') + ' − ' +
        n('balance.cash')),
      numbers('Numbers', [f.total(s.marketCap) + ' + ' + f.total(s.debt) + ' + ' +
        f.total(s.minority) + ' − ' + f.total(s.cash), f.total(s.evPrice)])
    ];
    if (s.evPrice <= 0) {
      lines.push(said('The net cash covers the price, so the price needs no revenue.'));
    }
    return lines;
  }

  function needed(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    return [
      said('Fairband searches for the revenue of year ' + n + ' at which the business is worth ' +
        'the amount of step 1. Every step below runs at that revenue. The revenue moves in a ' +
        'straight line to it from the revenue of the last twelve months, ' + f.total(s.revenue0) +
        '.'),
      numbers('Year ' + n, ['revenue needed', f.total(s.requiredRevenue)]),
      formula('trailing revenue + (revenue of year ' + n + ' − trailing revenue) × year ÷ ' + n),
      numbers(c.label, [f.total(s.revenue0) + ' + (' + f.total(s.requiredRevenue) + ' − ' +
        f.total(s.revenue0) + ') × ' + y.year + ' ÷ ' + n, f.total(y.revenue)])
    ];
  }

  function startProfit(c) {
    var s = c.s;
    var y = c.yr;
    var f = c.f;
    var n = s.runway;
    var target = c.name('margin.target');
    return [
      said('The operating profit moves in a straight line from the figure of the last twelve ' +
        'months, ' + f.total(s.operatingIncome0) + ', to the ' + target + '’s share of the ' +
        'revenue of year ' + n + '.'),
      formula('trailing operating profit + (' + target + ' × revenue of year ' + n +
        ' − trailing operating profit) × year ÷ ' + n),
      numbers(c.label, [f.total(s.operatingIncome0) + ' + (' + f.pct(s.targetMargin) + ' × ' +
        f.total(s.requiredRevenue) + ' − ' + par(f.total(s.operatingIncome0)) + ') × ' + y.year +
        ' ÷ ' + n, f.total(y.ebit)])
    ].concat(taxed(c));
  }

  function beside(c) {
    var s = c.s;
    var f = c.f;
    var n = c.name;
    var lines = [
      formula('net cash a share = (' + n('balance.cash') + ' − ' + n('balance.debt') + ' − ' +
        n('balance.minority') + ') ÷ (' + n('shares.diluted') + ' + ' + n('shares.committed') +
        ')'),
      numbers('Numbers', ['(' + f.total(s.cash) + ' − ' + f.total(s.debt) + ' − ' +
        f.total(s.minority) + ') ÷ ' + count(c), f.each(s.cashFloor)])
    ];
    if (s.burn === null) {
      lines.push(said('The company did not burn cash in the last twelve months.'));
    } else if (s.burnCoverYears !== null) {
      lines.push(said('The company burned ' + f.total(s.burn) + ' in the last twelve months. ' +
        'Its cash covers ' + C.decimal(s.burnCoverYears, 1) + ' years of that.'));
    }
    return lines;
  }

  function startList(c) {
    var s = c.s;
    var n = s.runway;
    if (s.reason !== null || !s.years.length) {
      var first = [said(NEEDS)];
      if (s.evPrice !== null) first.push(step(1, 'What the price pays for the business', pays(c)));
      first.push(said(s.reason === null ? 'The price needs no revenue.'
        : 'Fairband cannot work out the revenue the price needs: ' + s.reason + '.'));
      first.push(step(2, 'The cash beside it', beside(c)));
      return first;
    }
    return [
      said(NEEDS),
      step(1, 'What the price pays for the business', pays(c)),
      step(2, 'Revenue needed in year ' + n, needed(c)),
      step(3, 'Operating profit and tax of each year', startProfit(c)),
      step(4, 'Reinvestment of each year', reinvested(c, 'sales to capital',
        'The company pays for the revenue the next year adds, at the mature peers’ sales to ' +
        'capital: ' + multipleOf(s.salesToCapital).replace('x', '') + ' of revenue for each 1 ' +
        'of new capital.')),
      step(5, 'Free cash flow of each year, and its value today',
        flow(c, '− reinvestment', '− ' + c.f.total(c.yr.reinvestment))),
      step(6, 'Value of the years after year ' + n, afterGrowth(c)),
      step(7, 'Value of the business at that revenue', business(c).concat([
        said('This is the amount of step 1, so the search of step 2 ends at this revenue.')])),
      step(8, 'The cash beside it', beside(c))
    ];
  }

  /* ------------------------------------------------------------------ the three routes' table */

  var TABLES = {
    'revenue-growth': [['Revenue growth', 'growth', 'pct'], ['Revenue', 'revenue', 'total'],
      ['Operating margin', 'margin', 'pct'], ['Operating profit', 'ebit', 'total'],
      ['Profit after tax', 'nopat', 'total'], ['Reinvestment', 'reinvestment', 'total'],
      ['Free cash flow', 'fcff', 'total'], ['Value today', 'valueToday', 'total']],
    decline: [['Revenue growth', 'growth', 'pct'], ['Revenue', 'revenue', 'total'],
      ['Operating profit', 'ebit', 'total'], ['Profit after tax', 'nopat', 'total'],
      ['Reinvestment', 'reinvestment', 'total'], ['Capital released', 'release', 'total'],
      ['Free cash flow', 'fcff', 'total'], ['Value today', 'valueToday', 'total']],
    'start-up': [['Revenue', 'revenue', 'total'], ['Operating profit', 'ebit', 'total'],
      ['Profit after tax', 'nopat', 'total'], ['Reinvestment', 'reinvestment', 'total'],
      ['Free cash flow', 'fcff', 'total'], ['Value today', 'valueToday', 'total']]
  };

  function otherYears(c, pick) {
    var s = c.s;
    var f = c.f;
    var cols = TABLES[s.route];
    var cell = function (words) { return h('td', { className: 'figure-sm' }, words); };
    var rows = s.years.map(function (y) {
      return h.apply(null, ['tr', {
        key: y.year, className: 'is-year' + (y.year === c.y ? ' is-picked' : ''),
        onClick: function () { pick(y.year); }
      }].concat([String(y.year)].concat(cols.map(function (col) {
        return f[col[2]](y[col[1]]);
      })).map(cell)));
    });
    rows.push(
      h('tr', { key: 'after', className: 'is-terminal' },
        h('td', { className: 'caption', colSpan: cols.length - 1 }, 'After year ' + s.runway),
        cell(f.total(s.terminalValue)), cell(f.total(s.terminalToday))),
      h('tr', { key: 'sum', className: 'is-sum' },
        h('td', { className: 'caption', colSpan: cols.length },
          s.route === 'start-up' ? 'Value of the business at that revenue'
            : 'Value of the business'),
        h('td', { className: 'figure' }, f.total(s.firmValue))));
    return h('div', { className: 'app-valuation__scroll' },
      h('table', { className: 'app-valuation__years' },
        h('thead', null, h.apply(null, ['tr', null].concat(
          [['Year']].concat(cols).map(function (col) {
            return h('th', { className: 'caption' }, col[0]);
          })))),
        h('tbody', null, rows)));
  }

  /* The panel of one of the three routes. */
  function otherSteps(steps, year, open, pick, inputs) {
    var has = steps.years.length > 0;
    var at = has ? Math.min(Math.max(year, 1), steps.years.length) : 1;
    var c = {
      s: steps, y: at, yr: has ? steps.years[at - 1] : null, f: formatsOf(steps),
      name: namesOf(inputs), label: 'Year ' + at, moat: moatOf(inputs)
    };
    var lines = steps.route === 'revenue-growth' ? revenueList(c)
      : steps.route === 'decline' ? declineList(c) : startList(c);
    var list = h.apply(null, ['div', { className: 'app-valuation__list' }].concat(lines));
    var choice = !has ? null : h('select', {
      className: 'app-valuation__field app-valuation__year', value: at,
      'aria-label': 'Year of the numbers',
      onChange: function (ev) { pick(Number(ev.target.value)); }
    }, steps.years.map(function (y) {
      return h('option', { key: y.year, value: y.year }, y.year);
    }));
    var toggle = !has ? null : h('button', {
      type: 'button', className: 'caption app-valuation__link app-valuation__toggle',
      'aria-expanded': open ? 'true' : 'false',
      onClick: function () { C.valuation.open = !C.valuation.open; C.redraw(); }
    }, open ? 'Hide the years' : 'Show the years');
    return C.panel(steps.route === 'start-up' ? 'What the price needs'
      : 'How the value is calculated', toggle,
      h('div', { className: 'app-valuation__calc' },
        has ? h('p', { className: 'caption app-valuation__pick' },
          'Each formula shows the numbers of year', choice,
          open ? 'Click a year in the table to change it.' : null) : null,
        list,
        has && open ? otherYears(c, pick) : null,
        h('p', { className: 'caption app-valuation__rounded' }, ROUNDED)),
      'app-valuation__formulas');
  }

