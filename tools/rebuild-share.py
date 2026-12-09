#!/usr/bin/env python3
"""One-off rebuild for the Dragon Videos share fix and the black-frame share cards.

Run from the repo root. Reads dragons.html, writes one share page per video
at dragons/<item-id>.html, rewrites the room's Share buttons to those pages,
and rebuilds images/dragons-share.jpg, images/basketball-shooter-share.jpg,
images/watch-share.jpg and images/card-safe.jpg as full-bleed 1200x630 cards.
"""
import re
import sys

from PIL import Image, ImageDraw, ImageFont

TARGET_W, TARGET_H = 1200, 630

CSS = "body{margin:0;background:#0b0b14;color:#f5f1e6;font-family:Georgia,serif;text-align:center}main{max-width:720px;margin:0 auto;padding:32px 16px 48px}img{width:100%;height:auto;display:block;border-radius:8px}h1{font-size:2em;margin:20px 0 8px}p{line-height:1.5}.eyebrow{letter-spacing:.15em;text-transform:uppercase;font-size:.8em;color:#f4c95d}a.button{display:inline-block;margin:20px 0;background:#f4c95d;color:#0b0b14;font-weight:bold;text-decoration:none;padding:14px 28px;border-radius:999px;font-size:1.1em}a{color:#f4c95d}.note{opacity:.8}"

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>@@TITLE@@ \u2014 Dragon Videos \u2014 MocGoogle</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="@@CAPTION@@">
<meta property="og:type" content="video.other">
<meta property="og:site_name" content="MocGoogle">
<meta property="og:title" content="@@TITLE@@">
<meta property="og:description" content="@@CAPTION@@">
<meta property="og:image" content="@@IMAGE@@">
<meta property="og:url" content="https://mocgoogle.com/dragons/@@ID@@.html">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="@@TITLE@@">
<meta name="twitter:description" content="@@CAPTION@@">
<meta name="twitter:image" content="@@IMAGE@@">
<meta http-equiv="refresh" content="3; url=https://mocgoogle.com/dragons.html#@@ID@@">
<link rel="canonical" href="https://mocgoogle.com/dragons/@@ID@@.html">
<style>@@CSS@@</style>
</head>
<body>
<main>
<p class="eyebrow">Dragon Videos &middot; MocGoogle</p>
<img src="@@IMAGE@@" alt="@@TITLE@@">
<h1>@@TITLE@@</h1>
<p>@@CAPTION@@</p>
<p><a class="button" href="https://mocgoogle.com/dragons.html#@@ID@@">Watch it free</a></p>
<p class="note">Taking you to the Dragon Videos room&hellip;</p>
<p><a href="https://mocgoogle.com/dragons.html">All the Dragons</a></p>
</main>
</body>
</html>
"""


def esc(s):
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def annotate(im, text="mocgoogle.com", pos="center", size=46):
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=3)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    if pos == "right":
        x = TARGET_W - w - 24 - bbox[0]
    else:
        x = (TARGET_W - w) // 2 - bbox[0]
    y = TARGET_H - h - 18 - bbox[1]
    draw.text((x, y), text, font=font, fill="white", stroke_width=3, stroke_fill="black")
    return im


def save(im, path):
    im.convert("RGB").save(path, "JPEG", quality=88)
    print(path, Image.open(path).size, flush=True)


def from_banner(src, dst, label=False):
    im = Image.open(src).convert("RGB")
    mask = im.convert("L").point(lambda p: 255 if p > 12 else 0)
    box = mask.getbbox()
    if not box:
        raise SystemExit("no non-black pixels in " + src)
    print(src, "banner box", box, flush=True)
    im = im.crop(box)
    scale = max(TARGET_W / im.width, TARGET_H / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - TARGET_W) // 2
    top = (im.height - TARGET_H) // 2
    im = im.crop((left, top, left + TARGET_W, top + TARGET_H))
    if label:
        im = annotate(im)
    save(im, dst)


def main():
    room = open("dragons.html", encoding="utf-8").read()
    share_ids = re.findall(r'data-share="https://mocgoogle\.com/dragons(?:#|/)([A-Za-z0-9-]+)(?:\.html)?"', room)
    if len(share_ids) != 24:
        raise SystemExit("expected 24 share links, found %d" % len(share_ids))
    starts = []
    for item_id in share_ids:
        m = re.search(r'<div[^>]*\bid="' + re.escape(item_id) + r'"', room)
        if not m:
            raise SystemExit("no container div for " + item_id)
        starts.append((item_id, m.start()))
    items = []
    for i, (item_id, start) in enumerate(starts):
        end = starts[i + 1][1] if i + 1 < len(starts) else len(room)
        body = room[start:end]
        title = re.search(r'<div class="etitle">(.*?)</div>', body, re.S).group(1).strip()
        caption = re.search(r'<div class="elabel">(.*?)</div>', body, re.S).group(1).strip()
        poster = re.search(r'poster="([^"]+)"', body).group(1).strip()
        image = poster if poster.startswith("http") else "https://mocgoogle.com/" + poster.lstrip("/")
        items.append((item_id, title, caption, image))
    if len({i[0] for i in items}) != 24:
        raise SystemExit("duplicate item ids")
    # 1. Share cards, full-bleed 1200x630.
    im = Image.open("dragons/stills/free-rides.jpg").convert("RGB")
    im = im.crop((0, 465, 720, 843)).resize((TARGET_W, TARGET_H), Image.LANCZOS)
    save(annotate(im, pos="right", size=40), "images/dragons-share.jpg")
    im = Image.open("images/player-basketball-share.jpg").convert("RGB")
    portrait = im.crop((445, 0, 700, 585))
    top = portrait.crop((0, 190, 255, 324)).resize((TARGET_W, TARGET_H), Image.LANCZOS)
    save(annotate(top), "images/basketball-shooter-share.jpg")
    from_banner("images/watch-share.jpg", "images/watch-share.jpg", label=True)
    from_banner("images/card-safe.jpg", "images/card-safe.jpg")
    # 2. One share page per video, from the room's own titles, captions and posters.
    for item_id, title, caption, image in items:
        page = (TEMPLATE.replace("@@ID@@", item_id)
                .replace("@@TITLE@@", esc(title))
                .replace("@@CAPTION@@", esc(caption))
                .replace("@@IMAGE@@", esc(image))
                .replace("@@CSS@@", CSS))
        path = "dragons/%s.html" % item_id
        with open(path, "w", encoding="utf-8") as f:
            f.write(page)
        check = open(path, encoding="utf-8").read()
        assert ('og:image" content="' + image + '"') in check
        assert ('og:title" content="' + esc(title) + '"') in check
        assert 'Watch it free' in check
        print(path, title, image, flush=True)
    # 3. Point every Share button at its share page, nothing else in the room.
    new_room, n = re.subn(r'data-share="https://mocgoogle\.com/dragons(?:#|/)([A-Za-z0-9-]+)"', r'data-share="https://mocgoogle.com/dragons/\1.html"', room)
    if n == 0:
        # Already converted by an earlier run; just verify the links are there.
        if len(re.findall(r'data-share="https://mocgoogle\.com/dragons/[^"]*\.html"', room)) != 24:
            raise SystemExit("share links are neither old nor converted")
        new_room = room
    elif n != 24:
        raise SystemExit("expected 24 share links updated, got %d" % n)
    assert 'images/dragons-share.jpg' in new_room, "room og:image changed"
    assert len(re.findall(r'data-share="https://mocgoogle\.com/dragons/[^"]*\.html"', new_room)) == 24
    if new_room != room:
        with open("dragons.html", "w", encoding="utf-8") as f:
            f.write(new_room)
    print("dragons.html share links updated:", n, flush=True)
    print("OK", flush=True)


if __name__ == "__main__":
    sys.exit(main())
