"""Health checks for mcsgala.com, run twice a day by .github/workflows/site.yml.

    python3 tools/health.py --built            # checks public/ right after a build
    python3 tools/health.py --live <site-url>  # checks the published site and the Auctria links

Exits with an error when something is wrong; the workflow then opens a GitHub issue,
which emails the repository owner.
"""
import datetime, json, os, re, socket, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
SITE = json.load(open(os.path.join(ROOT, 'content/site.json')))
PAGES = [p['path'] for p in SITE['pages']]
BAD = ['[CONFIRM', '[DRESS', '[PARKING', '[RUN OF', 'PROOF NOTE', 'class="todo"', 'data-needs', 'data-fact=']
problems = []


def built():
    snap = json.load(open(os.path.join(ROOT, 'content/snapshot.json')))
    age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(snap['updated'].replace('Z', '+00:00'))
    if age.total_seconds() > 3 * 3600: problems.append(f"Auctria numbers are {age} old")
    if not snap['goal'] or snap['raised'] < 0: problems.append('Fundraising total looks wrong')
    if len(snap['levels']) < 10: problems.append(f"Only {len(snap['levels'])} sponsorship levels came back from Auctria")
    for path in PAGES + ['/scan/']:
        f = os.path.join(PUB, path.strip('/'), 'index.html')
        if not os.path.exists(f): problems.append(f'Missing page {path}'); continue
        html = open(f, encoding='utf-8').read()
        for b in BAD:
            if b in html: problems.append(f'{path} still shows "{b}"')
        for src in re.findall(r'(?:src|href)="((?:\.\./|)img/[^"]+)"', html):
            local = os.path.normpath(os.path.join(os.path.dirname(f), src))
            if not os.path.exists(local): problems.append(f'{path} points to a missing image {src}')
    print(f"Built site: {len(PAGES) + 1} pages checked, raised ${snap['raised']:,.0f} of ${snap['goal']:,.0f}")


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'mcsgala-health-check'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode('utf-8', 'ignore')


GITHUB_PAGES_IPS = {'185.199.108.153', '185.199.109.153', '185.199.110.153', '185.199.111.153'}


def points_at_github(host):
    """True once the domain's DNS reaches GitHub Pages. Before launch it still goes elsewhere."""
    if host.endswith('.github.io'): return True
    try:
        ips = {a[4][0] for a in socket.getaddrinfo(host, 443, socket.AF_INET)}
    except OSError:
        return False
    return bool(ips & GITHUB_PAGES_IPS)


def live(base):
    base = base.rstrip('/') + '/'
    host = urllib.parse.urlparse(base).hostname
    if not points_at_github(host):
        print(f'{host} does not point at GitHub Pages yet, so the page checks wait until the DNS switch.')
        pages = []
    else:
        pages = PAGES
    for path in pages:
        url = base + path.lstrip('/')
        try:
            code, html = get(url)
            if code != 200 or 'Waves of Hope Gala' not in html: problems.append(f'{url} returned {code}')
        except Exception as e:
            problems.append(f'{url} failed: {e}')
    for name, url in SITE['links'].items():
        try:
            code, _ = get(url)
            if code != 200: problems.append(f'Auctria {name} page returned {code}')
        except Exception as e:
            problems.append(f'Auctria {name} page failed: {e}')
    print(f'Live site {base}: {len(pages)} pages and {len(SITE["links"])} Auctria links checked')


if __name__ == '__main__':
    if '--built' in sys.argv: built()
    if '--live' in sys.argv: live(sys.argv[sys.argv.index('--live') + 1])
    if problems:
        print('PROBLEMS:'); [print(' -', p) for p in problems]
        sys.exit(1)
    print('All good.')
