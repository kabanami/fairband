/* The specimen sheet's script: three meters drawn as SVG from price ÷ value and the row's levels. */
(function () {
  'use strict';
  var ROWS = window.METER_ROWS;
  var WORDS = { 'well-below': 'Well below', below: 'Below', near: 'Near', above: 'Above', 'well-above': 'Well above' };
  var BANDS = ['well-below', 'below', 'near', 'above', 'well-above'];
  var caps = false;

  /* Where a price stands on the meter, 0 to 100. Indicative, not to scale: each band has a share
     of its own, the value is the centre, and a price beyond 3 times the value stands at the end. */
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

  /* 1. Needle: a thick track cut at the buy and trim levels, the fair band darker in its centre,
     and the price as an upright needle. */
  function needle(row, k) {
    var W = 84, H = 18, top = 6.5, th = 5;
    var x = pos(row.ratio, row.edges) / 100 * W;
    var s = '<svg width="' + W * k + '" height="' + H * k + '" viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true">';
    s += '<rect class="m-track" x="0" y="' + top + '" width="' + W + '" height="' + th + '" rx="2.5"/>';
    s += '<rect class="m-band" x="' + n(0.40 * W) + '" y="' + top + '" width="' + n(0.20 * W) + '" height="' + th + '"/>';
    s += '<rect class="m-gap" x="' + n(0.24 * W - 1) + '" y="' + (top - 1) + '" width="2" height="' + (th + 2) + '"/>';
    s += '<rect class="m-gap" x="' + n(0.76 * W - 1) + '" y="' + (top - 1) + '" width="2" height="' + (th + 2) + '"/>';
    s += '<rect class="m-ring" x="' + n(x - 3.5) + '" y="0" width="7" height="' + H + '" rx="3.5"/>';
    s += '<rect class="m-mark" x="' + n(x - 1.5) + '" y="1" width="3" height="' + (H - 2) + '" rx="1.5"/>';
    return s + '</svg>';
  }

  /* 2. Blocks: one block for each band, taller the farther the band is from the value. The
     price's block is filled; the centre block, the fair band, stays a shade darker. */
  function blocks(row, k) {
    var W = 62, H = 18, w = 10, gap = 3;
    var heights = [16, 11, 6, 11, 16];
    var s = '<svg width="' + W * k + '" height="' + H * k + '" viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true">';
    BANDS.forEach(function (b, i) {
      var h = heights[i];
      var cls = b === row.band ? 'm-mark' : b === 'near' ? 'm-band' : 'm-track';
      s += '<rect class="' + cls + '" x="' + n(i * (w + gap)) + '" y="' + n((H - h) / 2) + '" width="' + w +
        '" height="' + h + '" rx="2.5"/>';
    });
    return s + '</svg>';
  }

  /* 3. Dial: a half circle read like a gauge, the fair band at the top, the needle on the price. */
  function dial(row, k) {
    var W = 40, H = 23, cx = 20, cy = 20, R = 16, sw = 5;
    function pt(p, r) {
      var a = Math.PI * (1 - p / 100);
      return n(cx + r * Math.cos(a)) + ' ' + n(cy - r * Math.sin(a));
    }
    function arc(from, to, cls, width) {
      return '<path class="' + cls + '" stroke-width="' + width + '" d="M ' + pt(from, R) + ' A ' + R + ' ' + R +
        ' 0 0 1 ' + pt(to, R) + '"/>';
    }
    var p = pos(row.ratio, row.edges);
    var s = '<svg width="' + W * k + '" height="' + H * k + '" viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true">';
    s += arc(0, 21.4, 's-track', sw) + arc(26.6, 73.4, 's-track', sw) + arc(78.6, 100, 's-track', sw);
    s += arc(40, 60, 's-band', sw);
    s += '<path class="s-ring" stroke-width="6" stroke-linecap="round" d="M ' + cx + ' ' + cy + ' L ' + pt(p, R + 1.5) + '"/>';
    s += '<path class="s-mark" stroke-width="2.4" stroke-linecap="round" d="M ' + cx + ' ' + cy + ' L ' + pt(p, R + 1.5) + '"/>';
    s += '<circle class="m-mark" cx="' + cx + '" cy="' + cy + '" r="3"/>';
    return s + '</svg>';
  }

  var DESIGNS = [
    { id: 'needle', name: 'Needle', draw: needle,
      note: 'A thick track with two cuts, at the buy level and at the trim level. The darker part in the centre is the fair band, and the value is its middle. The upright needle is the price.' },
    { id: 'blocks', name: 'Blocks', draw: blocks,
      note: 'One block for each of the five bands, taller the farther the band is from the value. The filled block is the price’s band. The small centre block is the fair band.' },
    { id: 'dial', name: 'Dial', draw: dial,
      note: 'A half circle read like a gauge. The darker part at the top is the fair band, with the value at twelve o’clock. The needle points left for a price below the value and right for one above it.' }
  ];

  function cell(design, row, k) {
    var word = WORDS[row.band];
    var title = word + ' · ' + row.ratio.toFixed(2) + ' × value';
    return '<span class="pvv" role="img" aria-label="' + title + '" title="' + title + '">' + design.draw(row, k || 1) +
      '<span class="pvv__word">' + word + '</span></span>';
  }

  function panel(design, theme) {
    var body = ROWS.map(function (row) {
      return '<tr><td class="tk">' + row.ticker + '</td><td class="num">' + row.ratio.toFixed(2) + '</td><td>' +
        cell(design, row) + '</td></tr>';
    }).join('');
    var zoom = [ROWS[0], ROWS[2], ROWS[4]].map(function (row) {
      return '<div class="zoom__item">' + design.draw(row, 3) + '<span class="zoom__cap">' + WORDS[row.band] +
        ', three times the size</span></div>';
    }).join('');
    return '<div class="panel' + (caps ? ' caps' : '') + '" data-theme="' + theme + '">' +
      '<div class="panel__name">' + theme + ' theme</div><div class="panel__body">' +
      '<table class="rows"><thead><tr><th>Ticker</th><th class="num">Price ÷ value</th><th>Price vs value</th></tr></thead><tbody>' +
      body + '</tbody></table><div class="zoom">' + zoom + '</div></div></div>';
  }

  function render() {
    var html = '<div class="sheet"><div class="sheet__head"><div><h1>Price vs value: three meters with the band’s word</h1>' +
      '<p class="sheet__lede">No colour: the page’s greys and its ink. Each row is a real company at its last stored price. ' +
      'The middle column, price ÷ value, is here for reference only and is not part of the cell.</p></div>' +
      '<span class="sheet__ctl">The word in ' +
      '<button type="button" class="sheet__pick' + (caps ? '' : ' is-on') + '" data-caps="0">Sentence case</button>' +
      '<button type="button" class="sheet__pick' + (caps ? ' is-on' : '') + '" data-caps="1">Capitals</button></span></div>';
    DESIGNS.forEach(function (d, i) {
      html += '<section class="design"><h2 class="design__title"><b>' + (i + 1) + '</b>' + d.name + '</h2>' +
        '<p class="design__note">' + d.note + '</p><div class="design__panels">' + panel(d, 'dark') + panel(d, 'light') +
        '</div></section>';
    });
    html += '<p class="sheet__foot"><b>The scale is indicative, as you asked.</b> Each band has a fixed share of the meter and the value is ' +
      'its centre, so a price near a level stands near that level’s mark. A price beyond three times the value stands at the end. ' +
      'With this scale no meter needs a special mark for a price beyond it.</p></div>';
    document.getElementById('sheet').innerHTML = html;
    Array.prototype.forEach.call(document.querySelectorAll('[data-caps]'), function (b) {
      b.addEventListener('click', function () { caps = b.getAttribute('data-caps') === '1'; render(); });
    });
  }

  window.METERS = { render: render, setCaps: function (v) { caps = v; render(); } };
  render();
})();
