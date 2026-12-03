# Working on mcsgala.com

Read README.md first. It explains the folders, the build and the deploy.

## Who this is for
Tony Fitzgerald, an MCS board member, leads the site. Krista Post (Development Director, events@mcsfl.com)
owns gala facts and Auctria settings. Tony decides what goes live; no extra sign-off is needed.
The full plan is the "mcsgala.com build and launch plan" doc in Tony's Claude artifacts (the site lives at mcsgala.com; mcsgala.org is a separate site the print QR code opens).

## Rules for any change
- Build with `python3 build.py` and never hand-edit `public/`.
- Facts come from Auctria, MCS or Mote SEA, never from memory. Gala: Saturday, February 20, 2027,
  6:30 to 10:30 PM, Mote SEA, 225 University Town Center Drive, Sarasota, FL 34243. No early bird
  or discount language anywhere: early bird ended December 1, 2026.
- Unknown answers stay blank in `content/facts.json`. Never ship brackets or guessed details.
- Writing: no em dashes, no emojis, no "not this, but that" phrasing, plain and warm. Sentence case labels.
- No photos of children in MCS care, ever.
- Keep on every page: the Florida charitable solicitation disclosure, EIN 59-1771210, registration
  CH5547, the abuse hotline, and photo credits for CC BY images.
- Accessibility: WCAG 2.1 AA, the "Pause the fish" button, reduced-motion support, alt text on real photos.
- Auctria's data feed (`api.auctria.com/API/...`) is undocumented. If it changes, fix
  `fetch_snapshot()` in `build.py`; the twice-daily workflow opens a "Site health check failed" issue when it breaks.
- Hosting is GitHub Pages through `.github/workflows/site.yml`. Links in pages are written site-relative
  by the build so the site works at its github.io preview address and at mcsgala.com.
