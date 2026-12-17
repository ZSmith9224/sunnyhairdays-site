#!/usr/bin/env python3
"""One-time update (Dec 2026 website strategy): rebalanced homepage + new
/hair-extensions-encinitas landing page. Run once from the repo root."""
import re, html as H

P = "src/pages/index.html"
s = open(P, encoding="utf-8").read()
orig = s

SQ = "https://betsy-r-smith.square.site/"
WAIT = "https://docs.google.com/forms/d/e/1FAIpQLSeo836RYC2Ysw7NJDzkoX82JFqjv6P-mN9yIZYKZy8pQiGiIg/viewform"
LP = "/hair-extensions-encinitas"
ext_a = lambda t, cls="btn": '<a class="%s" href="%s">%s</a>' % (cls, LP, t)
sq_a = lambda t, cls="btn": '<a class="%s" href="%s" target="_blank" rel="noopener">%s</a>' % (cls, SQ, t)


def rep(a, b, count=1, text=None):
    global s
    t = s if text is None else text
    assert t.count(a) == count, (t.count(a), a[:80])
    t = t.replace(a, b)
    if text is None:
        s = t
    return t


# ---------- shared styles (added to the page's own style block) ----------
CSS = """
/* Dec 2026: hero, featured extensions, service overview, phone booking bar, landing page */
#shd .hero{padding:84px 18px 0;max-width:820px}
#shd .hero .hl{font-size:clamp(26px,4.2vw,44px);line-height:1.08;letter-spacing:.01em;margin:0 0 16px;font-weight:700}
#shd .hero .sub{font-size:15px;max-width:560px;margin:0 0 20px}
#shd .ctas{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 6px}
#shd .btn{display:inline-block;padding:13px 18px;border:1px solid var(--ink);text-decoration:none;font-size:12px;letter-spacing:.08em;line-height:1;background:#fff}
#shd .btn:hover{background:var(--bar);color:var(--ink)}
#shd .btn.p{background:var(--ink);color:#fff;border-color:var(--ink)}
#shd .btn.p:hover{background:var(--tealdk);border-color:var(--tealdk);color:#fff}
#shd .feat{margin:110px 18px 0;padding:46px 28px;background:var(--bar);display:grid;grid-template-columns:1fr 1.4fr;gap:28px;align-items:end;scroll-margin-top:90px}
#shd .feat h2.hl{font-size:clamp(24px,3.2vw,36px);line-height:1.1;margin:6px 0 0;font-weight:700;letter-spacing:.01em}
#shd .feat .bio{font-size:15px;margin:0 0 12px;max-width:520px}
#shd .feat .note{color:var(--ink);font-weight:700;margin:0 0 18px;text-transform:uppercase;letter-spacing:.06em}
#shd .svc4{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin:0 0 40px}
#shd .svc4 a.card{display:block;text-decoration:none;border-top:2px solid var(--ink);padding:14px 0 0}
#shd .svc4 a.card:hover h3{color:var(--tealdk)}
#shd .svc4 h3{margin:0 0 6px;font-size:13px}
#shd .svc4 .bio{margin:0 0 8px}
#shd .svc4 .go{font-size:11px;color:var(--mute)}
#shd .lp{padding:120px 18px 0;scroll-margin-top:70px}
#shd .lp3{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
#shd .lp h3{margin:0 0 4px}
#shd .lp .k{display:block;color:var(--mute);font-size:11px;margin:0 0 8px}
#shd .price{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
#shd .price div{border-top:1px dotted var(--mute);padding:12px 0 0}
#shd .price b{display:block;font-size:22px;letter-spacing:0;margin:2px 0 6px}
#shd .steps{counter-reset:st;display:grid;grid-template-columns:repeat(3,1fr);gap:18px;list-style:none;padding:0;margin:14px 0 0}
#shd .steps li{border-top:2px solid var(--ink);padding:12px 0 0}
#shd .quote{max-width:720px}
#shd .quote p{font-size:18px;line-height:1.5;text-transform:none;margin:14px 0 10px}
#shd .quote cite{font-style:normal;color:var(--mute);font-size:11px}
#shd [data-pending]{display:none!important}
#shd .stick{display:none}
@media (max-width:767px){
 #shd .hero{padding-top:56px}
 #shd .feat{grid-template-columns:1fr;padding:32px 20px;margin-top:80px;gap:10px}
 #shd .svc4,#shd .lp3,#shd .price,#shd .steps{grid-template-columns:1fr 1fr}
 #shd .btn{padding:14px 16px}
 #shd .stick{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:50;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:rgba(255,255,255,.96);border-top:1px solid #e3e1dc}
 #shd .stick a{flex:1;text-align:center;padding:14px 8px}
}
@media (max-width:420px){#shd .svc4,#shd .lp3,#shd .price,#shd .steps{grid-template-columns:1fr}}
"""
style_close = s.rfind("</style>", 0, s.find('<div id="shd">'))
s = s[:style_close] + CSS + s[style_close:]

