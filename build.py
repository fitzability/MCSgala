"""Build mcsgala.com into public/.

    python3 build.py            # pulls Auctria's current numbers, then builds
    python3 build.py --offline  # uses the last saved snapshot in content/snapshot.json
    python3 build.py --strict   # fails if Auctria can't be read (the twice-daily check uses this)
    python3 build.py --log      # also adds a line to content/history.csv

Edit the page in src/site.html, the MCS-only answers in content/facts.json and page titles in
content/site.json. Never edit public/ by hand: every build rewrites it.
"""
import copy, datetime, hashlib, io, json, os, re, shutil, sys, urllib.parse, urllib.request
from bs4 import BeautifulSoup
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'public')
SITE = json.load(open(os.path.join(ROOT, 'content/site.json')))
FACTS = json.load(open(os.path.join(ROOT, 'content/facts.json')))
NAMES = json.load(open(os.path.join(ROOT, 'content/sponsor_names.json')))
NEEDS_NAMES = {}   # level title -> why its logo needs names read; the workflow turns this into a GitHub issue
SNAP_FILE = os.path.join(ROOT, 'content/snapshot.json')
DOMAIN = SITE['domain']
API = 'https://api.auctria.com/API/'
AUCTION = SITE['auction']
SPONSOR_SOURCE = AUCTION + '/28b6c729f5304f1c9736b86fc6143613'
TICKET_SOURCE = AUCTION + '/b5526db051b511ea91bae14d12592328'


