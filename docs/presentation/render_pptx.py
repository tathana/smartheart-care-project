# -*- coding: utf-8 -*-
"""Render deck_spec into a PowerPoint file (13.333 x 7.5 in)."""
import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
import deck_spec as D

PT = 108.0            # spec units per inch


def emu(v):
    return Emu(int(round(v / PT * 914400)))


def rgb(h):
    return RGBColor.from_string(h)


ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}


def set_script_fonts(run, face):
    """python-pptx only writes <a:latin>. Thai runs need <a:cs> (and <a:ea>)
    or PowerPoint substitutes its own font for the complex-script part."""
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", face)


def add_rrect(slide, it):
    if it["r"] and it["r"] > 0:
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                     emu(it["x"]), emu(it["y"]),
                                     emu(it["w"]), emu(it["h"]))
        shp.adjustments[0] = min(0.5, it["r"] / min(it["w"], it["h"]))
    else:
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                     emu(it["x"]), emu(it["y"]),
                                     emu(it["w"]), emu(it["h"]))
    shp.shadow.inherit = False
    if it["fill"]:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(it["fill"])
    else:
        shp.fill.background()
    if it["line"]:
        shp.line.color.rgb = rgb(it["line"])
        shp.line.width = Pt(it["lw"])
    else:
        shp.line.fill.background()
    shp.text_frame.text = ""
    return shp


def add_text(slide, it):
    box = slide.shapes.add_textbox(emu(it["x"]), emu(it["y"]),
                                   emu(it["w"]), emu(it["h"]))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = ANCHOR[it["valign"]]
    p = tf.paragraphs[0]
    p.alignment = ALIGN[it["align"]]
    for txt, ov in it["runs"]:
        r = p.add_run()
        r.text = txt
        face = ov.get("font", it["font"])
        r.font.name = face
        r.font.size = Pt(ov.get("size", it["size"]))
        r.font.bold = ov.get("bold", it["bold"])
        r.font.color.rgb = rgb(ov.get("color", it["color"]))
        set_script_fonts(r, face)
        if it["space"]:
            r._r.get_or_add_rPr().set("spc", str(int(round(it["space"] * 100))))
    return box


def add_image(slide, it):
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       it["path"]) if it["path"] else None
    if src and os.path.exists(src):
        from PIL import Image
        with Image.open(src) as im:
            iw, ih = im.size
        sc = min(it["w"] / iw, it["h"] / ih)
        nw, nh = iw * sc, ih * sc
        return slide.shapes.add_picture(
            src, emu(it["x"] + (it["w"] - nw) / 2),
            emu(it["y"] + (it["h"] - nh) / 2), emu(nw), emu(nh))
    # no file yet: leave a labelled frame so the slide still reads
    add_rrect(slide, dict(t="rrect", x=it["x"], y=it["y"], w=it["w"], h=it["h"],
                          fill=D.CARD, line=D.CARDLINE, r=8, lw=1.4))
    add_text(slide, D.text(it["x"], it["y"], it["w"], it["h"],
                           "[ " + it["label"] + " ]", size=12, color=D.SLATE5,
                           align="c", valign="m"))
    print("   IMAGE missing, placeholder drawn:", it["path"])


def build(path):
    prs = Presentation()
    prs.slide_width = emu(D.W)
    prs.slide_height = emu(D.H)
    blank = prs.slide_layouts[6]
    for i, spec in enumerate(D.SLIDES):
        sl = prs.slides.add_slide(blank)
        bg = sl.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(D.WHITE)
        for it in spec:
            {"rrect": add_rrect, "image": add_image}.get(
                it["t"], add_text)(sl, it)
        sl.notes_slide.notes_text_frame.text = D.NOTES_LIST[i]
    prs.save(path)
    print("wrote", path, "-", len(prs.slides.__iter__.__self__._sldIdLst), "slides")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "out.pptx")