# ---------- head: title + description (homepage) ----------
TITLE = "Encinitas Hairstylist | Hair Extensions, Color &amp; Cuts | Betsy Smith"
DESC = ("Betsy Smith is an Encinitas hairstylist specializing in natural, lived-in color, seamless hair extensions, "
        "gray blending and modern cuts. Located inside Second Place Co. in downtown Encinitas.")
OLD_DESC = "Beaded row and tape-in hair extensions by Betsy Smith in Encinitas, North County San Diego. Now booking new extension clients. Book a consultation online."
head_end = s.find("</head>")
head, body = s[:head_end], s[head_end:]
head = head.replace("Hair Extensions in Encinitas &amp; North County | Betsy Smith", TITLE)
head = head.replace("Hair Extensions in Encinitas &amp; North County &#124; Betsy Smith", TITLE.replace("|", "&#124;"))
head = head.replace(OLD_DESC, DESC)
s = head + body
INDEX_HEAD_TEMPLATE = head  # used below for the landing page

# ---------- sections ----------
a = s.find('<section class="intro"'); b = s.find("</section>", a) + len("</section>")
HERO = ('<section class="intro hero" aria-label="Betsy Smith, Encinitas hairstylist">'
        '<h1 class="hl">Effortless hair for everyday life.</h1>'
        '<p class="bio sub">Specializing in natural color, seamless hair extensions, gray blending and modern cuts in downtown Encinitas. '
        'Thoughtfully customized to your hair and lifestyle.</p>'
        '<div class="ctas">' + sq_a("Book an Appointment", "btn p") + ext_a("Explore Hair Extensions") + '</div></section>')
s = s[:a] + HERO + s[b:]

FEAT = ('\n  <section class="feat" id="extensions" aria-label="Hair extensions">'
        '<div><span class="lab">—Hair Extensions</span><h2 class="hl">A little more of what you love.</h2></div>'
        '<div><p class="bio">Whether you’re looking for added fullness, extra length or a little more dimension, Betsy offers '
        'natural-looking extensions that blend seamlessly with your own hair.</p>'
        '<p class="note">Now welcoming new extension clients.</p>'
        '<div class="ctas">' + ext_a("Explore Hair Extensions", "btn p") + sq_a("Book a consultation") + '</div></div></section>')
trio = s.find('<section class="trio"')
s = s[:trio] + FEAT.strip() + "\n  " + s[trio:]

# old long extensions section moves to the landing page
a = s.find('<section class="ext" id="extensions"'); b = s.find("</section>", a) + len("</section>")
OLD_EXT = s[a:b]
s = s[:a] + s[b:]

# service overview: four equal cards, extensions first
SVC4 = ('<div class="svc4" aria-label="Services overview">'
        '<a class="card" href="' + LP + '"><h3>Hair Extensions</h3><p class="bio">Beaded row and tape-in extensions for fullness, volume and length, blended into your own hair.</p><span class="go">From $300 · Learn more →</span></a>'
        '<a class="card" href="#svc-color"><h3>Natural Color</h3><p class="bio">Sun-kissed, lived-in highlights and dimension that grow out softly.</p><span class="go">See color services →</span></a>'
        '<a class="card" href="#svc-color"><h3>Gray Blending</h3><p class="bio">Blend or cover gray at the root for a seamless, natural transition.</p><span class="go">See gray blending →</span></a>'
        '<a class="card" href="#svc-cuts"><h3>Cuts &amp; Styling</h3><p class="bio">Customized cuts with a gloss or treatment and a blowdry style.</p><span class="go">See cuts →</span></a>'
        '</div>')
a = s.find('<section class="svcs" id="services"')
hd = s.find('<div class="head">', a)
hd_end = s.find("</div>", hd) + len("</div>")
s = s[:hd_end] + SVC4 + s[hd_end:]
s = rep("<h3>I: Cuts</h3>", '<h3 id="svc-cuts">I: Cuts</h3>')
s = rep("<h3>II: Color</h3>", '<h3 id="svc-color">II: Color</h3>')

# header links to extensions go to the new page
s = s.replace('<a href="#extensions">Extensions</a>', '<a href="' + LP + '">Extensions</a>')
s = s.replace('<li><a href="#extensions"><span>II: Hair Extensions</span>', '<li><a href="' + LP + '"><span>II: Hair Extensions</span>')
s = s.replace('<a href="' + SQ + '" target="_blank" rel="noopener">Extensions consultation</a><a href="' + WAIT,
              '<a href="' + LP + '">Hair extensions</a><a href="' + SQ + '" target="_blank" rel="noopener">Extensions consultation</a><a href="' + WAIT, 1)

