"""Lift a live sunnyhairdays.com (Betsy Smith) page from its saved Squarespace copy into src/pages/.

python3 tools/lift.py            (all pages in tools/pages.txt)
python3 tools/lift.py /goods     (one page)

Keeps the page as Squarespace served it (body classes, sections, Zach's code
blocks, injected styles and scripts) and removes Squarespace itself:
 - the hidden Squarespace header and every Squarespace script
 - Squarespace's style sheets (replaced by css/sqs.css, a trimmed copy)
 - Google Fonts / Typekit (fonts are self-hosted in css/fonts.css)
Every image address on Squarespace's servers is pointed at the copy in static/img.
"""
import sys, re, json, os, html as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "/home/claude/bsh/raw"
DOMAIN = "https://www.sunnyhairdays.com"
amap = json.load(open(f"{ROOT}/asset-map.json"))
VAR = {w: set(os.listdir(f"{ROOT}/static/img/w{w}")) for w in (500, 1000, 1500)}
URL = r"(?:https?:)?//(?:images\.squarespace-cdn\.com/|static1\.squarespace\.com/static/63e5b065c667006df33d8e73/(?!t/))[^\s\"'()<>\\,]+"


def variant(path, u):
    f = re.search(r"[?&](?:amp;)?format=(\d+)w", u)
    if not f:
        return path
    n, name = int(f.group(1)), path[5:]
    for w in (500, 1000, 1500):
        if n <= w and name in VAR[w]: return f"/img/w{w}/{name}"
        if n <= w and name + ".jpg" in VAR[w]: return f"/img/w{w}/{name}.jpg"
    return path


def swap(m):
    u, tail = m.group(0), ""
    for q in ("&quot;", "&#39;"):
        if q in u:
            u, rest = u.split(q, 1); tail = q + rest + tail
    base = re.sub(r"[?#].*$", "", u.replace("&amp;", "&"))
    base = "https:" + base if base.startswith("//") else base.replace("http://", "https://")
    new = amap.get(base)
    return (variant(new, u) if new else u) + tail


SQS_SCRIPT = ("rollups", "SQUARESPACE", "wf-loading", "COOKIE_BANNER", "CONTROLLER =", "reserveSpaceForHeader",
              "var state =", "Static.")


def keep_script(m):
    attrs, body = m.group(1), m.group(2)
    if "ld+json" in attrs:
        return m.group(0)
    if "src=" in attrs:
        return m.group(0) if "googletagmanager.com/gtag" in attrs else ""
    if re.search(r'id="form-(context|block)', attrs):
        return ""
    if any(k in body for k in SQS_SCRIPT):
        return ""
    return m.group(0)


