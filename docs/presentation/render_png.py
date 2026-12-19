# -*- coding: utf-8 -*-
"""Render deck_spec to PNG so the layout can be eyeballed (visual QA)."""
import sys
import os
from PIL import Image, ImageDraw, ImageFont
import deck_spec as D

SS = 2  # supersample
FONTS = {
    ("Leelawadee UI", False): r"C:\Windows\Fonts\LeelawUI.ttf",
    ("Leelawadee UI", True):  r"C:\Windows\Fonts\LeelaUIb.ttf",
    ("Tahoma", False):        r"C:\Windows\Fonts\tahoma.ttf",
    ("Tahoma", True):         r"C:\Windows\Fonts\tahomabd.ttf",
    ("Consolas", False):      r"C:\Windows\Fonts\consola.ttf",
    ("Consolas", True):       r"C:\Windows\Fonts\consolab.ttf",
}
_cache = {}


def font(name, bold, px):
    k = (name, bold, round(px))
    if k not in _cache:
        _cache[k] = ImageFont.truetype(FONTS[(name, bold)], round(px))
    return _cache[k]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def wrap(draw, tokens, width):
    """tokens = [(word, font, color)] ; greedy wrap on spaces. Returns lines."""
    lines, cur, curw = [], [], 0.0
    for word, f, col in tokens:
        w = draw.textlength(word, font=f)
        if cur and curw + w > width:
            while cur and cur[-1][0].strip() == "":
                cur.pop()
            lines.append(cur)
            cur, curw = [], 0.0
            if word.strip() == "":
                continue
        cur.append((word, f, col))
        curw += w
    if cur:
        lines.append(cur)
    return lines


def tokenize(item):
    out = []
    for txt, ov in item["runs"]:
        f = font(ov.get("font", item["font"]),
                 ov.get("bold", item["bold"]),
                 ov.get("size", item["size"]) * D.SCALE_FONT * SS)
        col = rgb(ov.get("color", item["color"]))
        parts = txt.replace("\n", " ").split(" ")
        for i, p in enumerate(parts):
            if i:
                out.append((" ", f, col))
            if p:
                out.append((p, f, col))
    return out


def render(slide, path):
    img = Image.new("RGB", (int(D.W * SS), int(D.H * SS)), rgb(D.WHITE))
    dr = ImageDraw.Draw(img)
    overflow, missing = [], []
    for it in slide:
        if it["t"] == "rrect":
            box = [it["x"] * SS, it["y"] * SS,
                   (it["x"] + it["w"]) * SS, (it["y"] + it["h"]) * SS]
            dr.rounded_rectangle(box, radius=it["r"] * SS,
                                 fill=rgb(it["fill"]) if it["fill"] else None,
                                 outline=rgb(it["line"]) if it["line"] else None,
                                 width=max(1, round(it["lw"] * SS)))
        elif it["t"] == "image":
            box = [it["x"] * SS, it["y"] * SS,
                   (it["x"] + it["w"]) * SS, (it["y"] + it["h"]) * SS]
            src = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               it["path"]) if it["path"] else None
            if src and os.path.exists(src):
                im = Image.open(src).convert("RGB")
                sc = min((box[2] - box[0]) / im.width, (box[3] - box[1]) / im.height)
                nw, nh = int(im.width * sc), int(im.height * sc)
                im = im.resize((nw, nh), Image.LANCZOS)
                img.paste(im, (int(box[0] + ((box[2] - box[0]) - nw) / 2),
                               int(box[1] + ((box[3] - box[1]) - nh) / 2)))
            else:
                dr.rounded_rectangle(box, radius=8 * SS, fill=rgb(D.CARD),
                                     outline=rgb(D.CARDLINE),
                                     width=max(1, round(1.4 * SS)))
                f = font(D.TH, False, 12 * D.SCALE_FONT * SS)
                t = "[ " + it["label"] + " ]"
                tw = dr.textlength(t, font=f)
                dr.text((box[0] + ((box[2] - box[0]) - tw) / 2,
                         (box[1] + box[3]) / 2 - f.size * 0.6),
                        t, font=f, fill=rgb(D.SLATE5))
                missing.append(it["path"])
        else:
            toks = tokenize(it)
            lines = wrap(dr, toks, it["w"] * SS)
            lh = it["size"] * D.SCALE_FONT * SS * it["line_spacing"]
            total = lh * len(lines)
            if total > it["h"] * SS + 1:
                overflow.append((it["runs"][0][0][:44], round(total / SS, 1),
                                 round(it["h"], 1), len(lines)))
            if it["valign"] == "m":
                y = it["y"] * SS + (it["h"] * SS - total) / 2
            else:
                y = it["y"] * SS
            for ln in lines:
                lw_ = sum(dr.textlength(w, font=f) for w, f, _ in ln)
                if it["align"] == "c":
                    x = it["x"] * SS + (it["w"] * SS - lw_) / 2
                elif it["align"] == "r":
                    x = it["x"] * SS + it["w"] * SS - lw_
                else:
                    x = it["x"] * SS
                for w, f, col in ln:
                    dr.text((x, y), w, font=f, fill=col)
                    x += dr.textlength(w, font=f)
                y += lh
    img.resize((int(D.W), int(D.H)), Image.LANCZOS).save(path, quality=92)
    for m in missing:
        print("   IMAGE     missing, placeholder drawn: %s" % m)
    return overflow


NAMES = ["preview/part-%s.png" % i for i in D.IDS]


def overlaps(slide):
    """Text boxes that intersect each other. Text over a shape is fine and
    expected; two text boxes on top of each other never is."""
    tb = [it for it in slide if it["t"] == "text"]
    out = []
    for i, a in enumerate(tb):
        for b in tb[i + 1:]:
            ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ox > 1 and oy > 1:
                out.append((a["runs"][0][0][:26], b["runs"][0][0][:26],
                            round(ox, 1), round(oy, 1)))
    return out

if __name__ == "__main__":
    import os
    os.makedirs("preview", exist_ok=True)
    bad = 0
    for i, s in enumerate(D.SLIDES):
        ov = render(s, NAMES[i])
        print("slide %d : %s" % (i + 1, D.TITLES[i]))
        for row in ov:
            bad += 1
            print("   OVERFLOW  %-46s needs %6.1f  box %6.1f  (%d lines)" % row)
        for row in overlaps(s):
            bad += 1
            print("   OVERLAP   %-26s x %-26s  by %5.1f x %5.1f pt" % row)
    print("\ntotal layout warnings:", bad)
