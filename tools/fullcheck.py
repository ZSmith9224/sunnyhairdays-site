"""Whole-site check: every page in the sitemap (+ /play) at desktop and phone width.
Reports: HTTP status, h1 count, sideways scroll on phones, broken images, failed requests, script errors,
requests to Squarespace, and bytes downloaded. python3 fullcheck.py [base_url]"""
import sys, re, json, urllib.request
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8766"
sm = open("/home/claude/sunnyhairdays-site/dist/sitemap.xml").read()
paths = sorted(set(re.sub(r"^https://www\.sunnyhairdays\.com", "", u) or "/" for u in re.findall(r"<loc>(.*?)</loc>", sm)))
problems = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    for label, opts in [("desktop", dict(viewport={"width": 1440, "height": 900})),
                        ("phone", dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True))]:
        ctx = b.new_context(**opts)
        tot = 0
        for path in paths:
            pg = ctx.new_page(); errs = []; bad = []; sq = []; size = [0]
            pg.on("pageerror", lambda e: errs.append(str(e)[:140]))
            pg.on("console", lambda m: errs.append(m.text[:140]) if m.type == "error" and "ERR_TUNNEL" not in m.text and "net::" not in m.text else None)
            def resp(r):
                u = r.url
                if "squarespace" in u: sq.append(u[:90])
                if r.status >= 400 and BASE in u: bad.append(f"{r.status} {u.replace(BASE,'')[:80]}")
                try:
                    if BASE in u: size[0] += int(r.headers.get("content-length") or 0)
                except Exception: pass
            pg.on("response", resp)
            r = pg.goto(BASE + path, wait_until="load")
            pg.evaluate("""async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=700){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}}""")
            pg.wait_for_timeout(1200)
            info = pg.evaluate("""()=>({h1:[...document.querySelectorAll('h1')].filter(h=>h.offsetParent||getComputedStyle(h).position==='fixed').length,
              sw:document.documentElement.scrollWidth, cw:document.documentElement.clientWidth,
              broken:[...document.querySelectorAll('img')].filter(i=>i.complete&&i.currentSrc&&i.naturalWidth===0&&i.offsetWidth>0).map(i=>i.currentSrc.split('/').pop().slice(0,40)),
              title:document.title})""")
            issues = []
            if r.status != 200: issues.append(f"status {r.status}")
            if info["h1"] != 1: issues.append(f"{info['h1']} h1")
            if label == "phone" and info["sw"] > info["cw"] + 1: issues.append(f"sideways scroll {info['sw']}px")
            if info["broken"]: issues.append("broken images " + ", ".join(info["broken"][:3]))
            if bad: issues.append("failed " + "; ".join(sorted(set(bad))[:3]))
            if errs: issues.append("script errors: " + " | ".join(sorted(set(errs))[:2]))
            if sq: issues.append(f"{len(sq)} Squarespace requests e.g. {sq[0]}")
            tot += size[0]
            print(f"{label:7s} {path:40s} {size[0]/2**20:6.1f} MB  " + ("OK" if not issues else "; ".join(issues)), flush=True)
            if issues: problems.append((label, path, issues))
            pg.close()
        print(f"{label} total {tot/2**20:.0f} MB over {len(paths)} pages")
    b.close()
print(f"\n{len(problems)} page/size combinations with issues")
