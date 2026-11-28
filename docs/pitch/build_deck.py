"""Builds trustroom-pitch.pptx in the look of hackapertus.ch. Run: uv run --with python-pptx build_deck.py"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).parent
PNG = HERE / "mockups" / "png"
OUT = HERE / "trustroom-pitch.pptx"

NAVY = RGBColor(0x0E, 0x1D, 0x31)
NAVY_2 = RGBColor(0x17, 0x33, 0x56)
RED = RGBColor(0xE3, 0x06, 0x13)
CREAM = RGBColor(0xF6, 0xF3, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED_DARK = RGBColor(0xB4, 0xBE, 0xCB)
MUTED_LIGHT = RGBColor(0x5A, 0x63, 0x70)
LINE_DARK = RGBColor(0x2A, 0x3A, 0x52)
LINE_LIGHT = RGBColor(0xD9, 0xD3, 0xC6)

SERIF = "Abhaya Libre"
SANS = "Inter"
TOTAL = 10

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, runs, size, font=SANS, color=WHITE, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=0, line=None, bold=False):
    """One text box; runs is a list of paragraphs, each a list of (text, colour or None)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, 0)
    for index, paragraph_runs in enumerate(runs):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        if line is not None:
            paragraph.line_spacing = line
        for value, run_color in paragraph_runs:
            run = paragraph.add_run()
            run.text = value
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = run_color or color
            if spacing:
                run.font._element.set("spc", str(spacing))
    return box


