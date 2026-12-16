"""Screenshot rebuilt pages from the local build and put them beside the live
reference: python3 compare.py <view: desktop|phone> <name> [<name> ...]
Writes /home/claude/bsh/compare/<view>/<name>.jpg (live on the left, new on the right)."""
import sys, os, asyncio
from playwright.async_api import async_playwright
from PIL import Image

REF = "/home/claude/bsh/ref"
OUT = "/home/claude/bsh/compare"
BASE = "http://localhost:8766/"
VIEWS = {"desktop": dict(width=1440, height=900), "phone": dict(width=390, height=844)}


async def main(view, names):
    os.makedirs(f"{OUT}/{view}", exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport=VIEWS[view], device_scale_factor=1 if view == "desktop" else 2,
                                  is_mobile=view == "phone", has_touch=view == "phone")
        for n in names:
            page = await ctx.new_page()
            await page.goto(BASE + ("" if n=="index" else n.replace("__", "/")), wait_until="load")
            await page.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager')")
            await page.evaluate("""async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,90))}scrollTo(0,0)}""")
            await page.wait_for_timeout(1200)
            tmp = f"/tmp/new_{view}_{n}.jpg"
            await page.screenshot(path=tmp, full_page=True, type="jpeg", quality=70)
            await page.close()
            a, c = Image.open(f"{REF}/{view}/{n}.jpg"), Image.open(tmp)
            h = max(a.height, c.height)
            out = Image.new("RGB", (a.width + c.width + 20, h), (255, 0, 160))
            out.paste(a, (0, 0)); out.paste(c, (a.width + 20, 0))
            out.save(f"{OUT}/{view}/{n}.jpg", quality=60)
            print(n, "live", a.size, "new", c.size)
        await b.close()

asyncio.run(main(sys.argv[1], sys.argv[2:]))
