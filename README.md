# sunnyhairdays.com (Betsy Smith)

Static copy of Betsy's Squarespace site, hosted on Cloudflare Pages
(project `sunnyhairdays-site`, build `python3 build.py`, output `dist`;
every push to `main` deploys).

- `src/pages/` the 5 live pages (home + Hair Journal blog), lifted from Squarespace by `tools/lift.py`
- `src/css/` `sqs.css` (Squarespace's theme CSS, trimmed), `custom.css` (the site's Custom CSS), `fonts.css` (self-hosted fonts)
- `src/js/` `sqs-lite.js` (stand-ins for Squarespace's scripts), `site.js` (phone menu on blog pages)
- `static/` images (`img/`, with 500/1000/1500 px copies), uploaded files and videos (`s/`), fonts
- `_redirects` old addresses (`/contact` goes to the Visit section of the home page)

Booking, the waitlist and texting all link to outside services (Square, Google Forms), so nothing here needs a server.
Email (betsy@sunnyhairdays.com) is Google Workspace; its DNS records stay at Squarespace untouched.
