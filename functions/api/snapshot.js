// GET /api/snapshot: Auctria's current gala numbers, refreshed at most every 15 minutes.
// Runs as a Cloudflare Pages Function on the free plan. Same logic as fetch_snapshot() in build.py.
//
// Optional: bind a KV namespace as SNAPSHOTS in the Pages project settings. When Auctria is
// down or changes its data, the site then keeps serving the last good snapshot.

const AUCTION = 'db65364e-5c8a-4b2d-8ad3-bc76ae1afbc5';
const API = 'https://api.auctria.com/API/';
const SPONSOR_SOURCE = AUCTION + '/28b6c729f5304f1c9736b86fc6143613';
const TICKET_SOURCE = AUCTION + '/b5526db051b511ea91bae14d12592328';
const TTL = 900; // seconds

async function post(action, body) {
  const r = await fetch(API + action, {
    method: 'POST',
    headers: { 'content-type': 'application/json', accept: 'application/json' },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(action + ' ' + r.status);
  return r.json();
}

async function items(source, criteria, order) {
  let out = [], start = 0;
  for (;;) {
    const d = await post('Filter/Items', { auction: AUCTION, source, startIndex: start, maxRecords: 30, selection: { criteria, order } });
    const page = d.Result || [];
    out = out.concat(page);
    if (page.length < 30) return out;
    start += 30;
  }
}

async function thermometer() {
  const site = (await post('Website/Load', { auction: AUCTION, clientLock: null, name: 'default', type: 'website', subtype: 'active' })).Result;
  const def = typeof site.Definition === 'string' ? site.Definition : JSON.stringify(site.Definition);
  const m = def.match(/"id":"([0-9a-f]+)","type":"thermometer"/);
  if (!m) throw new Error('no thermometer');
  const st = (await post('Widget/State', { auction: AUCTION, blob: site.Id, widget: m[1], definition: null })).Result;
  return { raised: Number(st.Total), goal: Number(st.Target) };
}

function fmv(text) {
  const m = /Fair Market Value:\s*\$([\d,]+)/.exec(text || '');
  return m ? Number(m[1].replace(/,/g, '')) : null;
}

async function snapshot() {
  const [t, spons, tix] = await Promise.all([
    thermometer(),
    items(SPONSOR_SOURCE, [{ type: 'sponsorships', data: null }], ['Value:desc']),
    items(TICKET_SOURCE, [{ type: 'tickets', data: null }, { type: 'not-sponsorships', data: null }], ['DisplayId:asc']),
  ]);
  if (!spons.length) throw new Error('no sponsorship levels');
  return {
    updated: new Date().toISOString().replace(/\.\d+Z$/, 'Z'),
    raised: t.raised,
    goal: t.goal,
    tickets: tix.map((x) => ({ title: x.Title, price: x.EffValue, fmv: fmv(x.EffCatalogDescription) })),
    levels: spons.map((x) => ({ title: x.Title, number: x.Number, price: x.EffValue, qty: x.EffQuantity, left: x.RemainingQuantity, logo: x.ImageUrl || null })),
  };
}

function json(body, maxAge, extra = {}) {
  return new Response(body, {
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': `public, max-age=${maxAge}`, ...extra },
  });
}

export async function onRequestGet(context) {
  const cache = caches.default;
  const key = new Request(new URL('/api/snapshot', context.request.url).toString(), { method: 'GET' });
  const hit = await cache.match(key);
  if (hit) return hit;
  try {
    const body = JSON.stringify(await snapshot());
    const res = json(body, TTL);
    context.waitUntil(cache.put(key, res.clone()));
    if (context.env.SNAPSHOTS) context.waitUntil(context.env.SNAPSHOTS.put('last', body));
    return res;
  } catch (err) {
    if (context.env.SNAPSHOTS) {
      const last = await context.env.SNAPSHOTS.get('last');
      if (last) return json(last, 60, { 'x-snapshot': 'last-good' });
    }
    return new Response(JSON.stringify({ error: 'Auctria data is unavailable right now' }), {
      status: 503,
      headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
    });
  }
}
