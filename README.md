# mcsgala.com

The website for the **Waves of Hope Gala**, celebrating 50 years of Manatee Children's Services.
Saturday, February 20, 2027, 6:30 to 10:30 PM, at Mote SEA, Sarasota.

The site sells the night. Auctria still takes every payment: every Buy and Sponsor button opens
Auctria's own checkout. Prices, spots left, sponsor logos and the amount raised come from Auctria,
refreshed about every 15 minutes.

## What's in here

| Folder or file | What it is |
| --- | --- |
| `src/site.html` | The whole site in one file: header, footer, styles and all five pages. Edit the words and design here. |
| `src/llms.txt` | The summary AI assistants read. `{{dress_code}}` style markers fill in from `content/facts.json`. |
| `content/facts.json` | Answers only MCS can give: dress code, parking and valet, the order of the evening, style partners. A blank answer keeps every sentence that needs it off the site. |
| `content/site.json` | Page titles and descriptions for Google, the Auctria links, the QR code tagging. |
| `content/sponsor_alts.json` | Sponsor names for the logos, so screen readers say "Bringman Roofing" instead of "logo". |
| `content/snapshot.json` | Auctria's numbers from the last build. |
| `static/` | Images, icons, the live-update script and Cloudflare's header rules. Copied into `public/` as is. |
| `functions/api/snapshot.js` | A Cloudflare Pages Function at `/api/snapshot` that reads Auctria and caches the answer for 15 minutes. |
| `build.py` | Builds `public/` from all of the above. |
| `public/` | The finished site that Cloudflare serves. Never edit it by hand. |
| `qr/` | The print QR code. It points to `https://mcsgala.com/scan/`. |
| `tools/` | The approved December 2 proof and the share-image template, kept for reference. |

## Change something

1. Edit `src/site.html`, `content/facts.json` or `content/site.json`.
2. Run `pip install -r requirements.txt` once, then `python3 build.py`.
3. Commit and push. Cloudflare publishes the new version in about a minute.

`python3 build.py --offline` builds from the saved Auctria numbers when Auctria can't be reached.

## Pages

| Address | Page |
| --- | --- |
| `/` | Home: hero, countdown, amount raised, tickets, featured sponsorships, sponsor wall, Florida species, venue teaser, questions teaser |
| `/sponsorships/` | All 22 levels with live availability and a filter |
| `/mote-sea/` | An Evening at Mote SEA |
| `/what-to-wear/` | What to Wear |
| `/questions/` | Questions, with FAQ markup for search |
| `/scan/` | Same as home, for QR code visitors. Not indexed. |

## QR code tracking

The print QR code opens `/scan/`. Cloudflare Web Analytics counts visits to `/scan/`, and those are
your scans. Anyone who arrives there gets `utm_source=qr&utm_medium=print&utm_campaign=waves-of-hope-2027`
added to every Auctria link for the rest of their visit, so a test in Auctria will show whether
Auctria's own analytics picks the tag up. To tell sales apart for sure, make a copy of the ticket
item in Auctria and point the QR page's buttons at the copy.

## Publish on Cloudflare Pages (free)

1. In the Cloudflare account that holds mcsgala.com: Workers & Pages, Create, Pages, Connect to Git, pick this repository.
2. Build settings: framework **None**, build command **empty**, build output directory **`public`**. The `functions/` folder is picked up automatically.
3. Optional, recommended: Workers & Pages, KV, create a namespace, then in the Pages project Settings, Bindings, add it as **`SNAPSHOTS`**. The site then keeps showing the last good Auctria numbers if Auctria has an outage.
4. Custom domains: add `mcsgala.com` and `www.mcsgala.com`. This replaces the current forward to Auctria. Putting the forward back undoes it.
5. Turn on Web Analytics for the project (Metrics tab). It needs no cookies.
6. Check Security, Bots: AI crawlers must be allowed, or AI assistants can't read the site.
7. In Google Search Console, add mcsgala.com and submit `https://mcsgala.com/sitemap.xml`.

## Before launch

- [ ] Cheryl Andrews signs off on every fact and figure.
- [ ] Each button reaches the right Auctria page on an iPhone and a laptop, with no payment made.
- [ ] MCS answers the open items in `content/facts.json`, or launches without them.
- [ ] Sponsor agreements allow logos on the site.