def rect(slide, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def title(slide, words, y=1.05, size=58, color=WHITE, w=12.2):
    """Caps serif title that ends in a red full stop, like the hackapertus.ch hero."""
    text(slide, 0.6, y, w, 1.6, [[(words, None), (".", RED)]], size, font=SERIF, color=color, line=0.9)


def frame_slide(slide, number, dark, label="TrustRoom · Hack Apertus"):
    if dark:
        slide.shapes.add_picture(str(PNG / "bg-navy.png"), 0, 0, prs.slide_width, prs.slide_height)
    else:
        rect(slide, 0, 0, 13.333, 7.5, CREAM)
    rect(slide, 9.6, 0, 3.733, 0.07, RED)
    muted = MUTED_DARK if dark else MUTED_LIGHT
    text(slide, 0.6, 0.42, 6, 0.3, [[(label.upper(), None)]], 9.5, color=muted, spacing=300, bold=True)
    text(slide, 11.2, 0.42, 1.53, 0.3, [[(f"{number:02d} / {TOTAL}", None)]], 9.5, color=muted,
         spacing=300, bold=True, align=PP_ALIGN.RIGHT)


def picture(slide, name, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(PNG / name), Inches(x), Inches(y),
                                    Inches(w) if w else None, Inches(h) if h else None)


def notes(slide, value):
    slide.notes_slide.notes_text_frame.text = value


def new(number, dark, label="TrustRoom · Hack Apertus"):
    slide = prs.slides.add_slide(BLANK)
    frame_slide(slide, number, dark, label)
    return slide


# 1 Cover
s = new(1, True, "Hack Apertus · ti&m challenge")
text(s, 0.6, 1.7, 12, 3.4, [[("THE", None)], [("TRUSTROOM", None), (".", RED)]], 118, font=SERIF, line=0.82)
text(s, 0.6, 5.15, 7.4, 0.9, [[("An AI space inside the e-banking. Apertus works out each customer's money "
                                "question from their bookings and answers it inside the bank's own stack.", None)]],
     17, color=MUTED_DARK, line=1.3)
text(s, 0.6, 6.55, 8, 0.3, [[("TEAM MAKE APERTUS GREAT", None)]], 10, color=WHITE, spacing=300, bold=True)
notes(s, "0:15. We are Make Apertus Great. Our answer to the ti&m challenge is the TrustRoom: "
         "an AI space inside the e-banking.")

# 2 Same dashboard for everyone
s = new(2, False, "The e-banking today")
title(s, "ONE DASHBOARD FOR EVERYONE", color=NAVY, size=50)
text(s, 0.6, 2.6, 3.6, 2.4, [[("Balances, pending payments, recent movements.", None)], [("", None)],
                             [("Every customer sees the same tiles, whatever their life looks like.", None)]],
     17, color=MUTED_LIGHT, line=1.3)
pic = picture(s, "ebanking-crop.png", 4.55, 2.25, w=8.2)
pic.line.color.rgb = LINE_LIGHT
notes(s, "0:30. This is the ti&m e-banking as Daniela sees it today: total assets, account balances, "
         "pending payments, recent movements. Lukas, Jana and Marco see exactly the same tiles. "
         "Nothing here knows what Daniela is worried about.")

# 3 Daniela
s = new(3, True, "Meet Daniela")
text(s, 0.6, 1.35, 12.1, 3.2, [[("«WILL MY MONEY LAST", None)], [("UNTIL PAYDAY?»", None)]], 76,
     font=SERIF, line=0.88)
facts = [("34", "Pharmacy assistant at 60 %, Winterthur"),
         ("1", "Daughter, Lina (6), raised alone"),
         ("CHF 1'050", "Child support, not arrived this month")]
for index, (figure, caption) in enumerate(facts):
    x = 0.6 + index * 4.1
    rect(s, x, 4.75, 0.012, 1.55, LINE_DARK)
    text(s, x + 0.3, 4.8, 3.6, 0.8, [[(figure, None)]], 40, font=SERIF)
    text(s, x + 0.3, 5.7, 3.5, 0.6, [[(caption.upper(), None)]], 9.5, color=MUTED_DARK, spacing=200,
         bold=True, line=1.3)
notes(s, "0:30. Daniela is a part-time mum with one child. She needs to know whether the child support "
         "came in, and whether there is enough money to get through the month. "
         "This month the CHF 1'050 from Lina's father has not arrived, and rent and the dentist are due.")

# 4 Four customers
s = new(4, False, "Four customers")
title(s, "FOUR CUSTOMERS. FOUR QUESTIONS", color=NAVY, size=50)
people = [("Daniela, 34", "Winterthur · single parent", "«Will my money last until payday?»"),
          ("Lukas, 38", "Zürich · saving for Japan","«Where does my money go, and am I on track?»"),
          ("Jana, 26", "Bern · first job since 2025", "«What can I afford, and how do I build something up?»"),
          ("Marco, 46", "Wädenswil · homeowner, family", "«Fixed or SARON, and what does the house really cost?»")]
for index, (name, life, question) in enumerate(people):
    x = 0.6 + index * 3.07
    rect(s, x, 2.7, 2.82, 0.06, RED if index == 0 else NAVY)
    text(s, x, 3.0, 2.8, 0.5, [[(name, None)]], 30, font=SERIF, color=NAVY)
    text(s, x, 3.6, 2.8, 0.4, [[(life.upper(), None)]], 8.5, color=MUTED_LIGHT, spacing=150, bold=True)
    text(s, x, 4.3, 2.75, 2.4, [[(question, None)]], 25, font=SERIF, color=NAVY, line=1.0)
notes(s, "0:40. Daniela is one of four. Lukas earns well and wants to know where his money goes and "
         "whether the Japan trip is on track. Jana just started her first job: what can she afford, how "
         "does she build an emergency fund? Marco's fixed-rate mortgage tranche runs out in March: "
         "fixed or SARON? Four lives, four questions. None of them is answered by a list of balances.")

# 5 They take their data elsewhere
s = new(5, True, "The gap")
title(s, "SO THEY TAKE THEIR DATA ELSEWHERE", size=50)
steps = [("01", "A generic dashboard", "answers none of these questions."),
         ("02", "Consumer chatbots", "get the bank statements pasted in instead."),
         ("03", "The TrustRoom", "brings that help into the e-banking, where the data already is.")]
for index, (marker, head, body) in enumerate(steps):
    x = 0.6 + index * 4.1
    highlight = index == 2
    if highlight:
        rect(s, x - 0.25, 2.45, 3.95, 3.0, RED)
    text(s, x, 2.75, 3.4, 0.4, [[(marker, None)]], 12, color=WHITE if highlight else MUTED_DARK,
         spacing=300, bold=True)
    text(s, x, 3.3, 3.5, 1.1, [[(head, None)]], 28, font=SERIF, line=0.95)
    text(s, x, 4.05, 3.4, 1.4, [[(body, None)]], 17, color=WHITE if highlight else MUTED_DARK, line=1.3)
    if index < 2:
        text(s, x + 3.45, 3.32, 0.5, 0.6, [[("→", None)]], 30, color=MUTED_DARK)
text(s, 0.6, 6.5, 12, 0.35, [[("APERTUS · SWISS AND OPEN · NO CONSUMER CHATBOT SEES THE DATA", None)]], 9.5,
     color=MUTED_DARK, spacing=300, bold=True)
notes(s, "0:30. A generalised dashboard is not what they need. So the ones who use AI turn to consumer "
         "chatbots and paste their statements in. The TrustRoom brings that experience into the banking "
         "app. The model is Apertus, and no consumer chatbot ever sees the data.")

# 6 Personal boards
s = new(6, False, "Inside the TrustRoom")
title(s, "THE BOARD IS READY WHEN THEY ARRIVE", color=NAVY, size=46)
text(s, 0.6, 1.85, 12, 0.5, [[("Apertus read each customer's payment history and chose the tiles that answer "
                               "their question. Nobody set anything up.", None)]], 15, color=MUTED_LIGHT)
tiles = [("daniela.png", "Daniela"), ("lukas.png", "Lukas"), ("jana.png", "Jana"), ("marco.png", "Marco")]
for index, (file, name) in enumerate(tiles):
    x = 0.45 + index * 3.12
    rect(s, x + 0.15, 2.55, 2.75, 0.04, RED if index == 0 else NAVY)
    text(s, x + 0.15, 2.68, 2.8, 0.3, [[(name.upper(), None)]], 9.5, color=NAVY, spacing=300, bold=True)
    pic = picture(s, file, x, 3.0, w=3.05)
    if pic.height > Inches(4.35):
        # Keep the top of the stack: the hero tile carries the answer.
        ratio = Inches(4.35) / pic.height
        pic.crop_bottom = 1 - ratio
        pic.height = Inches(4.35)
notes(s, "0:30. Enter the TrustRoom and the board is already built. Daniela: what is left before payday, "
         "and the child support that hasn't come. Lukas: where his money goes each month and the bills due "
         "soon. Jana: her bills and her emergency fund. Marco: his mortgage, the 15 December deadline, and what "
         "is left each month. Apertus picked "
         "these from the payment history. The server computed every figure.")

# 7 Demo
s = new(7, True, "Live")
text(s, 0.6, 1.4, 12, 3.2, [[("DEMO", None), (".", RED)]], 190, font=SERIF, line=0.85)
cues = ["Ask a tile what's behind it", "Change the board in the chat"]
for index, cue in enumerate(cues):
    x = 0.6 + index * 4.6
    rect(s, x, 5.2, 0.012, 0.9, LINE_DARK)
    text(s, x + 0.3, 5.25, 3.6, 0.3, [[(f"0{index + 1}", None)]], 10, color=MUTED_DARK, spacing=300, bold=True)
    text(s, x + 0.3, 5.6, 3.6, 0.6, [[(cue, None)]], 18, color=WHITE)
notes(s, "2:30. Switch to the app, Daniela's TrustRoom. Seeing the board gives people ideas: what else "
         "could be on it? That is what the chat is for. 1) Open a tile and ask about it. 2) Maxim's two "
         "prompts in Daniela's interface. Candidate, confirm with Maxim: \"Add my grocery spending to the "
         "dashboard as a tile\". Second prompt: [FILL IN]. Reset Daniela's demo data before the pitch, "
         "since that tile already exists on prod. Then come back to the deck for the swipe.")

# 8 Swipe
s = new(8, False, "Categorisation")
title(s, "SWIPE WHERE APERTUS IS UNSURE", color=NAVY, size=46)
lines = [("01", "Apertus sorts every booking into a category."),
         ("02", "Where it is unsure, the customer decides with one swipe."),
         ("03", "Every answer teaches it for the next bookings.")]
for index, (marker, line_text) in enumerate(lines):
    y = 2.45 + index * 1.15
    rect(s, 0.6, y, 4.6, 0.012, LINE_LIGHT)
    text(s, 0.6, y + 0.2, 0.6, 0.3, [[(marker, None)]], 10, color=RED, spacing=300, bold=True)
    text(s, 1.25, y + 0.15, 4.0, 0.9, [[(line_text, None)]], 17, color=NAVY, line=1.25)
picture(s, "swipe.png", 5.85, 2.2, w=6.9)
notes(s, "0:30. Some bookings Apertus can't be sure of. Daniela's 11 bookings at Brockenhaus, a second-hand "
         "shop: Apertus says shopping, fairly sure, with groceries as its second choice. Daniela swipes left "
         "for shopping or right for groceries, and the answer counts for all 11 and for every future "
         "booking there.")

# 9 Takeaways
s = new(9, True, "What we learned")
title(s, "APERTUS AT HEART", size=50)
takeaways = [("01", "Plan, then act", "A 70B thinking model plans. A 70B model calls the tools, step by step, "
                                      "until every figure comes from the banking API."),
             ("02", "Listen", "Speech input runs on Apertus too. Customers who can't type, or would "
                              "rather not, just speak."),
             ("03", "Use context", "The tile is the context for a question. The generated board is the "
                                   "context for the whole chat.")]
for index, (marker, head, body) in enumerate(takeaways):
    x = 0.6 + index * 4.1
    rect(s, x, 2.45, 0.012, 3.6, LINE_DARK)
    text(s, x + 0.3, 2.5, 3.4, 0.3, [[(marker, None)]], 12, color=RED, spacing=300, bold=True)
    text(s, x + 0.3, 2.95, 3.5, 0.9, [[(head, None)]], 34, font=SERIF)
    text(s, x + 0.3, 3.95, 3.45, 2.0, [[(body, None)]], 16, color=MUTED_DARK, line=1.35)
notes(s, "0:50. What we take away about Apertus. One: with a planner, the 70B thinking model, and a "
         "separate 70B model as tool caller, it works step by step through several tools. "
         "Two: speech-to-text on Apertus makes the TrustRoom accessible, for example for people who can't "
         "use their hands. Three: with the right context it gets much better. The widget is the context "
         "for a question; the pre-generated widgets are the context for the entire conversation.")

# 10 Close
s = new(10, True, "Thank you")
text(s, 0.6, 1.9, 12, 3.0, [[("YOUR MONEY.", None)], [("YOUR QUESTIONS", None), (".", RED)]], 96,
     font=SERIF, line=0.88)
text(s, 0.6, 5.3, 10, 0.4, [[("trustroom-apertus.vercel.app", None)]], 18, color=WHITE)
text(s, 0.6, 6.55, 12, 0.3, [[("TEAM MAKE APERTUS GREAT · BUILT ON APERTUS", None)]], 10, color=MUTED_DARK,
     spacing=300, bold=True)
notes(s, "0:10. Your money, your questions, answered inside your bank. Thank you.")

prs.save(OUT)
print(OUT)
