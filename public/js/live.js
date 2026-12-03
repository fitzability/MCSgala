/* Live numbers from Auctria, and QR-code tagging for Auctria links.
   The page already shows the numbers from the last build; this only refreshes them.
   If /api/snapshot is down, nothing changes on the page. */
(function () {
  var TAG_KEY = 'mcs-utm';
  var AUCTRIA = 'https://event.auctria.com/db65364e-5c8a-4b2d-8ad3-bc76ae1afbc5/00bf75f0a81f4b06a0d69fc7cba21838';

  /* ---- QR visitors: anyone who arrives at /scan/ gets tagged Auctria links on every page they visit ---- */
  var tags = null;
  try {
    if (location.pathname.indexOf('/scan') === 0) {
      tags = 'utm_source=qr&utm_medium=print&utm_campaign=waves-of-hope-2027';
      sessionStorage.setItem(TAG_KEY, tags);
    } else {
      var q = new URLSearchParams(location.search);
      if (q.get('utm_source')) {
        var keep = [];
        ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'].forEach(function (k) {
          if (q.get(k)) keep.push(k + '=' + encodeURIComponent(q.get(k)));
        });
        tags = keep.join('&');
        sessionStorage.setItem(TAG_KEY, tags);
      } else {
        tags = sessionStorage.getItem(TAG_KEY);
      }
    }
  } catch (e) {}

  function tagged(href) {
    if (!tags || href.indexOf('auctria.com') < 0 || href.indexOf('utm_source=') >= 0) return href;
    var hash = '', i = href.indexOf('#');
    if (i >= 0) { hash = href.slice(i); href = href.slice(0, i); }
    return href + (href.indexOf('?') >= 0 ? '&' : '?') + tags + hash;
  }
  function tagLinks(root) {
    if (!tags) return;
    (root || document).querySelectorAll('a[href*="auctria.com"]').forEach(function (a) { a.href = tagged(a.getAttribute('href')); });
  }
  tagLinks();

  /* ---- live numbers ---- */
  function norm(t) { return String(t).replace(/&/g, 'and').replace(/\s+/g, ' ').trim().toLowerCase(); }
  function money(n) { return '$' + Math.round(n).toLocaleString('en-US'); }
  function state(lv) {
    var unlimited = lv.left >= 9999 || lv.left > lv.qty;
    if (unlimited || lv.qty <= 1) return lv.left > 0 ? ['open', 'Available'] : ['claimed', 'Claimed'];
    if (lv.left <= 0) return ['claimed', 'Claimed'];
    var unit = /table/i.test(lv.title) ? ' tables' : '';
    return [lv.left >= lv.qty ? 'open' : 'partial', lv.left + ' of ' + lv.qty + unit + ' open'];
  }
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text) e.textContent = text;
    return e;
  }
  // A logo saved at build time is reused only while Auctria still shows the same image;
  // when MCS uploads a new one (say, a table sponsor joins a shared logo), the new image shows.
  function logoFor(lv, img) {
    if (!lv.logo) return null;
    if (img && img.getAttribute('data-from') === lv.logo) return { src: img.getAttribute('src'), alt: img.getAttribute('alt'), from: lv.logo };
    return { src: lv.logo, alt: img ? img.getAttribute('alt') : lv.title + ' logo', from: lv.logo };
  }

  function apply(d) {
    var pct = d.goal ? Math.round(100 * d.raised / d.goal) : 0;
    document.querySelectorAll('[data-bind="raised"]').forEach(function (e) { e.textContent = money(d.raised); });
    document.querySelectorAll('[data-bind="raised-text"]').forEach(function (e) {
      e.textContent = 'raised toward the ' + money(d.goal) + ' goal, ' + pct + '% of the way there';
    });
    document.querySelectorAll('section.raised [role="progressbar"]').forEach(function (t) {
      t.setAttribute('aria-valuenow', pct);
      var f = t.querySelector('.bar-fill'); if (f) f.style.width = Math.min(pct, 100) + '%';
    });

    var tix = {};
    (d.tickets || []).forEach(function (t) { tix[norm(t.title)] = t; });
    document.querySelectorAll('[data-ticket]').forEach(function (art) {
      var t = tix[norm(art.getAttribute('data-ticket'))]; if (!t) return;
      var p = art.querySelector('[data-bind="price"]'); if (p) p.textContent = money(t.price);
      var f = art.querySelector('[data-bind="fmv"]'); if (f && t.fmv) f.textContent = money(t.fmv);
    });

    var by = {}, open = 0, claimed = 0;
    d.levels.forEach(function (lv) {
      by[norm(lv.title)] = lv;
      var s = state(lv)[0]; if (s !== 'claimed') open++; if (s !== 'open') claimed++;
    });
    var logos = {};
    document.querySelectorAll('article.card').forEach(function (card) {
      var h3 = card.querySelector('h3'); var lv = h3 && by[norm(h3.textContent)];
      if (!lv) return;
      var prevImg = card.querySelector('.logo-chip img');
      var st = state(lv);
      card.setAttribute('data-state', st[0]);
      var price = card.querySelector('p.price'); if (price) price.textContent = money(lv.price);
      var status = card.querySelector('p.status');
      if (status) { status.textContent = st[1]; status.className = st[0] === 'claimed' ? 'status claimed' : 'status'; }
      var foot = card.querySelector('.card-foot'); if (!foot) return;
      foot.textContent = '';
      var logo = st[0] !== 'open' ? logoFor(lv, prevImg) : null;
      if (logo) {
        var chip = el('span', { 'class': 'logo-chip' });
        chip.appendChild(el('img', { src: logo.src, alt: logo.alt, loading: 'lazy', 'data-from': logo.from }));
        foot.appendChild(chip);
        logos[norm(lv.title)] = logo;
      }
      if (st[0] !== 'claimed') {
        var a = el('a', { 'class': 'btn btn-sun btn-small', href: tagged(AUCTRIA + '#:~:text=' + encodeURIComponent(lv.title)), rel: 'noopener', 'data-level': lv.title }, 'Sponsor this');
        foot.appendChild(a);
      }
    });
    document.querySelectorAll('[data-count="open"]').forEach(function (b) { b.textContent = 'Still open (' + open + ')'; });
    document.querySelectorAll('[data-count="claimed"]').forEach(function (b) { b.textContent = 'Claimed (' + claimed + ')'; });
    document.querySelectorAll('[data-filter="all"]').forEach(function (b) { b.textContent = 'All ' + d.levels.length; });

    var wall = document.querySelector('div.wall');
    if (wall) {
      var prevWall = {};
      wall.querySelectorAll('[data-level]').forEach(function (b) { prevWall[norm(b.getAttribute('data-level'))] = b.querySelector('img'); });
      var frag = document.createDocumentFragment(), count = 0;
      d.levels.forEach(function (lv) {
        if (!lv.logo || state(lv)[0] === 'open') return;
        var l = logos[norm(lv.title)] || logoFor(lv, prevWall[norm(lv.title)]);
        var box = el('div', { 'data-level': lv.title });
        box.appendChild(el('img', { src: l.src, alt: l.alt, loading: 'lazy', 'data-from': l.from }));
        frag.appendChild(box); count++;
      });
      if (count) { wall.textContent = ''; wall.appendChild(frag); }
    }
  }

  if (!document.querySelector('[data-bind="raised"], article.card, [data-ticket]')) return;
  fetch('/api/snapshot', { headers: { accept: 'application/json' } })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) { if (d && d.levels && d.levels.length) apply(d); })
    .catch(function () {});
})();