# ---------- Auctria data (same logic as functions/api/snapshot.js) ----------
def post(action, body):
    req = urllib.request.Request(API + action, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def items(source, criteria, order):
    out, start = [], 0
    while True:
        d = post('Filter/Items', {'auction': AUCTION, 'source': source, 'startIndex': start, 'maxRecords': 30,
                                  'selection': {'criteria': criteria, 'order': order}})
        page = d.get('Result') or []
        out += page
        if len(page) < 30: return out
        start += 30

def thermometer():
    site = post('Website/Load', {'auction': AUCTION, 'clientLock': None, 'name': 'default', 'type': 'website', 'subtype': 'active'})['Result']
    definition = site['Definition'] if isinstance(site['Definition'], str) else json.dumps(site['Definition'])
    widget = re.search(r'"id":"([0-9a-f]+)","type":"thermometer"', definition).group(1)
    st = post('Widget/State', {'auction': AUCTION, 'blob': site['Id'], 'widget': widget, 'definition': None})['Result']
    return float(st['Total']), float(st['Target'])

def fmv(text):
    m = re.search(r'Fair Market Value:\s*\$([\d,]+)', text or '')
    return int(m.group(1).replace(',', '')) if m else None

def fetch_snapshot():
    raised, goal = thermometer()
    spons = items(SPONSOR_SOURCE, [{'type': 'sponsorships', 'data': None}], ['Value:desc'])
    tix = items(TICKET_SOURCE, [{'type': 'tickets', 'data': None}, {'type': 'not-sponsorships', 'data': None}], ['DisplayId:asc'])
    return {
        'updated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'raised': raised, 'goal': goal,
        'tickets': [{'title': t['Title'], 'price': t['EffValue'], 'fmv': fmv(t.get('EffCatalogDescription'))} for t in tix],
        'levels': [{'title': s['Title'], 'number': s['Number'], 'price': s['EffValue'], 'qty': s['EffQuantity'],
                    'left': s['RemainingQuantity'], 'logo': s.get('ImageUrl') or None} for s in spons],
    }


# ---------- helpers ----------
def norm(t): return re.sub(r'\s+', ' ', t.replace('&', 'and')).strip().lower()
def money(n): return '${:,.0f}'.format(n)

def level_state(lv):
    qty, left = lv['qty'], lv['left']
    unlimited = left >= 9999 or left > qty
    if unlimited or qty <= 1:
        return ('open', 'Available') if left > 0 else ('claimed', 'Claimed')
    if left <= 0: return 'claimed', 'Claimed'
    unit = ' tables' if 'table' in lv['title'].lower() else ''
    return ('open' if left >= qty else 'partial'), f'{left} of {qty}{unit} open'

def sponsor_url(title):
    return SITE['links']['sponsorships'] + '#:~:text=' + urllib.parse.quote(title)

def logo_file(url, title):
    """Save a copy of an Auctria logo under public/img/logos so the site never depends on their CDN."""
    slug = re.sub(r'[^a-z0-9]+', '-', norm(title)).strip('-')
    name = f'{slug}-{hashlib.sha1(url.encode()).hexdigest()[:8]}.webp'
    path = os.path.join(OUT, 'img/logos', name)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as r:
            im = Image.open(io.BytesIO(r.read())).convert('RGBA')
        im.thumbnail((500, 500)); im.save(path, 'WEBP', quality=88)
    return '/img/logos/' + name

def sponsor_names(lv):
    """Sponsor names read off a level's Auctria logo (content/sponsor_names.json).
    Auctria's public feed has the logo but no buyer names. If the logo changes (a table level
    gains a sponsor), the names already read stay up and the level is flagged for a fresh read."""
    entry = next((v for k, v in NAMES.items() if norm(k) == norm(lv['title'])), None)
    if not entry:
        if lv.get('logo'): NEEDS_NAMES[lv['title']] = {'logo': lv['logo'], 'why': 'new logo, no names read yet'}
        return []
    if lv.get('logo') and entry.get('logo') != lv['logo']:
        NEEDS_NAMES[lv['title']] = {'logo': lv['logo'], 'why': 'logo changed since the names were read', 'showing': entry['names']}
    return entry['names']

def alt_for(lv):
    names = sponsor_names(lv)
    if len(names) == 1: return names[0] + ' logo'
    if names: return 'Logos for ' + ', '.join(names[:-1]) + ' and ' + names[-1]
    return lv['title'] + ' logo'

def sponsor_block(soup, lv, src, partial):
    """Sponsor name(s) above a bigger logo, for a claimed or partly claimed level."""
    box = soup.new_tag('div', attrs={'class': 'sponsor'})
    names = sponsor_names(lv)
    if names:
        lab = soup.new_tag('p', attrs={'class': 'sponsor-label'}); lab.string = 'Sponsored so far by' if partial else 'Sponsored by'
        box.append(lab)
        ul = soup.new_tag('ul', attrs={'class': 'sponsor-names'})
        for n in names:
            li = soup.new_tag('li'); li.string = n; ul.append(li)
        box.append(ul)
    chip = soup.new_tag('span', attrs={'class': 'logo-chip'})
    chip.append(soup.new_tag('img', attrs={'src': src, 'alt': alt_for(lv), 'loading': 'lazy', 'data-from': lv['logo']}))
    box.append(chip)
    return box


# ---------- apply data and facts to the page ----------
def apply_snapshot(soup, snap, logos):
    by = {norm(l['title']): l for l in snap['levels']}
    pct = round(100 * snap['raised'] / snap['goal']) if snap['goal'] else 0
    for el in soup.select('[data-bind="raised"]'): el.string = money(snap['raised'])
    for el in soup.select('[data-bind="raised-text"]'):
        el.string = f"raised toward the {money(snap['goal'])} goal, {pct}% of the way there"
    for t in soup.select('section.raised [role="progressbar"]'):
        t['aria-valuenow'] = str(pct); t.select_one('.bar-fill')['style'] = f'width: {min(pct, 100)}%'
    tix = {norm(t['title']): t for t in snap['tickets']}
    for art in soup.select('[data-ticket]'):
        t = tix.get(norm(art['data-ticket']))
        if not t: continue
        art.select_one('[data-bind="price"]').string = money(t['price'])
        if t['fmv']: art.select_one('[data-bind="fmv"]').string = money(t['fmv'])
    counts = {'open': 0, 'claimed': 0}
    for lv in snap['levels']:
        st, _ = level_state(lv)
        counts['open'] += st != 'claimed'; counts['claimed'] += st != 'open'
    for card in soup.select('article.card'):
        h3 = card.find('h3')
        lv = by.get(norm(h3.text)) if h3 else None
        if not lv: continue
        st, label = level_state(lv)
        card['data-state'] = st
        card.select_one('p.price').string = money(lv['price'])
        s = card.select_one('p.status'); s.string = label; s['class'] = ['status', 'claimed'] if st == 'claimed' else ['status']
        foot = card.select_one('.card-foot'); foot.clear()
        if st != 'open' and lv['logo'] and lv['title'] in logos:
            foot.append(sponsor_block(soup, lv, logos[lv['title']], st == 'partial'))
        if st != 'claimed':
            a = soup.new_tag('a', attrs={'class': 'btn btn-sun btn-small', 'href': sponsor_url(lv['title']), 'rel': 'noopener', 'data-level': lv['title']})
            a.string = 'Sponsor this'; foot.append(a)
    for b in soup.select('[data-count]'):
        word = 'Still open' if b['data-count'] == 'open' else 'Claimed'
        b.string = f"{word} ({counts[b['data-count']]})"
    for b in soup.select('[data-filter="all"]'): b.string = f"All {len(snap['levels'])}"
    for wall in soup.select('div.wall'):
        wall.clear()
        for lv in snap['levels']:
            if lv['title'] in logos and level_state(lv)[0] != 'open':
                names = sponsor_names(lv)
                f = soup.new_tag('figure', attrs={'data-level': lv['title'], 'class': 'group' if len(names) > 1 else ''})
                if not f['class']: del f['class']
                if names:
                    cap = soup.new_tag('figcaption'); ul = soup.new_tag('ul')
                    for n in names:
                        li = soup.new_tag('li'); li.string = n; ul.append(li)
                    cap.append(ul); f.append(cap)
                box = soup.new_tag('span', attrs={'class': 'logo'})
                box.append(soup.new_tag('img', attrs={'src': logos[lv['title']], 'alt': alt_for(lv), 'loading': 'lazy', 'data-from': lv['logo']}))
                f.append(box); wall.append(f)
    gala = datetime.datetime(2027, 2, 20, 18, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=-5)))
    days = max(0, (gala - datetime.datetime.now(datetime.timezone.utc)).days)
    for el in soup.select('#cd-d'): el.string = str(days)

