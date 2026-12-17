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


def check_function_routes(root="."):
    """Stop the build if a Pages Function can hide files that ship with the site.

    A function at functions/<dir>/... answers every request under /<dir>/, and Cloudflare
    does not fall back to static/<dir>/ by itself. That is how /files/[name].js once hid the
    game's can images. Any function whose folder also exists in static/ must call next()
    so the site's own file is served first.
    """
    import os
    fdir, sdir = os.path.join(root, "functions"), os.path.join(root, "static")
    if not os.path.isdir(fdir):
        return
    problems = []
    for base, _, names in os.walk(fdir):
        for n in names:
            if not n.endswith((".js", ".ts")):
                continue
            p = os.path.join(base, n)
            top = os.path.relpath(p, fdir).replace(os.sep, "/").split("/")[0]
            if top.startswith("_") or "." in top:
                continue
            if os.path.isdir(os.path.join(sdir, top)) and os.listdir(os.path.join(sdir, top)):
                code = open(p, encoding="utf-8").read()
                if "next(" not in code and "ASSETS.fetch(" not in code:
                    problems.append("%s answers /%s/ but static/%s/ has files; call next() first" % (p, top, top))
    if problems:
        raise SystemExit("BUILD STOPPED:\n  " + "\n  ".join(problems))



def hash_versions(dist="dist"):
    """Give every "?v=" link a fingerprint of the file's contents instead of the build time.

    Two deploys in the same minute used to get the same ?v= tag, so browsers and Cloudflare
    kept serving the older script. Now the tag only changes when the file itself changes.
    """
    import os, re, hashlib
    cache = {}

    def tag(m):
        path = m.group(1)
        f = os.path.join(dist, path.lstrip("/"))
        if path not in cache:
            cache[path] = hashlib.md5(open(f, "rb").read()).hexdigest()[:10] if os.path.isfile(f) else None
        return path + "?v=" + (cache[path] or m.group(2))

    pat = re.compile(r"(/[A-Za-z0-9_./~%-]+\.[a-z0-9]+)\?v=([A-Za-z0-9]+)")
    for root, _, files in os.walk(dist):
        for n in files:
            if n.endswith((".html", ".css", ".js")):
                p = os.path.join(root, n)
                s = open(p, encoding="utf-8").read()
                t = pat.sub(tag, s)
                if t != s:
                    open(p, "w", encoding="utf-8").write(t)


if __name__ == "__main__":
    check_function_routes()
    main()
    add_analytics()
    from tools.posters import add_posters
    add_posters()
    hash_versions()
