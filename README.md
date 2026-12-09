# mcsgala.com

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
| `content/sponsor_names.json` | Sponsor names for each claimed level, read off its Auctria logo (Auctria's public feed has the logo but no buyer names). Shown above the logo on the cards and the thank-you wall, and used as the alt text. Each entry keeps the logo link the names were read from; when Auctria swaps in a new logo, the old names stay up and the next scheduled run opens a "Sponsor names needed on the site" issue. Fix it by opening the logo, reading the names, and updating the entry with the new logo link. |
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

Run it any time from the repo's Actions tab: **Build, publish and check mcsgala.com**, then **Run workflow**.

## QR code tracking

The print QR code in `qr/` opens `https://mcsgala.org/?qr`. mcsgala.org is a separate site, not this one,
so those scans are not counted here. If a future QR code opens `https://mcsgala.com/?qr` instead,
this site tracks it like this:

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
3. In Google Analytics, Admin, Data streams, Configure tag settings, Configure your domains: add `mcsgala.com`, `auctria.com` and `auctria.events`.
4. In Auctria, open the event website Editor, the Site element, Site Settings, and paste the same ID into **Google Analytics Id**.
5. Make one test purchase through the QR code and confirm each step shows up.

Google Analytics uses cookies. Auctria marks its Google Analytics option as an advanced feature with limited support, so step 5 matters.

## Hosting and the domain

GitHub Pages hosts the site for free from this repository (Settings, Pages, Source: **GitHub Actions**;
Custom domain: **mcsgala.com**; then **Enforce HTTPS** once GitHub offers it). Preview address before the DNS
switch: https://fitzability.github.io/MCSgala/ (it redirects to mcsgala.com once the custom domain is set).

**Status, December 4, 2026:** TinyURL had not yet released mcsgala.com, so Don registered mcsgala2027.com
(GoDaddy) with the records below and forwards mcsgala.com to it. The GitHub custom domain is **mcsgala2027.com**
for now (Enforce HTTPS on). Its verification TXT value is 5ec4de98c3bf1a54777053971d4b10. When mcsgala.com is
released, decide with Tony whether to switch the custom domain back.

mcsgala.com is registered at Name.com. Before launch its nameservers were TinyURL's (ns1 to ns4.tinyurl.com),
which redirected it to mcsgala.org. To point it at the site, switch it to Name.com's default nameservers, then add:

| Type | Host | Answer |
| --- | --- | --- |
| TXT | _github-pages-challenge-fitzability | 8cb22cfe9f5cfa3fccdf5fdd8c98b0 (GitHub domain verification; keep it for good) |
| A | (blank) | 185.199.108.153 |
| A | (blank) | 185.199.109.153 |
| A | (blank) | 185.199.110.153 |
| A | (blank) | 185.199.111.153 |
| AAAA | (blank) | 2606:50c0:8000::153, 2606:50c0:8001::153, 2606:50c0:8002::153, 2606:50c0:8003::153 |
| CNAME | www | fitzability.github.io |

Delete any default parking or wildcard (`*`) records. Then verify the domain in GitHub (profile Settings, Pages,
mcsgala.com, Verify) and tick Enforce HTTPS in the repository's Pages settings.

mcsgala.org is a separate site at GoDaddy that the print QR code opens. Leave its DNS alone.
