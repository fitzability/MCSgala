# mcsgala.org

The website for the **Waves of Hope Gala**, celebrating 50 years of Manatee Children's Services.
Saturday, February 20, 2027, 6:30 to 10:30 PM, at Mote SEA, Sarasota.

The site sells the night. Auctria still takes every payment: every Buy and Sponsor button opens
Auctria's own checkout. Prices, spots left, sponsor logos and the amount raised come from Auctria.
The site is hosted free on GitHub Pages and rebuilds itself twice a day.

## What's in here

| Folder or file | What it is |
| --- | --- |
| `src/site.html` | The whole site in one file: header, footer, styles and all five pages. Edit the words and design here. |
| `src/llms.txt` | The summary AI assistants read. `{{dress_code}}` style markers fill in from `content/facts.json`. |
| `content/facts.json` | Answers only MCS can give: dress code, parking and valet, the order of the evening, style partners. A blank answer keeps every sentence that needs it off the site. |
| `content/site.json` | Page titles and descriptions, the Auctria links, the QR code address, the Google Analytics ID. |
| `content/sponsor_alts.json` | Sponsor names for the logos, so screen readers say "Bringman Roofing" instead of "logo". |
| `content/snapshot.json` | Auctria's numbers from the last build. |
| `content/history.csv` | One line per twice-daily check: time, amount raised, levels open and claimed, sponsor spots left. |
| `static/` | Images, icons and `js/track.js` (QR code and Auctria click tracking). Copied into `public/` as is. |
| `build.py` | Builds `public/` from all of the above. |
| `tools/health.py` | The health checks the twice-daily run uses. |
| `tools/qr_manatee.py` | Draws the manatee QR codes in `qr/` and tests each one with real QR readers. |
| `.github/workflows/site.yml` | Builds, publishes and checks the site on every change and at 6:05 AM and 6:05 PM Eastern. |
| `public/` | The finished site. Never edit it by hand. |

## Change something

1. Edit `src/site.html`, `content/facts.json` or `content/site.json`.
2. Commit and push. GitHub rebuilds and publishes in about two minutes.

To build on your own computer: `pip install -r requirements.txt`, then `python3 build.py`
(or `python3 build.py --offline` to use the saved Auctria numbers).

## Twice-daily update and health check

At 6:05 AM and 6:05 PM Eastern, the workflow:
1. Reads Auctria: amount raised, ticket prices, every sponsorship level, spots left, sponsor logos.
2. Rebuilds the site and checks every page: no missing images, no placeholder text, fresh numbers.
3. Saves a line to `content/history.csv`.
4. Publishes, then loads the live pages and the three Auctria checkout links.
5. If anything fails, opens a GitHub issue titled **Site health check failed**. GitHub emails the repo owner.
   The site keeps showing the last good numbers until the next good run.

Run it any time from the repo's Actions tab: **Build, publish and check mcsgala.org**, then **Run workflow**.

## QR code tracking

The print QR code (`qr/`) opens `https://mcsgala.org/?qr`. That address works today too: until
launch, GoDaddy forwards it to Auctria.

| Step | What's recorded | Where to see it |
| --- | --- | --- |
| Scan | A `qr_scan` event, with date and time, and the visit is credited to source `qr`, medium `print` | Google Analytics |
| Website | Every page the QR visitor views | Google Analytics |
| Click to Auctria | An `auctria_click` event: which button, which page, `from_qr` yes or no | Google Analytics |
| On Auctria | Auctria links carry `utm_source=qr`, and with the same Google Analytics ID set in Auctria, the visit continues through Auctria's pages | Google Analytics, Auctria's Website Analytics |
| Purchase | Every ticket and sponsorship sale with its date and time | Auctria reports (Purchased Tickets, Sponsorship Sales), exported to compare with the QR scan times |

To switch Google Analytics on:
1. Create a free Google Analytics 4 property for the gala and copy its Measurement ID (it starts with `G-`).
2. Put it in `content/site.json` as `"ga4": "G-XXXXXXX"` and push.
3. In Google Analytics, Admin, Data streams, Configure tag settings, Configure your domains: add `mcsgala.org`, `auctria.com` and `auctria.events`.
4. In Auctria, open the event website Editor, the Site element, Site Settings, and paste the same ID into **Google Analytics Id**.
5. Make one test purchase through the QR code and confirm each step shows up.

Google Analytics uses cookies. Auctria marks its Google Analytics option as an advanced feature with limited support, so step 5 matters.

## Hosting and the domain

GitHub Pages hosts the site for free from this repository (Settings, Pages, Source: **GitHub Actions**;
Custom domain: **mcsgala.org**; then **Enforce HTTPS** once it's offered).

mcsgala.org's DNS is at GoDaddy (nameservers pdns13/pdns14.domaincontrol.com). To point it at the site:

| Type | Name | Value |
| --- | --- | --- |
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| AAAA (optional) | @ | 2606:50c0:8000::153, 2606:50c0:8001::153, 2606:50c0:8002::153, 2606:50c0:8003::153 |
| CNAME | www | fitzability.github.io |

First turn off GoDaddy's forwarding for mcsgala.org and delete the two A records it uses today
(15.197.225.128 and 3.33.251.168). The domain has no email (MX) records to protect. Never add a wildcard (`*`) record.
mcsgala.com is a separate TinyURL redirect to mcsgala.org and can stay as it is.
