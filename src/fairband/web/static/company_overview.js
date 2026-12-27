/* The company page's Overview tab (the company page's design, 8), loaded after company.js: two
   columns, at the left Company (8.1), the brief clamped to three lines with Show more and Show
   less over the company's eight facts; Fairband value (8.2), the one block of Fairband's own
   figures, with the basis chip in its head, the meter as the drawer draws it, the four levels
   under it and, where the company has a published report, the report's line; Quality (spec
   2026-12-27 quality rank, 11), the company's Quality rank over its five parts, each a thin bar
   whose fill and figure fade with the part's rank; and Key statistics (8.3), eight groups in
   three columns; at the right Price (8.4), the chart company_chart.js draws; Price facts (8.5),
   three groups of the trading rows and the price changes; and News (8.6), the stories with their
   count, which fills what the column leaves so the two columns end on one line (8.7). The blocks
   are built from company.js's parts and formatters (FairbandPage.companyPage) and hang on it with
   the tab's function, draw.overview, which the page draws under the tabs once the tab's answer
   and the company's detail are in. A vendor's address is a link only where it is a web address
   (safeHref, 10.6). */
(function () {
  'use strict';

  var h = React.createElement;
  var F = Fairband;
  var P = FairbandPage;
  var C = P.companyPage;

  /* The Overview (8): the grid's two columns, which end on one line (8.7). At the left Company on
     the answer's company, keyed on the company so each company's brief opens closed, Fairband
     value and Quality on the company's detail, and Key statistics on the answer, with Fairband's
     forward P/E, the company's row's or the detail's (statistics), which grows to the row where
     the right column is the taller. At the right first Price, company_chart.js's chart
     (FairbandPage.companyChart, loaded after this script and read as the tab draws) on the
     answer's prices, keyed on the company so each company's chart opens at 1Y with no day picked;
     then Price facts on the answer; then News, which fills what is left, on the answer's stories
     and the note the page sets on them where newer news did not load (company.js, newer). */
  function overview(answer, detail) {
    return h('div', { className: 'app-company__grid' },
      h('div', { className: 'app-company__col' },
        h(Company, { key: 'company ' + answer.symbol, company: answer.company }),
        value(detail),
        quality(detail),
        statistics(answer, detail)),
      h('div', { className: 'app-company__col' },
        h(P.companyChart.Chart, { key: 'price ' + answer.symbol, prices: answer.prices }),
        priceFacts(answer),
        news({ stories: answer.news.stories, note: answer.news.note || null })));
  }

  /* -------------------------------------------------------------------- links */

  /* The address the page makes a link of (10.6): `address` as given where its scheme, as a
     browser reads it, is http or https; null for any other scheme (javascript:, data:), for an
     address with none and for no address. */
  function safeHref(address) {
    if (typeof address !== 'string' || !address) return null;
    try {
      var scheme = new URL(address).protocol;
      return scheme === 'http:' || scheme === 'https:' ? address : null;
    } catch (e) {
      return null;
    }
  }

  /* ------------------------------------------------------------------ Company */

  /* The Company block (8.1), keeping whether its brief is open. */
  function Company(props) {
    var open = React.useState(false);
    return companyBlock(props.company, open[0], function () { open[1](!open[0]); });
  }

  /* The block of the answer's company `c`: the brief, clamped to three lines unless `open`, and
     Show more or Show less, which calls `toggle`; neither without a brief. Under it the eight
     facts in two lists of four: the CEO, the website, the employees and the day it listed; the
     sector, the industry, the country and the exchange. */
  function companyBlock(c, open, toggle) {
    return C.panel('Company', null, [
      c.brief ? h('p', {
        key: 'brief', className: 'body app-company__brief' + (open ? '' : ' is-clamped')
      }, c.brief) : null,
      c.brief ? h('button', {
        key: 'more', type: 'button', className: 'caption app-company__more',
        'aria-expanded': open ? 'true' : 'false', onClick: toggle
      }, open ? 'Show less' : 'Show more') : null,
      h('div', { key: 'facts', className: 'app-company__two' },
        C.kv([
          ['CEO', c.ceo || '—', true],
          ['Website', website(c.website), true],
          ['Employees', C.count(c.employees)],
          ['Listed', C.day(c.listed)]
        ]),
        C.kv([
          ['Sector', c.sector || '—', true],
          ['Industry', c.industry || '—', true],
          ['Country', c.country || '—', true],
          ['Exchange', c.exchange || '—', true]
        ]))
    ]);
  }

  /* The website: a link that opens in a new tab where it is a web address, its text without its
     scheme and a leading www.; else the address as text, or the dash without one. */
  function website(address) {
    var href = safeHref(address);
    if (!href) return address || '—';
    return h('a', {
      className: 'app-link', href: href, target: '_blank', rel: 'noopener noreferrer'
    }, href.replace(/^https?:\/\//i, '').replace(/^www\./i, ''));
  }

  /* ----------------------------------------------------------- Fairband value */

  /* The Fairband value block (8.2) of the company's detail `d`: the basis chip in its head, the
     basis of the band the meter draws (FairbandPage.bandBasis); the meter as the drawer draws it
     (FairbandPage.meter), its price in figure, and the four levels of the value it draws
     in two columns (FairbandPage.levelRows); a row with no band, its refusal's sentence in the
     meter's place where it is refused, and no levels. Then the report's line, where the company
     has a published report. */
  function value(d) {
    var rows = P.levelRows(d);
    var refusal = d.result.refusal;
    return C.panel('Fairband value', h(F.BasisChip, { basis: P.bandBasis(d) }), [
      rows ? h('div', { key: 'meter', className: 'app-company__meter' }, P.meter(d, false))
        : refusal ? h('p', { key: 'refusal', className: 'body app-refusal' }, refusal) : null,
      rows ? h('div', { key: 'levels', className: 'app-company__two' },
        C.kv(rows.slice(0, 2)), C.kv(rows.slice(2))) : null,
      rows ? P.heldPart(d, C.redraw, P.onShow.company) : null,
      d.report ? reportLine(d.result.symbol, d.report) : null
    ]);
  }

  /* The published report's line, under a rule: its stance in the Stance column's chip classes,
     faded once the window of the snapshot it rests on has expired, with a title then that says so;
     its mode and its day in the reader's time zone (full report, 11 Nov 2026); who wrote it; and
     the link to the report on the company page's Research tab (FairbandPage.researchHref, the
     Research tab's design, 7.1). */
  function reportLine(symbol, report) {
    return h('div', { key: 'report', className: 'app-company__research' },
      h('span', {
        className: 'fb-stance fb-stance--' + report.stance +
          (report.expired ? ' fb-stance--expired' : '') + ' label',
        title: report.expired ? 'The snapshot window of this report has expired' : null
      }, report.stance),
      h('p', { className: 'caption' }, report.mode + ', ' + C.day(P.localIso(report.createdAt))),
      h(F.PrincipalChip, { principal: report.principal, actor: report.actor }),
      h('a', { className: 'app-link', href: P.researchHref(symbol) }, 'Open the report'));
  }

  /* ------------------------------------------------------------------ Quality */

  /* Each part's definition by its JSON name (spec 2026-12-27 quality rank, 11), which its row's
     title and accessible name give before the part's rank. */
  var QUALITY_DEFINITIONS = {
    returns: 'Return on invested capital over ten years, and gross profit ÷ total assets over' +
      ' three years.',
    stability: 'The share of the last ten years with a return on invested capital above the' +
      ' hurdle rate, and how little that return varies from year to year.',
    cashConversion: 'Free cash flow after stock-based pay ÷ net income over ten years, counted' +
      ' up to 100%.',
    dilution: 'Change in the diluted share count over five years. A falling count ranks higher.',
    safety: 'Operating cash flow ÷ total debt over three years, ranked within the industry.'
  };

  /* The Quality block (spec 2026-12-27 quality rank, 11) of the company's detail `d`: in its head
     the note that the rank is among all companies and 100 is best. With a rank, its whole number
     (Fairband.formatRank) in the block's largest figure, at full strength, and beside it its
     lines: the share of companies it is at or above; its position in its group (position); and
     where the record has fewer than ten kept years, their count. Then a row a part, in
     Fairband.QUALITY_PARTS' order (qualityRow). With no rank, one line: the reason where the
     company has one, else "No rank yet.", for a company with no row and for one recorded after
     the last ranking, which never read it. */
  function quality(d) {
    var q = d.quality;
    var note = h('span', { className: 'caption app-company__note app-quality__note' },
      'rank among all companies, 100 is best');
    if (!q || q.rank == null) {
      return C.panel('Quality', note, h('p', { className: 'body app-quality__none' },
        q && q.reason ? 'No rank: ' + q.reason + '.' : 'No rank yet.'));
    }
    var rank = F.formatRank(q.rank);
    return C.panel('Quality', note, [
      h('div', { key: 'head', className: 'app-quality__head' },
        h('span', { className: 'figure-lg app-quality__rank' }, rank),
        h('div', { className: 'caption app-quality__lines' },
          h('div', null, 'at or above ' + rank + '% of companies'),
          q.group ? h('div', null, position(q.group)) : null,
          q.years < 10 ? h('div', null, 'short record: ' + q.years + ' years') : null)),
      q.parts ? F.QUALITY_PARTS.map(function (part) {
        return qualityRow(part, q.parts[part[0]]);
      }) : null
    ]);
  }

  /* The company's position in `group`, the group its Safety is ranked in: 3rd of 15 in
     Industrial - Distribution; among the whole population, 3rd of 1,453 companies. */
  function position(group) {
    var of = ordinal(group.position) + ' of ' + C.count(group.size);
    return group.kind === 'all' ? of + ' companies' : of + ' in ' + group.name;
  }

  /* A count as an ordinal: 1st, 2nd, 3rd, 4th, 11th, 12th, 13th, 21st, 101st. */
  function ordinal(n) {
    var tens = n % 100;
    var suffix = tens >= 11 && tens <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th';
    return C.count(n) + suffix;
  }

  /* A part's row, `part` its JSON name and its name, `rank` its rank: the name; a thin track
     whose fill is as wide as the rank's whole number; and that number. The fill and the number
     take the strength 0.15 + 0.85 × the number ÷ 100, to two decimals, and the name and the track
     keep theirs. The row's title and accessible name are the part's definition and its rank: the
     row is a group, as a generic element takes no name, and not an image, which would hide the
     name and the number inside it. */
  function qualityRow(part, rank) {
    var n = F.formatRank(rank);
    var strength = (0.15 + 0.85 * n / 100).toFixed(2);
    var words = QUALITY_DEFINITIONS[part[0]] + ' Rank ' + n + ' of 100.';
    return h('div', {
      key: part[0], className: 'app-quality__row', role: 'group', title: words, 'aria-label': words
    },
      h('span', { className: 'body app-quality__name' }, part[1]),
      h('span', { className: 'app-quality__track' },
        h('i', { className: 'app-quality__fill', style: { width: n + '%', opacity: strength } })),
      h('span', { className: 'figure app-quality__num', style: { opacity: strength } }, n));
  }

  /* ----------------------------------------------------------- Key statistics */

  /* The Key statistics block (8.3) of the overview answer, in the formats of 14.1: compact
     amounts, a money one with its currency's mark; percents to one decimal, the dividend yield
     to two; multiples with their x and the dash at 0; ratios and scores as plain numbers. Three
     stacks: Size, Margins and Returns; Valuation and Financial health; the two growth groups,
     the newest fiscal year's named by its year, and Dividends. In three columns a stack each; in
     two (index.html) the third stack's groups go under the first two, Growth beside the yearly
     rates a share and Dividends under Growth. Valuation's second row is the forward P/E (the
     founder, 2026-11-26), which FMP's stored answers do not hold: Fairband's own multiple, the
     price over the analysts' EPS of the next twelve months, the figure the screen's Forward P/E
     column and the drawer show: the company's row's where the page holds it
     (FairbandPage.shown), moved with the live price between two price refreshes, else the
     multiple of the result of `detail`, the company's detail (spec 2026-11-27 automatic
     refresh, 4.2 "One company in full"); the dash without one. The P/E before it is the vendor's,
     stored under the block's data date, and stays as stored. */
  function statistics(answer, detail) {
    var s = answer.statistics;
    var result = (detail && detail.result) || {};
    var multiples = (result.intermediates || {}).multiples || {};
    var row = P.shown(result.symbol);
    var size = s.size;
    var m = s.margins;
    var r = s.returns;
    var v = s.valuation;
    var health = s.health;
    var g = s.growth;
    var dividends = s.dividends;
    var year = g.fiscalYear == null ? 'Growth, last fiscal year' : 'Growth, fiscal ' + g.fiscalYear;
    var first = [
      C.group('Size', [
        ['Market cap', C.big(size.marketCap)],
        ['Enterprise value', C.big(size.enterpriseValue)],
        ['Shares', C.big(size.shares)],
        ['Free float', C.points(size.freeFloat)],
        ['Revenue', C.big(size.revenue)],
        ['Employees', C.count(size.employees)],
        ['Beta', C.decimal(size.beta, 2)]
      ]),
      C.group('Margins', [
        ['Gross', C.percent(m.gross)],
        ['EBITDA', C.percent(m.ebitda)],
        ['Operating', C.percent(m.operating)],
        ['Pretax', C.percent(m.pretax)],
        ['Net', C.percent(m.net)]
      ]),
      C.group('Returns', [
        ['ROE', C.percent(r.roe)],
        ['ROA', C.percent(r.roa)],
        ['ROIC', C.percent(r.roic)],
        ['ROCE', C.percent(r.roce)]
      ])
    ];
    var second = [
      C.group('Valuation', [
        ['P/E', C.multiple(v.pe)],
        ['Forward P/E', C.multiple(row ? row.peForward : multiples.pe_forward)],
        ['PEG', C.decimal(v.peg, 2)],
        ['P/B', C.multiple(v.pb)],
        ['P/S', C.multiple(v.ps)],
        ['P/FCF', C.multiple(v.pfcf)],
        ['EV/Sales', C.multiple(v.evSales)],
        ['EV/EBITDA', C.multiple(v.evEbitda)],
        ['EV/FCF', C.multiple(v.evFcf)],
        ['Earnings yield', C.percent(v.earningsYield)],
        ['FCF yield', C.percent(v.fcfYield)]
      ]),
      C.group('Financial health', [
        ['Debt to equity', C.decimal(health.debtToEquity, 2)],
        ['Net debt to EBITDA', C.decimal(health.netDebtToEbitda, 2)],
        ['Current ratio', C.decimal(health.currentRatio, 2)],
        ['Quick ratio', C.decimal(health.quickRatio, 2)],
        ['Interest cover', C.multiple(health.interestCover)],
        ['Altman Z', C.decimal(health.altmanZ, 1)],
        ['Piotroski', health.piotroski == null ? '—' : C.count(health.piotroski) + ' of 9']
      ])
    ];
    var third = [
      C.group(year, [
        ['Revenue', C.percent(g.revenue)],
        ['EBITDA', C.percent(g.ebitda)],
        ['EPS', C.percent(g.eps)],
        ['Free cash flow', C.percent(g.freeCashFlow)]
      ]),
      perShare(s.perShare),
      C.group('Dividends', [
        ['Yield', C.percent(dividends.yield, 2)],
        ['Payout', C.percent(dividends.payout)],
        ['Dividend a share', C.money(dividends.perShare)],
        ['Paid', dividends.frequency || '—', true],
        ['Last payment', C.day(dividends.lastPayment)]
      ])
    ];
    return C.panel('Key statistics',
      h('p', { className: 'caption app-company__note' },
        'trailing twelve months, unless the row says'),
      h('div', { className: 'app-company__three' },
        h('div', { className: 'app-company__stack' }, first),
        h('div', { className: 'app-company__stack' }, second),
        h('div', { className: 'app-company__stack' }, third)));
  }

  /* The yearly growth a share over three, five and ten years, a small table under its title:
     revenue, net income, cash flow and the dividend, each rate as the read gives it (14.3), in
     figure-sm, so twelve rates fit one of the block's three columns. */
  var PER_SHARE = [
    ['revenue', 'Revenue'], ['netIncome', 'Net income'], ['cashFlow', 'Cash flow'],
    ['dividend', 'Dividend']
  ];

  function perShare(rates) {
    return h('div', { key: 'per-share', className: 'app-company__group' },
      h('h3', { className: 'label app-company__grouptitle' }, 'Growth a year, per share'),
      C.table(['', '3Y', '5Y', '10Y'], PER_SHARE.map(function (row) {
        var rate = rates[row[0]];
        return [row[1], C.percent(rate.y3), C.percent(rate.y5), C.percent(rate.y10)];
      }), 'figure-sm'));
  }

  /* ------------------------------------------------------------- Price facts */

  /* The Price facts block (8.5) of the overview answer: three groups side by side, or in two
     columns (index.html) Trading beside the two price changes, one under the other. Trading, from
     the stored quote's row: the money rows to cents, the day's and the year's range from low to
     high, each over a bar whose dot stands at the price (rangeDots, on the answer's stored quote
     and the company's row the page holds; the founder, 2026-12-04), the volumes compact as bare
     counts and the next earnings date. Price change and Price change, years: each a change, a
     percent as given to one decimal with its sign, in the text's own colour (14.1). */
  function priceFacts(answer) {
    var t = answer.trading;
    var c = answer.priceChange;
    return C.panel('Price facts', null,
      h('div', { className: 'app-company__three' },
        C.group('Trading', tradingRows(t, rangeDots(answer.quote, P.shown(answer.symbol)))),
        C.group('Price change', [
          ['1 day', moved(c.d1)],
          ['5 days', moved(c.d5)],
          ['1 month', moved(c.m1)],
          ['3 months', moved(c.m3)],
          ['6 months', moved(c.m6)],
          ['Year to date', moved(c.ytd)]
        ]),
        C.group('Price change, years', [
          ['1 year', moved(c.y1)],
          ['3 years', moved(c.y3)],
          ['5 years', moved(c.y5)],
          ['10 years', moved(c.y10)]
        ])));
  }

  /* The Trading group's rows of the overview answer's `trading`, each its name and its figure
     as text, the two ranges each over its bar (ranged) where `dots`, { day, year }, gives the
     price its dot stands at (rangeDots): the list the Price facts block draws, and the drawer
     under its chart (app.js, facts), so the two show the same rows in the same words. */
  function tradingRows(t, dots) {
    var at = dots || {};
    return [
      ['Open', C.money(t.open)],
      ['Previous close', C.money(t.previousClose)],
      ['Day range', ranged(t.dayLow, t.dayHigh, at.day)],
      ['52 weeks', ranged(t.yearLow, t.yearHigh, at.year)],
      ['50-day average', C.money(t.average50)],
      ['200-day average', C.money(t.average200)],
      ['Volume', C.big(t.volume)],
      ['Average volume', C.big(t.averageVolume)],
      ['Next earnings', C.day(t.nextEarnings)]
    ];
  }

  /* A range of two money figures, low to high: $355.75 – $360.83; the dash where either end is
     missing. */
  function range(low, high) {
    var from = C.money(low);
    var to = C.money(high);
    return from === '—' || to === '—' ? '—' : from + ' – ' + to;
  }

  /* The prices the two ranges' bars stand their dots at (the founder, 2026-12-04), from
     `quote`, the answer's stored quote, whose day the ranges are of, and `row`, the company's
     row the page holds (FairbandPage.shown), live between two price refreshes, or none. The
     year's dot stands at the price the page shows: the row's, else the quote's. The day's range
     is that one day's, so its dot stands at the row's price only where that price is of the
     quote's day, and else at the quote's own: a price of another day has no place in this day's
     range. Null where there is no such price, and the range then draws no bar. */
  function rangeDots(quote, row) {
    var stored = quote && C.ok(quote.price) ? quote.price : null;
    var shown = row && C.ok(row.price) ? row.price : null;
    var sameDay = shown != null && !!quote && !!quote.day && row.priceDate === quote.day;
    return { day: sameDay ? shown : stored, year: shown != null ? shown : stored };
  }

  /* A range's figure (the founder, 2026-12-04): its two ends as text (range) over a bar whose
     dot stands at `price`, in US dollars as the ends are, by its share of the way from the low
     to the high, to a tenth of a percent. A price outside the range, a later one than the stored
     ends, stands at the bar's end. The bar says in words, on hover and to a reader who does not
     see it, the price and that share, or the side the price is outside on. The text alone where
     there is no price, an end is missing or the low is not under the high: a bar needs a width.
     Nothing moves: the dot takes its place at each draw (index.html, .app-range). */
  function ranged(low, high, price) {
    var ends = range(low, high);
    var from = low && low.value;
    var to = high && high.value;
    if (ends === '—' || !C.ok(price) || !C.ok(from) || !C.ok(to) || !(from < to)) return ends;
    var share = Math.min(1, Math.max(0, (price - from) / (to - from)));
    var words = C.money(C.dollars(price)) + ', ' + (price > to ? 'above the high'
      : price < from ? 'below the low'
        : Math.round(share * 100) + '% of the way from the low to the high');
    return h('span', { className: 'app-range' },
      h('span', { className: 'app-range__ends' }, ends),
      h('span', { className: 'app-range__bar', role: 'img', title: words, 'aria-label': words },
        h('span', { className: 'app-range__run' },
          h('span', {
            className: 'app-range__dot', style: { left: Math.round(share * 1000) / 10 + '%' }
          }))));
  }

  /* A price change, a percent as given, with its sign: +1.2%, −0.7%; none at 0.0%. */
  function moved(x) { return C.signed(C.points(x == null ? x : Math.abs(x)), x); }

  /* -------------------------------------------------------------------- News */

  /* The News block (8.6) of `newsState`, { stories, note }: the stories newest first, as the
     overview read gives them or the second read put in their place (10.5), each its day, its
     title, a link that opens in a new tab only where its address is a web address (10.6), and its
     publisher under it; the count of stories in the block's head, and after it, where `note`, the
     server's sentence why newer news did not load, is set, that sentence. The block fills what
     its column leaves and its list scrolls inside it, a region the keyboard reaches (8.7). */
  function news(newsState) {
    var stories = newsState.stories || [];
    return C.panel('News',
      h('div', { className: 'app-company__newshead' },
        h('p', { className: 'caption app-company__note' },
          stories.length + (stories.length === 1 ? ' story' : ' stories')),
        newsState.note ? h('p', { className: 'caption app-company__note' },
          'newer news did not load: ' + newsState.note) : null),
      h('ul', { className: 'app-company__news', tabIndex: 0 }, stories.map(story)),
      'app-company__panel--fill');
  }

  /* One story: its day, then its title and, where it has one, its publisher. */
  function story(s, i) {
    var href = safeHref(s.url);
    var title = s.title || '—';
    return h('li', { key: i },
      h('span', { className: 'figure-sm app-company__newsday' }, C.day(s.day)),
      h('div', null,
        href ? h('a', {
          className: 'body app-company__newstitle', href: href, target: '_blank',
          rel: 'noopener noreferrer'
        }, title) : h('span', { className: 'body app-company__newstitle' }, title),
        s.publisher ? h('p', { className: 'caption app-company__newsby' }, s.publisher) : null));
  }

  /* What the page and the tests use: the tab's function, its blocks, and the link rule. */
  C.safeHref = safeHref;
  C.Company = Company;
  C.companyBlock = companyBlock;
  C.value = value;
  C.quality = quality;
  C.statistics = statistics;
  C.priceFacts = priceFacts;
  C.tradingRows = tradingRows;
  C.rangeDots = rangeDots;
  C.news = news;
  C.draw.overview = overview;
})();