def apply_facts(soup):
    for el in soup.select('[data-needs]'):
        if not FACTS.get(el['data-needs']): el.decompose()
    for el in soup.select('[data-fact]'):
        el.replace_with(FACTS[el['data-fact']])
    for p in soup.select('[data-style-partners]'):
        partners = FACTS.get('style_partners') or []
        if partners:
            p.clear(); p.append('Style partners: ')
            for i, sp in enumerate(partners):
                a = soup.new_tag('a', attrs={'href': sp['url'], 'target': '_blank', 'rel': 'noopener'}); a.string = sp['name']
                if i: p.append(', ')
                p.append(a)
            p.append('.')
        del p['data-style-partners']


# ---------- pages ----------
def set_meta(soup, page, canonical, noindex=False):
    head = soup.head
    for tag in head.select('meta[name="claude:viewport-fit-sides"], meta[name="description"], meta[property^="og:"], meta[name^="twitter:"], link[rel="canonical"], meta[name="robots"], link[rel="icon"], link[rel="apple-touch-icon"]'):
        tag.decompose()
    head.title.string = page['title']
    after = head.title
    def add(tag, **attrs):
        nonlocal after
        t = soup.new_tag(tag, attrs=attrs); after.insert_after(t); after = t
    add('meta', name='description', content=page['description'])
    add('link', rel='canonical', href=canonical)
    if noindex: add('meta', name='robots', content='noindex, follow')
    add('meta', property='og:type', content='website')
    add('meta', property='og:site_name', content='Waves of Hope Gala')
    add('meta', property='og:title', content=page['title'])
    add('meta', property='og:description', content=page['description'])
    add('meta', property='og:url', content=canonical)
    add('meta', property='og:image', content=DOMAIN + '/img/og.jpg')
    add('meta', property='og:image:width', content='1200')
    add('meta', property='og:image:height', content='630')
    add('meta', property='og:image:alt', content="A smiling manatee in a party hat in front of a shark tank, with the Waves of Hope Gala date and venue")
    add('meta', name='twitter:card', content='summary_large_image')
    add('link', rel='icon', type='image/png', href='/favicon.png')
    add('link', rel='apple-touch-icon', href='/apple-touch-icon.png')

