#!/usr/bin/env python3
"""Still images ("posters") for the site's videos.

iPhones in Low Power Mode don't autoplay background videos; without a poster the video
shows as an empty box. This does two things:

  python3 tools/posters.py make     -> for every video used in dist/*.html, writes a small
                                       still next to it in static/ (clip-name-poster.jpg)
  add_posters("dist")              -> (called from build.py) adds poster="..." to every
                                       <video> that has a matching still and no poster yet
"""
import os, re, subprocess, sys

VIDEO_SRC = re.compile(r'''src=["'](/[^"'#?]+\.(?:mp4|webm|mov))''')


def poster_path(video):  # "/s/clip.mp4" -> "/s/clip-poster.jpg"
    return re.sub(r"\.(mp4|webm|mov)$", "-poster.jpg", video)


def videos_in(dist):
    found = set()
    for root, _, files in os.walk(dist):
        for n in files:
            if n.endswith(".html"):
                s = open(os.path.join(root, n), encoding="utf-8", errors="ignore").read()
                for m in re.finditer(r"<video\b.*?</video>", s, re.S):
                    found.update(VIDEO_SRC.findall(m.group(0)))
    return sorted(found)


def make(dist="dist", static="static"):
    made = 0
    for v in videos_in(dist):
        src = os.path.join(static, v.lstrip("/"))
        out = os.path.join(static, poster_path(v).lstrip("/"))
        if not os.path.exists(src) or os.path.exists(out):
            continue
        # a frame half a second in, at most 720px wide, small JPEG
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "0.5", "-i", src, "-frames:v", "1",
                        "-vf", "scale='min(720,iw)':-2", "-q:v", "9", out], check=True)
        made += 1
        print("  %s  %d KB" % (out, os.path.getsize(out) // 1024))
    print("made %d stills" % made)


def add_posters(dist="dist"):
    n = 0
    for root, _, files in os.walk(dist):
        for f in files:
            if not f.endswith(".html"):
                continue
            p = os.path.join(root, f)
            s = open(p, encoding="utf-8").read()

            def fix(m):
                nonlocal n
                tag = m.group(0)
                open_tag = re.match(r"<video\b[^>]*>", tag).group(0)
                if "poster=" in open_tag:
                    return tag
                srcs = VIDEO_SRC.findall(tag)
                if not srcs or not os.path.exists(os.path.join(dist, poster_path(srcs[0]).lstrip("/"))):
                    return tag
                n += 1
                return tag.replace(open_tag, open_tag[:-1].rstrip("/") + ' poster="%s">' % poster_path(srcs[0]), 1)

            t = re.sub(r"<video\b.*?</video>", fix, s, flags=re.S)
            if t != s:
                open(p, "w", encoding="utf-8").write(t)
    print("video stills on %d videos" % n)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "make":
    make()
