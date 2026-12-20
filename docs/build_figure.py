"""Build docs/methods.png and docs/methods.pdf: the three method diagrams in one figure.

Row 1: method 1 and method 2 side by side. Row 2: method 3. Both rows are left-aligned.
Needs Graphviz (`dot`), Pillow and pypdf:  pip install pillow pypdf
Usage: python docs/build_figure.py
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops
from pypdf import PageObject, PdfReader, PdfWriter, Transformation

DOCS = Path(__file__).parent
DPI = 150
GAP = 60  # pixels between panels in the same row
OVERLAP = 80  # pixels the second row is pulled up over the first row's blank padding
ROWS = [["method1_direct", "method2_one_step"], ["method3_agentic"]]
TITLE_LEFT = "-Glabeljust=l"

tmp = Path(tempfile.mkdtemp())
for m in sum(ROWS, []):
    # dpi is only for the PNG; a dpi on the PDF would scale the page
    subprocess.run(["dot", "-Tpng", f"-Gdpi={DPI}", TITLE_LEFT, f"{m}.dot", "-o", str(tmp / f"{m}.png")], cwd=DOCS, check=True)
    subprocess.run(["dot", "-Tpdf", "-Gmargin=0", TITLE_LEFT, f"{m}.dot", "-o", str(tmp / f"{m}.pdf")], cwd=DOCS, check=True)

# PNG
panels = [[Image.open(tmp / f"{m}.png").convert("RGB") for m in row] for row in ROWS]
row_w = [sum(p.width for p in row) + GAP * (len(row) - 1) for row in panels]
row_h = [max(p.height for p in row) for row in panels]
canvas = Image.new("RGB", (max(row_w), sum(row_h) - OVERLAP * (len(ROWS) - 1)), "white")
y = 0
for row, rw, rh in zip(panels, row_w, row_h):
    x = 0
    for p in row:
        # keep the darker pixel where panels overlap, so white padding never hides another panel's lines
        region = canvas.crop((x, y, x + p.width, y + p.height))
        canvas.paste(ImageChops.darker(region, p), (x, y))
        x += p.width + GAP
    y += rh - OVERLAP
canvas.save(DOCS / "methods.png")

# PDF (vector), measured from the PDF pages themselves
gap = GAP * 72 / DPI
pull = OVERLAP * 72 / DPI
pages = [[PdfReader(tmp / f"{m}.pdf").pages[0] for m in row] for row in ROWS]
widths = [[float(p.mediabox.width) for p in row] for row in pages]
heights = [[float(p.mediabox.height) for p in row] for row in pages]
row_w = [sum(w) + gap * (len(w) - 1) for w in widths]
row_h = [max(h) for h in heights]
height = sum(row_h) - pull * (len(ROWS) - 1)
page = PageObject.create_blank_page(width=max(row_w), height=height)
y_top = height
for row, w_row, h_row, rw, rh in zip(pages, widths, heights, row_w, row_h):
    x = 0
    y_top -= rh
    for p, w, h in zip(row, w_row, h_row):
        page.merge_transformed_page(p, Transformation().translate(x, y_top + rh - h))
        x += w + gap
    y_top += pull
writer = PdfWriter()
writer.add_page(page)
with open(DOCS / "methods.pdf", "wb") as f:
    writer.write(f)
print("built docs/methods.png and docs/methods.pdf", canvas.size)
