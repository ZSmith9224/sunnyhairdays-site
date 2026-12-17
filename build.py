#!/usr/bin/env python3
"""Build sunnyhairdays.com (Betsy Smith) into dist/ for Cloudflare Pages.

src/pages/<name>.html are whole pages (lifted from Squarespace by tools/lift.py);
<name> is the address with / written as __ (index = the home page).
Each is written to dist/<address>.html, which Cloudflare Pages serves without
the .html. {{build}} becomes a timestamp so browsers pick up new CSS/JS.
No packages needed: plain Python 3.
"""
import os, re, shutil, time

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, DIST = os.path.join(ROOT, "src"), os.path.join(ROOT, "dist")
DOMAIN = "https://www.sunnyhairdays.com"



def main():
    build = time.strftime("%Y%m%d%H%M")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "static"), DIST)
    for sub in ("css", "js"):
        shutil.copytree(os.path.join(SRC, sub), os.path.join(DIST, sub))
    for extra in ("_redirects", "_headers"):
        if os.path.exists(os.path.join(ROOT, extra)):
            shutil.copy(os.path.join(ROOT, extra), DIST)
    urls = []
    for f in sorted(os.listdir(os.path.join(SRC, "pages"))):
        if not f.endswith(".html"):
            continue
        stem = f[:-5]
        path = "/" if stem == "index" else "/" + stem.replace("__", "/")
        html = open(os.path.join(SRC, "pages", f), encoding="utf-8").read().replace("{{build}}", build)
        out = os.path.join(DIST, ("index" if stem == "index" else path.strip("/")) + ".html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(html)
        if not re.search(r'<meta name="robots" content="noindex', html):
            urls.append(path)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += ["<url><loc>%s%s</loc></url>" % (DOMAIN, "" if u == "/" else u) for u in urls]
    sm.append("</urlset>")
    open(os.path.join(DIST, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    open(os.path.join(DIST, "robots.txt"), "w").write("User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % DOMAIN)
    print("built %d pages into dist/" % len(urls))


CF_ANALYTICS = """<!-- Cloudflare Web Analytics --><script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{"token": "13f9179b8fb84e928ab5b3431c7c7e68"}'></script><!-- End Cloudflare Web Analytics -->"""


def add_analytics(dist="dist"):
    """Put the Cloudflare Web Analytics beacon before </body> on every built page."""
    import os
    n = 0
    for root, _, files in os.walk(dist):
        for name in files:
            if not name.endswith(".html"):
                continue
            p = os.path.join(root, name)
            h = open(p, encoding="utf-8").read()
            if "cloudflareinsights" in h or "</body>" not in h:
                continue
            i = h.rfind("</body>")
            open(p, "w", encoding="utf-8").write(h[:i] + CF_ANALYTICS + h[i:])
            n += 1
    print("analytics beacon on %d pages" % n)


if __name__ == "__main__":
    main()
    add_analytics()