def lift(path):
    name = path.strip("/").replace("/", "__") or "index"
    raw = open(f"{RAW}/{name}.html", encoding="utf-8").read()
    bpos = raw.find("<body")
    head, body = raw[:bpos], raw[bpos:]

    # ---- head: only what the page itself says, plus Zach's injected code
    keep = []
    keep.append(re.search(r"<title>.*?</title>", head, re.S).group(0))
    for m in re.finditer(r"<meta\b[^>]*>", head):
        t = m.group(0)
        if re.search(r'(name|property|itemprop)="(description|og:[^"]*|twitter:[^"]*|robots|name|url|image|thumbnailUrl)"', t) or "viewport" in t:
            keep.append(t)
    for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", head, re.S):
        k = keep_script(m)
        if k: keep.append(k)
    for m in re.finditer(r"<style\b([^>]*)>(.*?)</style>", head, re.S):
        if "data-sqsp-font-ids" in m.group(1):
            continue  # Google's Source Code Pro: self-hosted in fonts.css
        keep.append(m.group(0))
    icon = re.search(r'<link rel="icon"[^>]*>', head)
    if icon: keep.append(icon.group(0))
    c = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    canon = c.group(1).replace("http://", "https://") if c else DOMAIN + ("" if path == "/" else path)
    headhtml = "\n".join(keep)

    # ---- store sections: Squarespace draws these in the browser from JSON, so take
    # the drawn markup from the rendered copy (spc/ref/dom) instead
    dom_f = f"/home/claude/bsh/ref/dom/{name}.html"
    if os.path.exists(dom_f):
        dom = open(dom_f, encoding="utf-8").read()
        def sec(html, sid):
            m = re.search(r'<section\b[^>]*data-section-id="%s"' % sid, html)
            if not m: return None
            i, depth, pos = m.start(), 0, m.start()
            for t in re.finditer(r"<(/?)section\b", html[i:]):
                depth += -1 if t.group(1) else 1
                if depth == 0:
                    end = html.find(">", i + t.start()) + 1
                    return i, end
            return None
        for sid in re.findall(r'<section\b[^>]*class=[\'"][^\'"]*(?:product-list-section|product-detail-section|related-products-section|cdk-section)[^\'"]*[\'"][^>]*data-section-id="([^"]+)"', body, re.S):
            a, b = sec(body, sid), sec(dom, sid)
            if a and b:
                body = body[:a[0]] + dom[b[0]:b[1]] + body[a[1]:]

    # ---- forms: Squarespace draws them from a JSON definition; build them as plain
    # HTML (Squarespace's class names, so the site's form styles still apply).
    # js/spc.js sends them to Web3Forms.
    for bid in re.findall(r'data-sqsp-block="form"[^>]*?id="(block-[0-9a-f]+)"', body):
        start = body.rfind("<div", 0, body.find(f'id="{bid}"'))
        depth, end = 0, None
        for t in re.finditer(r"<(/?)div\b", body[start:]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                end = start + t.start() + len("</div>"); break
        block = body[start:end]
        ctx = re.search(r'id="form-context-([0-9a-f]+)"[^>]*>(.*?)</script>', block, re.S)
        if not ctx: continue
        d = json.loads(ctx.group(2))
        rows = []
        for f in d.get("formFields", []):
            t, label = f.get("type"), H.escape(f.get("title") or f.get("label") or "")
            req = " required" if f.get("required") else ""
            star = ' <span class="description required">(required)</span>' if req else ""
            nm = H.escape(f.get("title") or t or "field")
            if t == "textarea":
                inp = f'<textarea class="field-element" name="{nm}" rows="5"{req}></textarea>'
            elif t == "email":
                inp = f'<input class="field-element" type="email" name="{nm}" autocomplete="email"{req}>'
            elif t == "phone":
                inp = f'<input class="field-element" type="tel" name="{nm}" autocomplete="tel"{req}>'
            else:
                ac = ' autocomplete="name"' if t == "name" else ""
                inp = f'<input class="field-element" type="text" name="{nm}"{ac}{req}>'
            rows.append(f'<div class="form-item field {H.escape(t or "")}"><label><span class="title">{label}{star}</span>{inp}</label></div>')
        msg = d.get("formSubmissionMessage") or {}
        thanks = msg.get("html") if isinstance(msg, dict) else str(msg)
        btn = H.escape(d.get("formSubmitButtonText") or "Submit")
        form = (f'<div class="form-wrapper spc-form-wrap"><form class="spc-form" data-form-name="{H.escape(d.get("formName") or "Form")}" novalidate>'
                + "".join(rows) +
                '<input type="checkbox" name="botcheck" class="spc-hp" tabindex="-1" autocomplete="off" aria-hidden="true">'
                '<p class="form-error" role="alert" hidden></p>'
                f'<div class="form-button-wrapper"><button class="button sqs-system-button sqs-editable-button sqs-button-element--primary" type="submit">{btn}</button></div>'
                f'</form><div class="form-submission-text" role="status" hidden>{thanks or "<p>Thank you!</p>"}</div></div>')
        inner = block.find('<div class="sqs-block-content">')
        styles = "".join(re.findall(r'<style id="container-styles">.*?</style>', block, re.S))
        body = body[:start] + block[:inner] + '<div class="sqs-block-content">' + form + styles + "</div></div>" + body[end:]

    # ---- body: drop the hidden Squarespace header and Squarespace's scripts
    # the home page draws its own header (#shd); the blog pages use Squarespace's
    if 'id="shd"' in body:
        body = re.sub(r'<header\b[^>]*id="header".*?</header>', "", body, count=1, flags=re.S)
    body = re.sub(r"<script\b([^>]*)>(.*?)</script>", keep_script, body, flags=re.S)
    body = re.sub(r'<link\b[^>]*(googleapis|typekit|sqspcdn|squarespace)[^>]*>', "", body)
    body = re.sub(r'\sdata-block-(?:css|scripts)="[^"]*"', "", body)
    body = body.replace("</body>", "").replace("</html>", "")
    # site links: absolute sunnyhairdays.com links become relative, so the test site stays on itself
    body = re.sub(r'href="https?://(?:www\.)?sunnyhairdays\.com(/[^"]*)?"', lambda m: 'href="%s"' % (m.group(1) or "/"), body)

    out = ("<!doctype html>\n<html lang=\"en-US\">\n<head>\n<meta charset=\"utf-8\">\n"
           + headhtml +
           f'\n<link rel="canonical" href="{canon}">'
           '\n<link rel="stylesheet" href="/css/fonts.css?v={{build}}">'
           '\n<link rel="stylesheet" href="/css/sqs.css?v={{build}}">'
           '\n<link rel="stylesheet" href="/css/sqs-lite.css?v={{build}}">'
           '\n<link rel="stylesheet" href="/css/custom.css?v={{build}}">'
           '\n<link rel="stylesheet" href="/css/site.css?v={{build}}">'
           '\n<script src="/js/asset-map.js?v={{build}}"></script>'
           '\n<script src="/js/sqs-lite.js?v={{build}}"></script>'
           "\n</head>\n" + body +
           '\n<script src="/js/site.js?v={{build}}" defer></script>\n</body>\n</html>\n')
    # Second Place photos and videos used on this site are kept in static/s too
    out = re.sub(r"https?://(?:www\.)?(?:secondplaceco|sunnyhairdays)\.com/s/", "/s/", out)
    out = re.sub(URL, swap, out)
    # files Zach uploaded (served from static1.../t/<id>/<time>/<name>) live in static/s/
    out = re.sub(r"https?://static1\.squarespace\.com/static/63e5b065c667006df33d8e73/t/[0-9a-f]+/\d+/([^\s\"'?()<>]+)(\?[^\s\"'()<>]*)?", r"/s/\1", out)
    # share images need a full address for Facebook, iMessage etc.
    out = re.sub(r'(<meta (?:property|name|itemprop)="(?:og:image|twitter:image|image|thumbnailUrl)"[^>]*content=")(/[^"]+)', lambda m: m.group(1) + DOMAIN + m.group(2), out)
    # the Contact page didn't move: its links go to the Visit section of the home page
    out = out.replace('href="/contact"', 'href="/#visit"').replace('>Contact form<', '>Contact<')
    left = sorted(set(re.findall(r"images\.squarespace-cdn\.com/[^\s\"'()<>\\]{0,80}", out)))
    os.makedirs(f"{ROOT}/src/pages", exist_ok=True)
    open(f"{ROOT}/src/pages/{name}.html", "w", encoding="utf-8").write(out)
    return name, left


if __name__ == "__main__":
    paths = sys.argv[1:] or [l.strip() for l in open(f"{ROOT}/tools/pages.txt") if l.strip()]
    for p in paths:
        n, left = lift(p)
        print(f"{p:45} {'still on Squarespace: %d' % len(left) if left else 'ok'}")
