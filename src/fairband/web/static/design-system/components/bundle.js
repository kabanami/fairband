/* @ds-bundle: {"format":4,"namespace":"Fairband","components":[{"name":"ScreenTable"},{"name":"PhaseBadge"},{"name":"BandMeter"},{"name":"ValueCell"},{"name":"ValueBridge"},{"name":"ValidityWindow"},{"name":"PrincipalChip"},{"name":"BasisChip"},{"name":"OverrideRecord"},{"name":"ReportReader"},{"name":"ProposalCard"},{"name":"ConfirmDialog"},{"name":"TaggedInput"},{"name":"Button"},{"name":"BandHistory"},{"name":"HistoryBars"},{"name":"SpreadChart"},{"name":"SensitivityGrid"}]} */
(function (global) {
  'use strict';

  var React = global.React;
  var h = React.createElement;

  function cx() {
    var out = [];
    for (var i = 0; i < arguments.length; i++) if (arguments[i]) out.push(arguments[i]);
    return out.join(' ');
  }

  /* Damodaran's six life-cycle phases, in order. */
  var PHASES = {
    1: 'Start-up', 2: 'Young growth', 3: 'High growth',
    4: 'Mature growth', 5: 'Mature stable', 6: 'Decline'
  };

  /* One chip, one question.
     PRINCIPALS sit on a write and answer who did it.
     BASIS sits on a computed number and answers which inputs went in.
     They never share a chip: the engine is the author of both the mechanical
     and the reviewed number, so a principal cannot tell them apart. */
  var PRINCIPALS = {
    owner: { word: 'Owner', note: 'Written by you' },
    agent: { word: 'Agent', note: 'Written by an agent over MCP' },
    system: { word: 'System', note: 'Written by the system' }
  };
  var BASIS = {
    mechanical: { word: 'mechanical', note: 'Computed from the system’s own inputs only' },
    // fairband: a review can hold no override, the mechanical value entered as the reviewed
    // value (method 14.6), so the note names the review and not a count of overrides.
    reviewed: { word: 'reviewed', note: 'Entered by a review, with its overrides inside, if any' }
  };
  var GLYPH_INPUT = '◆';
  var GLYPH_DERIVED = 'ƒ';

  var FRESHNESS = {
    current: { word: 'Current', mark: '' },
    aging: { word: 'Aging — past two thirds of its validity window', mark: '!' },
    expired: { word: 'Expired — past the end of its validity window', mark: '×' }
  };

  // fairband: the price against the value in five bands, in band order, keyed by the engine's
  // codes (classifier-designation spec 7.1). A fact about the price, never an action.
  var DESIGNATION = { 'well-below': 'Well below', 'below': 'Below', 'near': 'Near',
                      'above': 'Above', 'well-above': 'Well above' };

  // fairband: the agent's stance words in the order the screen sorts them (spec 2026-11-06 Tier 2,
  // 18.1): the word of the company's latest published report, never derived here from the levels.
  var AGENT_STANCES = ['buy', 'hold', 'trim', 'avoid'];

  /* ------------------------------------------------------------- formatting */

  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  /* Reader view: 3 Dec 2026. The ISO string never leaves the markup — it rides
     in the datetime attribute and the title, so sorting, diffing and grepping
     are unaffected. Parsed by hand rather than via Date, which would shift the
     day across a timezone. */
  function readable(iso) {
    if (!iso) return '—';
    var s = String(iso);
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (!m) return s;
    var day = Number(m[3]) + ' ' + MONTHS[Number(m[2]) - 1] + ' ' + m[1];
    var t = /[T ](\d{2}:\d{2})/.exec(s);
    return t ? day + ', ' + t[1] : day;
  }

  function DateText(props) {
    var iso = props.value;
    if (!iso) return h('span', { className: props.className }, '—');
    return h('time', {
      className: props.className,
      dateTime: String(iso),
      title: String(iso)
    }, readable(iso));
  }

  /* Counts are figures, so they group in threes like every other figure. */
  function fmtCount(n) {
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }

  // fairband: the portfolio's figures (spec 2026-12-09 portfolio, 10.3), grouped in threes, a
  // minus U+2212, an em dash for no figure. Whole dollars, `$36,288`; whole dollars with their
  // sign, `+$20,938`, `−$1,831`, and `$0` for anything that rounds to 0; a fraction as a
  // percentage to one decimal with its sign, `+57.7%`, `−19.9%`, and `0.0%` for anything that
  // reads 0.0; a count of shares to six decimals at most, the zeros after its last digit dropped
  // and its whole part grouped, `1,200`, `33.333333`.
  function wholeMoney(v) {
    if (v == null || isNaN(Number(v))) return '—';
    var whole = Math.round(Math.abs(Number(v)));
    return (Number(v) < 0 && whole !== 0 ? '−$' : '$') + fmtCount(whole);
  }
  function signedWholeMoney(v) {
    if (v == null || isNaN(Number(v))) return '—';
    var whole = Math.round(Math.abs(Number(v)));
    return (whole === 0 ? '$' : Number(v) > 0 ? '+$' : '−$') + fmtCount(whole);
  }
  function signedPercent(v) {
    if (v == null || isNaN(Number(v))) return '—';
    var shown = Math.abs(Number(v) * 100).toFixed(1);
    return (shown === '0.0' ? '' : Number(v) > 0 ? '+' : '−') + shown + '%';
  }
  function shareCount(v) {
    if (v == null || isNaN(Number(v))) return '—';
    var shown = Math.abs(Number(v)).toFixed(6).replace(/\.?0+$/, '');
    var parts = shown.split('.');
    return (Number(v) < 0 && shown !== '0' ? '−' : '') + fmtCount(parts[0]) +
      (parts.length > 1 ? '.' + parts[1] : '');
  }

  /* One currency, so the symbol goes in the text rather than in a caption. */
  function money(v) {
    if (v === null || v === undefined || isNaN(Number(v))) return '—';
    var n = Number(v);
    return (n < 0 ? '−$' : '$') + Math.abs(n).toFixed(2);
  }

  function signedMoney(v) {
    var n = Number(v);
    if (isNaN(n)) return '—';
    return (n > 0 ? '+$' : n < 0 ? '−$' : '$') + Math.abs(n).toFixed(2);
  }

  function pct(v, dp) { return v.toFixed(dp === undefined ? 1 : dp) + '%'; }

  // fairband: a figure's all-zero decimals taken off, $108.00 as $108 and 9.0% as 9%, a figure
  // with any other decimal kept ($12.50, 1.20x): a round figure shows no ".0" (spec 2026-12-17
  // slides view, 9). The `tidy` option of BandMeter, SpreadChart, BandHistory, MultipleHistory
  // and SensitivityGrid.
  function tidyZeros(text) { return String(text).replace(/(\d)\.0+(?!\d)/g, '$1'); }

  function markFor(freshness) {
    return FRESHNESS[freshness] && freshness !== 'current' ? FRESHNESS[freshness].mark : '';
  }

  /* ---------------------------------------------------------------- Button */

  function Button(props) {
    var p = props || {};
    var className = cx('fb-btn', 'control', 'fb-btn--' + (p.variant || 'secondary'),
      p.size === 'sm' && 'fb-btn--sm', p.className);
    // fairband: given href, the button is a link in the button's look, since a link stays a link
    // (Button.md): Company page goes to the company page by its hash, in the drawer
    // (spec 2026-11-06 Tier 2, 18.2; spec 2026-11-16 company page, 11 and 13).
    if (p.href) {
      return h('a', { className: className, href: p.href, 'aria-label': p['aria-label'] },
        p.children);
    }
    return h('button', {
      type: p.type || 'button',
      className: className,
      disabled: !!p.disabled,
      // fairband: a menu's toggle says whether its menu is open (growth-routes spec 6.3).
      'aria-expanded': p['aria-expanded'],
      // fairband: a toggle says whether it is on (spec 2026-11-06 Tier 2, 18.4).
      'aria-pressed': p['aria-pressed'],
      // fairband: a control can name itself in full, as Top ↑ is "Back to top"
      // (classifier-designation spec 8.3).
      'aria-label': p['aria-label'],
      onClick: p.onClick
    }, p.children);
  }

  /* ------------------------------------------------------------------ Mark */

  /* Three unequal bands crossed by a price marker: the cover's picture, cut to
     the fewest parts that still read at 24px. Drawn inline rather than loaded
     as an image so it follows the theme; assets/Logos/ holds the flat files for
     everything outside the app. */
  function Mark(props) {
    var p = props || {};
    var n = p.size || 24;
    var labelled = p.label !== null;
    return h('svg', {
      className: cx('fb-logo', p.tone === 'ink' && 'fb-logo--ink', p.className),
      width: n, height: n, viewBox: '0 0 32 32',
      role: labelled ? 'img' : null,
      'aria-hidden': labelled ? null : 'true',
      'aria-label': labelled ? (p.label || 'Fairband') : null
    },
      h('rect', { className: 'fb-logo__b1', x: 7, y: 4, width: 25, height: 5, rx: 1.5 }),
      h('rect', { className: 'fb-logo__b2', x: 0, y: 12, width: 32, height: 8, rx: 1.5 }),
      h('rect', { className: 'fb-logo__b3', x: 11, y: 23, width: 21, height: 5, rx: 1.5 }),
      h('rect', { className: 'fb-logo__pin', x: 18.6, y: 2, width: 2.8, height: 28, rx: 1.4 }),
      h('circle', { className: 'fb-logo__pin', cx: 20, cy: 3.6, r: 2.8 })
    );
  }

  /* ----------------------------------------------------------- RunProgress */

  /* An engine run over the whole universe. Three states and no fourth: a company
     is valued, it is waiting, or it failed. Determinate always — the engine knows
     the universe before it starts, so there is never a reason to show motion in
     place of a number. */
  function RunProgress(props) {
    var p = props || {};
    var total = Math.max(0, Number(p.total) || 0);
    if (!total) return null;

    var done = Math.max(0, Math.min(total, Number(p.done) || 0));
    var failed = Math.max(0, Math.min(total - done, Number(p.failed) || 0));
    var settled = done + failed;
    var pending = total - settled;
    var stage = p.stage || 'valuing';

    function n(v) { return h('span', { className: 'fb-run__n figure-sm' }, fmtCount(v)); }

    var failedPart = failed
      ? (p.onShowFailed
          ? h('button', {
              key: 'f', type: 'button', className: 'fb-run__failed control',
              onClick: p.onShowFailed, title: 'Show the companies that failed'
            }, n(failed), ' failed')
          : h('span', { key: 'f', className: 'fb-run__failed' }, n(failed), ' failed'))
      : null;

    var track = h('div', {
      className: 'fb-run__track',
      role: 'progressbar',
      'aria-valuemin': 0,
      'aria-valuemax': total,
      'aria-valuenow': settled,
      'aria-label': stage + ', ' + fmtCount(settled) + ' of ' + fmtCount(total)
        + (failed ? ', ' + fmtCount(failed) + ' failed' : '')
    },
      done ? h('div', {
        className: 'fb-run__seg fb-run__seg--done',
        style: { width: (done / total) * 100 + '%' }
      }) : null,
      failed ? h('div', {
        className: 'fb-run__seg fb-run__seg--failed',
        style: { width: (failed / total) * 100 + '%' }
      }) : null
    );

    /* Every count that is zero is left out rather than printed as 0. */
    var counts = [];
    if (p.compact) {
      counts.push(h('span', { key: 'o' }, n(settled), ' of ', n(total)));
    } else {
      if (done) counts.push(h('span', { key: 'd' }, n(done), ' done'));
      if (pending) counts.push(h('span', { key: 'p' }, n(pending), ' pending'));
    }
    if (failedPart) counts.push(failedPart);

    var joined = [];
    counts.forEach(function (c, i) {
      if (i) joined.push(h('span', { key: 's' + i, className: 'fb-run__sep' }, ' · '));
      joined.push(c);
    });

    return h('div', {
      className: cx('fb-run', p.compact && 'fb-run--compact', p.className)
    },
      h('span', { className: 'fb-run__stage label' }, stage.toUpperCase()),
      track,
      h('span', { className: 'fb-run__counts caption' }, joined)
    );
  }

  /* ------------------------------------------------------------- AppHeader */

  function AppHeader(props) {
    var p = props || {};
    var views = p.views || [];
    return h('header', { className: cx('fb-hdr', p.className) },
      h('span', { className: 'fb-hdr__lock' },
        h(Mark, { size: 24, label: null }),
        h('span', { className: 'fb-hdr__name' }, p.name || 'Fairband')),
      views.length ? h('nav', { className: 'fb-hdr__nav', 'aria-label': 'Views' },
        views.map(function (v) {
          var on = v.id === p.view;
          return h('button', {
            key: v.id,
            type: 'button',
            className: cx('fb-hdr__view', 'control', on && 'is-on'),
            'aria-current': on ? 'page' : null,
            onClick: p.onViewChange ? function () { p.onViewChange(v.id); } : null
          },
            h('span', null, v.label),
            v.count ? h('span', { className: 'fb-hdr__count figure-sm' }, v.count) : null
          );
        })
      ) : null,
      h('div', { className: 'fb-hdr__right' },
        p.children,
        /* A run in progress replaces the stamp: the stamp describes the last
           finished run, and saying when that was while a new one is underway
           reads as if the numbers below are current. */
        p.run
          ? h(RunProgress, {
              compact: true,
              total: p.run.total,
              done: p.run.done,
              failed: p.run.failed,
              stage: p.run.stage,
              onShowFailed: p.run.onShowFailed
            })
          : (p.engineRanAt
              ? h('span', { className: 'fb-hdr__ran caption' },
                  'engine ran ', h(DateText, { value: p.engineRanAt }))
              : null)
      )
    );
  }

  /* ------------------------------------------------------------ PhaseBadge */

  function PhaseBadge(props) {
    var p = props || {};
    // fairband: a company with no phase has no badge, only an em dash; never "1 Start-up".
    if (p.phase == null) return h('span', { className: 'fb-screen__none' }, '—');
    var n = Number(p.phase);
    var name = p.label || PHASES[n] || ('Phase ' + n);
    return h('span', {
      className: cx('fb-phase', 'fb-phase--' + n, p.size === 'sm' && 'fb-phase--sm'),
      title: 'Life-cycle phase ' + n + ' of 6 — ' + name
    },
      h('span', { className: 'fb-phase__n figure-sm' }, n),
      p.showLabel === false ? null : h('span', { className: 'fb-phase__label label' }, name)
    );
  }

  /* --------------------------------------------------------- PrincipalChip */

  function PrincipalChip(props) {
    var p = props || {};
    var key = PRINCIPALS[p.principal] ? p.principal : 'system';
    var who = PRINCIPALS[key];
    return h('span', {
      className: cx('fb-chip', 'fb-chip--principal', p.weight === 'strong' && 'fb-chip--strong',
        p.compact && 'fb-chip--compact'),
      title: who.note + (p.actor ? ' (' + p.actor + ')' : '') + (p.reason ? ' — ' + p.reason : '')
    },
      h('span', { className: 'fb-chip__glyph', 'aria-hidden': 'true' }, GLYPH_INPUT),
      h('span', { className: 'fb-chip__who figure-sm' }, who.word),
      p.actor ? h('span', { className: 'fb-chip__role figure-sm' }, p.actor) : null,
      !p.compact && p.at ? h('span', { className: 'fb-chip__at caption' },
        h(DateText, { value: p.at })) : null
    );
  }

  /* ------------------------------------------------------------- BasisChip */

  function BasisChip(props) {
    var p = props || {};
    var key = BASIS[p.basis] ? p.basis : 'mechanical';
    return h('span', {
      className: cx('fb-chip', 'fb-chip--basis', 'fb-chip--' + key, p.compact && 'fb-chip--compact'),
      title: BASIS[key].note
    },
      p.showGlyph === false ? null
        : h('span', { className: 'fb-chip__glyph', 'aria-hidden': 'true' }, GLYPH_DERIVED),
      h('span', { className: 'fb-chip__basis label' }, BASIS[key].word)
    );
  }

  /* ------------------------------------------------------------- ValueCell */

  function ValueCell(props) {
    var p = props || {};
    var basis = BASIS[p.basis] ? p.basis : 'mechanical';
    var f = FRESHNESS[p.freshness] ? p.freshness : 'current';
    var dates = [];
    if (p.asOf) dates.push(['as of', p.asOf]);
    if (p.observedAt) dates.push(['observed', p.observedAt]);
    if (p.enteredAt) dates.push(['entered', p.enteredAt]);
    return h('span', {
      className: cx('fb-value', 'fb-value--' + f, 'fb-value--' + basis,
        p.emphasis === 'strong' && 'fb-value--strong',
        p.align === 'left' && 'fb-value--left'),
      title: BASIS[basis].note + (f === 'current' ? '' : ' · ' + FRESHNESS[f].word)
    },
      h('span', { className: 'fb-value__glyph', 'aria-hidden': 'true' }, GLYPH_DERIVED),
      h('span', { className: p.emphasis === 'strong' ? 'figure-lg' : 'figure' },
        p.format === 'plain' ? p.value : money(p.value)),
      p.showBasis === false ? null
        : h('span', { className: cx('fb-value__basis label', 'fb-value__basis--' + basis) },
            BASIS[basis].word),
      f === 'current' ? null : h('span', {
        className: 'fb-mark fb-mark--' + f, title: FRESHNESS[f].word
      }, FRESHNESS[f].mark),
      dates.length && p.showDates ? h('span', { className: 'fb-value__dates caption' },
        dates.map(function (d, i) {
          return h(React.Fragment, { key: d[0] },
            i ? ' · ' : null, d[0] + ' ', h(DateText, { value: d[1] }));
        })) : null
    );
  }

  /* ----------------------------------------------------------- ValueBridge */

  /* The one place the two chip families meet: a walk from the mechanical
     number to the reviewed one, one line per override. */
  function ValueBridge(props) {
    var p = props || {};
    var overrides = p.overrides || [];
    return h('div', { className: 'fb-bridge' },
      h('table', { className: 'fb-bridge__t' },
        h('thead', null, h('tr', null,
          h('th', { className: 'label', 'aria-label': 'Glyph' }),
          h('th', { className: 'label' }, 'Line'),
          h('th', { className: 'label' }, 'Who or which'),
          h('th', { className: 'label fb-num' }, 'Value')
        )),
        h('tbody', null,
          h('tr', null,
            h('td', { className: 'fb-bridge__g fb-bridge__g--f', 'aria-hidden': 'true' }, GLYPH_DERIVED),
            // fairband: a held review keeps the mechanical value of the day it was made (spec
            // 2026-11-23 held reviewed value, 5.7), so the line says that day where it is given.
            h('td', { className: 'body' }, 'Mechanical value' +
              (p.mechanicalDay ? ' of ' + readable(String(p.mechanicalDay).slice(0, 10)) : '')),
            h('td', null, h(BasisChip, { basis: 'mechanical', showGlyph: false })),
            h('td', { className: 'fb-num figure' }, money(p.mechanical))
          ),
          overrides.map(function (o, i) {
            return h('tr', { key: o.tag + i },
              h('td', { className: 'fb-bridge__g fb-bridge__g--d', 'aria-hidden': 'true' }, GLYPH_INPUT),
              h('td', null,
                h('span', { className: 'fb-bridge__chg body' },
                  'Override — ',
                  h('code', { className: 'fb-tag figure-sm' }, o.tag), ' ',
                  h('span', { className: 'fb-bridge__from figure-sm' }, o.from),
                  ' → ',
                  h('span', { className: 'figure-sm' }, o.to)),
                o.reason ? h('span', { className: 'fb-bridge__reason body' }, o.reason)
                  : h('span', { className: 'fb-bridge__reason caption fb-bridge__noreason' },
                      'No reason given')),
              h('td', null, h(PrincipalChip, { principal: o.principal, actor: o.actor })),
              h('td', {
                className: cx('fb-num figure', Number(o.delta) >= 0
                  ? 'fb-delta--up' : 'fb-delta--down')
              }, signedMoney(o.delta))
            );
          }),
          h('tr', { className: 'fb-bridge__sum' },
            h('td', { className: 'fb-bridge__g fb-bridge__g--f', 'aria-hidden': 'true' }, GLYPH_DERIVED),
            h('td', { className: 'body' }, 'Reviewed value'),
            h('td', null, h(BasisChip, { basis: 'reviewed', showGlyph: false })),
            // fairband: under a page's one headline figure, `hero: false` sets the sum in figure,
            // its border-strong rule kept (CompanyReport's one hero; spec 2026-11-06 Tier 2, 18.4).
            h('td', { className: 'fb-num ' + (p.hero === false ? 'figure' : 'figure-lg') },
              money(p.reviewed))
          )
        )
      ),
      p.note ? h('p', { className: 'fb-bridge__note caption' }, p.note) : null
    );
  }

  /* ------------------------------------------------------------- BandMeter */

  function BandMeter(props) {
    var p = props || {};
    var low = Number(p.low), high = Number(p.high), price = Number(p.price);
    var fair = p.fairValue == null ? (low + high) / 2 : Number(p.fairValue);
    var buy = p.buyLevel == null ? null : Number(p.buyLevel);
    var trim = p.trimLevel == null ? null : Number(p.trimLevel);
    // fairband: the reviewed value, a second marker when the caller passes one (spec 2026-11-06
    // Tier 2, 18.2): on the track, in ink with the price marker's surface ring, placed as the
    // price is; the caption names it. No word is derived from it: the head's word stays the
    // caller's.
    var reviewed = p.reviewedValue == null ? null : Number(p.reviewedValue);
    // fairband: `tidy` takes the all-zero decimals off the band's two labels and the head's
    // price, $108.00 as $108 (spec 2026-12-17 slides view, 9); absent, they are as before.
    var shown = p.tidy ? function (v) { return tidyZeros(money(v)); } : money;

    // fairband: the scale comes from the value, never from the price (spec 2026-11-23 refresh
    // experience, 4.7): 0.45 to 1.55 times the fair value, widened for a level outside it or
    // within 0.10 times the value of an end, so each level keeps a tenth of the value clear of
    // either end and an outer zone keeps a width; under policy v19's levels none widens, and the
    // fair value sits in the centre of every meter. A value at or below zero has no such scale
    // and keeps the rule before this one: every point, the price and the reviewed value among
    // them, with 12% of padding.
    var levels = [low, high].concat(buy == null ? [] : [buy], trim == null ? [] : [trim]);
    var min, max;
    if (fair > 0) {
      min = Math.min(fair * 0.45, Math.min.apply(null, levels) - fair * 0.10);
      max = Math.max(fair * 1.55, Math.max.apply(null, levels) + fair * 0.10);
    } else {
      var pts = levels.concat([price, fair]);
      if (reviewed != null) pts.push(reviewed);
      var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts);
      var pad = ((hi - lo) || Math.abs(hi) || 1) * 0.12;
      min = lo - pad;
      max = hi + pad;
    }
    var at = function (v) { return ((v - min) / (max - min)) * 100; };
    // fairband: a marker beyond an end of the scale, the price's or the reviewed value's, is
    // pinned 7px in from that end; a pinned price draws a break mark on the track before it, so
    // its place does not read as true (spec 2026-11-23 refresh experience, 4.7). Its title and the
    // head keep the true price. A marker inside the scale stands where its figure lies, but never
    // nearer an end than those 7px, so a price at an end keeps its dot and its ring on the meter
    // (the look in a browser, 2026-11-24).
    var beyond = function (v) { return v > max ? 'high' : v < min ? 'low' : null; };
    var place = function (v) {
      var end = beyond(v);
      return end === 'high' ? 'calc(100% - 7px)' : end === 'low' ? '7px'
        : 'clamp(7px, ' + at(v) + '%, calc(100% - 7px))';
    };
    var pinned = beyond(price);

    // fairband: the head shows the price and its gap and no chip of the price-vs-value word, which
    // the meter neither takes nor derives: the gap says price ÷ value in words, and the zones keep
    // their colours, each marking a part of the meter (spec 2026-11-27 automatic refresh, 4.6
    // point 6).
    var toFair = fair ? (fair - price) / fair : 0;
    // fairband: the caller's gap text when it gives one, price ÷ value and the value's name in one
    // form ("0.82 × the reviewed value"), '' for none; without one the derived percentage (spec
    // 2026-11-06 Tier 2, 18.2 item 2, plan 4).
    var gap = p.gap === undefined
      ? pct(Math.abs(toFair) * 100) + (toFair >= 0 ? ' below' : ' above') + ' fair value'
      : p.gap;
    // fairband: the band's two labels sit outside their ticks, the low one ending at its tick and
    // the high one starting at its, so they cannot overlap (spec 2026-11-23 refresh experience,
    // 4.7); each keeps its near edge 8px off the price marker, at any width, and the other moves
    // on 8px past it (spec 2026-11-06 Tier 2, 18.2 item 2, plan 4: on QCOM the marker's dot
    // covered "$179.11"). The tier says where the price lies against the band, under it, in it or
    // over it; each span gives bundle.css its tick, the marker's place, its length in ch and the
    // other label's (the tier is mono).
    var side = price < low ? 'under' : price > high ? 'over' : 'in';
    var label = function (v, end, other) {
      var text = shown(v);
      return h('span', {
        className: 'fb-band__tier-label--' + end,
        style: {
          '--tick': at(v) + '%', '--price': place(price), '--len': text.length + 'ch',
          '--other': shown(other).length + 'ch'
        }
      }, text);
    };

    var holdFrom = buy == null ? 0 : at(buy);
    var holdTo = trim == null ? 100 : at(trim);
    var caption = [p.caption, reviewed == null ? null : 'reviewed ' + money(reviewed)]
      .filter(Boolean).join(' · ');

    return h('div', {
      className: 'fb-band',
      style: p.width ? { maxWidth: p.width + 'px' } : null
    },
      h('div', { className: 'fb-band__head' },
        // fairband: under a page's one headline figure, `hero: false` sets the price in figure
        // (CompanyReport's one hero; spec 2026-11-06 Tier 2, 18.4).
        h('span', { className: 'fb-band__price ' + (p.hero === false ? 'figure' : 'figure-lg') },
          shown(price)),
        gap ? h('span', { className: 'fb-band__gap caption' }, gap) : null
      ),

      /* the band's own numbers, on their own tier above the track */
      h('div', { className: 'fb-band__tier fb-band__tier--' + side + ' figure-sm' },
        label(low, 'low', high),
        label(high, 'high', low),
        /* a div, not a span: the tier's span rule centres its labels on their
           own position, which would drag the bracket half its width left */
        h('div', {
          className: 'fb-band__bracket',
          style: { left: at(low) + '%', width: (at(high) - at(low)) + '%' }
        })
      ),

      h('div', { className: 'fb-band__track' },
        // fairband: the zones keep their fills and lose the three action words; the caller
        // names the levels (classifier-designation spec 7.3).
        h('div', { className: 'fb-band__clip' },
          h('div', {
            className: 'fb-zone fb-zone--hold',
            style: { left: holdFrom + '%', width: (holdTo - holdFrom) + '%' }
          }),
          h('div', {
            className: 'fb-zone fb-zone--fair',
            style: { left: at(low) + '%', width: (at(high) - at(low)) + '%' }
          }),
          buy == null ? null : h('div', {
            className: 'fb-zone fb-zone--buy', style: { left: 0, width: at(buy) + '%' }
          }),
          trim == null ? null : h('div', {
            className: 'fb-zone fb-zone--trim', style: { left: at(trim) + '%', right: 0 }
          }),
          // fairband: the fair value's marker takes the caller's fairTitle as its title, the hover
          // of a mechanical value it stands for (spec 2026-11-19 7.5); without one it has none.
          h('div', {
            className: 'fb-band__fairmark', style: { left: at(fair) + '%' },
            title: p.fairTitle || null
          }),
          // fairband: the break mark before a pinned price, two strokes of the ground across the
          // track (spec 2026-11-23 refresh experience, 4.7).
          pinned ? h('div', { className: 'fb-band__break fb-band__break--' + pinned }) : null
        ),
        h('div', {
          // fairband: a price beyond the scale is pinned at its end (spec 2026-11-23 refresh
          // experience, 4.7).
          className: cx('fb-band__price-mark', pinned && 'fb-band__price-mark--pinned'),
          style: { left: place(price) },
          // fairband: the price alone: the meter takes no word (spec 2026-11-27 automatic refresh,
          // 4.6 point 6).
          title: 'Price ' + money(price)
        }),
        // fairband: the reviewed value's marker, under the price's (spec 2026-11-06 Tier 2, 18.2),
        // pinned as the price is (spec 2026-11-23 refresh experience, 4.7).
        reviewed == null ? null : h('div', {
          className: 'fb-band__reviewed-mark',
          style: { left: place(reviewed) },
          title: 'Reviewed value ' + money(reviewed)
        })
      ),

      p.showScale === false ? null : h('div', { className: 'fb-band__scale figure-sm' },
        buy == null ? null : h('span', { style: { left: at(buy) + '%' } },
          money(buy), h('em', { className: 'label' }, 'Buy')),
        h('span', { style: { left: at(fair) + '%' } },
          money(fair), h('em', { className: 'label' }, 'Fair value')),
        trim == null ? null : h('span', { style: { left: at(trim) + '%' } },
          money(trim), h('em', { className: 'label' }, 'Trim'))
      ),

      // fairband: the caller's caption, then "reviewed $283.00" when a reviewed value is passed
      // (spec 2026-11-06 Tier 2, 18.2); its title the caller's captionTitle, the hover of the
      // mechanical value the caption names (spec 2026-11-19 7.5); without one it has none.
      caption ? h('div', {
        className: 'fb-band__caption caption', title: p.captionTitle || null
      }, caption) : null
    );
  }

  /* -------------------------------------------------------- ValidityWindow */

  function ValidityWindow(props) {
    var p = props || {};
    var from = Date.parse(p.validFrom), until = Date.parse(p.validUntil);
    var now = Date.parse(p.today || p.enteredAt || p.validFrom);
    var span = Math.max(until - from, 1);
    var ratio = (now - from) / span;
    var pos = Math.min(Math.max(ratio, 0), 1) * 100;
    // fairband: the state as the screen's Freshness column judges it (spec 2026-11-04 8.2): on
    // whole days, each date read as its calendar day; aging once agingFraction of the window has
    // passed, the effective aging_fraction the caller passes (0.6667 by default); expired after
    // the window's last day.
    var fraction = p.agingFraction == null ? 0.6667 : p.agingFraction;
    var day = function (iso) { return Date.parse(String(iso).slice(0, 10)) / 864e5; };
    var elapsed = day(p.today || p.enteredAt || p.validFrom) - day(p.validFrom);
    var length = day(p.validUntil) - day(p.validFrom);
    var state = elapsed > length ? 'expired' : elapsed >= fraction * length ? 'aging'
      : 'current';
    var rows = [
      ['As of', p.asOf, 'the period this fact describes'],
      ['Observed', p.observedAt, 'read from its source'],
      ['Entered', p.enteredAt, 'written into Fairband']
    ];
    return h('div', { className: cx('fb-window', 'fb-window--' + state) },
      p.tag ? h('code', { className: 'fb-tag figure-sm' }, p.tag) : null,
      h('dl', { className: 'fb-window__dates' }, rows.map(function (r) {
        return h(React.Fragment, { key: r[0] },
          h('dt', { className: 'label' }, r[0]),
          h('dd', null,
            h(DateText, { className: 'figure-sm', value: r[1] }),
            h('span', { className: 'fb-window__gloss caption' }, r[2]))
        );
      })),
      h('div', { className: 'fb-window__track' },
        h('div', { className: 'fb-window__fill', style: { width: pos + '%' } }),
        h('div', { className: 'fb-window__now', style: { left: pos + '%' } })
      ),
      h('div', { className: 'fb-window__ends caption' },
        h('span', null, 'valid from ', h(DateText, { value: p.validFrom })),
        h('span', { className: cx('fb-window__until', state !== 'current' && 'is-' + state) },
          state === 'expired' ? [FRESHNESS.expired.mark + ' expired '] : null,
          state === 'aging' ? [FRESHNESS.aging.mark + ' '] : null,
          state === 'expired' ? null : 'until ',
          h(DateText, { value: p.validUntil }))
      )
    );
  }

  /* ----------------------------------------------------------- TaggedInput */

  function TaggedInput(props) {
    var p = props || {};
    var id = 'fb-' + String(p.tag || 'input').replace(/[^A-Za-z0-9_-]/g, '-');
    return h('div', { className: cx('fb-input', p.locked && 'fb-input--locked') },
      h('div', { className: 'fb-input__head' },
        h('label', { className: 'fb-input__label label', htmlFor: id }, p.label),
        h('code', { className: 'fb-tag figure-sm' }, p.tag)
      ),
      h('div', { className: 'fb-input__field' },
        h('input', {
          id: id, className: 'fb-input__control figure',
          defaultValue: p.value, readOnly: !!p.locked,
          inputMode: 'decimal', onChange: p.onChange
        }),
        p.unit ? h('span', { className: 'fb-input__unit caption' }, p.unit) : null
      ),
      h('div', { className: 'fb-input__foot' },
        h(PrincipalChip, { principal: p.principal || 'owner', actor: p.actor, compact: true }),
        p.reason
          ? h('p', { className: 'fb-input__reason body' }, p.reason)
          : h('p', { className: 'fb-input__reason fb-input__reason--missing caption' },
              'A reason is required before this change is saved.')
      )
    );
  }

  /* ======================================================= the three records
     An agent never writes a value. It writes three kinds of record, and each
     has its own lifecycle:
       OverrideRecord — one tagged input, applied at once by the server.
       ReportReader   — prose with cited numbers, published or rejected whole.
       ProposalCard   — a trade, policy change or thesis revision, held for
                        the Owner. The only record with a confirm. */

  var OVERRIDE_STATES = {
    'applied': { word: 'applied', tone: 'applied' },
    'refused-locked': { word: 'refused · locked input', tone: 'refused' },
    'refused-evidence': { word: 'refused · needs extra evidence', tone: 'refused' },
    'refused-unit': { word: 'refused · unit or range', tone: 'refused' },
    'refused-not-input': { word: 'refused · a value, not an input', tone: 'refused' },
    'conflict-stale': { word: 'conflict · stale revision', tone: 'stale' },
    // fairband: the store's two other states (spec 2026-11-06 Tier 2, 18.3): an input the row's
    // route does not read, refused; an override dropped, no longer inside the value, in a tone of
    // its own, since it is neither refused nor stale. Neither is drawn as applied.
    'refused-route': { word: 'refused · not on the route', tone: 'refused' },
    'dropped': { word: 'dropped', tone: 'dropped' }
  };

  var LIFETIMES = {
    lasting: { word: 'lasting', gloss: 'stays until you ask for an updated valuation' },
    'period-tied': { word: 'period-tied', gloss: 'ends with its period' }
  };

  function RecordState(props) {
    var tone = props.tone || 'applied';
    return h('span', { className: cx('fb-rec__state', 'fb-rec__state--' + tone, 'label') },
      props.children);
  }

  function Evidence(props) {
    var items = props.items || [];
    if (!items.length) return null;
    return h('span', { className: 'fb-ev body' }, items.map(function (e, i) {
      return h(React.Fragment, { key: (e.ref || '') + i },
        i ? ' · ' : null,
        e.kind || 'evidence', ' ',
        h('code', { className: 'fb-ev__ref figure-sm' }, e.ref),
        e.note ? h('span', { className: 'fb-ev__note' }, ' — ' + e.note) : null
      );
    }));
  }

  function Payload(props) {
    var rows = Array.isArray(props.payload)
      ? props.payload
      : Object.keys(props.payload || {}).map(function (k) { return [k, props.payload[k]]; });
    return h('div', { className: cx('fb-payload', props.muted && 'is-muted') },
      h('dl', { className: 'figure-sm' }, rows.map(function (r) {
        return h(React.Fragment, { key: r[0] },
          h('dt', null, r[0]),
          h('dd', null, String(r[1])));
      }))
    );
  }

  /* --------------------------------------------------------- OverrideRecord */

  function OverrideRecord(props) {
    var p = props || {};
    var key = OVERRIDE_STATES[p.state] ? p.state : 'applied';
    var st = OVERRIDE_STATES[key];
    var applied = key === 'applied';
    var life = LIFETIMES[p.lifetime] || LIFETIMES.lasting;

    return h('article', { className: cx('fb-rec', 'fb-rec--' + st.tone) },
      h('header', { className: 'fb-rec__head' },
        h(PrincipalChip, { principal: p.principal || 'agent', actor: p.actor }),
        h('span', { className: 'fb-rec__kind label' }, 'Override'),
        h(RecordState, { tone: st.tone }, st.word),
        p.revisionFrom || p.revisionTo ? h('span', { className: 'fb-rec__rev figure-sm' },
          'review ', p.revisionFrom, p.revisionTo ? ' → ' + p.revisionTo : null) : null
      ),
      h('div', { className: 'fb-rec__body' },
        h('div', { className: 'fb-rec__chg' },
          h('code', { className: 'fb-tag figure-sm' }, p.tag),
          h('span', { className: 'fb-rec__from figure' }, p.from),
          h('span', { className: 'fb-rec__arrow', 'aria-hidden': 'true' }, '→'),
          h('span', { className: 'figure' }, p.to)
        ),
        applied
          ? h('dl', { className: 'fb-rec__f' },
              h('dt', { className: 'label' }, 'Lifetime'),
              h('dd', { className: 'body' }, life.word,
                p.period ? h('span', { className: 'fb-rec__period figure-sm' }, ' · ' + p.period) : null,
                h('span', { className: 'fb-rec__gloss caption' }, ' — ' + life.gloss)),
              h('dt', { className: 'label' }, 'Reason'),
              h('dd', { className: 'body' }, p.reason),
              p.evidence && p.evidence.length ? h('dt', { className: 'label' }, 'Evidence') : null,
              p.evidence && p.evidence.length
                ? h('dd', null, h(Evidence, { items: p.evidence })) : null,
              h('dt', { className: 'label' }, 'Result'),
              // fairband: an applied override with no effect to show, outside a valued review,
              // reads the caller's sentence instead of an empty figure
              // (spec 2026-11-06 Tier 2, 18.3).
              p.effect == null && p.resultNote
                ? h('dd', { className: 'caption fb-rec__gloss' }, p.resultNote)
                : h('dd', { className: 'body' },
                    h('b', { className: 'fb-rec__effect' }, signedMoney(p.effect)), ' per share',
                    p.reviewed != null ? h(React.Fragment, null, ' · reviewed ',
                      h('span', { className: 'figure-sm' }, money(p.reviewed))) : null,
                    p.validUntil ? h('span', { className: 'fb-rec__gloss caption' },
                      ' · valid to ', h(DateText, { value: p.validUntil })) : null)
            )
          : h('p', { className: 'fb-rec__msg body' }, p.message)
      )
    );
  }

  /* ------------------------------------------------------------ ReportReader */

  /* `ref` is reserved in React and never reaches a function component, so the
     citation's reference travels as `source`. */
  function Cite(props) {
    return h('span', {
      className: 'fb-cite figure-sm',
      title: 'traces to ' + props.source
    }, props.children);
  }

  // fairband: a key's own entry in a plain map, so a cite's ref never reads an Object method as
  // its footnote number (spec 2026-11-06 Tier 2, 13.1).
  function own(map, key) {
    return Object.prototype.hasOwnProperty.call(map, key) ? map[key] : null;
  }

  // fairband: a cite as the reader shows it: its dotted underline and its ref in the title, then
  // its footnote number as a superscript, [n], from the caller's footnotes (ref → n); a ref the
  // map lacks has none (spec 2026-11-06 Tier 2, 13.1 and 18.4).
  function cited(part, footnotes, key, inCell) {
    var n = own(footnotes, String(part.ref).trim());
    // fairband: in a table's cell, `inCell`, a cite and its number sit in one span, which the
    // stylesheet does not let wrap, so the number never starts a line of its own; elsewhere, or
    // without a number, they are drawn as before and wrap as text does (spec 2026-11-15 9).
    var pair = inCell && n != null;
    return h(pair ? 'span' : React.Fragment,
      pair ? { className: 'fb-cite__pair', key: key } : { key: key },
      h(Cite, { source: part.ref }, part.cite),
      n == null ? null : h('sup', { className: 'fb-cite__n' }, '[' + n + ']'));
  }

  // fairband: a run of pieces, plain text and cites, that holds nothing but white space
  // (spec 2026-11-06 Tier 2, 13.1).
  function blankPieces(pieces) {
    return pieces.every(function (piece) { return typeof piece === 'string' && !piece.trim(); });
  }

  // fairband: a run of pieces without the white space at its two ends
  // (spec 2026-11-06 Tier 2, 13.1).
  function trimPieces(pieces) {
    var out = pieces.slice();
    while (out.length && typeof out[0] === 'string' && !out[0].trim()) out.shift();
    while (out.length && typeof out[out.length - 1] === 'string' && !out[out.length - 1].trim()) {
      out.pop();
    }
    if (typeof out[0] === 'string') out[0] = out[0].replace(/^\s+/, '');
    if (typeof out[out.length - 1] === 'string') {
      out[out.length - 1] = out[out.length - 1].replace(/\s+$/, '');
    }
    return out;
  }

  // fairband: a block's pieces as nodes, the cites inline: a `**` opens or closes bold across the
  // pieces, so a bold run may hold a cite; an unpaired `**`, the last of an odd count, and a lone
  // `*` stay text (spec 2026-11-06 Tier 2, 13.1). `inCell` says the pieces are a table's cell,
  // where a cite keeps its number (spec 2026-11-15 9).
  function inlineNodes(pieces, footnotes, inCell) {
    var marks = 0;
    pieces.forEach(function (piece) {
      if (typeof piece === 'string') marks += piece.split('**').length - 1;
    });
    var paired = marks - marks % 2;
    var out = [];
    var bold = null;
    var key = 0;
    function put(node) { (bold || out).push(node); }
    pieces.forEach(function (piece) {
      if (typeof piece !== 'string') { put(cited(piece, footnotes, 'c' + key++, inCell)); return; }
      piece.split('**').forEach(function (text, i) {
        if (i && paired) {
          paired -= 1;
          if (!bold) bold = [];
          else { out.push(h('strong', { key: 'b' + key++ }, bold)); bold = null; }
        } else if (i) put('**');
        if (text) put(text);
      });
    });
    return out;
  }

  // fairband: a table row's cells, split at each `|` of the plain text, a cite staying in its
  // cell; the white space before the opening `|` and the empty cell after a closing `|` are no
  // cells (spec 2026-11-06 Tier 2, 13.1).
  function tableCells(line) {
    var cells = [[]];
    line.forEach(function (piece) {
      if (typeof piece !== 'string') { cells[cells.length - 1].push(piece); return; }
      piece.split('|').forEach(function (text, i) {
        if (i) cells.push([]);
        if (text) cells[cells.length - 1].push(text);
      });
    });
    cells.shift();
    if (cells.length > 1 && blankPieces(cells[cells.length - 1])) cells.pop();
    return cells.map(trimPieces);
  }

  // fairband: the section's text as blocks, the shape the agent wrote
  // (spec 2026-11-06 Tier 2, 13.1 and 18.4). The parts are read as lines, a plain part split at
  // each line break and a cite inline in its line. A blank line closes a block. A line that opens
  // with `- ` or `• ` is a bullet, and one that opens with a number of one or two digits and `. `
  // or `) ` a numbered item, its list starting at the first item's number. A line whose first
  // character, after white space, is `|` and that holds a second `|` is a table row; a row of `-`
  // and `:` cells is the separator, which makes the rows above it the header and shows nowhere.
  // Any other line joins the paragraph with a space. In any block `**` sets bold and a cite keeps
  // its mark and its [n].
  // fairband: the reading and the drawing are two steps, which a page that lays a section's blocks
  // out itself calls as `reportText.read` and `reportText.draw` (spec 2026-11-17 research tab, 9).
  // A block is { kind: 'p' | 'ul' | 'ol' | 'table', items, head?, start? }: a paragraph's items are
  // its lines; a list's its items, a numbered list's from `start`; a table's its rows of cells,
  // under its `head` rows. A line, an item and a cell are each a list of pieces, a text or a cite.
  function readBlocks(parts) {
    var lines = [[]];
    (parts || []).forEach(function (part) {
      if (part && typeof part === 'object') { lines[lines.length - 1].push(part); return; }
      if (typeof part !== 'string') return;
      part.split(/\r?\n/).forEach(function (text, i) {
        if (i) lines.push([]);
        var line = lines[lines.length - 1];
        if (!text) return;
        if (typeof line[line.length - 1] === 'string') line[line.length - 1] += text;
        else line.push(text);
      });
    });

    var found = [];
    var block = null;
    function open(kind, extra) {
      if (block && block.kind === kind) return;
      if (block) found.push(block);
      block = Object.assign({ kind: kind, items: [] }, extra);
    }
    lines.forEach(function (line) {
      var head = typeof line[0] === 'string' ? line[0] : '';
      var bars = line.reduce(function (n, piece) {
        return typeof piece === 'string' ? n + piece.split('|').length - 1 : n;
      }, 0);
      var mark;
      if (blankPieces(line)) {
        if (block) found.push(block);
        block = null;
      } else if (/^\s*\|/.test(head) && bars >= 2) {
        open('table', { head: [] });
        var cells = tableCells(line);
        var separator = cells.every(function (cell) {
          return cell.length === 1 && typeof cell[0] === 'string' && /^:?-+:?$/.test(cell[0]);
        });
        if (!separator) block.items.push(cells);
        else if (!block.head.length) { block.head = block.items; block.items = []; }
      } else if ((mark = /^\s*[-•]\s/.exec(head))) {
        open('ul');
        block.items.push([head.slice(mark[0].length)].concat(line.slice(1)));
      } else if ((mark = /^\s*(\d{1,2})[.)]\s/.exec(head))) {
        open('ol', { start: Number(mark[1]) });
        block.items.push([head.slice(mark[0].length)].concat(line.slice(1)));
      } else {
        open('p');
        block.items.push(line);
      }
    });
    if (block) found.push(block);
    return found;
  }

  // fairband: one block's element under `key`, the cites numbered from the caller's footnotes
  // (ref → n): a paragraph's lines joined with a space, a list's items, a table in its scroller
  // (spec 2026-11-17 research tab, 9).
  function drawBlock(b, footnotes, key) {
    function row(cells, cell, i) {
      return h('tr', { key: i }, cells.map(function (pieces, j) {
        return h(cell, { key: j, className: cell === 'th' ? 'label' : 'body' },
          // fairband: a table's cell keeps a cite with its number (spec 2026-11-15 9)
          inlineNodes(pieces, footnotes, true));
      }));
    }
    if (b.kind === 'p') {
      var pieces = [];
      b.items.forEach(function (line, i) {
        pieces = pieces.concat(i ? [' '] : [], trimPieces(line));
      });
      return h('p', { className: 'fb-report__prose body', key: key },
        inlineNodes(pieces, footnotes));
    }
    if (b.kind === 'table') {
      return h('div', { className: 'fb-report__scroll', key: key },
        h('table', { className: 'fb-report__table' },
          b.head.length ? h('thead', null, b.head.map(function (cells, i) {
            return row(cells, 'th', i);
          })) : null,
          h('tbody', null, b.items.map(function (cells, i) { return row(cells, 'td', i); }))));
    }
    return h(b.kind, { className: 'fb-report__list body', start: b.start, key: key },
      b.items.map(function (item, i) {
        return h('li', { key: i }, inlineNodes(trimPieces(item), footnotes));
      }));
  }

  // fairband: a section's text as the reader draws it, the blocks read and each drawn under its
  // index (spec 2026-11-17 research tab, 9).
  function blocks(parts, footnotes) {
    return readBlocks(parts).map(function (b, k) { return drawBlock(b, footnotes, k); });
  }

  function ReportReader(props) {
    var p = props || {};
    var rejected = p.state === 'rejected';
    var cites = p.cites || {};
    var findings = p.findings || [];
    // fairband: a cited number keeps its dotted underline and its ref in the title, and is
    // followed by its footnote number as a superscript, [n], from the caller's footnotes (ref → n),
    // which number the report's references; a ref the map lacks has none
    // (spec 2026-11-06 Tier 2, 13.1 and 18.4).
    var footnotes = p.footnotes || {};
    // fairband: the charts the caller draws for a section, by its heading, sit under the heading
    // and above the section's sentences (spec 2026-11-06 Tier 2, 18.4).
    var charts = p.charts || {};

    return h('article', { className: cx('fb-rec', 'fb-report', rejected ? 'fb-rec--refused' : 'fb-rec--applied') },
      h('header', { className: 'fb-rec__head' },
        h('span', { className: 'fb-rec__kind label' }, 'Report'),
        h('span', { className: 'fb-rec__mode label' }, p.mode || 'valuation review'),
        h(RecordState, { tone: rejected ? 'refused' : 'applied' },
          rejected ? 'rejected' : 'published'),
        h('span', { className: 'fb-rec__rev figure-sm' },
          rejected ? findings.length + (findings.length === 1 ? ' finding' : ' findings') : p.revision)
      ),
      h('div', { className: 'fb-rec__body' },
        rejected
          ? h(React.Fragment, null,
              h('p', { className: 'fb-report__unchanged caption' },
                'The published report is unchanged. A rejected submission never replaces it.'),
              h('table', { className: 'fb-report__findings' },
                h('thead', null, h('tr', null,
                  h('th', { className: 'label' }, 'Where'),
                  h('th', { className: 'label' }, 'What failed'))),
                h('tbody', null, findings.map(function (f, i) {
                  return h('tr', { key: i },
                    h('td', { className: 'fb-report__where figure-sm' }, f.where),
                    h('td', null,
                      h('span', { className: 'fb-report__what body' }, f.what),
                      f.detail ? h('span', { className: 'fb-report__detail caption' },
                        ' — ' + f.detail) : null));
                }))
              ))
          : h(React.Fragment, null,
              // fairband: the cites line only when the caller passes cites, as the report page
              // did (spec 2026-11-06 Tier 2, 18.2 and 18.4); a reader without them draws none.
              p.cites ? h('p', { className: 'fb-report__cites caption' },
                // fairband: the line under the title says what the report rests on in the reader's
                // words, each date a DateText and no record's id, which Appendix A names: the
                // data's date; "priced that day" where the price's is the same day, else the
                // price's date, nothing without one; the end of the validity window, nothing
                // without one; the full report a valuation review reuses (spec 2026-11-15 7).
                'On the data of ', h(DateText, { value: cites.dataDate }),
                cites.priceDate == null ? null
                  : cites.priceDate === cites.dataDate ? ' · priced that day'
                  : h(React.Fragment, null, ' · priced ', h(DateText, { value: cites.priceDate })),
                cites.validUntil == null ? null : h(React.Fragment, null, ' · valid until ',
                  h(DateText, { value: cites.validUntil })),
                cites.reusesFullReportOf ? h(React.Fragment, null, ' · reuses the full report of ',
                  h(DateText, { value: cites.reusesFullReportOf })) : null) : null,
              (p.sections || []).map(function (s, i) {
                return h('section', { key: i, className: 'fb-report__section' },
                  s.heading ? h('h4', { className: 'heading' }, s.heading) : null,
                  own(charts, String(s.heading || '').trim()),
                  blocks(s.parts, footnotes)
                );
              }),
              p.appendixes === false ? null : h('p', { className: 'fb-report__appx caption' },
                'Appendix A the audit · Appendix B the glossary')
            )
      )
    );
  }

  /* ------------------------------------------------------------ ProposalCard */

  var PROPOSAL_TONES = {
    pending: 'pending', stale: 'stale', confirmed: 'applied', rejected: 'refused'
  };

  function ProposalCard(props) {
    var p = props || {};
    var state = PROPOSAL_TONES[p.state] ? p.state : 'pending';
    var tone = PROPOSAL_TONES[state];

    return h('article', { className: cx('fb-rec', 'fb-rec--' + tone) },
      h('header', { className: 'fb-rec__head' },
        state === 'pending' || state === 'stale'
          ? h(PrincipalChip, { principal: p.principal || 'agent', actor: p.actor }) : null,
        h('span', { className: 'fb-rec__kind label' }, 'Proposal · ' + (p.kind || 'trade')),
        h(RecordState, { tone: tone }, state)
      ),
      h('div', { className: 'fb-rec__body' },
        state === 'confirmed' ? h(React.Fragment, null,
          h('p', { className: 'body fb-rec__outcome' },
            'Confirmed by ', (p.by || 'Owner'),
            p.record ? h(React.Fragment, null, ' · resulting record ',
              h('span', { className: 'fb-rec__link figure-sm' }, p.record)) : null),
          h('p', { className: 'fb-rec__gloss caption' },
            h(DateText, { value: p.at }), ' · confirming again returns this same outcome')
        ) : null,

        state === 'rejected' ? h(React.Fragment, null,
          h('p', { className: 'body fb-rec__outcome' }, '“' + (p.rejectionReason || '') + '”'),
          h('p', { className: 'fb-rec__gloss caption' },
            'Rejected by ', (p.by || 'Owner'), ' · ', h(DateText, { value: p.at }))
        ) : null,

        state === 'stale' ? h('p', { className: 'fb-rec__msg body' },
          'The target moved to review ',
          h('span', { className: 'figure-sm' }, p.currentRevision),
          '. This proposal cannot be confirmed; the agent must propose again against the current revision.'
        ) : null,

        state === 'pending' ? h('dl', { className: 'fb-rec__f' },
          h('dt', { className: 'label' }, 'Reason'),
          h('dd', { className: 'body' }, p.reason),
          p.evidence && p.evidence.length ? h('dt', { className: 'label' }, 'Evidence') : null,
          p.evidence && p.evidence.length ? h('dd', null, h(Evidence, { items: p.evidence })) : null
        ) : null,

        p.payload ? h('div', { className: 'fb-rec__pay' },
          state === 'pending' ? h('span', { className: 'fb-rec__paylab label' },
            'Exact payload, as the server will apply it') : null,
          h(Payload, { payload: p.payload, muted: state !== 'pending' })
        ) : null,

        state === 'pending' || state === 'stale' ? h('p', { className: 'fb-rec__gloss caption' },
          'target · review ', h('span', { className: 'figure-sm' }, p.targetRevision),
          p.at ? h(React.Fragment, null, ' · proposed ', h(DateText, { value: p.at })) : null
        ) : null,

        state === 'pending' ? h('div', { className: 'fb-rec__foot' },
          h(Button, { variant: 'primary', size: 'sm', onClick: p.onConfirm }, 'Confirm…'),
          h(Button, { variant: 'danger', size: 'sm', onClick: p.onReject }, 'Reject with a reason')
        ) : null
      )
    );
  }

  /* ----------------------------------------------------------- ConfirmDialog */

  function ConfirmDialog(props) {
    var p = props || {};
    var state = p.state || 'open';
    var stale = state === 'stale';
    // fairband: without targetRevision there is no revision line, and without onReject no Reject;
    // confirmVariant styles Confirm, 'primary' or 'danger', so a delete's one affirmative button
    // is the danger one (spec 2026-11-04 9.6).
    return h('div', { className: cx('fb-dlg', 'fb-dlg--' + state), role: 'dialog', 'aria-modal': 'true' },
      h('h4', { className: 'fb-dlg__title title' }, p.title || 'Confirm this change'),
      // fairband: note replaces the sentence under the title, for a write the reader can undo, as a
      // setting is by Reset; without it the sentence stays (spec 2026-11-04 8.5).
      h('p', { className: 'fb-dlg__warn-note caption' }, p.note == null ? 'This cannot be undone.' : p.note),
      p.payload ? h(Payload, { payload: p.payload, muted: stale }) : null,
      stale
        ? h('p', { className: 'fb-dlg__stale body' },
            'The target changed while this was open. Reload to see the current revision; this '
            + 'confirmation no longer binds to anything.')
        : p.targetRevision == null ? null : h('p', { className: 'fb-rec__gloss caption' },
            'target · review ', h('span', { className: 'figure-sm' }, p.targetRevision)),
      h('div', { className: 'fb-dlg__foot' },
        h(Button, {
          variant: p.confirmVariant === 'danger' ? 'danger' : 'primary', size: 'sm',
          disabled: stale || state === 'confirming' || state === 'done',
          onClick: p.onConfirm
        }, state === 'confirming' ? 'Confirming…' : 'Confirm'),
        stale
          ? h(Button, { size: 'sm', onClick: p.onReload }, 'Reload')
          : p.onReject ? h(Button, { variant: 'danger', size: 'sm', onClick: p.onReject }, 'Reject')
            : null,
        h(Button, { variant: 'quiet', size: 'sm', onClick: p.onCancel }, 'Cancel')
      )
    );
  }

  /* ------------------------------------------------------- screen filters */

  /* Cap size is derived — price x shares, recomputed with everything else — so a
     company moves between these on its own. The floor is the universe's floor,
     not a bucket boundary. */
  var CAPS = [
    { id: 'mega',  word: 'Mega',  note: '$200B and above' },
    { id: 'large', word: 'Large', note: '$10B to $200B' },
    { id: 'mid',   word: 'Mid',   note: '$2B to $10B' },
    { id: 'small', word: 'Small', note: 'below $2B, down to the size floor' }
  ];

  // fairband: the Quality filter's five bands, best first (B-484; the founder, 2026-12-30). A
  // band is one segment of the Quality column's bar: its id is the count of segments a rank
  // fills (qualitySegments), and its word the whole numbers that fill that count, so the rows a
  // band keeps are the rows whose bar ends on that segment.
  var QUALITY_BANDS = [
    { id: 5, word: '81–100' },
    { id: 4, word: '61–80' },
    { id: 3, word: '41–60' },
    { id: 2, word: '21–40' },
    { id: 1, word: '0–20' }
  ];

  /* The eleven GICS sectors, in GICS order. A sector is a fact about the company,
     not a judgement, so it gets no colour: eleven hues would be a categorical
     palette, and Fairband does not have one. */
  var SECTORS = [
    'Communication Services', 'Consumer Discretionary', 'Consumer Staples',
    'Energy', 'Financials', 'Health Care', 'Industrials',
    'Information Technology', 'Materials', 'Real Estate', 'Utilities'
  ];

  // fairband: the price-vs-value words lead the groups (classifier-designation spec 7.3); the page
  // filters on the row's own word.
  // fairband: the watchlist group, list ids, follows the sector (spec 2026-11-04 9.4). The clean
  // flag has gone with the Flags and the Warnings columns (spec 2026-11-19 7.5).
  // fairband: the agent's stance group follows the designation; the reviewed flag's menu row reads
  // "Has a review" (spec 2026-11-06 Tier 2, 18.1).
  // fairband: the industry group, the names of the level under the sector, follows the sector
  // (B-32; the founder, 2026-11-22).
  // fairband: the quality group, the bands' ids, follows the phase, as the Quality column follows
  // Phase's (B-484).
  var FILTER_GROUPS = ['designation', 'stance', 'phase', 'quality', 'cap', 'sector', 'industry',
                       'watchlist'];
  var FILTER_FLAGS = ['reviewedOnly', 'hideExpired'];
  var FLAG_WORDS = { reviewedOnly: 'Reviewed only', hideExpired: 'Hide expired' };
  var FLAG_ROWS = { reviewedOnly: 'Has a review' };

  var EMPTY_FILTERS = { designation: [], stance: [], phase: [], quality: [], cap: [],
                        sector: [], industry: [],
                        watchlist: [], reviewedOnly: false, hideExpired: false };

  function listOf(f, key) { return (f && f[key]) || []; }

  function capWord(id) {
    for (var i = 0; i < CAPS.length; i++) if (CAPS[i].id === id) return CAPS[i].word;
    return id;
  }

  /* Phases read as a run where they are one: 4, 5, 6 is "Phase 4-6". */
  function phaseWord(list) {
    var ns = list.slice().sort(function (a, b) { return a - b; });
    if (ns.length === 1) return 'Phase ' + ns[0];
    var run = true;
    for (var i = 1; i < ns.length; i++) if (ns[i] !== ns[i - 1] + 1) run = false;
    if (run) return 'Phase ' + ns[0] + '–' + ns[ns.length - 1];
    if (ns.length <= 3) return 'Phase ' + ns.join(', ');
    return ns.length + ' phases';
  }

  // fairband: the Quality chip's word (B-484). Bands that touch read as one range of whole
  // numbers, "Quality 61–100", and one band is such a range; two bands apart read both, best
  // first, "Quality 81–100 + 41–60"; more read by their count.
  function qualityWord(list) {
    var words = QUALITY_BANDS
      .filter(function (b) { return list.indexOf(b.id) !== -1; })
      .map(function (b) { return b.word; });
    var ids = list.slice().sort(function (a, b) { return b - a; });
    var run = true;
    for (var i = 1; i < ids.length; i++) if (ids[i] !== ids[i - 1] - 1) run = false;
    if (run) {
      return 'Quality ' + words[words.length - 1].split('–')[0] + '–' + words[0].split('–')[1];
    }
    if (words.length === 2) return 'Quality ' + words.join(' + ');
    return words.length + ' Quality bands';
  }

  /* One chip per group, so the bar says what is on without growing with it. */
  // fairband: `lists` are the watchlists, [{ id, name }], whose names the watchlist chip reads.
  function summarise(f, lists) {
    var out = [];
    if (!f) return out;
    // fairband: "Price vs value: Below + Near", the chosen words in band order.
    if (listOf(f, 'designation').length) {
      out.push({ key: 'designation', word: 'Price vs value: ' + Object.keys(DESIGNATION)
        .filter(function (k) { return f.designation.indexOf(k) !== -1; })
        .map(function (k) { return DESIGNATION[k]; }).join(' + ') });
    }
    // fairband: "Stance: buy + hold", the chosen words in the screen's order (spec 2026-11-06
    // Tier 2, 18.1).
    if (listOf(f, 'stance').length) {
      out.push({ key: 'stance', word: 'Stance: ' + AGENT_STANCES
        .filter(function (k) { return f.stance.indexOf(k) !== -1; }).join(' + ') });
    }
    if (listOf(f, 'phase').length) out.push({ key: 'phase', word: phaseWord(f.phase) });
    // fairband: the Quality chip follows the phase's (B-484).
    if (listOf(f, 'quality').length) out.push({ key: 'quality', word: qualityWord(f.quality) });
    if (listOf(f, 'cap').length) {
      out.push({ key: 'cap', word: f.cap.length > 2
        ? f.cap.length + ' cap sizes'
        : f.cap.map(capWord).join(' + ') + ' cap' });
    }
    if (listOf(f, 'sector').length) {
      out.push({ key: 'sector', word: f.sector.length > 2
        ? f.sector.length + ' sectors'
        : f.sector.join(' + ') });
    }
    // fairband: one or two chosen industries by name, more than two by their count, as the
    // sectors read (B-32).
    if (listOf(f, 'industry').length) {
      out.push({ key: 'industry', word: f.industry.length > 2
        ? f.industry.length + ' industries'
        : f.industry.join(' + ') });
    }
    // fairband: one or two chosen lists by name, more than two by their count (spec 2026-11-04
    // 9.4); a list whose name is not at hand yet reads in the count.
    if (listOf(f, 'watchlist').length) {
      var n = f.watchlist.length;
      var names = (lists || []).filter(function (w) { return f.watchlist.indexOf(w.id) !== -1; })
        .map(function (w) { return w.name; });
      out.push({ key: 'watchlist', word: n <= 2 && names.length === n
        ? names.join(' + ')
        : n + (n === 1 ? ' watchlist' : ' watchlists') });
    }
    FILTER_FLAGS.forEach(function (k) {
      if (f[k]) out.push({ key: k, word: FLAG_WORDS[k] });
    });
    return out;
  }

  function anyFilter(f, q) {
    if (q) return true;
    return summarise(f).length > 0;
  }

  /* ----------------------------------------------------------- ScreenTable */

  // fairband: the formats of the extra columns (spec 6.3). A fraction reads as a percentage to
  // one decimal, a multiple to one decimal with x, a market cap in billions; a minus is U+2212.
  function signed(s) { return /^-0?\.?0*$/.test(s) ? s.slice(1) : s.replace(/^-/, '−'); }
  function percent(v) {
    return v == null || isNaN(Number(v)) ? '—' : signed((Number(v) * 100).toFixed(1)) + '%';
  }
  function multiple(v) {
    return v == null || isNaN(Number(v)) ? '—' : signed(Number(v).toFixed(1)) + 'x';
  }
  function billions(v) {
    if (v == null || isNaN(Number(v))) return '—';
    return '$' + (Number(v) / 1e9).toLocaleString('en-US',
      { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' bn';
  }
  // fairband: a span of years to one decimal with its unit; a score to `dp` decimals.
  function years(v) {
    return v == null || isNaN(Number(v)) ? '—' : signed(Number(v).toFixed(1)) + ' years';
  }
  function fixed(v, dp) {
    return v == null || isNaN(Number(v)) ? '—' : signed(Number(v).toFixed(dp));
  }
  function figureCell(text) { return h('td', { className: 'fb-num figure' }, text); }
  // fairband: the cell of a figure column whose row has no figure, an em dash in ink-faint, as
  // Reviewed draws one (spec 2026-11-27 automatic refresh, 4.6 points 4 and 5).
  function noFigureCell() {
    return h('td', { className: 'fb-num figure' }, h('span', { className: 'fb-screen__none' }, '—'));
  }
  // fairband: the cell of one of the portfolio's seven columns (spec 2026-12-09 portfolio, 10.3):
  // the row's figure in the column's format, or the em dash of a row with no figure.
  function heldCell(v, format) {
    return v == null || isNaN(Number(v)) ? noFigureCell() : figureCell(format(v));
  }
  // fairband: the live box (spec 2026-11-27 automatic refresh, 4.6 point 11; the founder,
  // 2026-11-28): the text of a Price or a Day figure in a span of its own, always, so the figure
  // keeps its place whether the box is painted or not; the cell carries fb-live, which paints it,
  // while the row's price is live (`livePrice`).
  function liveBox(text) {
    return h('span', { className: 'fb-screen__box' }, text);
  }
  function wordCell(text) { return h('td', { className: 'body' }, text == null ? '—' : text); }
  function dateCell(iso) {
    return h('td', { className: 'fb-num figure' }, h(DateText, { value: iso }));
  }
  // fairband: the coverage mark's words: the report's date and its actor, and that the window of
  // the snapshot the report rests on has expired, once it has (spec 2026-11-06 Tier 2, 18.1).
  function coverage(c) {
    return 'Report ' + readable(String(c.at).slice(0, 10)) + ' by ' + c.actor +
      (c.expired ? '; its snapshot window has expired' : '');
  }

  // fairband: the hover of a mechanical value (spec 2026-11-19 7.5): the count of the row's
  // quality warnings and their plain words, in the row's order, "3 warnings: heavy capital
  // spending; negative free cash flow; new shares issued.", then the note; "1 warning: …" for one
  // and the note alone for none. `warned` is its first sentence, the mark's name.
  function warned(words) {
    return words.length + (words.length === 1 ? ' warning: ' : ' warnings: ') +
      words.join('; ') + '.';
  }
  function warningsHover(words, note) {
    return words && words.length ? warned(words) + ' ' + note : note;
  }

  // fairband: the warnings mark (spec 2026-11-19 7.5 and 9): the bullet of IBM Plex Mono, U+2022,
  // enlarged to read as a dot (form A of the look), in the value's ink, before a mechanical value
  // with the policy's count of quality warnings or more and no review. An image named by the
  // hover's first sentence, as the coverage mark is; no title of its own, since the value it
  // stands in carries the hover. A mark, not a control.
  function WarningMark(props) {
    return h('span', {
      className: 'fb-warnmark', role: 'img', 'aria-label': warned(props.words || [])
    }, '•');
  }

  // fairband: the Quality rank (spec 2026-12-27 quality rank, 10). The whole number the page shows
  // of a rank, which the row holds exact: rounded half up, 20.5 to 21; null for no rank.
  function formatRank(q) {
    return q == null ? null : Math.floor(q + 0.5);
  }
  // fairband: the segments of the bar's five a rank fills, one for each 20 points of its whole
  // number and at least one: 91 fills five, 80 four, 65 four and 7 one; none for no rank.
  function qualitySegments(q) {
    return q == null ? 0 : Math.max(1, Math.ceil(formatRank(q) / 20));
  }
  // fairband: the rank's five equal parts, each its JSON name and its name, in the order the
  // tooltip and the bar's name read them.
  var QUALITY_PARTS = [['returns', 'Returns'], ['stability', 'Stability'],
                       ['cashConversion', 'Cash conversion'], ['dilution', 'Dilution'],
                       ['safety', 'Safety']];
  // fairband: the bar's name, "Quality 73 of 100. Returns 98, Stability 20, Cash conversion 42,
  // Dilution 85, Safety 65.", each figure its whole number; "Quality 73 of 100." alone for a rank
  // whose parts are missing.
  function qualityName(q, parts) {
    var head = 'Quality ' + formatRank(q) + ' of 100.';
    if (!parts) return head;
    return head + ' ' + QUALITY_PARTS.map(function (part) {
      return part[1] + ' ' + formatRank(parts[part[0]]);
    }).join(', ') + '.';
  }
  // fairband: the tooltip's height, 145px, stated once: its two borders of 1px, its padding of
  // space-2 above and below, the head's line in the large figure type (26px), the hairline and its
  // margins of space-1 (9px), five rows of 16px and the six gaps of 2px between its seven children
  // (bundle.css, .fb-quality__tip). tests/web/test_quality_column.py sums it from those rules and
  // holds it to this figure. A tooltip with no parts is its head alone, shorter.
  var QUALITY_TIP_HEIGHT = 145;
  // fairband: the room under a bar that its tooltip needs to stand below it: the 4px between them
  // and QUALITY_TIP_HEIGHT, with more than 10px to spare. With less, it stands above the bar.
  var QUALITY_TIP_ROOM = 160;
  // fairband: where the tooltip of a bar stands, so it stays inside the window: 4px under the
  // bar's box, its left edge at the bar's left; above the bar where less than QUALITY_TIP_ROOM is
  // left under it (`above`, the tooltip moved up by its own height), and with its right edge at
  // the bar's right where less than 200px is left right of the bar's left (`end`, moved left by
  // its own width). A bar the table's scroller cuts at the window's left or right edge sets the
  // tooltip's edge 4px inside the window. `rect` is the bar's box in the window, `win` the
  // window's inner size.
  function qualityTipPlace(rect, win) {
    var above = win.height - rect.bottom < QUALITY_TIP_ROOM;
    var end = win.width - rect.left < 200;
    return { left: end ? Math.min(rect.right, win.width - 4) : Math.max(rect.left, 4),
             top: above ? rect.top - 4 : rect.bottom + 4, above: above, end: end };
  }
  // fairband: the tooltip of a bar, which the page draws, since the browser's own has one style
  // of text: the word Quality and the whole number lead, in ink, the number in the tooltip's
  // largest type, larger and stronger than the word; under a hairline, the five parts, each its
  // name in the label type, in sentence case, and its whole number, both 12px, in ink-muted. `at`
  // is its place (qualityTipPlace). It has the look of the charts' tooltip and opens and closes
  // at once. A rank whose parts are missing draws the head alone.
  function QualityTip(props) {
    var at = props.at;
    var parts = props.parts;
    return h('div', {
      className: cx('fb-quality__tip', at.above && 'is-above', at.end && 'is-end'),
      role: 'tooltip', style: { left: at.left, top: at.top }
    },
      h('div', { className: 'fb-quality__tiphead' },
        h('span', { className: 'heading' }, 'Quality'),
        h('span', { className: 'figure-lg' }, formatRank(props.quality))),
      parts ? h('hr') : null,
      parts ? QUALITY_PARTS.map(function (part) {
        return h('div', { key: part[0], className: 'fb-quality__part' },
          h('span', { className: 'label' }, part[1]),
          h('span', { className: 'figure-sm' }, formatRank(parts[part[0]])));
      }) : null);
  }
  // fairband: the Quality cell's bar of five segments, the first qualitySegments(quality) filled,
  // an image named by the rank and its parts (qualityName). While the pointer is on it, its box
  // padded to its row's height, it draws its tooltip at the place qualityTipPlace gives for the
  // box, and the tooltip goes as the pointer leaves. A scroll anywhere while it is open, the
  // table's or the window's, closes it too: its place is the bar's as the pointer entered, fixed
  // in the window, so a scroll would leave it over another row. The listener on the window, in
  // its capturing phase, lives only while the tooltip is open. No handler of a click: a click on
  // the cell opens the row, as on every cell.
  function QualityBar(props) {
    var place = React.useState(null);
    var open = place[0] !== null;
    React.useEffect(function () {
      if (!open) return undefined;
      function close() { place[1](null); }
      global.addEventListener('scroll', close, { capture: true, passive: true });
      return function () { global.removeEventListener('scroll', close, { capture: true }); };
    }, [open]);
    var on = qualitySegments(props.quality);
    var segments = [0, 1, 2, 3, 4].map(function (i) {
      return h('i', { key: i, className: cx('fb-quality__seg', i < on && 'is-on') });
    });
    return h('span', {
      className: 'fb-quality', role: 'img',
      'aria-label': qualityName(props.quality, props.parts),
      onMouseEnter: function (e) {
        place[1](qualityTipPlace(e.currentTarget.getBoundingClientRect(),
          { width: global.innerWidth, height: global.innerHeight }));
      },
      onMouseLeave: function () { place[1](null); }
    }, segments,
      open ? h(QualityTip, { quality: props.quality, parts: props.parts, at: place[0] }) : null);
  }

  var COLUMNS = [
    // fairband: the watchlist mark (spec 2026-11-04 9.4), at the left of the Ticker cell given
    // onWatch: ▶ in accent when the company is on a list, ▸ in ink-faint when on none. A click,
    // Enter or Space on it asks the consumer to open its popup and never opens the row.
    { key: 'ticker', head: 'Ticker', locked: true,
      cell: function (r, p) {
        return h('td', { className: 'fb-screen__ticker ticker' },
          p.onWatch ? h('button', {
            type: 'button', className: cx('fb-watch control', r.watched && 'fb-watch--on'),
            'aria-label': 'Watchlists for ' + r.ticker,
            'aria-pressed': r.watched ? 'true' : 'false',
            onClick: function (e) { e.stopPropagation(); p.onWatch(r); },
            onKeyDown: function (e) {
              if (e.key === 'Enter' || e.key === ' ') e.stopPropagation();
            }
          }, r.watched ? '▶' : '▸') : null,
          // fairband: given companyHref, the ticker's text is a link to the company page at the
          // address it gives for the row (spec 2026-11-16 company page, 12). A click on it, or
          // Enter on it, stops at the link, so the row does not open and the browser follows it.
          p.companyHref ? h('a', {
            className: 'fb-screen__company', href: p.companyHref(r),
            onClick: function (e) { e.stopPropagation(); },
            onKeyDown: function (e) { if (e.key === 'Enter') e.stopPropagation(); }
          }, r.ticker) : r.ticker,
          // fairband: the coverage mark (spec 2026-11-06 Tier 2, 18.1): ◆, the write glyph, after
          // the ticker when the company has a published report, in prov-input, in ink-faint once
          // the report's snapshot window has expired; its title names the report's date and actor.
          // A mark, not a control: the row opens as it does without it.
          r.covered ? h('span', {
            className: cx('fb-covered', r.covered.expired && 'fb-covered--expired'),
            title: coverage(r.covered), role: 'img', 'aria-label': coverage(r.covered)
          }, GLYPH_INPUT) : null);
      } },
    { key: 'name', head: 'Company',
      cell: function (r, p) {
        return h('td', { className: 'fb-screen__name body' },
          // fairband: given companyHref, the company's name is a link to the company page too, at
          // the address the ticker's link names (the founder, 2026-11-24). A click on it stops at
          // the link, so the row does not open and the browser follows it, and Enter on it, which
          // a click can focus, likewise. It is out of the Tab order: the ticker's link before it
          // is the keyboard's stop for the address. A row with no name has no link, so its cell
          // stays empty.
          p.companyHref && r.name ? h('a', {
            className: 'fb-screen__company', href: p.companyHref(r), tabIndex: -1,
            onClick: function (e) { e.stopPropagation(); },
            onKeyDown: function (e) { if (e.key === 'Enter') e.stopPropagation(); }
          }, r.name) : r.name);
      } },
    { key: 'phase', head: 'Phase',
      cell: function (r) { return h('td', null, h(PhaseBadge, { phase: r.phase, size: 'sm' })); } },
    { key: 'band', head: 'Fair band', num: true,
      cell: function (r) {
        return h('td', { className: 'fb-num figure-sm fb-screen__band' },
          money(r.fairLow) + ' – ' + money(r.fairHigh));
      } },
    { key: 'fairValue', head: 'Fair value', num: true,
      cell: function (r) { return h('td', { className: 'fb-num figure-sm' }, money(r.fairValue)); } },
    { key: 'buyLevel', head: 'Buy level', num: true,
      cell: function (r) { return h('td', { className: 'fb-num figure-sm' }, money(r.buyLevel)); } },
    { key: 'trimLevel', head: 'Trim level', num: true,
      cell: function (r) { return h('td', { className: 'fb-num figure-sm' }, money(r.trimLevel)); } },
    // fairband: given mechanicalNote (spec 2026-11-19 7.5), the head's title is the note, and a
    // cell with a value has the hover as its title, the warnings mark before the figure where the
    // row is marked; a cell with no value, a refusal's or a placeholder's em dash, has neither.
    // Without the note the cell is as it was.
    { key: 'mechanical', head: 'Mechanical', num: true, basis: true,
      title: function (p) { return p.mechanicalNote || null; },
      cell: function (r, p) {
        if (!p.mechanicalNote || r.mechanical == null) {
          return h('td', { className: 'fb-num figure fb-screen__mech' }, money(r.mechanical));
        }
        return h('td', {
          className: 'fb-num figure fb-screen__mech',
          title: warningsHover(r.warnings || [], p.mechanicalNote)
        }, r.marked ? h(WarningMark, { words: r.warnings || [] }) : null, money(r.mechanical));
      } },
    { key: 'reviewed', head: 'Reviewed', num: true, basis: true,
      cell: function (r) {
        // fairband: a held reviewed value that expired early (spec 2026-11-23 held reviewed
        // value, 5.3 and 5.7) shows on the row in the columns the screen opens with: Expired's
        // glyph and colour beside the figure, with the words in its title.
        return h('td', { className: 'fb-num figure' },
          r.reviewed == null ? h('span', { className: 'fb-screen__none' }, '—') : money(r.reviewed),
          r.expiredEarly ? h('span', { className: 'fb-mark fb-mark--expired',
            title: 'Expired early' }, FRESHNESS.expired.mark) : null);
      } },
    // fairband: a price that moved between two numbers, `priceMove` 1 or -1, has ▲ or ▼ before
    // it (spec 2026-11-23 refresh experience, 4.2).
    // fairband: the arrow carries fb-up or fb-down, so it takes the move's colour, teal or
    // terracotta, whether a price update or a run's end marked it; it alone marks the move: the
    // cell takes no tint, and the arrow stays 3 seconds (spec 2026-11-27 automatic refresh, 4.6
    // point 3; the founder, 2026-11-28).
    // fairband: the figure stands in the live box, before which the arrow stands, painted where
    // the row's price is live; a row with no price, an em dash, has no box (spec 2026-11-27
    // automatic refresh, 4.6 point 11). The cell's class fb-screen__price gives it the left
    // padding the arrow needs beside a box.
    { key: 'price', head: 'Price', num: true, locked: true,
      cell: function (r) {
        var figure = r.price != null && !isNaN(Number(r.price));
        // fairband: a holding whose company left the Screen, `offScreen`, has its stored price in
        // caution, the colour of an aging figure, and the price's date in the hover (spec
        // 2026-12-09 portfolio, 10.5).
        return h('td', {
          className: cx('fb-num figure fb-screen__price', figure && r.livePrice && 'fb-live',
            r.offScreen && 'fb-screen__old'),
          title: r.offScreen
            ? 'Price of ' + readable(r.priceDate) + ': the company is no longer on the Screen'
            : null
        },
          r.priceMove ? h('span', {
            className: cx('fb-screen__move', r.priceMove > 0 ? 'fb-up' : 'fb-down'),
            'aria-hidden': 'true'
          }, r.priceMove > 0 ? '▲' : '▼') : null,
          figure ? liveBox(money(r.price)) : money(r.price));
      } },
    // fairband: the Day column (spec 2026-11-27 automatic refresh, 4.6 point 4): the day's change
    // in percent, two decimals with its sign and U+2212 for a minus, `+0.82%`, `−1.25%`, in
    // move-up above zero and move-down below; a change that reads 0.00% is flat, in ink-muted,
    // whatever its sign. An em dash where the row has none.
    // fairband: the figure stands in the live box, painted where the row's price is live; the em
    // dash has none (spec 2026-11-27 automatic refresh, 4.6 point 11).
    { key: 'dayChange', head: 'Day', num: true,
      cell: function (r) {
        var v = r.dayChange;
        if (v == null || isNaN(Number(v))) return noFigureCell();
        var shown = Math.abs(Number(v)).toFixed(2);
        var dir = shown === '0.00' ? 'flat' : Number(v) > 0 ? 'up' : 'down';
        var sign = dir === 'up' ? '+' : dir === 'down' ? '−' : '';
        return h('td', { className: cx('fb-num figure fb-day--' + dir, r.livePrice && 'fb-live') },
          liveBox(sign + shown + '%'));
      } },
    // fairband: price ÷ value as a number, `0.85x`, two decimals always, with the multiple's
    // suffix as the P/E columns write theirs, right-aligned: no chip, no mark and no colour. The
    // row's word is the cell's hover; a row without one shows an em dash, never a word from the
    // levels or a figure without its word (spec 2026-11-27 automatic refresh, 4.6 point 5; the
    // word is classifier-designation spec 7.3's).
    { key: 'designation', head: 'Price vs value', num: true,
      cell: function (r) {
        var word = DESIGNATION[r.designation];
        if (!word || r.priceToValue == null) return noFigureCell();
        return h('td', { className: 'fb-num figure', title: word }, fixed(r.priceToValue, 2) + 'x');
      } },
    // fairband: the agent's stance (spec 2026-11-06 Tier 2, 18.1), the word of the company's latest
    // published report as a chip in the stance tokens, avoid in ink; an em dash without a report.
    // The design system's own Stance, derived from the levels, stays gone: the word is the agent's.
    // fairband: once the window of the snapshot the report rests on has expired, the word takes
    // ink-faint, as the coverage mark does, and its title says so: a stale stance never reads as
    // current (spec 2026-11-06 Tier 2, 18.1).
    { key: 'agentStance', head: 'Stance',
      cell: function (r) {
        if (r.agentStance == null) return h('td', null, h('span', { className: 'fb-screen__none' }, '—'));
        var stale = !!(r.covered && r.covered.expired);
        return h('td', null, h('span', {
          className: cx('fb-stance', 'fb-stance--' + r.agentStance, stale && 'fb-stance--expired', 'label'),
          title: stale ? coverage(r.covered) : null
        }, r.agentStance));
      } },
    { key: 'overrides', head: 'Overrides',
      cell: function (r) {
        return h('td', null, r.overrides
          ? h(PrincipalChip, { principal: 'system', compact: true, actor: String(r.overrides) })
          : h('span', { className: 'caption fb-screen__none' }, 'none'));
      } },
    { key: 'entered', head: 'Entered',
      cell: function (r) {
        var f = FRESHNESS[r.freshness] ? r.freshness : 'current';
        // fairband: a table cell shows the entered date only (values-and-provenance), so a
        // timestamp here reads as its date; the full ISO stays in datetime and the title.
        var iso = r.enteredAt ? String(r.enteredAt) : '';
        return h('td', { className: 'fb-screen__when caption' },
          iso ? h('time', { dateTime: iso, title: iso }, readable(iso.slice(0, 10)))
            : h(DateText, { value: iso }),
          // fairband: a held reviewed value that expired early (spec 2026-11-23 held reviewed
          // value, 5.7) takes Expired's glyph and colour, and says so in the mark's words.
          f === 'current' ? null : h('span', {
            className: 'fb-mark fb-mark--' + f,
            title: r.expiredEarly ? 'Expired early' : FRESHNESS[f].word
          }, FRESHNESS[f].mark));
      } },
    // fairband: the extra columns of spec 6.3, each a plain figure, word or date from the row.
    { key: 'sector', head: 'Sector', cell: function (r) { return wordCell(r.sector); } },
    // fairband: the industry, the level under the sector (B-32).
    { key: 'industry', head: 'Industry', cell: function (r) { return wordCell(r.industry); } },
    { key: 'capBand', head: 'Cap', cell: function (r) { return wordCell(r.capBand); } },
    { key: 'marketCap', head: 'Market cap', num: true,
      cell: function (r) { return figureCell(billions(r.marketCap)); } },
    { key: 'moat', head: 'Moat', cell: function (r) { return wordCell(r.moat); } },
    // fairband: the Quality rank (spec 2026-12-27 quality rank, 10): a row with a rank draws its
    // bar of five segments, which draws its own tooltip; a row with none an em dash in ink-faint,
    // the reason as its title where the row has one, and no title where it has none, a company
    // recorded and not yet ranked, or not yet recorded.
    { key: 'quality', head: 'Quality',
      cell: function (r) {
        if (r.quality == null) {
          return h('td', { className: 'body', title: r.qualityNote || null },
            h('span', { className: 'fb-screen__none' }, '—'));
        }
        return h('td', null, h(QualityBar, { quality: r.quality, parts: r.qualityParts }));
      } },
    { key: 'impliedGrowth', head: 'Implied growth', num: true,
      cell: function (r) { return figureCell(percent(r.impliedGrowth)); } },
    { key: 'expectedReturn', head: 'Expected return', num: true,
      cell: function (r) { return figureCell(percent(r.expectedReturn)); } },
    { key: 'epv', head: 'EPV', num: true,
      cell: function (r) { return figureCell(money(r.epv)); } },
    // fairband: no column for the P/E on earnings without one-time items. The engine finds no
    // such items since method 1.7, so the column held the P/E again on every row (the founder,
    // 2026-11-22).
    { key: 'peReported', head: 'P/E', num: true,
      cell: function (r) { return figureCell(multiple(r.peReported)); } },
    { key: 'peForward', head: 'Forward P/E', num: true,
      cell: function (r) { return figureCell(multiple(r.peForward)); } },
    { key: 'high52w', head: '52w high', num: true,
      cell: function (r) { return figureCell(money(r.high52w)); } },
    { key: 'low52w', head: '52w low', num: true,
      cell: function (r) { return figureCell(money(r.low52w)); } },
    // fairband: the price against each of the two levels, price ÷ level − 1, the row's
    // fraction as a percentage, so a sort finds the rows nearest a level (the founder,
    // 2026-12-04).
    { key: 'fromHigh52w', head: 'From 52w high', num: true,
      cell: function (r) { return figureCell(percent(r.fromHigh52w)); } },
    { key: 'fromLow52w', head: 'From 52w low', num: true,
      cell: function (r) { return figureCell(percent(r.fromLow52w)); } },
    { key: 'change1y', head: '1y', num: true,
      cell: function (r) { return figureCell(percent(r.change1y)); } },
    { key: 'change3y', head: '3y', num: true,
      cell: function (r) { return figureCell(percent(r.change3y)); } },
    { key: 'change5y', head: '5y', num: true,
      cell: function (r) { return figureCell(percent(r.change5y)); } },
    { key: 'drawdown', head: 'Drawdown', num: true,
      cell: function (r) { return figureCell(percent(r.drawdown)); } },
    // fairband: the names of the lists the company is on, in the lists' order, joined by ` · `; an
    // em dash for none (spec 2026-11-04 9.4).
    { key: 'watchlists', head: 'Watchlists',
      cell: function (r, p) {
        var names = (p.watchlists || []).filter(function (w) {
          return (r.watchlists || []).indexOf(w.id) !== -1;
        }).map(function (w) { return w.name; });
        return wordCell(names.length ? names.join(' · ') : null);
      } },
    { key: 'refusal', head: 'Refusal',
      cell: function (r) { return h('td', { className: 'caption' }, r.refusal || ''); } },
    { key: 'priceDate', head: 'Price date', num: true,
      cell: function (r) { return dateCell(r.priceDate); } },
    { key: 'dataDate', head: 'Data date', num: true,
      cell: function (r) { return dateCell(r.dataDate); } },
    { key: 'validUntil', head: 'Valid until', num: true,
      cell: function (r) { return dateCell(r.validUntil); } },
    // fairband: the growth route's value a share, a Mature Stable or growth row's cross-check
    // (calibration spec 5.7, growth-routes spec 5.12).
    { key: 'growthRouteValue', head: 'Growth-route value', num: true,
      cell: function (r) { return figureCell(money(r.growthRouteValue)); } },
    // fairband: a growth row's target margin, the mature peers' median (growth-routes spec 5.5).
    { key: 'targetMargin', head: 'Target margin', num: true,
      cell: function (r) { return figureCell(percent(r.targetMargin)); } },
    // fairband: the margin the price needs, a growth row's; the one figure of a row refused for
    // its target margin (growth-routes spec 5.11).
    { key: 'impliedMargin', head: 'Implied margin', num: true,
      cell: function (r) { return figureCell(percent(r.impliedMargin)); } },
    // fairband: a Start-up row's year-10 revenue the price needs and the years its cash covers
    // the trailing burn (start-up and decline spec 9.2, 9.4).
    { key: 'requiredRevenue', head: 'Needs by yr 10', num: true,
      cell: function (r) { return figureCell(billions(r.requiredRevenue)); } },
    { key: 'burnCover', head: 'Cash cover', num: true,
      cell: function (r) { return figureCell(years(r.burnCover)); } },
    // fairband: a Decline row's synthetic rating, its ten-year probability of default π, Altman
    // Z″, Piotroski F and the decline rate its price implies (spec 10.7 to 10.9).
    { key: 'rating', head: 'Rating', cell: function (r) { return wordCell(r.rating); } },
    { key: 'distressProbability', head: 'π', num: true,
      cell: function (r) { return figureCell(percent(r.distressProbability)); } },
    { key: 'altmanZ', head: 'Altman Z″', num: true,
      cell: function (r) { return figureCell(fixed(r.altmanZ, 2)); } },
    { key: 'piotroskiF', head: 'Piotroski F', num: true,
      cell: function (r) { return figureCell(r.piotroskiF == null ? '—' : r.piotroskiF); } },
    { key: 'impliedDeclineRate', head: 'Implied decline', num: true,
      cell: function (r) { return figureCell(percent(r.impliedDeclineRate)); } },
    // fairband: the portfolio's seven columns, a holding's figures from the owner's transactions,
    // each scoped to the portfolio, so the table draws it, and its Columns menu offers it, under
    // the portfolio's scope alone (spec 2026-12-09 portfolio, 10.3).
    { key: 'shares', head: 'Shares', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.shares, shareCount); } },
    { key: 'cost', head: 'Avg cost', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.cost, money); } },
    { key: 'costBasis', head: 'Cost basis', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.costBasis, wholeMoney); } },
    { key: 'marketValue', head: 'Market value', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.marketValue, wholeMoney); } },
    { key: 'gainValue', head: 'Gain', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.gainValue, signedWholeMoney); } },
    { key: 'gain', head: 'Gain %', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.gain, signedPercent); } },
    { key: 'weight', head: 'Weight', num: true, scope: 'portfolio',
      cell: function (r) { return heldCell(r.weight, percent); } }
  ];

  // fairband: what each column holds, one or two short sentences for an equity investor, by the
  // column's key in the catalog's order (the founder, 2026-12-08). The column's head carries them
  // as its title, and the Columns menu's row for the column does too. A figure a setting can
  // change is stated at its default and says so.
  var COLUMN_HELP = {
    ticker: 'Ticker symbol.',
    name: 'Company name.',
    phase: 'Stage in the corporate life cycle, from Start-up to Decline. It determines which ' +
      'valuation model applies.',
    band: 'The price range considered fairly valued: fair value ±10% at the default settings.',
    fairValue: 'Intrinsic value per share: the reviewed value where there is one, otherwise the ' +
      'mechanical value.',
    buyLevel: 'Fair value less the margin of safety. By default the margin is 20% for a Wide ' +
      'moat, 30% for Narrow and 40% for None.',
    trimLevel: 'The price at which the share is well above fair value: 1.35 × fair value at the ' +
      'default settings.',
    mechanical: 'Model estimate of intrinsic value per share, computed from reported financials ' +
      'and consensus estimates. Its inputs are not reviewed.',
    reviewed: 'Intrinsic value per share after research: an agent or you reviewed the model\'s ' +
      'inputs and confirmed or adjusted them.',
    price: 'Share price in US dollars. Live during the regular session, otherwise the last close.',
    dayChange: 'Price change from the previous close.',
    designation: 'Price ÷ fair value. Below 1.00x the share trades at a discount to fair value, ' +
      'above it at a premium.',
    agentStance: 'Conclusion of the latest research report: buy, hold, trim or avoid.',
    overrides: 'Number of model inputs the review changed.',
    entered: 'Date Fairband last updated the row. A mark beside it shows a value that is aging ' +
      'or expired.',
    sector: 'The company\'s sector.',
    industry: 'The company\'s industry within its sector.',
    capBand: 'Size by market capitalisation. By default Mega starts at $200B, Large at $10B and ' +
      'Mid at $2B.',
    marketCap: 'Market capitalisation in US dollars.',
    moat: 'Durability of the competitive advantage: Wide, Narrow or None. A wider moat earns a ' +
      'longer forecast period and a smaller margin of safety.',
    // fairband: the Quality rank's (spec 2026-12-27 quality rank, 10); the parts' definitions
    // stand on the company page and on the Methodology page.
    quality: 'Quality rank among all ranked companies: 100 is best, and each segment is 20 ' +
      'points. Equal parts: Returns, Stability, Cash conversion, Dilution and Safety.',
    impliedGrowth: 'Long-run earnings growth the current price implies, solved by reverse DCF.',
    expectedReturn: 'Estimated annual return over three years by default: net shareholder ' +
      'yield, plus growth, plus the convergence of price to fair value.',
    epv: 'Earnings power value per share: trailing EPS ÷ the required return. The value of ' +
      'current earnings with no growth.',
    peReported: 'Price ÷ trailing twelve-month GAAP diluted EPS.',
    peForward: 'Price ÷ consensus EPS for the next twelve months.',
    high52w: 'Highest close of the past 52 weeks.',
    low52w: 'Lowest close of the past 52 weeks.',
    fromHigh52w: 'How far the price is below its 52-week high.',
    fromLow52w: 'How far the price is above its 52-week low.',
    change1y: 'Price change over one year, excluding dividends.',
    change3y: 'Cumulative price change over three years, excluding dividends.',
    change5y: 'Cumulative price change over five years, excluding dividends.',
    drawdown: 'Decline from the highest close of the past five years.',
    watchlists: 'Your watchlists that hold the company.',
    refusal: 'Why the model gives no value for the company.',
    priceDate: 'Date of the stored price.',
    dataDate: 'Date Fairband last read the company\'s financial statements.',
    validUntil: 'Date the value expires: the next earnings date, or 91 days after the data date ' +
      'if none is known.',
    growthRouteValue: 'Value per share under the Mature Growth model. For a company valued with ' +
      'another model, it serves as a cross-check.',
    targetMargin: 'Operating margin assumed at maturity: the median of mature peers. Shown for ' +
      'High Growth, Young Growth and Start-up companies.',
    impliedMargin: 'Operating margin at maturity that the current price implies. Shown for High ' +
      'Growth and Young Growth companies.',
    requiredRevenue: 'Year-10 revenue the current price implies. Shown for Start-up companies, ' +
      'which receive no value.',
    burnCover: 'Years of cash left at the trailing burn rate. Shown for Start-up companies.',
    rating: 'Synthetic credit rating from interest coverage. Shown for Decline companies.',
    distressProbability: 'Probability of distress within ten years, from the synthetic rating. ' +
      'Shown for Decline companies.',
    altmanZ: 'Altman Z″ score of bankruptcy risk: below 1.1 is distress, above 2.6 is safe. ' +
      'Shown for Decline companies.',
    piotroskiF: 'Piotroski F-score: points scored on nine tests of financial strength. Shown ' +
      'for Decline companies.',
    impliedDeclineRate: 'Annual revenue decline the current price implies. Shown for Decline ' +
      'companies.',
    // fairband: the portfolio's seven columns, word for word (spec 2026-12-09 portfolio, 10.3).
    shares: 'The shares you hold, from your transactions.',
    cost: 'Your average cost a share.',
    costBasis: 'What you paid for the shares you hold: shares times your average cost.',
    marketValue: 'Shares times the price.',
    gainValue: 'Market value less cost basis. Dividends are not counted.',
    gain: 'The gain as a share of the cost basis. Dividends are not counted.',
    weight: 'Market value as a share of the portfolio, cash included.'
  };

  // fairband: the title of a column's head: its sentences (COLUMN_HELP), then, after a space,
  // the column's own title where it has one, the Mechanical column's note (spec 2026-11-19 7.5).
  function headTitle(c, p) {
    var own = c.title ? c.title(p) : null;
    var words = COLUMN_HELP[c.key] || null;
    return words && own ? words + ' ' + own : words || own;
  }

  // fairband: the designation column ends the default list (classifier-designation spec 7.3).
  // fairband: the Day column follows the price (spec 2026-11-27 automatic refresh, 4.6 point 4).
  // fairband: the Quality column follows Phase, so the default is ten columns (spec 2026-12-27
  // quality rank, 10).
  var DEFAULT_COLUMNS = ['ticker', 'name', 'phase', 'quality', 'band', 'mechanical',
                         'reviewed', 'price', 'dayChange', 'designation'];

  // fairband: the portfolio's own default, fourteen columns, which the reset of its Columns menu
  // returns (spec 2026-12-09 portfolio, 10.3).
  var PORTFOLIO_COLUMNS = ['ticker', 'name', 'shares', 'cost', 'price', 'dayChange',
                           'costBasis', 'marketValue', 'gainValue', 'gain', 'weight',
                           'fairValue', 'designation', 'agentStance'];

  // fairband: the cell `cell` of the column `key`, its class list given fb-changed where the row's
  // `changed` names the column's figure, the tint that fades as a run ends (spec 2026-11-23
  // refresh experience, 4.2): the Fair band's for either end, `fairLow` or `fairHigh`, every other
  // column's for its own key. A row with no `changed` draws its cells as they are.
  // fairband: Price vs value's for its number, `priceToValue`, or its word, `designation`, as the
  // Fair band's reads both its ends: the cell shows the ratio now, its word in the hover (spec
  // 2026-11-27 automatic refresh, 4.6 points 3 and 5; the refresh experience design, 4.2).
  // fairband: never the Price cell's: a changed price is marked by its arrow alone, at a price
  // update and after a run's end (spec 2026-11-27 automatic refresh, 4.6 point 3; the founder,
  // 2026-11-28).
  function tinted(cell, r, key) {
    var changed = r.changed;
    if (!changed || !cell || cell.type !== 'td' || key === 'price') return cell;
    var marked = key === 'band' ? changed.fairLow || changed.fairHigh
      : key === 'designation' ? changed.priceToValue || changed.designation : changed[key];
    if (!marked) return cell;
    return React.cloneElement(cell, { className: cx(cell.props.className, 'fb-changed') });
  }

  // fairband: a column's catalog entry by its key; null for a key the catalog does not know.
  function columnOf(key) {
    for (var i = 0; i < COLUMNS.length; i++) if (COLUMNS[i].key === key) return COLUMNS[i];
    return null;
  }

  // fairband: the list with `from` taken out and put back at `to`'s index, so the dragged column
  // stands where the target stood and the columns between shift by one.
  function moved(list, from, to) {
    var at = list.indexOf(to);
    var next = list.filter(function (k) { return k !== from; });
    next.splice(at, 0, from);
    return next;
  }

  function ScreenTable(props) {
    var p = props || {};
    var rows = p.rows || [];
    var open = React.useState(false);
    var fopen = React.useState(false);
    // fairband: the drag in progress (the dragged key) and whether a drop just ended one, whose
    // click must not sort; `over` is the header showing the drop edge and the side it shows on.
    var drag = React.useRef({ from: null, dropped: false });
    var over = React.useState(null);
    // fairband: while a menu is open, a press or focus outside the bar's menus or Escape closes
    // both (growth-routes spec 6.3); the listeners live only while one is open.
    var barRef = React.useRef(null);
    React.useEffect(function () {
      if (!open[0] && !fopen[0]) return undefined;
      function close() { open[1](false); fopen[1](false); }
      function onOutside(e) {
        var cols = barRef.current ? barRef.current.querySelectorAll('.fb-screen__cols') : [];
        for (var i = 0; i < cols.length; i++) if (cols[i].contains(e.target)) return;
        close();
      }
      function onKeyDown(e) { if (e.key === 'Escape') close(); }
      document.addEventListener('pointerdown', onOutside);
      document.addEventListener('focusin', onOutside);
      document.addEventListener('keydown', onKeyDown);
      return function () {
        document.removeEventListener('pointerdown', onOutside);
        document.removeEventListener('focusin', onOutside);
        document.removeEventListener('keydown', onKeyDown);
      };
    }, [open[0], fopen[0]]);
    // fairband: a catalog column with a scope is the view's of that name alone: the table draws
    // it, and the Columns menu offers it, only where the view hands the same `scope`. The Screen
    // and a watchlist hand none (spec 2026-12-09 portfolio, 10.3).
    function inScope(c) { return !c.scope || c.scope === p.scope; }
    var visible = p.columns || DEFAULT_COLUMNS;
    // fairband: the columns render in the list's order, unknown keys and repeats left out. The
    // lock is on visibility, not position: a locked column the list leaves out still shows,
    // Ticker first and Price last. The chooser and a header drop work on this order.
    // fairband: a column out of the view's scope is left out as an unknown key is (spec
    // 2026-12-09 portfolio, 10.3).
    var shown = visible.map(function (key) {
      return columnOf(key);
    }).filter(function (c, i, all) { return c && all.indexOf(c) === i && inScope(c); });
    if (shown.indexOf(columnOf('ticker')) === -1) shown.unshift(columnOf('ticker'));
    if (shown.indexOf(columnOf('price')) === -1) shown.push(columnOf('price'));
    visible = shown.map(function (c) { return c.key; });

    // fairband: given onColumnsChange, a header drags onto another and the dragged column takes
    // the target's place. The target shows the drop edge; nothing else changes during the drag.
    // A press clears the drop flag, so a click the browser sends after a drop is the only one
    // that does not sort.
    function dragHandlers(c) {
      return {
        onPointerDown: function () { drag.current.dropped = false; },
        onDragStart: function (e) {
          drag.current.from = c.key;
          e.dataTransfer.effectAllowed = 'move';
          // fairband: a type of its own, which no text field accepts, so a header dropped on FIND
          // types nothing; Firefox starts a drag only with some data set.
          e.dataTransfer.setData('application/x-fairband-column', c.key);
        },
        onDragOver: function (e) {
          var from = drag.current.from;
          if (from == null) return;
          e.preventDefault();
          e.dataTransfer.dropEffect = 'move';
          // fairband: the edge shows where the column will land: a column from the left lands
          // after the target (its trailing edge), one from the right before it (its leading edge).
          var after = visible.indexOf(from) < visible.indexOf(c.key);
          over[1](function (o) {
            if (from === c.key) return null;
            return o && o.key === c.key && o.after === after ? o : { key: c.key, after: after };
          });
        },
        onDragLeave: function (e) {
          if (e.currentTarget.contains(e.relatedTarget)) return;
          over[1](function (o) { return o && o.key === c.key ? null : o; });
        },
        onDrop: function (e) {
          var from = drag.current.from;
          if (from == null) return;
          e.preventDefault();
          drag.current.dropped = true;
          over[1](null);
          if (from !== c.key) p.onColumnsChange(moved(visible, from, c.key));
        },
        onDragEnd: function () {
          drag.current.from = null;
          over[1](null);
        }
      };
    }

    function toggle(key) {
      if (!p.onColumnsChange) return;
      var next = visible.indexOf(key) === -1
        ? visible.concat([key])
        : visible.filter(function (k) { return k !== key; });
      p.onColumnsChange(next);
    }

    var filters = p.filters || EMPTY_FILTERS;
    var sectors = p.sectors || SECTORS;
    // fairband: the industries the menu lists, names, those of the chosen sectors as the caller
    // finds them; a table handed none draws no INDUSTRY section (B-32).
    var industries = p.industries || [];
    // fairband: the user's watchlists, [{ id, name }], for the menu and the chip (spec 2026-11-04
    // 9.4).
    var lists = p.watchlists || [];
    // fairband: the lists the Filters menu offers; with `listFilter: false` none, so the menu
    // draws no WATCHLISTS section, as the watchlist page's table, whose list the page's selector
    // chooses (spec 2026-11-22 7.1). The chips and the Watchlists column still read `lists`.
    var menuLists = p.listFilter === false ? [] : lists;
    var chips = summarise(p.filters, lists);
    var narrowed = anyFilter(p.filters, p.query);

    function setGroup(key, value) {
      if (!p.onFiltersChange) return;
      var next = {};
      FILTER_GROUPS.forEach(function (k) { next[k] = listOf(filters, k).slice(); });
      FILTER_FLAGS.forEach(function (k) { next[k] = !!filters[k]; });
      next[key] = value;
      p.onFiltersChange(next);
    }

    function toggleIn(key, value) {
      var list = listOf(filters, key);
      setGroup(key, list.indexOf(value) === -1
        ? list.concat([value])
        : list.filter(function (v) { return v !== value; }));
    }

    function clearAll() {
      if (p.onQueryChange) p.onQueryChange('');
      if (p.onFiltersChange) {
        // fairband: the designation group leads, as in EMPTY_FILTERS; the watchlist group clears
        // with the rest (spec 2026-11-04 9.4), the stance group too (spec 2026-11-06 Tier 2,
        // 18.1).
        // fairband: the industry group clears with the rest (B-32).
        // fairband: the quality group clears with the rest (B-484).
        p.onFiltersChange({ designation: [], stance: [], phase: [], quality: [], cap: [],
                            sector: [], industry: [],
                            watchlist: [], reviewedOnly: false, hideExpired: false });
      }
    }

    function checkRow(key, on, onChange, label) {
      return h('label', { key: key, className: 'fb-menu__row control' },
        h('input', { type: 'checkbox', checked: on, onChange: onChange }),
        label);
    }

    function count() {
      if (p.total == null) return h('span', { className: 'fb-screen__count caption' }, p.footnote);
      if (!narrowed) {
        // fairband: the count is of rows, one a ticker, and a company of two tickers has two, so
        // the word is "rows" (the founder, 2026-12-03, B-359). One reads "1 row", as the
        // watchlist page's head counts a list of one (spec 2026-11-22 7.1).
        return h('span', { className: 'fb-screen__count caption' },
          h('b', null, fmtCount(p.total)), p.total === 1 ? ' row' : ' rows');
      }
      return h('span', { className: 'fb-screen__count caption' },
        h('b', null, fmtCount(rows.length)), ' of ', h('b', null, fmtCount(p.total)),
        h('span', { className: 'fb-screen__sep' }, ' · '),
        h('button', { type: 'button', className: 'fb-screen__clear control', onClick: clearAll },
          'Clear'));
    }

    return h('div', { className: cx('fb-screen', p.dense && 'fb-screen--dense') },
      p.chooser === false && !p.onQueryChange && !p.onFiltersChange
        ? null
        // fairband: the bar's ref, where the menus' outside-press check looks (spec 6.3).
        : h('div', { className: 'fb-screen__bar', ref: barRef },
        h('div', { className: 'fb-screen__side' },
          p.onQueryChange ? h('span', { className: 'fb-screen__find' },
            h('label', { className: 'fb-screen__findlabel label', htmlFor: 'fb-q' }, 'FIND'),
            h('input', {
              id: 'fb-q', type: 'text', className: 'fb-screen__q',
              placeholder: 'Ticker or company', value: p.query || '',
              onChange: function (e) { p.onQueryChange(e.target.value); }
            }),
            // fairband: Clear, a word, while the field has text; it empties the query only
            // (growth-routes spec 6.4), then hands focus back to the field, since the button
            // unmounts with the text and focus would fall to the page.
            p.query ? h('button', { type: 'button', className: 'fb-screen__clear control',
              onClick: function () {
                p.onQueryChange('');
                var q = document.getElementById('fb-q');
                if (q) q.focus();
              } }, 'Clear') : null) : null,
          chips.length ? h('span', { className: 'fb-screen__chips' },
            chips.map(function (c) {
              return h('button', {
                key: c.key, type: 'button', className: 'fb-screen__chip control',
                title: 'Remove this filter',
                onClick: function () {
                  setGroup(c.key, FILTER_FLAGS.indexOf(c.key) === -1 ? [] : false);
                }
              }, c.word);
            })) : null
        ),
        h('div', { className: 'fb-screen__side' },
          count(),
          p.onFiltersChange ? h('div', { className: 'fb-screen__cols' },
            h(Button, {
              // fairband: opening Filters closes Columns: one menu open at a time (spec 6.3).
              size: 'sm', onClick: function () { fopen[1](!fopen[0]); open[1](false); },
              'aria-expanded': fopen[0] ? 'true' : 'false'
            }, 'Filters ▾'),
            fopen[0] ? h('div', { className: 'fb-menu fb-menu--filters' },
              h('div', { className: 'fb-menu__body' },
                // fairband: PRICE VS VALUE leads the menu, the five words in band order
                // (classifier-designation spec 7.3).
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'PRICE VS VALUE'),
                  Object.keys(DESIGNATION).map(function (k) {
                    return checkRow(k, listOf(filters, 'designation').indexOf(k) !== -1,
                      function () { toggleIn('designation', k); },
                      h('span', null, DESIGNATION[k]));
                  })),
                h('hr'),
                // fairband: STANCE, the agent's four words (spec 2026-11-06 Tier 2, 18.1), after
                // PRICE VS VALUE; a row without a published report matches none.
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'STANCE'),
                  AGENT_STANCES.map(function (k) {
                    return checkRow(k, listOf(filters, 'stance').indexOf(k) !== -1,
                      function () { toggleIn('stance', k); },
                      h('span', null, k));
                  })),
                h('hr'),
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'PHASE'),
                  [1, 2, 3, 4, 5, 6].map(function (n) {
                    return checkRow('p' + n, listOf(filters, 'phase').indexOf(n) !== -1,
                      function () { toggleIn('phase', n); },
                      h(PhaseBadge, { phase: n, size: 'sm' }));
                  })),
                h('hr'),
                // fairband: QUALITY, after PHASE as the Quality column follows Phase's: a checkbox
                // for each of the bar's five segments, as a band of whole numbers, best first. A
                // row with no rank matches none (B-484; the founder, 2026-12-30).
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'QUALITY'),
                  QUALITY_BANDS.map(function (b) {
                    return checkRow('q' + b.id, listOf(filters, 'quality').indexOf(b.id) !== -1,
                      function () { toggleIn('quality', b.id); },
                      h('span', null, b.word));
                  })),
                h('hr'),
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'CAP SIZE'),
                  CAPS.map(function (c) {
                    return checkRow(c.id, listOf(filters, 'cap').indexOf(c.id) !== -1,
                      function () { toggleIn('cap', c.id); },
                      h('span', null, c.word,
                        h('span', { className: 'fb-menu__note caption' }, c.note)));
                  })),
                h('hr'),
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'SECTOR'),
                  sectors.map(function (name) {
                    return checkRow(name, listOf(filters, 'sector').indexOf(name) !== -1,
                      function () { toggleIn('sector', name); },
                      h('span', null, name));
                  })),
                // fairband: INDUSTRY, after SECTOR: a checkbox for each industry the caller
                // hands, those of the chosen sectors, since every sector's together are over a
                // hundred; while it hands none, one line that asks for a sector (B-32; the
                // founder, 2026-11-22).
                p.industries ? h('hr') : null,
                p.industries ? h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'INDUSTRY'),
                  industries.length ? industries.map(function (name) {
                    return checkRow(name, listOf(filters, 'industry').indexOf(name) !== -1,
                      function () { toggleIn('industry', name); },
                      h('span', null, name));
                  }) : h('span', { className: 'fb-menu__hint caption' },
                    'Choose a sector to list its industries.')) : null,
                // fairband: the user's lists by name, after SECTOR; a row on any chosen list
                // matches. Without a list there is no section (spec 2026-11-04 9.4), nor with
                // `listFilter: false` (menuLists).
                menuLists.length ? h('hr') : null,
                menuLists.length ? h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'WATCHLISTS'),
                  menuLists.map(function (w) {
                    return checkRow('w' + w.id, listOf(filters, 'watchlist').indexOf(w.id) !== -1,
                      function () { toggleIn('watchlist', w.id); },
                      h('span', null, w.name));
                  })) : null,
                h('hr'),
                h('div', { className: 'fb-menu__sec' },
                  h('span', { className: 'fb-menu__h label' }, 'VALUE'),
                  FILTER_FLAGS.map(function (k) {
                    // fairband: a flag's menu row may read otherwise than its chip: the reviewed
                    // flag's row is "Has a review" (spec 2026-11-06 Tier 2, 18.1).
                    return checkRow(k, !!filters[k],
                      function () { setGroup(k, !filters[k]); },
                      h('span', null, FLAG_ROWS[k] || FLAG_WORDS[k]));
                  }))
              ),
              h('div', { className: 'fb-menu__foot' },
                h('button', {
                  type: 'button', className: 'fb-menu__reset control', onClick: clearAll
                }, 'Clear all filters'))
            ) : null
          ) : null,
          p.chooser === false ? null : h('div', { className: 'fb-screen__cols' },
          h(Button, {
            // fairband: opening Columns closes Filters: one menu open at a time (spec 6.3).
            size: 'sm', onClick: function () { open[1](!open[0]); fopen[1](false); },
            'aria-expanded': open[0] ? 'true' : 'false'
          }, 'Columns ▾'),
          open[0] ? h('div', { className: 'fb-menu' },
            // fairband: the chosen columns in the table's order, then the rest in catalog order.
            // fairband: the columns of the view's scope alone, as the table draws them (spec
            // 2026-12-09 portfolio, 10.3).
            shown.concat(COLUMNS.filter(function (c) { return shown.indexOf(c) === -1; }))
            .filter(inScope)
            .map(function (c) {
              var on = c.locked || visible.indexOf(c.key) !== -1;
              // fairband: the row's title says what its column holds, as the column's head
              // does (COLUMN_HELP; the founder, 2026-12-08).
              return h('label', { key: c.key, title: COLUMN_HELP[c.key], className: cx('fb-menu__row control', c.locked && 'is-locked') },
                h('input', {
                  type: 'checkbox', checked: on, disabled: !!c.locked,
                  onChange: function () { toggle(c.key); }
                }),
                h('span', null, c.head));
            }),
            h('hr'),
            // fairband: the reset names the default's ten columns (spec 2026-11-27 automatic
            // refresh, 4.6 point 4; spec 2026-12-27 quality rank, 10).
            // fairband: under the portfolio's scope it returns the portfolio's default and names
            // its fourteen columns (spec 2026-12-09 portfolio, 10.3).
            h('button', {
              type: 'button', className: 'fb-menu__reset control',
              onClick: function () {
                if (!p.onColumnsChange) return;
                p.onColumnsChange((p.scope === 'portfolio' ? PORTFOLIO_COLUMNS : DEFAULT_COLUMNS).slice());
              }
            }, p.scope === 'portfolio' ? 'Reset to the default fourteen'
              : 'Reset to the default ten')
          ) : null
        )
        )
      ),
      h('table', { className: 'fb-table' },
        h('thead', null, h('tr', null, shown.map(function (c) {
          var sorted = p.sort && p.sort.column === c.key;
          return h('th', Object.assign({
            key: c.key,
            // fairband: the header a dragged column is over carries the drop edge on the side
            // where the column will land.
            className: cx('label', c.num && 'fb-num', sorted && 'is-sorted',
              over[0] && over[0].key === c.key &&
                (over[0].after ? 'is-drop-after' : 'is-drop-before')),
            // fairband: the head's title says what the column holds (COLUMN_HELP; the founder,
            // 2026-12-08); a column may carry a title of its own after it, the Mechanical
            // column's note (spec 2026-11-19 7.5).
            title: headTitle(c, p),
            'aria-sort': sorted ? (p.sort.direction === 'desc' ? 'descending' : 'ascending') : null,
            // fairband: the cell names its column; given onSort, a click, Enter or Space asks
            // the consumer to sort by it. The component still sorts nothing itself. The click
            // that follows a drop is consumed, so a drop never sorts.
            'data-key': c.key,
            tabIndex: p.onSort ? 0 : null,
            onClick: p.onSort ? function () {
              if (drag.current.dropped) { drag.current.dropped = false; return; }
              p.onSort(c.key);
            } : null,
            onKeyDown: p.onSort ? function (e) {
              if (e.key !== 'Enter' && e.key !== ' ') return;
              e.preventDefault();
              p.onSort(c.key);
            } : null,
            draggable: p.onColumnsChange ? true : null
          }, p.onColumnsChange ? dragHandlers(c) : null),
            c.basis ? h('span', { className: 'fb-screen__basisg', 'aria-hidden': 'true' },
              GLYPH_DERIVED) : null,
            c.head,
            sorted ? h('span', { className: 'fb-sort', 'aria-hidden': 'true' },
              p.sort.direction === 'desc' ? '▼' : '▲') : null
          );
        }))),
        h('tbody', null, rows.map(function (r) {
          // fairband: the row under the pointer, `pointed`, is marked, and given onPoint the
          // pointer's entering a row and leaving it are heard, so the portfolio's strip and its
          // table mark the one holding (spec 2026-12-09 portfolio, 10.4).
          return h('tr', {
            key: r.ticker,
            className: cx(r.selected && 'is-selected', r.pointed && 'is-pointed'),
            onMouseEnter: p.onPoint ? function () { p.onPoint(r); } : null,
            onMouseLeave: p.onPoint ? function () { p.onPoint(null); } : null,
            // fairband: the open row is marked aria-current, not aria-selected (an option's
            // attribute). Given onOpen, a row takes focus and opens on a click, Enter or Space;
            // it stays a native row, never role="button", whose cells would turn presentational.
            'aria-current': r.selected ? 'true' : null,
            tabIndex: p.onOpen ? 0 : null,
            onClick: p.onOpen ? function () { p.onOpen(r); } : null,
            onKeyDown: p.onOpen ? function (e) {
              if (e.key !== 'Enter' && e.key !== ' ') return;
              e.preventDefault();
              p.onOpen(r);
            } : null
          }, shown.map(function (c) {
            // fairband: the cell sees the props (spec 2026-11-04 9.4); fairband: a changed figure's
            // cell takes the tint (tinted; spec 2026-11-23 refresh experience, 4.2).
            return h(React.Fragment, { key: c.key }, tinted(c.cell(r, p), r, c.key));
          }));
        }))
      )
    );
  }

  /* ================================================================ charts */

  var CW = 680;

  function useMeasuredWidth(ref, fallback) {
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

  function niceTicks(min, max, n) {
    n = n || 4;
    if (!isFinite(min) || !isFinite(max)) { min = 0; max = 1; }
    if (min === max) { max = min + (Math.abs(min) || 1); }
    var raw = (max - min) / n;
    var mag = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10));
    var norm = raw / mag;
    var step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10) * mag;
    var out = [];
    for (var v = Math.floor(min / step) * step; v <= Math.ceil(max / step) * step + step * 1e-6; v += step) {
      out.push(Math.round(v / step) * step);
    }
    return out;
  }

  /* Axis ticks stay bare — the title names the measure, and a currency symbol
     down five ticks is noise. Direct labels and tooltips carry the symbol. */
  function compact(v) {
    var a = Math.abs(v);
    if (a >= 1e9) return (v / 1e9).toFixed(a >= 1e10 ? 0 : 1) + 'B';
    if (a >= 1e6) return (v / 1e6).toFixed(a >= 1e7 ? 0 : 1) + 'M';
    if (a >= 1e3) return (v / 1e3).toFixed(a >= 1e4 ? 0 : 1) + 'K';
    return Math.round(a) === a ? String(v) : v.toFixed(2);
  }

  // fairband: `most`, the labels an axis carries at most, seven when absent: a line of a hundred
  // months on a half-width panel carries as many as fit (spec 2026-11-06 Tier 2, 18.4).
  function labelEvery(n, most) { return Math.max(1, Math.ceil(n / (most || 7))); }

  // fairband: the ticks a plot `width` px wide holds, one to `per` px, seven at most, as the axis
  // carries when given none, and two at least: a chart as narrow as the Research tab's thins its
  // ticks rather than print them into each other, and one as wide as the report page drew it
  // prints as before (spec 2026-11-17 research tab, 7.9).
  function ticksHeld(width, per) { return Math.min(7, Math.max(2, Math.floor(width / per))); }

  // fairband: `kept`, the index of the trailing twelve months' point, -1 without one: its tick
  // prints as the two ends' do, and a tick other than theirs within `every` slots of it is
  // dropped, so no two printed ticks stand fewer bars apart than before; it stands at least two
  // slots from either end on a chart of eight bars or more (spec 2026-11-15 6.5, 6.6).
  function periodLabel(d, i, n, most, kept) {
    var every = labelEvery(n, most);
    if (i === 0 || i === n - 1 || i === kept) return d.period;
    if (i % every !== 0) return '';
    if (n - 1 - i < every) return '';
    if (kept >= 0 && Math.abs(i - kept) < every) return '';
    return d.period;
  }

  function nearestIndex(event, node, n, left, right) {
    if (!node || n < 2) return 0;
    var box = node.getBoundingClientRect();
    var t = (event.clientX - box.left - left) / (right - left);
    return Math.max(0, Math.min(n - 1, Math.round(t * (n - 1))));
  }

  function Grid(props) {
    var p = props;
    return h('g', { className: 'fb-c__grid' }, p.ticks.map(function (t) {
      var y = p.scale(t);
      return h('g', { key: t },
        h('line', { x1: p.left, x2: p.right, y1: y, y2: y }),
        h('text', { className: 'fb-c__tick', x: p.left - 8, y: y + 3.5 }, p.format(t))
      );
    }));
  }

  function XAxis(props) {
    var p = props;
    // fairband: the trailing twelve months' tick, "to date", is always printed, as the ends' are
    // (spec 2026-11-15 6.5, 6.6); a series with no point of that kind labels as before.
    var kept = -1;
    p.series.forEach(function (d, i) { if (d.kind === 'trailing') kept = i; });
    return h('g', { className: 'fb-c__xaxis' },
      h('line', { className: 'fb-c__axisline', x1: p.left, x2: p.right, y1: p.y, y2: p.y }),
      p.series.map(function (d, i) {
        var text = periodLabel(d, i, p.series.length, p.most, kept);
        if (!text) return null;
        var mark = markFor(d.freshness);
        // fairband: `centred`, the chart's width, HistoryBars' with `values`: every label stands
        // centred under its bar, the two ends' too, moved inward only as far as keeps it inside
        // the drawing, a label 6.6px a character of the 11px mono and its stale mark two more
        // (spec 2026-12-17 slides view, 14). Without it the end labels keep their anchors.
        var half = (text.length + (mark ? 2 : 0)) * 6.6 / 2;
        var x = p.centred ? Math.min(Math.max(p.x(i), half), p.centred - half) : p.x(i);
        var end = p.centred ? null : i === 0 ? 'fb-c__tick--start'
          : (i === p.series.length - 1 ? 'fb-c__tick--end' : null);
        return h('text', { key: d.period, className: cx('fb-c__tick', end), x: x, y: p.y + 16 },
          text,
          mark ? h('tspan', { className: 'fb-c__stale fb-c__stale--' + d.freshness }, ' ' + mark) : null
        );
      })
    );
  }

  function Tip(props) {
    if (props.at == null) return null;
    return h('div', { className: 'fb-c__tip', style: { left: props.at + 'px' } }, props.children);
  }

  function DataTable(props) {
    if (!props.show) return null;
    return h('table', { className: 'fb-c__table' },
      h('thead', null, h('tr', null, props.head.map(function (c, i) {
        return h('th', { key: c, className: cx('label', i > 0 && 'fb-num') }, c);
      }))),
      h('tbody', null, props.rows.map(function (r) {
        return h('tr', { key: r[0] }, r.map(function (c, i) {
          return h('td', { key: i, className: cx(i === 0 ? 'figure-sm' : 'figure-sm fb-num') }, c);
        }));
      }))
    );
  }

  /* ----------------------------------------------------------- BandHistory */

  function BandHistory(props) {
    var p = props || {};
    var series = p.series || [];
    var n = series.length;
    var PH = p.height || 220;
    var wrap = React.useRef(null);
    var W = useMeasuredWidth(wrap, p.width || CW);
    var L = 56, R = W - 86, T = 12, B = T + PH, H = B + 30;
    var node = React.useRef(null);
    var hover = React.useState(null);
    var at = hover[0], setAt = hover[1];
    // fairband: `tidy` takes the all-zero decimals off the price's end label and the axis's
    // ticks, $100.00 as $100 and 1.0K as 1K (spec 2026-12-17 slides view, 9); the tooltip and the
    // table twin keep theirs. Absent, they are as before.
    var shown = p.tidy ? function (v) { return tidyZeros(money(v)); } : money;
    var axis = p.tidy ? function (v) { return tidyZeros(compact(v)); } : compact;

    // fairband: a period with no band in force, before the first snapshot or on a refused one,
    // draws the price alone: the band and its edges run over the periods that have one, a lone
    // period's half a period to each side within the plot, and the scale reads only the figures
    // there are (spec 2026-11-06 Tier 2, 18.4).
    var banded = function (d) { return d.fairLow != null && d.fairHigh != null; };
    var vals = [];
    series.forEach(function (d) {
      if (banded(d)) vals.push(d.fairLow, d.fairHigh);
      vals.push(d.price);
    });
    var ticks = niceTicks(Math.min.apply(null, vals), Math.max.apply(null, vals), 4);
    var lo = ticks[0], hi = ticks[ticks.length - 1];
    var X = function (i) { return n < 2 ? (L + R) / 2 : L + (R - L) * i / (n - 1); };
    var Y = function (v) { return B - (B - T) * (v - lo) / (hi - lo); };

    var runs = [], run = null;
    series.forEach(function (d, i) {
      if (!banded(d)) { run = null; return; }
      if (!run) { run = []; runs.push(run); }
      run.push(i);
    });
    var half = n < 2 ? (R - L) / 2 : (R - L) / (n - 1) / 2;
    var edge = function (r, key) {
      var pts = r.map(function (i) { return [X(i), series[i][key]]; });
      if (pts.length > 1) return pts;
      return [[Math.max(L, pts[0][0] - half), pts[0][1]], [Math.min(R, pts[0][0] + half), pts[0][1]]];
    };
    var points = function (pts) {
      return pts.map(function (q) { return q[0] + ',' + Y(q[1]); }).join(' ');
    };
    var line = series.map(function (d, i) { return X(i) + ',' + Y(d.price); }).join(' ');
    var last = series[n - 1] || {};
    var cur = at == null ? null : series[at];

    return h('figure', { className: 'fb-c' },
      h('figcaption', { className: 'fb-c__head' },
        h('span', { className: 'fb-c__title heading' }, p.title || 'Price against the fair band'),
        h('span', { className: 'fb-c__sub caption' },
          p.subtitle || 'Band from the phase model, recomputed each quarter'),
        h(BasisChip, { basis: p.basis || 'mechanical', compact: true })
      ),
      h('div', { className: 'fb-c__plot', ref: wrap },
        h('svg', {
          ref: node, className: 'fb-c__svg', width: W, height: H,
          viewBox: '0 0 ' + W + ' ' + H, role: 'img',
          'aria-label': (p.title || 'Price against the fair band') + ' — ' + n + ' periods',
          onMouseMove: function (e) { setAt(nearestIndex(e, node.current, n, L, R)); },
          onMouseLeave: function () { setAt(null); }
        },
          h(Grid, { ticks: ticks, scale: Y, left: L, right: R, format: axis }),
          runs.map(function (r, k) {
            var top = edge(r, 'fairHigh'), bottom = edge(r, 'fairLow');
            return h(React.Fragment, { key: k },
              h('polygon', { className: 'fb-c__band', points: points(top.concat(bottom.slice().reverse())) }),
              h('polyline', { className: 'fb-c__bandedge', points: points(top) }),
              h('polyline', { className: 'fb-c__bandedge', points: points(bottom) }));
          }),
          h('polyline', { className: 'fb-c__line fb-c__line--price', points: line }),
          cur ? h('line', { className: 'fb-c__crosshair', x1: X(at), x2: X(at), y1: T, y2: B }) : null,
          cur ? h('circle', { className: 'fb-c__dot fb-c__dot--price', cx: X(at), cy: Y(cur.price), r: 4.5 }) : null,
          h('circle', { className: 'fb-c__dot fb-c__dot--price', cx: X(n - 1), cy: Y(last.price), r: 4.5 }),
          h('text', { className: 'fb-c__endlabel', x: X(n - 1) + 12, y: Y(last.price) + 4 }, shown(last.price)),
          // fairband: the axis carries as many ticks as the plot's width holds, one to 64px, a
          // quarter's tick ("Q4 2021") being wider than a year's, so the Research tab's price
          // chart, about 372px wide at a 1,440px window, prints no tick into the next
          // (spec 2026-11-17 research tab, 7.9).
          h(XAxis, { series: series, x: X, y: B, left: L, right: R, most: ticksHeld(R - L, 64) })
        ),
        h(Tip, { at: cur ? X(at) : null },
          h('span', { className: 'label' }, cur ? cur.period : ''),
          cur ? h('span', { className: 'figure-sm' }, 'price ' + money(cur.price)) : null,
          cur ? h('span', { className: 'figure-sm' }, banded(cur)
            ? 'band ' + money(cur.fairLow) + ' – ' + money(cur.fairHigh) : 'no band') : null
        )
      ),
      h(DataTable, {
        show: p.tableView,
        head: ['Period', 'Price', 'Band low', 'Band high'],
        rows: series.map(function (d) {
          return [d.period, money(d.price), money(d.fairLow), money(d.fairHigh)];
        })
      })
    );
  }

  /* -------------------------------------------------------- MultipleHistory */

  // fairband: a multiple's history against its own average, the P/E's on a company report
  // (spec 2026-11-06 Tier 2, 18.4 and 13.7), in BandHistory's marks and tokens: the series a line
  // in chart-1, 2px with round joins and caps, a null value a gap in it (a point alone between
  // gaps a dot of the line's width); the average a 1px solid chart-context reference line,
  // labelled at its right end in ink-faint, outside the plot as SpreadChart labels its hurdle,
  // `averageLabel` over the figure, moved clear of the last value's label; the last value labelled
  // at the line's end in ink beside the end marker and its surface-raised ring; chart-grid solid
  // and the ticks bare, the unit in the labels alone; as many period labels as fit the width; a
  // crosshair and a tooltip; the table twin, period and value, behind `tableView`. One series, so
  // no legend: the title names it.
  function MultipleHistory(props) {
    var p = props || {};
    var series = p.series || [];
    var n = series.length;
    var PH = p.height || 180;
    var wrap = React.useRef(null);
    var W = useMeasuredWidth(wrap, p.width || CW);
    var L = 56, R = W - 86, T = 12, B = T + PH, H = B + 30;
    var node = React.useRef(null);
    var hover = React.useState(null);
    var at = hover[0], setAt = hover[1];
    var unit = p.unit == null ? 'x' : p.unit;
    // fairband: `tidy` takes the all-zero decimals off every figure `label` writes, the last
    // value's and the average's labels, the tooltip's and the table twin's, 25.0x as 25x (spec
    // 2026-12-17 slides view, 9); a figure with any other decimal keeps it. Absent, they are as
    // before. Its ticks write none below a thousand.
    var label = function (v) {
      if (v == null) return '—';
      var written = signed(Number(v).toFixed(1)) + unit;
      return p.tidy ? tidyZeros(written) : written;
    };

    var vals = [];
    series.forEach(function (d) { if (d.value != null) vals.push(d.value); });
    if (p.average != null) vals.push(p.average);
    var ticks = niceTicks(Math.min.apply(null, vals), Math.max.apply(null, vals), 4);
    var lo = ticks[0], hi = ticks[ticks.length - 1];
    var X = function (i) { return n < 2 ? (L + R) / 2 : L + (R - L) * i / (n - 1); };
    var Y = function (v) { return B - (B - T) * (v - lo) / (hi - lo); };

    var runs = [], run = null, end = -1;
    series.forEach(function (d, i) {
      if (d.value == null) { run = null; return; }
      if (!run) { run = []; runs.push(run); }
      run.push(X(i) + ',' + Y(d.value));
      end = i;
    });
    var last = end < 0 ? null : series[end];
    var avg = p.average == null ? null : Y(p.average);
    var named = avg;
    if (avg != null && last && Math.abs(Y(last.value) - avg) < 30) {
      named = avg <= Y(last.value) ? Y(last.value) - 30 : Y(last.value) + 30;
      if (named - 12 < 0) named = Y(last.value) + 30;
    }
    if (named != null) named = Math.min(named, H - 13); // its figure's baseline at most H - 2
    var cur = at == null ? null : series[at];
    // As many period labels as fit: the axis's text is 11px mono, 6.6px a character, and a label
    // needs its own width and half its neighbour's, the first and the last anchored at the ends.
    var widest = 0;
    series.forEach(function (d) { widest = Math.max(widest, String(d.period).length); });
    var most = Math.max(1, Math.floor((R - L) / (widest * 6.6 * 1.5 + 12)));

    return h('figure', { className: 'fb-c' },
      h('figcaption', { className: 'fb-c__head' },
        h('span', { className: 'fb-c__title heading' }, p.title),
        p.subtitle ? h('span', { className: 'fb-c__sub caption' }, p.subtitle) : null,
        h(BasisChip, { basis: p.basis || 'mechanical', compact: true })
      ),
      h('div', { className: 'fb-c__plot', ref: wrap },
        h('svg', {
          ref: node, className: 'fb-c__svg', width: W, height: H,
          viewBox: '0 0 ' + W + ' ' + H, role: 'img',
          'aria-label': p.title + ' — ' + n + ' periods',
          onMouseMove: function (e) { setAt(nearestIndex(e, node.current, n, L, R)); },
          onMouseLeave: function () { setAt(null); }
        },
          h(Grid, { ticks: ticks, scale: Y, left: L, right: R, format: compact }),
          avg == null ? null : h('line', { className: 'fb-c__ref', x1: L, x2: R, y1: avg, y2: avg }),
          avg == null ? null : h('text', { className: 'fb-c__endlabel fb-c__endlabel--context' },
            h('tspan', { x: R + 12, y: named - 2 }, p.averageLabel || 'average'),
            h('tspan', { x: R + 12, y: named + 11 }, label(p.average))),
          runs.map(function (r, k) {
            return h('polyline', {
              key: k, className: 'fb-c__line fb-c__line--1',
              points: (r.length === 1 ? r.concat(r) : r).join(' ')
            });
          }),
          cur ? h('line', { className: 'fb-c__crosshair', x1: X(at), x2: X(at), y1: T, y2: B }) : null,
          cur && cur.value != null
            ? h('circle', { className: 'fb-c__dot fb-c__dot--1', cx: X(at), cy: Y(cur.value), r: 4.5 }) : null,
          last ? h('circle', { className: 'fb-c__dot fb-c__dot--1', cx: X(end), cy: Y(last.value), r: 4.5 }) : null,
          last ? h('text', { className: 'fb-c__endlabel', x: X(end) + 12, y: Y(last.value) + 4 }, label(last.value)) : null,
          h(XAxis, { series: series, x: X, y: B, left: L, right: R, most: most })
        ),
        h(Tip, { at: cur ? X(at) : null },
          h('span', { className: 'label' }, cur ? cur.period : ''),
          cur ? h('span', { className: 'figure-sm' }, cur.value == null ? 'no value' : label(cur.value)) : null
        )
      ),
      h(DataTable, {
        show: p.tableView,
        head: ['Period', p.title || 'Value'],
        rows: series.map(function (d) { return [d.period, label(d.value)]; })
      })
    );
  }

  /* ------------------------------------------------------------ HistoryBars */

  function columnPath(x, w, yVal, yZero, r) {
    var up = yVal <= yZero;
    r = Math.min(r, w / 2, Math.abs(yZero - yVal));
    var e = up ? yVal + r : yVal - r;
    return 'M' + x + ',' + yZero + ' V' + e +
      ' Q' + x + ',' + yVal + ' ' + (x + r) + ',' + yVal +
      ' H' + (x + w - r) + ' Q' + (x + w) + ',' + yVal + ' ' + (x + w) + ',' + e +
      ' V' + yZero + ' Z';
  }

  // fairband: where a point's box and the bar's figure stand at one bar of a chart with a line
  // over its bars, so that no figure crosses a bar's top, the baseline, the line or the other's
  // box (spec 2026-12-17 slides view, 14). `top` is the bar's top, `point` the line's point,
  // `reach` the line's height at the box's two edges, `base` the baseline, `bottom` the period
  // axis's line, under which its ticks stand, and `figured` whether the bar carries a figure,
  // its baseline 7px over the top and its type 12px. The box, 17px high, stands 5px over its
  // point, a point below zero's 5px under it; where that crosses the bar's top, the bar's figure
  // or the line, or leaves its point's side of the baseline, on the other side; where neither
  // holds, it stays next to its point with the line under a corner: a point below zero's under
  // it, wholly under the baseline, and a point above zero's over the bar's figure, or its top,
  // where that box stands over the point as clear of it as its own and within a box's height,
  // else over the point. Where the point or its box over it meets the bar's figure, the figure
  // is lifted over the box. Answers the box's top and the figure's lift; HistoryBars keeps the
  // box in the drawing.
  function overPlace(top, point, reach, base, bottom, figured) {
    var figure = figured ? [top - 17, top - 5] : null;
    var line = [Math.min(reach[0], reach[1], point) - 3, Math.max(reach[0], reach[1], point) + 3];
    var meets = function (a, b) { return !!b && a[0] < b[1] && b[0] < a[1]; };
    var side = point > base ? function (box) { return box[0] >= base + 3; }
      : function (box) { return box[1] <= base - 3; };
    var free = function (box) {
      return !meets(box, figure) && !meets(box, [top - 3, top + 3]) && side(box) &&
        !meets(box, line) && box[1] <= bottom + 4;
    };
    var over = [point - 27, point - 10], under = [point + 10, point + 27];
    var lifted = { box: over[0], lift: over[0] - 5 - (top - 7) };
    if (meets([point - 5, point + 5], figure)) return lifted;
    var sides = point > base ? [under, over] : [over, under];
    if (free(sides[0])) return { box: sides[0][0], lift: 0 };
    if (free(sides[1])) return { box: sides[1][0], lift: 0 };
    if (point > base) return { box: under[0], lift: 0 };
    var high = (figure ? figure[0] : top - 3) - 20, gap = point - (high + 17);
    if (gap >= 10 && gap <= 17) return { box: high, lift: 0 };
    return meets(over, figure) ? lifted : { box: over[0], lift: 0 };
  }

  // fairband: a figure HistoryBars writes on a bar or a point of its line, with the minus sign,
  // U+2212, as the bundle's other formats write it, where its format wrote a hyphen (`compact`
  // does), and no sign on a negative zero (spec 2026-12-17 slides view, 14).
  function withMinus(s) { return signed(String(s)); }

  function HistoryBars(props) {
    var p = props || {};
    var series = p.series || [];
    var n = series.length;
    var PH = p.height || 180;
    var wrap = React.useRef(null);
    var W = useMeasuredWidth(wrap, p.width || CW);
    var L = 56, R = W - 16, T = 12, B = T + PH, H = B + 30;
    var hover = React.useState(null);
    var at = hover[0], setAt = hover[1];
    var fmt = p.format || compact;
    // fairband: `values`, a figure on each bar, for a slide, which has no hover: the chart draws
    // no grid and no axis of values, since each bar states its own, so the plot starts as near
    // the left edge as it ends at the right; the bars run from zero to their largest value and
    // their lowest, with a figure's room over the one and under the other; the last bar that is
    // not an estimate takes the heavier figure (spec 2026-12-17 slides view, 14).
    if (p.values) L = 16;

    var values = series.map(function (d) { return d.value; });
    var signed = values.some(function (v) { return v < 0; });
    var ticks = niceTicks(Math.min(0, Math.min.apply(null, values)),
      Math.max(0, Math.max.apply(null, values)), 4);
    var lo = ticks[0], hi = ticks[ticks.length - 1];
    if (p.values) {
      lo = Math.min(0, Math.min.apply(null, values));
      hi = Math.max(0, Math.max.apply(null, values));
      if (hi === lo) hi = lo + 1;
    }
    // fairband: a point's `line`, a second measure drawn as a line over the bars, the operating
    // margin over revenue on a slide, the one chart that holds two (the founder's decision 10): a
    // linear scale of its own with no axis, its zero on the bars' baseline, `top` twice its
    // largest value. A point below zero raises the baseline to leave the line the room its
    // lowest point needs, at most two fifths of the plot, and the bars take the room above it; a
    // pixel of the line is worth the larger of what the two rooms need. A series with a bar
    // below zero draws no line (spec 2026-12-17 slides view, 14).
    var lines = [];
    if (!signed) series.forEach(function (d) { if (d.line != null) lines.push(d.line); });
    var lined = lines.length > 0;
    var lineFmt = function (v) { return withMinus((p.lineFormat || compact)(v)); };
    var lineLo = lined ? Math.max(0, -Math.min.apply(null, lines)) : 0;
    var lineTop = (lined ? Math.max(0, 2 * Math.max.apply(null, lines)) : 0) || lineLo || 1;
    var base = B - PH * Math.min(0.4, lineLo / (lineLo + lineTop));
    var per = Math.max(lineTop / (base - T), lineLo > 0 ? lineLo / (B - base) : 0);
    var LY = function (v) { return base - v / per; };
    // A line below zero has its lowest point on the plot's bottom, so the period axis stands a
    // box's room under it, 30px, for that point's box under it.
    var axis = B + (base < B ? 30 : 0);
    H = axis + 30;
    var low = base - (p.values && lo < 0 ? 16 : 0), high = T + (p.values ? 16 : 0);
    var Y = function (v) { return low - (low - high) * (v - lo) / (hi - lo); };
    var slot = (R - L) / Math.max(n, 1);
    var bw = Math.min(24, slot - 10);
    var X = function (i) { return L + slot * i + (slot - bw) / 2; };
    var zero = Y(0);
    var cur = at == null ? null : series[at];
    // fairband: the value stands on the last bar that is not an estimate, so the figure a reader
    // sees first is a reported one; a chart of estimates alone prints none (spec 2026-11-15 6.6).
    var capped = -1;
    series.forEach(function (d, i) { if (d.kind !== 'estimate') capped = i; });
    // fairband: with `values`, the period axis names every bar where each label fits its slot
    // with 8px to spare, since a bar that states its value on a printed slide must state its
    // period too: a label is 6.6px a character of the axis's 11px mono, its stale mark two more,
    // and every label stands centred under its bar (XAxis's `centred`), so a label that fits its
    // slot stands clear of the drawing's edges too. Where they do not fit, and without `values`,
    // the shared rule holds (spec 2026-12-17 slides view, 14).
    var widest = 0;
    series.forEach(function (d) {
      widest = Math.max(widest, String(d.period).length + (markFor(d.freshness) ? 2 : 0));
    });
    var named = !!p.values && n > 1 && slot >= widest * 6.6 + 8;
    // fairband: the line's path, broken where a point has no line, and where each point's box and
    // its bar's figure stand (overPlace; spec 2026-12-17 slides view, 14).
    var path = '';
    series.forEach(function (d, i) {
      if (!lined || d.line == null) return;
      var joined = i > 0 && series[i - 1].line != null;
      path += (joined ? ' L' : (path ? ' M' : 'M')) + (X(i) + bw / 2) + ',' + LY(d.line);
    });
    var placed = series.map(function (d, i) {
      if (!lined || d.line == null) return null;
      var y = LY(d.line), text = lineFmt(d.line), w = text.length * 6.6 + 10;
      var edge = function (e) {
        return e && e.line != null ? y + (LY(e.line) - y) * Math.min(1, w / 2 / slot) : y;
      };
      var place = overPlace(Y(d.value), y, [edge(series[i - 1]), edge(series[i + 1])], base, axis,
        !!p.values || i === capped);
      // Every box stays inside the drawing, a lifted figure moving with it.
      var box = Math.min(Math.max(place.box, 0), H - 17);
      if (place.lift) place.lift += box - place.box;
      place.box = box;
      place.text = text;
      place.w = w;
      return place;
    });
    var lift = function (i) { return placed[i] ? placed[i].lift : 0; };

    return h('figure', { className: 'fb-c' },
      h('figcaption', { className: 'fb-c__head' },
        h('span', { className: 'fb-c__title heading' }, p.title),
        p.unit ? h('span', { className: 'fb-c__sub caption' }, p.unit) : null,
        h(BasisChip, { basis: p.basis || 'mechanical', compact: true })
      ),
      // fairband: a line brings a legend under the title, the bars' name and the line's (spec
      // 2026-12-17 slides view, 14).
      lined ? h('ul', { className: 'fb-c__legend' },
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--bar' }),
          h('span', { className: 'label' }, p.name || p.title)),
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--over' }),
          h('span', { className: 'label' }, p.lineName))
      ) : null,
      h('div', { className: 'fb-c__plot', ref: wrap },
        h('svg', {
          className: 'fb-c__svg', width: W, height: H,
          viewBox: '0 0 ' + W + ' ' + H, role: 'img',
          // fairband: `by`, what the bars run by, "period" where a bar is not a fiscal year and
          // "quarter" on a chart of quarters; "fiscal year" when absent (spec 2026-11-15 6.6).
          'aria-label': p.title + ' by ' + (p.by || 'fiscal year')
        },
          // fairband: with `values` no grid; the zero line where a line's point below zero
          // raises the baseline too (spec 2026-12-17 slides view, 14).
          p.values ? null : h(Grid, { ticks: ticks, scale: Y, left: L, right: R, format: fmt }),
          signed || base < B
            ? h('line', { className: 'fb-c__zero', x1: L, x2: R, y1: zero, y2: zero }) : null,
          h('g', null, series.map(function (d, i) {
            // fairband: `inverse`, a measure whose lower values are the better ones (net debt over
            // EBITDA, the share count's change), takes the diverging pair the other way round:
            // chart-pos below zero, chart-neg above (spec 2026-11-06 Tier 2, 18.4).
            var good = p.inverse ? d.value < 0 : d.value >= 0;
            var cls = !signed ? 'fb-c__bar'
              : (good ? 'fb-c__bar fb-c__bar--pos' : 'fb-c__bar fb-c__bar--neg');
            return h('path', {
              key: d.period,
              // fairband: a bar that is not a fiscal year takes its kind's class beside the
              // sign's: `trailing`, the trailing twelve months, `estimate`, an analysts' estimate
              // (spec 2026-11-15 6.6).
              className: cx(cls, d.kind && 'fb-c__bar--' + d.kind, at === i && 'is-hovered'),
              d: columnPath(X(i), bw, Y(d.value), zero, 4),
              onMouseEnter: function () { setAt(i); },
              onMouseLeave: function () { setAt(null); }
            });
          })),
          // fairband: the line over the bars on a ring of the ground, so it reads over a bar, a
          // dot a point and the point's figure in a box on the ground; the bars' figures are drawn
          // after it, so their halos break the line under them (spec 2026-12-17 slides view, 14).
          lined ? h('path', { className: 'fb-c__overhalo', d: path }) : null,
          lined ? h('path', { className: 'fb-c__over', d: path }) : null,
          lined ? h('g', null, series.map(function (d, i) {
            if (d.line == null) return null;
            var x = X(i) + bw / 2, place = placed[i];
            return h('g', { key: d.period },
              h('circle', { className: 'fb-c__overdot', cx: x, cy: LY(d.line), r: 4 }),
              h('rect', {
                className: 'fb-c__overbox', x: x - place.w / 2, y: place.box, width: place.w,
                height: 17, rx: 3
              }),
              h('text', { className: 'fb-c__overvalue', x: x, y: place.box + 12.5 }, place.text));
          })) : null,
          // fairband: with `values`, a figure on each bar where the cap value stands on its one,
          // the last bar's that is not an estimate the heavier, lifted over a point's box where the
          // point sits in it (spec 2026-12-17 slides view, 14).
          p.values ? h('g', null, series.map(function (d, i) {
            return h('text', {
              key: d.period,
              className: cx('fb-c__barvalue', i === capped && 'fb-c__barvalue--last'),
              x: X(i) + bw / 2, y: Y(d.value) + (d.value < 0 ? 14 : -7) + lift(i)
            }, withMinus(fmt(d.value)));
          })) : null,
          // fairband: the value on `capped`, the last bar that is not an estimate (spec 2026-11-15 6.6).
          // fairband: none under `values`, which writes it with the others, and lifted over a
          // point's box as they are (spec 2026-12-17 slides view, 14).
          p.values || capped < 0 ? null : h('text', {
            className: 'fb-c__capvalue', x: X(capped) + bw / 2,
            y: Y(series[capped].value) + (series[capped].value < 0 ? 14 : -7) + lift(capped)
          }, fmt(series[capped].value)),
          // fairband: the axis carries as many ticks as the plot's width holds, one to 70px, the
          // room the last year's tick and "to date", anchored at its end, need side by side, so a
          // chart as narrow as the Research tab's (320px to about 420px) thins its year ticks
          // rather than print the last year's into the trailing twelve months' ("2026to date").
          // At the report page's 550px six bars, eight and nine print as before; seven print
          // every other tick, and all seven from 562px
          // (spec 2026-11-17 research tab, 7.9).
          // fairband: with `values`, every label centred under its bar inside the chart's width,
          // and a label under every bar where they fit (`named`; spec 2026-12-17 slides view, 14).
          h(XAxis, Object.assign({
            series: series, x: function (i) { return X(i) + bw / 2; }, y: axis, left: L, right: R,
            centred: p.values ? W : null,
            most: ticksHeld(R - L, 70)
          }, named ? { most: n } : null))
        ),
        h(Tip, { at: cur ? X(at) + bw / 2 : null },
          // fairband: the tooltip names a point by its `label`, the period in words, and by the
          // period when it has none (spec 2026-11-15 6.6).
          h('span', { className: 'label' }, cur ? cur.label || cur.period : ''),
          cur ? h('span', { className: 'figure-sm' }, fmt(cur.value) + (p.unit ? ' ' + p.unit : '')) : null,
          cur && cur.freshness && cur.freshness !== 'current'
            ? h('span', { className: 'caption' }, FRESHNESS[cur.freshness].word) : null
        )
      ),
      h(DataTable, {
        show: p.tableView,
        // fairband: a line brings its column to the table twin, under its name, an em dash where
        // a point has none (spec 2026-12-17 slides view, 14).
        head: ['Period', p.title || 'Value'].concat(lined ? [p.lineName || 'Line'] : []),
        rows: series.map(function (d) {
          // fairband: the table twin names a point by its `label`, the period in words, and by
          // the period when it has none (spec 2026-11-15 6.6).
          return [(d.label || d.period) + markFor(d.freshness), fmt(d.value)];
        }).map(function (row, i) {
          var v = series[i].line;
          return lined ? row.concat(v == null ? '—' : lineFmt(v)) : row;
        })
      })
    );
  }

  /* ------------------------------------------------------------ SpreadChart */

  function SpreadChart(props) {
    var p = props || {};
    var series = p.series || [];
    var n = series.length;
    var PH = p.height || 180;
    var wrap = React.useRef(null);
    var W = useMeasuredWidth(wrap, p.width || CW);
    var L = 56, R = W - 78, T = 12, B = T + PH, H = B + 30;
    var node = React.useRef(null);
    var hover = React.useState(null);
    var at = hover[0], setAt = hover[1];

    var vals = [];
    series.forEach(function (d) { vals.push(d.roic, d.wacc); });
    var ticks = niceTicks(Math.min.apply(null, vals), Math.max.apply(null, vals), 4);
    var lo = ticks[0], hi = ticks[ticks.length - 1];
    var X = function (i) { return n < 2 ? (L + R) / 2 : L + (R - L) * i / (n - 1); };
    var Y = function (v) { return B - (B - T) * (v - lo) / (hi - lo); };

    var pts = [];
    series.forEach(function (d, i) {
      pts.push({ t: i, roic: d.roic, wacc: d.wacc });
      var next = series[i + 1];
      if (!next) return;
      var d0 = d.roic - d.wacc, d1 = next.roic - next.wacc;
      if ((d0 > 0 && d1 < 0) || (d0 < 0 && d1 > 0)) {
        var f = d0 / (d0 - d1);
        var meet = d.wacc + (next.wacc - d.wacc) * f;
        pts.push({ t: i + f, roic: meet, wacc: meet });
      }
    });

    var runs = [], run = null, carry = null;
    pts.forEach(function (pt) {
      var gap = pt.roic - pt.wacc;
      if (Math.abs(gap) < 1e-9) {
        if (run) run.pts.push(pt);
        carry = pt; run = null;
        return;
      }
      var sign = gap > 0 ? 'pos' : 'neg';
      if (!run || run.sign !== sign) {
        run = { sign: sign, pts: carry ? [carry] : [] };
        runs.push(run);
      }
      run.pts.push(pt);
      carry = null;
    });

    var area = function (r) {
      return r.pts.map(function (pt) { return X(pt.t) + ',' + Y(pt.roic); })
        .concat(r.pts.slice().reverse().map(function (pt) { return X(pt.t) + ',' + Y(pt.wacc); }))
        .join(' ');
    };

    var last = series[n - 1] || {};
    var cur = at == null ? null : series[at];
    // fairband: `hurdleLabel`, the hurdle's name in the legend, the tooltip and the table twin,
    // "WACC" when absent: the Research tab's is the policy's required return, "Hurdle rate" as the
    // export's returns table names it (spec 2026-11-06 Tier 2, 18.4).
    var hurdle = p.hurdleLabel || 'WACC';
    // fairband: `tidy` takes the all-zero decimals off the two end labels, 9.0% as 9% (spec
    // 2026-12-17 slides view, 9); absent, they are as before.
    var endLabel = function (v) { return p.tidy ? tidyZeros(pct(v)) : pct(v); };

    return h('figure', { className: 'fb-c' },
      h('figcaption', { className: 'fb-c__head' },
        h('span', { className: 'fb-c__title heading' },
          p.title || 'Return on capital against cost of capital'),
        h('span', { className: 'fb-c__sub caption' }, p.subtitle || 'The gap is the subject'),
        h(BasisChip, { basis: p.basis || 'mechanical', compact: true })
      ),
      h('ul', { className: 'fb-c__legend' },
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--1' }), h('span', { className: 'label' }, 'ROIC')),
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--context' }), h('span', { className: 'label' }, hurdle)),
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--pos' }), h('span', { className: 'label' }, 'creating value')),
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--neg' }), h('span', { className: 'label' }, 'destroying value'))
      ),
      h('div', { className: 'fb-c__plot', ref: wrap },
        h('svg', {
          ref: node, className: 'fb-c__svg', width: W, height: H,
          viewBox: '0 0 ' + W + ' ' + H, role: 'img',
          'aria-label': 'Return on invested capital against cost of capital, ' + n + ' periods',
          onMouseMove: function (e) { setAt(nearestIndex(e, node.current, n, L, R)); },
          onMouseLeave: function () { setAt(null); }
        },
          h(Grid, { ticks: ticks, scale: Y, left: L, right: R, format: function (t) { return pct(t, 0); } }),
          h('g', null, runs.map(function (r, i) {
            return h('polygon', { key: i, className: 'fb-c__spread fb-c__spread--' + r.sign, points: area(r) });
          })),
          h('polyline', {
            className: 'fb-c__line fb-c__line--context',
            points: series.map(function (d, i) { return X(i) + ',' + Y(d.wacc); }).join(' ')
          }),
          h('polyline', {
            className: 'fb-c__line fb-c__line--1',
            points: series.map(function (d, i) { return X(i) + ',' + Y(d.roic); }).join(' ')
          }),
          cur ? h('line', { className: 'fb-c__crosshair', x1: X(at), x2: X(at), y1: T, y2: B }) : null,
          h('circle', { className: 'fb-c__dot fb-c__dot--1', cx: X(n - 1), cy: Y(last.roic), r: 4.5 }),
          h('text', { className: 'fb-c__endlabel', x: X(n - 1) + 12, y: Y(last.roic) + 4 }, endLabel(last.roic)),
          h('text', { className: 'fb-c__endlabel fb-c__endlabel--context', x: X(n - 1) + 12, y: Y(last.wacc) + 4 }, endLabel(last.wacc)),
          // fairband: the axis carries as many ticks as the plot's width holds, one to 56px, a
          // year's tick, so no chart of the Research tab prints more year ticks than its width
          // holds (spec 2026-11-17 research tab, 7.9).
          h(XAxis, { series: series, x: X, y: B, left: L, right: R, most: ticksHeld(R - L, 56) })
        ),
        h(Tip, { at: cur ? X(at) : null },
          h('span', { className: 'label' }, cur ? cur.period : ''),
          cur ? h('span', { className: 'figure-sm' }, 'ROIC ' + pct(cur.roic)) : null,
          cur ? h('span', { className: 'figure-sm' }, hurdle + ' ' + pct(cur.wacc)) : null,
          // fairband: the spread's sign in the delta's colours (classifier-designation spec 7.3).
          cur ? h('span', { className: cx('label', cur.roic >= cur.wacc ? 'fb-delta--up' : 'fb-delta--down') },
            (cur.roic >= cur.wacc ? '+' : '') + pct(cur.roic - cur.wacc) + ' spread') : null
        )
      ),
      h(DataTable, {
        show: p.tableView,
        head: ['Period', 'ROIC', hurdle, 'Spread'],
        rows: series.map(function (d) {
          return [d.period, pct(d.roic), pct(d.wacc), (d.roic >= d.wacc ? '+' : '') + pct(d.roic - d.wacc)];
        })
      })
    );
  }

  /* -------------------------------------------------------- SensitivityGrid */

  var SENS_STOPS = [0.02, 0.10, 0.30];

  function sensStep(value, price) {
    // fairband: a pair the engine valued none at has no fill and reads as an em dash, never as
    // far below the price (spec 2026-11-06 Tier 2, 18.4).
    if (value == null) return 'none';
    if (!price) return 'mid';
    var d = (value - price) / price;
    var a = Math.abs(d);
    if (a < SENS_STOPS[0]) return 'mid';
    return (d > 0 ? 'pos' : 'neg') + '-' + (a < SENS_STOPS[1] ? 1 : a < SENS_STOPS[2] ? 2 : 3);
  }

  function SensitivityGrid(props) {
    var p = props || {};
    var rows = p.rows || [], cols = p.cols || [], cells = p.cells || [];
    var price = p.price, current = p.current || {};
    // fairband: `tidy` takes the all-zero decimals off each cell's figure and the subtitle's
    // price, $120.00 as $120 (spec 2026-12-17 slides view, 9); the cells' titles keep theirs.
    // Absent, every figure is as before.
    var shown = p.tidy ? function (v) { return tidyZeros(money(v)); } : money;

    return h('figure', { className: 'fb-c fb-sens' },
      h('figcaption', { className: 'fb-c__head' },
        h('span', { className: 'fb-c__title heading' }, p.title || 'Value per share by assumption'),
        h('span', { className: 'fb-c__sub caption' },
          p.subtitle || ('against a price of ' + shown(price))),
        h(BasisChip, { basis: p.basis || 'mechanical', compact: true })
      ),
      h('table', { className: 'fb-sens__grid' },
        h('caption', { className: 'caption' },
          (p.rowLabel || 'Terminal growth') + ' × ' + (p.colLabel || 'Discount rate') +
          '. Every cell carries its value; the ring marks the assumption in force.'),
        h('thead', null, h('tr', null,
          h('th', { className: 'label' }, ''),
          cols.map(function (c) { return h('th', { key: c, className: 'label fb-num' }, c); })
        )),
        h('tbody', null, rows.map(function (r, ri) {
          return h('tr', { key: r },
            h('th', { className: 'label fb-num', scope: 'row' }, r),
            cols.map(function (c, ci) {
              var v = (cells[ri] || [])[ci];
              var step = sensStep(v, price);
              var isNow = current.row === ri && current.col === ci;
              return h('td', {
                key: c,
                className: cx('fb-sens__cell', 'fb-sens__cell--' + step, isNow && 'is-current'),
                title: (p.rowLabel || 'g') + ' ' + r + ' · ' + (p.colLabel || 'r') + ' ' + c +
                  ' → ' + money(v) + (isNow ? ' · in force' : '')
              }, h('span', { className: 'figure-sm' }, shown(v)));
            })
          );
        }))
      ),
      h('ul', { className: 'fb-c__legend fb-sens__scale' },
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--neg3' }), h('span', { className: 'label' }, 'well below price')),
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--mid' }), h('span', { className: 'label' }, 'at price')),
        h('li', null, h('span', { className: 'fb-c__key fb-c__key--pos3' }), h('span', { className: 'label' }, 'well above price'))
      )
    );
  }

  global.Fairband = {
    AppHeader: AppHeader,
    Mark: Mark,
    RunProgress: RunProgress,
    ScreenTable: ScreenTable,
    BandHistory: BandHistory,
    // fairband: the multiples history chart (spec 2026-11-06 Tier 2, 18.4).
    MultipleHistory: MultipleHistory,
    HistoryBars: HistoryBars,
    SpreadChart: SpreadChart,
    SensitivityGrid: SensitivityGrid,
    PhaseBadge: PhaseBadge,
    BandMeter: BandMeter,
    ValueCell: ValueCell,
    ValueBridge: ValueBridge,
    ValidityWindow: ValidityWindow,
    PrincipalChip: PrincipalChip,
    BasisChip: BasisChip,
    OverrideRecord: OverrideRecord,
    ReportReader: ReportReader,
    // fairband: the hover of a mechanical value and the warnings mark, for the screen's Mechanical
    // column, the drawer and the company page (spec 2026-11-19 7.5).
    warningsHover: warningsHover,
    WarningMark: WarningMark,
    // fairband: the reader of a section's text in the two steps ReportReader takes, the blocks
    // and one block's element, for a page that lays the blocks out itself
    // (spec 2026-11-17 research tab, 9).
    reportText: { read: readBlocks, draw: drawBlock },
    ProposalCard: ProposalCard,
    ConfirmDialog: ConfirmDialog,
    TaggedInput: TaggedInput,
    Button: Button,
    PHASES: PHASES,
    // fairband: the five price-vs-value words, for the drawer's caption.
    DESIGNATION: DESIGNATION,
    DEFAULT_COLUMNS: DEFAULT_COLUMNS,
    // fairband: every column's key in catalog order, so a page can drop a saved key it no
    // longer knows.
    COLUMN_KEYS: COLUMNS.map(function (c) { return c.key; }),
    // fairband: what each column holds, by its key, the words of its head's title (the founder,
    // 2026-12-08).
    COLUMN_HELP: COLUMN_HELP,
    // fairband: the Quality rank's whole number, its bar's filled segments, its parts, its bar
    // and its tooltip with the tooltip's place, for the Screen's column and the company page
    // (spec 2026-12-27 quality rank, 10 and 11).
    formatRank: formatRank,
    qualitySegments: qualitySegments,
    QUALITY_PARTS: QUALITY_PARTS,
    qualityTipPlace: qualityTipPlace,
    QualityTip: QualityTip,
    QualityBar: QualityBar,
    // fairband: the Quality filter's bands (B-484).
    QUALITY_BANDS: QUALITY_BANDS,
    CAPS: CAPS,
    SECTORS: SECTORS,
    EMPTY_FILTERS: EMPTY_FILTERS,
    formatDate: readable,
    formatMoney: money,
    // fairband: the extra columns' percentage, for the detail drawer.
    formatPercent: percent,
    // fairband: the portfolio's default columns and the formats of its figures, for its head and
    // its list of transactions (spec 2026-12-09 portfolio, 10.2, 10.3 and 11.2).
    PORTFOLIO_COLUMNS: PORTFOLIO_COLUMNS,
    formatWholeMoney: wholeMoney,
    formatSignedWholeMoney: signedWholeMoney,
    formatSignedPercent: signedPercent,
    formatShares: shareCount
  };
})(typeof window !== 'undefined' ? window : this);
