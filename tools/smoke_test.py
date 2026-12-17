#!/usr/bin/env python3
"""Live smoke test: checks that every page and every local file the site uses actually loads.

Usage:  python3 tools/smoke_test.py https://www.smithworkbench.com [dist]

It reads the built site in dist/ and collects:
  - every page (each .html file, as its live URL)
  - every local file referenced from HTML, CSS or JS: src/href/srcset values, url(...) in CSS,
    and quoted "/path/file.ext" strings inside scripts (e.g. the game's can images)
then requests each one from the live site and fails (exit 1) if anything is not a 200.
Large files are checked with HEAD (or a 1-byte range request), so nothing big is downloaded.
"""
import os
import re
import sys
import concurrent.futures as cf
import urllib.request
import urllib.error
from urllib.parse import urljoin, urlsplit, quote, unquote

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://www.smithworkbench.com").rstrip("/")
DIST = sys.argv[2] if len(sys.argv) > 2 else "dist"
UA = "smithworkbench-smoke-test/1.0"

# Paths that show up in the code but are never loaded by visitors:
#  - "/img/~/..." is a template that a script turns into /img/w500/... or /img/w1500/...
#  - "/universal/..." icons belong to Squarespace's editor, left over in the old stylesheet
IGNORE = re.compile(r"/~/|^/universal/")

EXT = r"(?:png|jpe?g|gif|webp|avif|svg|ico|css|js|mjs|json|woff2?|ttf|otf|mp4|webm|mov|mp3|wav|ogg|m4a|pdf|zip|txt|xml)"
ATTR = re.compile(r'''(?:src|href|poster|data-src|content)\s*=\s*["']([^"'#?]+)''', re.I)
SRCSET = re.compile(r'''srcset\s*=\s*["']([^"']+)''', re.I)
CSSURL = re.compile(r'''url\(\s*["']?([^"')#?]+)''', re.I)
QUOTED = re.compile(r'''["'`](/[A-Za-z0-9_~%./ -]+\.''' + EXT + r''')(?:\?[^"'`]*)?["'`]''', re.I)


def page_url(rel):
    rel = rel.replace(os.sep, "/")
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel[: -len(".html")]


def collect():
    pages, files = set(), set()
    for root, _, names in os.walk(DIST):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, DIST)
            if n.endswith(".html"):
                if n in ("404.html",) or rel.startswith("_"):
                    continue
                pages.add(page_url(rel))
            if not n.endswith((".html", ".css", ".js", ".mjs")):
                continue
            here = "/" + os.path.dirname(rel).replace(os.sep, "/")
            text = open(p, encoding="utf-8", errors="ignore").read()
            refs = ATTR.findall(text) + CSSURL.findall(text) + QUOTED.findall(text)
            for s in SRCSET.findall(text):
                refs += [part.strip().split(" ")[0] for part in s.split(",") if part.strip()]
            for r in refs:
                r = r.strip()
                if not r or r.startswith(("data:", "mailto:", "tel:", "javascript:", "#", "{", "$")):
                    continue
                if r.startswith(("http://", "https://", "//")):
                    if urlsplit(urljoin(BASE, r)).netloc != urlsplit(BASE).netloc:
                        continue  # other sites are not ours to check
                    r = urlsplit(urljoin(BASE, r)).path
                elif not r.startswith("/"):
                    if n.endswith(".js"):
                        continue  # relative strings in scripts are usually not URLs
                    r = urljoin(here.rstrip("/") + "/", r)
                if "${" in r or "+" in r or "*" in r:
                    continue
                if re.search(r"\." + EXT + r"$", r, re.I) and not IGNORE.search(r):
                    files.add(r)
    return pages, files


def check(path):
    url = BASE + quote(unquote(path), safe="/~%-._ ").replace(" ", "%20")
    big = re.search(r"\.(mp4|webm|mov|zip|pdf|mp3|wav)$", path, re.I)
    for method in (("HEAD",) if big else ("GET",)):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, "Range": "bytes=0-0"} if big else {"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return path, r.status
        except urllib.error.HTTPError as e:
            return path, e.code
        except Exception as e:  # network trouble: report, don't crash
            return path, "error: %s" % e
    return path, "?"


def main():
    if not os.path.isdir(DIST):
        sys.exit("no %s/ folder: run python3 build.py first" % DIST)
    pages, files = collect()
    targets = sorted(pages) + sorted(files - pages)
    bad = []
    with cf.ThreadPoolExecutor(12) as ex:
        for path, status in ex.map(check, targets):
            if status not in (200, 206):
                bad.append((path, status))
    print("checked %d pages and %d files on %s" % (len(pages), len(files), BASE))
    if bad:
        print("\nBROKEN (%d):" % len(bad))
        for path, status in bad:
            print("  %s  %s" % (status, path))
        sys.exit(1)
    print("all good")


if __name__ == "__main__":
    main()
