# /// script
# dependencies = ["markdown", "xhtml2pdf>=0.2.29"]
# ///
"""Render technical_report.md to MakeApertusGreat_Report.pdf: uv run to_pdf.py [source.md] [output.pdf]"""
import re
import sys
from pathlib import Path

import markdown
from xhtml2pdf import pisa
from xhtml2pdf.config.resources import ResourceAccessPolicy

here = Path(__file__).parent
src = sys.argv[1] if len(sys.argv) > 1 else here / "technical_report.md"
out = sys.argv[2] if len(sys.argv) > 2 else here / "MakeApertusGreat_Report.pdf"
font = Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
policy = ResourceAccessPolicy(allow_remote=False, base_dir=here, extra_roots=(font.parent,))
body = markdown.markdown(open(src, encoding="utf-8").read(), extensions=["tables", "fenced_code", "sane_lists"])
body = re.sub(r"<p>((?:(?!<p>).)*?)</p>\s*<table>", r'<p class="keep">\1</p>\n<table repeat="1">', body, flags=re.S)
html = f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Body; src: url('{font}'); }}
@page {{ size: a4; margin: 2cm 1.8cm; @frame footer {{ -pdf-frame-content: foot; bottom: 1cm; margin-left: 1.8cm; margin-right: 1.8cm; height: 1cm; }} }}
body {{ font-family: Body; font-size: 9.5pt; line-height: 1.35; }}
h1, h2, h3, a, th, td, li {{ font-family: Body; }}
h1, h2, h3 {{ -pdf-keep-with-next: true; }}
h1 {{ font-size: 16pt; }} h2 {{ font-size: 13pt; margin-top: 14pt; }} h3 {{ font-size: 11pt; margin-top: 10pt; }}
.keep {{ -pdf-keep-with-next: true; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0; }}
th, td {{ border: 0.5pt solid #999; padding: 3pt; font-size: 8pt; vertical-align: top; }}
th {{ background-color: #eee; }}
code {{ font-family: Courier; color: #333; background-color: #ececec; font-size: 8.5pt; }}
pre {{ font-family: Courier; background-color: #f2f2f2; padding: 4pt; font-size: 8pt; }}
</style></head><body>{body}
<div id="foot" style="text-align:center; font-size:8pt;">Page <pdf:pagenumber> of <pdf:pagecount></div></body></html>"""
with open(out, "wb") as f:
    result = pisa.CreatePDF(html, dest=f, encoding="utf-8", resource_policy=policy)
sys.exit(1 if result.err else 0)
