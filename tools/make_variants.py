"""Smaller copies of every image for phones and thumbnails: static/img/w500/, w1000/ and w1500/.
Writes tools/img_widths.json (file name -> full width) for the lift and for sqs-lite.js."""
import os, json
from PIL import Image
import imagequant
D = "/home/claude/sunnyhairdays-site/static/img"; widths = {}
for w in (500, 1000, 1500): os.makedirs(f"{D}/w{w}", exist_ok=True)
for n in sorted(os.listdir(D)):
    p = f"{D}/{n}"
    if not os.path.isfile(p) or not n.lower().endswith((".jpg", ".jpeg", ".png", ".webp")): continue
    try: im = Image.open(p); im.load()
    except Exception as e: print("skip", n, e); continue
    widths[n] = im.width
    for w in (500, 1000, 1500):
        out = f"{D}/w{w}/{n}"
        if im.width <= w or os.path.exists(out) or os.path.exists(out + ".jpg"): continue
        t = im.copy(); t.thumbnail((w, w * 10), Image.LANCZOS)
        if n.lower().endswith((".jpg", ".jpeg")):
            t.convert("RGB").save(out, quality=80, optimize=False, progressive=True)
        else:
            # PNGs: 256-colour palette (looks the same at these sizes, a fraction of the weight)
            q = imagequant.quantize_pil_image(t.convert("RGBA"), dithering_level=1.0, max_colors=256, min_quality=0, max_quality=88)
            q.save(out)
            if os.path.getsize(out) > 0 and t.mode != "P":
                t.save(out + ".full.png")
                if os.path.getsize(out + ".full.png") < os.path.getsize(out): os.replace(out + ".full.png", out)
                else: os.remove(out + ".full.png")
# opaque PNGs: keep the copies as JPEG (named <name>.png.jpg) when that is clearly smaller
for n in sorted(os.listdir(D)):
    p = f"{D}/{n}"
    if not n.lower().endswith(".png") or not os.path.isfile(p): continue
    im = Image.open(p)
    opaque = im.mode in ("RGB", "L") or (im.mode in ("RGBA", "LA") and im.getchannel("A").getextrema()[0] == 255) or (im.mode == "P" and "transparency" not in im.info)
    if not opaque: continue
    for w in (500, 1000, 1500):
        v = f"{D}/w{w}/{n}"
        if not os.path.exists(v): continue
        Image.open(v).convert("RGB").save(v + ".jpg", quality=82, progressive=True)
        if os.path.getsize(v + ".jpg") < os.path.getsize(v) * 0.8: os.remove(v)
        else: os.remove(v + ".jpg")
json.dump(widths, open("/home/claude/sunnyhairdays-site/tools/img_widths.json", "w"), separators=(",", ":"))
print(len(widths), "images")
