/* QR code tracking, from the scan to Auctria.
   1. A QR code that opens mcsgala.com/?qr (the current print code opens the separate mcsgala.org site). That visit is a "qr_scan" in Google Analytics.
   2. For the rest of that visit, every Auctria link carries utm_source=qr, so Auctria's own
      analytics can see the visitor came from the QR code.
   3. Every click on an Auctria link is an "auctria_click", marked from_qr yes or no.
   With the same Google Analytics ID set in Auctria (Site Settings, Google Analytics Id), the
   visit continues on Auctria's pages, through checkout.
   Without an Analytics ID, steps 1 and 3 are skipped and the Auctria tagging still works. */
(function () {
  var KEY = 'mcs-utm';
  var QR_TAGS = 'utm_source=qr&utm_medium=print&utm_campaign=waves-of-hope-2027';
  var params = new URLSearchParams(location.search);
  var tags = null, qrLanding = false;
  try {
    if (params.has('qr')) {
      tags = QR_TAGS; qrLanding = true;
      sessionStorage.setItem(KEY, tags);
    } else if (params.get('utm_source')) {
      var keep = [];
      ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'].forEach(function (k) {
        if (params.get(k)) keep.push(k + '=' + encodeURIComponent(params.get(k)));
      });
      tags = keep.join('&');
      sessionStorage.setItem(KEY, tags);
    } else {
      tags = sessionStorage.getItem(KEY);
    }
  } catch (e) {}

  function send(name, data) { if (typeof window.gtag === 'function') window.gtag('event', name, data || {}); }
  var fromQr = !!(tags && tags.indexOf('utm_source=qr') >= 0);

  if (qrLanding) {
    send('qr_scan', { landing_page: location.pathname });
    // tidy the address bar so a shared link doesn't count as another scan
    try { history.replaceState(null, '', location.pathname + location.hash); } catch (e) {}
  }

  function tagged(href) {
    if (!tags || href.indexOf('auctria') < 0 || href.indexOf('utm_source=') >= 0) return href;
    var hash = '', i = href.indexOf('#');
    if (i >= 0) { hash = href.slice(i); href = href.slice(0, i); }
    return href + (href.indexOf('?') >= 0 ? '&' : '?') + tags + hash;
  }
  if (tags) {
    document.querySelectorAll('a[href*="auctria"]').forEach(function (a) { a.setAttribute('href', tagged(a.getAttribute('href'))); });
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href*="auctria"]') : null;
    if (!a) return;
    send('auctria_click', {
      link_text: (a.getAttribute('data-level') || a.textContent || '').trim().slice(0, 90),
      link_url: a.href.split('?')[0],
      from_qr: fromQr ? 'yes' : 'no',
      page: location.pathname
    });
  }, true);
})();
