"""Rebuilds slide 6 of trustroom-pitch-final.pptx around Daniela's board. Run: uv run --with python-pptx edit_final_slide6.py"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
DECK = HERE / "trustroom-pitch-final.pptx"
NAVY = RGBColor(0x0E, 0x1D, 0x31)
RED = RGBColor(0xE3, 0x06, 0x13)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x5A, 0x63, 0x70)
LINE = RGBColor(0xD9, 0xD3, 0xC6)

prs = Presentation(DECK)
slide = prs.slides[5]

# Keep background, red bar, label, slide number and title; drop the four-persona content.
keep_text = {"INSIDE THE TRUSTROOM", "06 / 10"}
for shape in list(slide.shapes):
    text = shape.text_frame.text if shape.has_text_frame else ""
    is_frame = shape.shape_type == 1 and (shape.width > Inches(13) or shape.height < Inches(0.08) and shape.top < Inches(0.1))
    is_title = text.startswith("THE BOARD IS READY")
    if is_frame or text in keep_text or is_title:
        continue
    shape._element.getparent().remove(shape._element)

title = next(s for s in slide.shapes if s.has_text_frame and s.text_frame.text.startswith("THE BOARD IS READY"))
title.text_frame.paragraphs[0].runs[0].text = "HER BOARD IS READY WHEN SHE ARRIVES"


def text(x, y, w, h, value, size, font="Inter", color=NAVY, bold=False, align=PP_ALIGN.LEFT, line=None,
         anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, 0)
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    if line is not None:
        paragraph.line_spacing = line
    run = paragraph.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def rule(x, y, w, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.04))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False


def label(x, y, value):
    box = text(x, y, 5, 0.3, value, 9.5, bold=True)
    box.text_frame.paragraphs[0].runs[0].font._element.set("spc", "300")


# Left column: the problem, then what we built.
rule(0.6, 2.45, 5.9, NAVY)
label(0.6, 2.6, "PROBLEM")
text(0.6, 3.0, 5.8, 1.4, "Today, Daniela turns to commercial chatbots for her insights.", 27,
     font="Abhaya Libre", line=1.0)
rule(0.6, 4.75, 5.9, NAVY)
label(0.6, 4.9, "WHAT WE BUILT")
text(0.6, 5.3, 5.8, 0.9, "At Hack Apertus we built the TrustRoom, a personal AI space right inside the e-banking.",
     17, color=MUTED, line=1.3)
arrow = text(0.6, 6.4, 5.8, 0.4, "This is how Daniela's banking opens now  ", 17, bold=True)
run = arrow.text_frame.paragraphs[0].add_run()
run.text = "→"
run.font.name = "Inter"
run.font.size = Pt(20)
run.font.bold = True
run.font.color.rgb = RED

# Right column: her first two tiles.
rule(7.2, 2.45, 5.55, RED)
label(7.2, 2.6, "SOLUTION")
slide.shapes.add_picture(str(HERE / "mockups" / "png" / "daniela-wide.png"), Inches(7.1), Inches(2.95),
                         height=Inches(4.3))

slide.notes_slide.notes_text_frame.text = (
    "0:30. What happens today is that Daniela uses commercial chatbots to get her insights. During Hack "
    "Apertus we built the TrustRoom, a personalised AI space directly in the e-banking. With it, Daniela "
    "arrives at her banking like this: what is left before payday, CHF 124.96, or CHF 1'174.96 if the child "
    "support comes, and the child support that has not arrived this month. The server computed every figure."
)

prs.save(DECK)
print(DECK)