def faq_jsonld(soup):
    qa = []
    for d in soup.select('div.faq details'):
        q = d.summary.get_text(' ', strip=True)
        a = ' '.join(p.get_text(' ', strip=True) for p in d.find_all('p'))
        qa.append({'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}})
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': qa}

def render(base, view, page, path, noindex=False, canonical_path=None):
    soup = copy.copy(base)
    for v in soup.select('[data-view]'):
        if v['data-view'] == view: del v['hidden']
        else: v.decompose()
    for a in soup.select('[data-nav]'):
        if a['data-nav'] == view: a['aria-current'] = 'page'
        elif a.has_attr('aria-current'): del a['aria-current']
    lds = soup.find_all('script', type='application/ld+json')
    for s in lds:
        if '"FAQPage"' in s.string: s.decompose()
    if view == 'questions':
        s = soup.new_tag('script', type='application/ld+json'); s.string = json.dumps(faq_jsonld(soup), ensure_ascii=False)
        soup.head.append(s)
    set_meta(soup, page, DOMAIN + (canonical_path or path), noindex)
    write(path, soup)

def relative(html, path):
    """Site-root links become relative, so the site works at its GitHub preview address
    (username.github.io/mcsgala/) and at mcsgala.com alike."""
    depth = len([p for p in path.strip('/').split('/') if p])
    pre = '../' * depth
    html = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{pre}', html)
    html = re.sub(r'(href|src)=""', lambda m: f'{m.group(1)}="{pre or "./"}"', html)
    html = re.sub(r'url\((["\']?)/(?!/)', lambda m: f'url({m.group(1)}{pre}', html)
    return html

def write(path, soup):
    out = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/404' else os.path.join(OUT, '404.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    html = str(soup)
    if path != '/404': html = relative(html, path)
    if not html.lstrip().lower().startswith('<!doctype'): html = '<!doctype html>' + html
    open(out, 'w', encoding='utf-8').write(html)


def ga4_snippet(soup):
    """Google Analytics 4, only when content/site.json has an ID. QR visitors (?qr) are recorded as
    source qr / medium print, and the linker carries the visit across to Auctria's pages."""
    gid = SITE.get('ga4')
    if not gid: return
    u = SITE['qr']['utm']
    qs = '&'.join(f'{k}={v}' for k, v in u.items())
    domains = json.dumps(SITE.get('ga4_linker_domains', []))
    s1 = soup.new_tag('script', attrs={'async': None, 'src': f'https://www.googletagmanager.com/gtag/js?id={gid}'})
    s2 = soup.new_tag('script')
    s2.string = (
        "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());"
        "var mcsCfg={linker:{domains:" + domains + ",accept_incoming:true}};"
        "if(/[?&]qr(=|&|$)/.test(location.search)){mcsCfg.page_location=location.origin+location.pathname+'?" + qs + "';}"
        f"gtag('config','{gid}',mcsCfg);"
    )
    soup.head.append(s1); soup.head.append(s2)


def log_history(snap):
    path = os.path.join(ROOT, 'content/history.csv')
    states = [level_state(l)[0] for l in snap['levels']]
    spots = sum(l['left'] for l in snap['levels'] if l['left'] < 9999 and l['left'] <= l['qty'])
    row = [snap['updated'], f"{snap['raised']:.2f}", f"{snap['goal']:.0f}",
           str(round(100 * snap['raised'] / snap['goal']) if snap['goal'] else 0), str(len(states)),
           str(states.count('open')), str(states.count('partial')), str(states.count('claimed')), str(spots)]
    new = not os.path.exists(path)
    with open(path, 'a') as f:
        if new: f.write('checked_at_utc,raised,goal,percent,levels,levels_open,levels_partly_claimed,levels_claimed,sponsor_spots_left\n')
        f.write(','.join(row) + '\n')


def main():
    offline = '--offline' in sys.argv
    if offline:
        snap = json.load(open(SNAP_FILE))
    else:
        try:
            snap = fetch_snapshot()
            if not snap['levels'] or not snap['goal']: raise ValueError('Auctria returned no sponsorship levels or goal')
            json.dump(snap, open(SNAP_FILE, 'w'), indent=1)
        except Exception as e:
            if '--strict' in sys.argv:
                print('HEALTH CHECK FAILED: could not read Auctria:', e); sys.exit(1)
            print('Could not reach Auctria, using the saved snapshot:', e)
            snap = json.load(open(SNAP_FILE))
    if '--log' in sys.argv: log_history(snap)

    # fresh public/ (keep downloaded logos between builds)
    keep = os.path.join(ROOT, '.logo-cache')
    if os.path.isdir(os.path.join(OUT, 'img/logos')):
        shutil.rmtree(keep, ignore_errors=True); shutil.copytree(os.path.join(OUT, 'img/logos'), keep)
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, 'static'), OUT)
    if os.path.isdir(keep): shutil.copytree(keep, os.path.join(OUT, 'img/logos'), dirs_exist_ok=True); shutil.rmtree(keep)

    logos = {}
    for lv in snap['levels']:
        if lv['logo'] and level_state(lv)[0] != 'open':
            try: logos[lv['title']] = logo_file(lv['logo'], lv['title'])
            except Exception as e: print('logo failed', lv['title'], e)

    base = BeautifulSoup(open(os.path.join(ROOT, 'src/site.html'), encoding='utf-8').read(), 'html.parser')
    apply_facts(base)
    flag = os.path.join(ROOT, '.sponsor-names-needed.json')
    if os.path.exists(flag): os.remove(flag)
    apply_snapshot(base, snap, logos)
    if NEEDS_NAMES:
        json.dump(NEEDS_NAMES, open(flag, 'w'), indent=1)
        for t, v in NEEDS_NAMES.items(): print(f"Sponsor names needed: {t} ({v['why']})")
    ga4_snippet(base)
    s = base.new_tag('script', src='/js/track.js', defer=None); base.body.append(s)

    for page in SITE['pages']:
        render(base, page['view'], page, page['path'])
    home = SITE['pages'][0]
    render(base, 'home', home, SITE['qr']['lands_on'], noindex=True, canonical_path='/')

    # 404
    soup = copy.copy(base)
    views = soup.select('[data-view]')
    for v in views[1:]: v.decompose()
    views[0].clear(); del views[0]['hidden']
    views[0].append(BeautifulSoup(
        '<section class="sec" style="padding-top: 96px; min-height: 60vh"><div class="wrap"><p class="eyebrow">Page not found</p>'
        '<h1 style="font-size: clamp(42px, 6vw, 72px)">This page swam off</h1>'
        '<p class="lede">The page you were looking for isn\'t in the tank. Try one of these instead.</p>'
        '<div class="ctas"><a class="btn btn-sun" href="/">Gala home</a><a class="btn btn-glass" href="/sponsorships/">Sponsorships</a></div>'
        '</div></section>', 'html.parser'))
    for s in soup.find_all('script', type='application/ld+json'): s.decompose()
    set_meta(soup, {'title': 'Page not found | Waves of Hope Gala 2027', 'description': home['description']}, DOMAIN + '/', noindex=True)
    write('/404', soup)

    os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
    json.dump(snap, open(os.path.join(OUT, 'data/snapshot.json'), 'w'), indent=1)

    # robots, sitemap, llms.txt
    today = datetime.date.today().isoformat()
    open(os.path.join(OUT, 'robots.txt'), 'w').write(
        f"User-agent: *\nAllow: /\nDisallow: /scan/\nDisallow: /api/\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    urls = ''.join(f"  <url><loc>{DOMAIN}{p['path']}</loc><lastmod>{today}</lastmod></url>\n" for p in SITE['pages'])
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')
    llms = open(os.path.join(ROOT, 'src/llms.txt'), encoding='utf-8').read()
    lines = []
    for line in llms.split('\n'):
        m = re.search(r'\{\{(\w+)\}\}', line)
        if m:
            if not FACTS.get(m.group(1)): continue
            line = line.replace(m.group(0), FACTS[m.group(1)])
        lines.append(line)
    open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(lines))

    print(f"Built {len(SITE['pages']) + 2} pages. Raised {money(snap['raised'])} of {money(snap['goal'])}; snapshot {snap['updated']}.")


if __name__ == '__main__':
    main()
