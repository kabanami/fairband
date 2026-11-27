/* The live prices (spec 2026-11-27 automatic refresh, 4.2 "The page asks, the server reads"),
   loaded after controls.js. The page asks the server for the prices it holds, GET /api/prices,
   on a cycle of its own: as the page loads where it is shown, then the interval the answer gives
   (the Settings page's Seconds between price updates) after each answer landed, never while the
   page is hidden, and at once as it shows again, as the read of the refresh's state does
   (controls.js). The server answers at once with the prices it holds and reads the vendor itself
   where they are older than the interval, so the next ask gets the new ones. The read can call
   the vendor, so it carries the request header that guards the vendor reads (web/app.py). Each
   answer is laid on the rows the page holds (FairbandPage.applyPrices, app.js), which marks the
   prices that moved and orders a table sorted by a column that follows the price, and then
   onPrices runs, which controls.js sets to draw the status line's time of the prices. An answer
   with no price changes nothing. An answer that turns live prices off after one that had them on
   (the day's record stored, or the switch turned off) reads the rows again once
   (FairbandPage.reload), so the Screen, the drawer and the company page's head show the record.
   A failed ask is tried again after the last interval known, 10 seconds before any answer gave
   one. FairbandPage.prices gives the last answer's state, live(), at() and has(symbol), whether
   it gave the company a price, a time as the status line writes it, clock(date), and ask(),
   which asks at once. */
(function () {
  'use strict';

  var P = FairbandPage;
  var FIRST_S = 10; /* the interval before an answer gives one, the setting's default */
  var held = { live: false, at: null, quoted: {} }; /* the last answer's, its prices by symbol */
  var interval = FIRST_S; /* seconds: the last interval an answer gave */
  var timer = null;
  var latest = 0;

  /* The server's prices asked now, unless the page is hidden: the answer is laid on the rows
     and the next ask set `interval` seconds after it landed; an ask overtaken by a newer one is
     dropped, so only the newest answer lands. An answer that turns live prices off after one
     that had them on reads the rows again, once: the rows then hold the record, not the last
     prices laid on them. A failed ask sets the next all the same. */
  function ask() {
    clearTimeout(timer);
    timer = null;
    if (document.hidden) return;
    var request = ++latest;
    fetch('/api/prices', { headers: { 'X-Fairband-Request': '1' } })
      .then(function (response) {
        if (!response.ok) throw new Error('the server answered ' + response.status);
        return response.json();
      })
      .then(function (body) {
        if (request !== latest) return;
        var wasLive = held.live;
        var live = body.live === true;
        held = { live: live, at: body.at || null, quoted: live && body.prices || {} };
        if (body.interval > 0) interval = body.interval;
        P.applyPrices(body);
        if (wasLive && !held.live) P.reload();
        if (P.onPrices) P.onPrices();
        timer = setTimeout(ask, interval * 1000);
      })
      .catch(function () {
        if (request !== latest) return;
        timer = setTimeout(ask, interval * 1000);
      });
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) ask();
  });

  /* The hour and minute of `date` on the reader's clock, 14:32, as the status line writes the
     time the server read the prices (4.6 point 12). */
  function clock(date) {
    return two(date.getHours()) + ':' + two(date.getMinutes());
  }

  /* `n`, an hour or a minute, in two digits, 09 for 9, as the status line's time writes it. */
  function two(n) { return (n < 10 ? '0' : '') + n; }

  /* Whether the last answer gave `symbol` a live price: the company page's head writes the
     prices' time and the live change only for a company the vendor quoted, since another's row
     holds its record's price (spec 2026-11-27 automatic refresh, 4.6 point 13). */
  function has(symbol) {
    return Object.prototype.hasOwnProperty.call(held.quoted, symbol);
  }

  P.prices = {
    live: function () { return held.live; },
    at: function () { return held.at; },
    has: has,
    clock: clock,
    ask: ask
  };

  ask();
})();