# phone booking bar
STICK = '<div class="stick" aria-label="Book">' + sq_a("Book", "btn p") + ext_a("Extensions") + '</div>'
s = rep('<section class="wide" id="second-place"', STICK + '\n  <section class="wide" id="second-place"')
open(P, "w", encoding="utf-8").write(s)
print("homepage updated")

# ---------- landing page ----------
lp = s
LP_TITLE = "Hair Extensions in Encinitas | Beaded Row &amp; Tape-In | Betsy Smith"
LP_DESC = ("Natural-looking beaded row and tape-in hair extensions by Betsy Smith in downtown Encinitas, North County San Diego. "
           "Add fullness, volume and length. Now welcoming new extension clients.")
he = lp.find("</head>"); head, body = lp[:he], lp[he:]
head = head.replace(TITLE, LP_TITLE).replace(TITLE.replace("|", "&#124;"), LP_TITLE.replace("|", "&#124;")).replace(DESC, LP_DESC)
head = head.replace('<link rel="canonical" href="https://www.sunnyhairdays.com">', '<link rel="canonical" href="https://www.sunnyhairdays.com' + LP + '">')
head = head.replace('content="https://www.sunnyhairdays.com"/>', 'content="https://www.sunnyhairdays.com' + LP + '"/>')
# page data: keep the salon/person data, replace the FAQ with the extension FAQ below
head = re.sub(r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"FAQPage".*?</script>', '', head, flags=re.S)
body = re.sub(r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"FAQPage".*?</script>', '', body, flags=re.S)

faq = re.findall(r"<details><summary>(.*?)</summary><p class=\"bio\">(.*?)</p></details>", OLD_EXT)
FAQ_LD = '<script type="application/ld+json">' + __import__("json").dumps({
    "@context": "https://schema.org", "@type": "FAQPage",
    "mainEntity": [{"@type": "Question", "name": H.unescape(q), "acceptedAnswer": {"@type": "Answer", "text": H.unescape(re.sub("<[^>]+>", "", a_))}} for q, a_ in faq]},
    ensure_ascii=False) + "</script>"
SERVICE_LD = '<script type="application/ld+json">' + __import__("json").dumps({
    "@context": "https://schema.org", "@type": "Service", "serviceType": "Hair extensions",
    "name": "Beaded row and tape-in hair extensions", "provider": {"@id": "https://www.sunnyhairdays.com/#salon"},
    "areaServed": ["Encinitas", "Leucadia", "Cardiff", "Carlsbad", "Solana Beach", "Del Mar", "North County San Diego"],
    "url": "https://www.sunnyhairdays.com" + LP,
    "offers": {"@type": "Offer", "priceCurrency": "USD", "price": "300", "description": "Extensions start at $300; quote at a $50 consultation that goes toward your first service."}},
    ensure_ascii=False) + "</script>"
head += FAQ_LD + SERVICE_LD

# header links point back to the homepage sections
start = body.find('<div id="shd">'); stop = body.find('<section class="intro')
hdr = body[start:stop]
hdr = re.sub(r'href="#(betsy|work|services|studio|new-guests|giana|second-place|visit|reviews)"', r'href="/#\1"', hdr)
body = body[:start] + hdr + body[stop:]

methods = re.search(r'<div class="col e1">.*?</div><div class="col e2">.*?</div>', OLD_EXT.replace("\n    ", ""), re.S)
faq_html = OLD_EXT[OLD_EXT.find('<div class="faq">'):OLD_EXT.rfind("</div>") + 6]
mb = re.search(r'<p class="bio">M\. B\.|<blockquote[^>]*>(?:(?!</blockquote>).)*Extensions(?:(?!</blockquote>).)*</blockquote>', s, re.S)
LAND = (
    '<section class="intro hero" aria-label="Hair extensions in Encinitas">'
    '<span class="lab">—Hair Extensions in Encinitas + North County San Diego</span>'
    '<h1 class="hl">Natural-looking hair extensions in Encinitas.</h1>'
    '<p class="bio sub">Betsy adds fullness and/or length with hair extensions using the beaded row and tape-in methods and the highest quality hair, '
    'blended into your cut and color so they look like your own. Now welcoming new extension clients.</p>'
    '<div class="ctas">' + sq_a("Book a Consultation", "btn p") + '<a class="btn" href="' + WAIT + '" target="_blank" rel="noopener">Join the waitlist</a></div></section>\n'

    # before & after: hidden until Betsy's photos arrive (remove data-pending to show)
    '  <section class="lp" id="before-after" data-pending="before-and-after photos from Betsy" aria-label="Before and after">'
    '<h2 class="lab">—Before + After</h2><div class="lp3"><!-- photos go here --></div></section>\n'

    '  <section class="lp" id="benefits" aria-label="What extensions can do"><h2 class="lab">—What Extensions Can Do</h2><div class="lp3">'
    '<div><h3>I: Fullness</h3><p class="bio">Thicker-looking hair from root to ends, especially for fine hair that could use a little more.</p></div>'
    '<div><h3>II: Volume</h3><p class="bio">Body and movement where you want it, without changing your cut.</p></div>'
    '<div><h3>III: Length</h3><p class="bio">Extra length that’s cut and blended into your own hair, so it looks like it grew that way.</p></div>'
    '</div></section>\n'

    '  <section class="lp" id="methods" aria-label="Extension methods"><h2 class="lab">—Two Methods</h2><div class="lp3">'
    + (methods.group(0) if methods else "") +
    '<div class="col"><h3>Which one?</h3><p class="bio">It depends on your hair and your goals. Betsy will recommend a method at your consultation and blend it into your cut and color.</p></div>'
    '</div></section>\n'

    '  <section class="lp" id="pricing" aria-label="Pricing"><h2 class="lab">—Pricing</h2><div class="price">'
    '<div><span class="k">Consultation</span><b>$50</b><p class="bio">About 30 minutes. The fee goes toward your first service.</p></div>'
    '<div><span class="k">Extensions</span><b>From $300</b><p class="bio">You’ll get a price quote at your consultation, based on how much fullness and length you want.</p></div>'
    # maintenance pricing: hidden until Betsy confirms it (remove data-pending to show)
    '<div data-pending="maintenance pricing from Betsy"><span class="k">Maintenance</span><b>$—</b><p class="bio">Move-ups and maintenance.</p></div>'
    '<div><span class="k">Gratuity-free</span><b>No tipping</b><p class="bio">We are a gratuity-free salon, so relax and enjoy your service.</p></div>'
    '</div></section>\n'

    '  <section class="lp" id="process" aria-label="How it works"><h2 class="lab">—How It Works</h2><ol class="steps">'
    '<li><h3>I: Book a consultation</h3><p class="bio">Book online. It’s $50 and about 30 minutes, and the fee goes toward your first service.</p></li>'
    '<li><h3>II: Talk it through</h3><p class="bio">Betsy looks at your hair, talks through your goals, recommends a method and gives you a price quote.</p></li>'
    '<li><h3>III: Your extensions</h3><p class="bio">Betsy installs your extensions and blends them into your cut and color so they look like your own.</p></li>'
    '</ol></section>\n'

    '  <section class="lp" id="kind-words" aria-label="What clients say"><h2 class="lab">—Kind Words</h2><blockquote class="quote">'
    '<p>“I also recently had her give me extensions … for my wedding, and she made the process inviting, easy and not overwhelming at all.”</p>'
    '<cite>M. B. · Extensions</cite></blockquote>'
    '<p class="note" style="margin-top:14px"><a href="https://maps.google.com/?cid=17202273354228303652" target="_blank" rel="noopener">Read all reviews on Google</a></p></section>\n'

    '  <section class="lp" id="questions" aria-label="Extension questions">' + faq_html.replace('<h3 class="lab">—Extension Questions</h3>', '<h2 class="lab">—Extension Questions</h2>') + '</section>\n'

    '  <section class="feat" id="book" aria-label="Book">'
    '<div><span class="lab">—Start Here</span><h2 class="hl">Ready for a little more?</h2></div>'
    '<div><p class="bio">Book your extensions consultation online. If the dates you want are full, book the earliest opening and join the waitlist.</p>'
    '<div class="ctas">' + sq_a("Book a Consultation", "btn p") + '<a class="btn" href="' + WAIT + '" target="_blank" rel="noopener">Join the waitlist</a>'
    '<a class="btn" href="sms:+16198008729">Text 619.800.8729</a></div></div></section>\n  '
)
a = body.find('<section class="intro'); b = body.find('<div class="stick"')
body = body[:a] + LAND + body[b:]
body = body.replace(ext_a("Extensions"), sq_a("Book a Consultation", "btn"), 1).replace(sq_a("Book", "btn p") + sq_a("Book a Consultation", "btn"), sq_a("Book a Consultation", "btn p") + '<a class="btn" href="' + WAIT + '" target="_blank" rel="noopener">Waitlist</a>', 1)
open("src/pages/hair-extensions-encinitas.html", "w", encoding="utf-8").write(head + body)
print("landing page written")
