"""Build 'Cartography in ArcGIS Pro Layouts' - a 10-page how-to PDF."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                PageBreak, Table, TableStyle, KeepTogether, NextPageTemplate)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle, PolyLine, Polygon, Group
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping

F = "/usr/share/fonts/truetype/liberation/"
for name, file in [("Sans", "LiberationSans-Regular"), ("Sans-B", "LiberationSans-Bold"),
                   ("Sans-I", "LiberationSans-Italic"), ("Sans-BI", "LiberationSans-BoldItalic"),
                   ("Serif", "LiberationSerif-Regular"), ("Serif-I", "LiberationSerif-Italic"),
                   ("Serif-B", "LiberationSerif-Bold")]:
    pdfmetrics.registerFont(TTFont(name, F + file + ".ttf"))
addMapping("Sans", 0, 0, "Sans"); addMapping("Sans", 1, 0, "Sans-B")
addMapping("Sans", 0, 1, "Sans-I"); addMapping("Sans", 1, 1, "Sans-BI")

INK = colors.HexColor("#1F2A36")
MUTED = colors.HexColor("#5B6875")
ACCENT = colors.HexColor("#1F6F8B")
ACCENT_LT = colors.HexColor("#E6F1F5")
WARN_LT = colors.HexColor("#FBF1E3")
WARN = colors.HexColor("#B5651D")
RULE = colors.HexColor("#C9D3DB")
WATER = colors.HexColor("#3A7CA5")

W, H = A4
M = 18 * mm

ss = {
    "h1": ParagraphStyle("h1", fontName="Sans-B", fontSize=19, leading=23, textColor=INK, spaceAfter=3),
    "kicker": ParagraphStyle("k", fontName="Sans-B", fontSize=8, leading=10, textColor=ACCENT, spaceAfter=2),
    "lede": ParagraphStyle("lede", fontName="Sans", fontSize=10.5, leading=14.5, textColor=MUTED, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Sans-B", fontSize=11.5, leading=14, textColor=ACCENT, spaceBefore=7, spaceAfter=3),
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.4, leading=12.8, textColor=INK, spaceAfter=4),
    "bul": ParagraphStyle("bul", fontName="Sans", fontSize=9.4, leading=12.6, textColor=INK, leftIndent=11, bulletIndent=1, spaceAfter=2.2),
    "small": ParagraphStyle("small", fontName="Sans", fontSize=8, leading=10.5, textColor=MUTED),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.6, leading=11, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Sans-B", fontSize=8.6, leading=11, textColor=colors.white),
    "tip": ParagraphStyle("tip", fontName="Sans", fontSize=9, leading=12.2, textColor=INK),
    "cap": ParagraphStyle("cap", fontName="Sans-I", fontSize=8, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceAfter=4),
}


def P(t, s="body"): return Paragraph(t, ss[s])
def B(t): return Paragraph(t, ss["bul"], bulletText="\u2022")
def H2(t): return P(t, "h2")


def box(title, items, bg=ACCENT_LT, edge=ACCENT, width=None):
    content = [Paragraph(f"<font name='Sans-B' color='#{edge.hexval()[2:]}'>{title}</font>", ss["tip"])]
    for i in items:
        content.append(Paragraph(i, ss["tip"]))
    t = Table([[content]], colWidths=[width or (W - 2 * M)])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


def grid_table(rows, widths, head=True):
    data = []
    for r_i, r in enumerate(rows):
        data.append([Paragraph(c, ss["cellb"] if (head and r_i == 0) else ss["cell"]) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
    if head:
        st.append(("BACKGROUND", (0, 0), (-1, 0), ACCENT))
    t.setStyle(TableStyle(st))
    return t


def two_col(left, right, lw=0.5, gap=6 * mm):
    total = W - 2 * M
    a = (total - gap) * lw
    b = total - gap - a
    t = Table([[left, right]], colWidths=[a + gap, b])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (0, -1), gap), ("RIGHTPADDING", (1, 0), (1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return t


# ---------------------------------------------------------------- diagrams
def d_hierarchy():
    d = Drawing(W - 2 * M, 70)
    levels = [("1  Thematic data + its labels", 1.0, 11, "Sans-B"),
              ("2  Title, legend", 0.78, 10, "Sans-B"),
              ("3  Base features (roads, water, admin)", 0.56, 9, "Sans"),
              ("4  Scale bar, north arrow, inset", 0.36, 8.5, "Sans"),
              ("5  Credits, sources, neatline", 0.2, 8, "Sans")]
    y = 56
    for txt, a, fs, fn in levels:
        w = 60 + 300 * a
        d.add(Rect(0, y, w, 11, fillColor=ACCENT, fillOpacity=0.15 + 0.85 * a, strokeColor=None))
        d.add(String(w + 6, y + 2.5, txt, fontName=fn, fontSize=fs - 1, fillColor=INK))
        y -= 13.5
    return d


def d_layout_grid():
    d = Drawing(190, 140)
    d.add(Rect(0, 0, 190, 140, fillColor=colors.white, strokeColor=MUTED, strokeWidth=0.8))
    mg = 10
    for x in (mg, 190 - mg):
        d.add(Line(x, 0, x, 140, strokeColor=colors.HexColor("#3BA0C9"), strokeWidth=0.5, strokeDashArray=[2, 2]))
    for y in (mg, 140 - mg):
        d.add(Line(0, y, 190, y, strokeColor=colors.HexColor("#3BA0C9"), strokeWidth=0.5, strokeDashArray=[2, 2]))
    d.add(Line(130, 0, 130, 140, strokeColor=colors.HexColor("#3BA0C9"), strokeWidth=0.5, strokeDashArray=[2, 2]))
    # map frame
    d.add(Rect(mg, mg, 116, 120, fillColor=colors.HexColor("#DCE8DC"), strokeColor=None))
    d.add(String(mg + 58, 68, "MAP FRAME", fontName="Sans-B", fontSize=8, fillColor=MUTED, textAnchor="middle"))
    d.add(String(mg + 58, 58, "~65-75% of page", fontName="Sans", fontSize=7, fillColor=MUTED, textAnchor="middle"))
    # side panel
    d.add(Rect(134, 108, 46, 22, fillColor=INK, strokeColor=None))
    d.add(String(157, 116, "TITLE", fontName="Sans-B", fontSize=7, fillColor=colors.white, textAnchor="middle"))
    d.add(Rect(134, 56, 46, 46, fillColor=colors.HexColor("#EEF2F5"), strokeColor=None))
    d.add(String(157, 77, "Legend", fontName="Sans", fontSize=7, fillColor=MUTED, textAnchor="middle"))
    d.add(Rect(134, 30, 46, 22, fillColor=colors.HexColor("#EEF2F5"), strokeColor=None))
    d.add(String(157, 39, "Inset", fontName="Sans", fontSize=7, fillColor=MUTED, textAnchor="middle"))
    d.add(Rect(134, 10, 46, 16, fillColor=colors.HexColor("#F6F8FA"), strokeColor=None))
    d.add(String(157, 15, "Scale / credits", fontName="Sans", fontSize=6, fillColor=MUTED, textAnchor="middle"))
    return d


def ramp(d, x, y, cols, label, w=26, h=13):
    for i, c in enumerate(cols):
        d.add(Rect(x + i * w, y, w, h, fillColor=colors.HexColor(c), strokeColor=colors.white, strokeWidth=0.5))
    d.add(String(x, y + h + 4, label, fontName="Sans-B", fontSize=8, fillColor=INK))


def d_color_schemes():
    d = Drawing(W - 2 * M, 118)
    ramp(d, 0, 84, ["#F1EEF6", "#BDC9E1", "#74A9CF", "#2B8CBE", "#045A8D"], "Sequential - low to high (rates, density)")
    ramp(d, 260, 84, ["#CA0020", "#F4A582", "#F7F7F7", "#92C5DE", "#0571B0"], "Diverging - departure from a midpoint")
    ramp(d, 0, 40, ["#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E"], "Qualitative - categories, no order")
    ramp(d, 260, 40, ["#440154", "#3B528B", "#21918C", "#5EC962", "#FDE725"], "Viridis - perceptually uniform, CVD-safe")
    d.add(String(0, 22, "Rule of thumb: lightness carries order. If your data has order, your colours must too -",
                 fontName="Sans-I", fontSize=8, fillColor=MUTED))
    d.add(String(0, 11, "never use a rainbow or random scheme for quantities.", fontName="Sans-I", fontSize=8, fillColor=MUTED))
    return d


def d_road_casing():
    d = Drawing(230, 88)
    # bad
    d.add(String(0, 76, "Without symbol-layer drawing", fontName="Sans-B", fontSize=7.5, fillColor=INK))
    for pts in ([5, 40, 100, 40], [52, 70, 52, 8]):
        d.add(Line(*pts, strokeColor=colors.HexColor("#555555"), strokeWidth=7))
        d.add(Line(*pts, strokeColor=colors.HexColor("#F2C14E"), strokeWidth=4.5))
    d.add(Line(5, 40, 100, 40, strokeColor=colors.HexColor("#555555"), strokeWidth=7))
    d.add(Line(5, 40, 100, 40, strokeColor=colors.HexColor("#F2C14E"), strokeWidth=4.5))
    # good
    d.add(String(125, 76, "With symbol-layer drawing", fontName="Sans-B", fontSize=7.5, fillColor=INK))
    for pts in ([130, 40, 225, 40], [177, 70, 177, 8]):
        d.add(Line(*pts, strokeColor=colors.HexColor("#555555"), strokeWidth=7))
    for pts in ([130, 40, 225, 40], [177, 70, 177, 8]):
        d.add(Line(*pts, strokeColor=colors.HexColor("#F2C14E"), strokeWidth=4.5))
    d.add(String(52, 0, "casing breaks at junction", fontName="Sans-I", fontSize=6.5, fillColor=WARN, textAnchor="middle"))
    d.add(String(177, 0, "clean merged junction", fontName="Sans-I", fontSize=6.5, fillColor=ACCENT, textAnchor="middle"))
    return d


def d_point_positions():
    d = Drawing(150, 110)
    cx, cy = 75, 52
    d.add(Circle(cx, cy, 4, fillColor=INK, strokeColor=None))
    pos = {(1, 1): "1", (1, -1): "2", (-1, 1): "3", (-1, -1): "4", (1, 0): "5", (0, 1): "6", (0, -1): "7", (-1, 0): "8"}
    for (dx, dy), n in pos.items():
        x, y = cx + dx * 32, cy + dy * 26
        shade = {"1": 1.0, "2": 0.8, "3": 0.65, "4": 0.5}.get(n, 0.3)
        d.add(Rect(x - 13, y - 7, 26, 14, fillColor=ACCENT, fillOpacity=shade, strokeColor=None))
        d.add(String(x, y - 3, n, fontName="Sans-B", fontSize=8, fillColor=colors.white if shade > 0.45 else INK, textAnchor="middle"))
    d.add(String(75, 0, "Preferred point-label positions (1 = best)", fontName="Sans-I", fontSize=7, fillColor=MUTED, textAnchor="middle"))
    return d


def d_type_conventions():
    d = Drawing(W - 2 * M, 92)
    items = [
        (0, 70, "Swan River", "Serif-I", 12, WATER, "Water: italic, blue, serif"),
        (0, 40, "P E R T H", "Sans-B", 12, INK, "Major places: bold, caps, spaced"),
        (0, 10, "Subiaco", "Sans", 10, INK, "Minor places: regular, smaller"),
        (265, 70, "DARLING RANGE", "Serif", 10.5, colors.HexColor("#6B4E2E"), "Landforms: serif, brown, caps"),
        (265, 40, "Kings Park", "Sans-I", 10, colors.HexColor("#3E7B3E"), "Parks: italic, green"),
        (265, 10, "Great Eastern Hwy", "Sans", 8.5, colors.HexColor("#555555"), "Roads: small, follow the line"),
    ]
    for x, y, t, fn, fs, c, note in items:
        d.add(String(x, y, t, fontName=fn, fontSize=fs, fillColor=c))
        d.add(String(x + 120, y + 1, note, fontName="Sans", fontSize=7.5, fillColor=MUTED))
    return d


def d_halo_vs_mask():
    d = Drawing(240, 70)
    import math
    for ox, title in ((0, "Thick white halo"), (125, "Knockout mask / thin halo")):
        d.add(String(ox, 60, title, fontName="Sans-B", fontSize=7.5, fillColor=INK))
        for i in range(6):
            y = 8 + i * 8
            pts = []
            for k in range(0, 112, 4):
                pts += [ox + k, y + 2.5 * math.sin(k / 9.0 + i)]
            d.add(PolyLine(pts, strokeColor=colors.HexColor("#B08A5A"), strokeWidth=0.7))
    # halo version
    d.add(Rect(18, 22, 74, 14, fillColor=colors.white, strokeColor=None))
    d.add(String(55, 25, "Mt Dale", fontName="Sans-B", fontSize=10, fillColor=INK, textAnchor="middle"))
    # mask version: small knockout only around letters
    d.add(Rect(152, 23.5, 56, 11, fillColor=colors.white, fillOpacity=0.85, strokeColor=None))
    d.add(String(180, 25, "Mt Dale", fontName="Sans-B", fontSize=10, fillColor=INK, textAnchor="middle"))
    return d


# ---------------------------------------------------------------- page decorations
def on_cover(c, doc):
    c.saveState()
    c.setFillColor(INK); c.rect(0, H - 118 * mm, W, 118 * mm, stroke=0, fill=1)
    # stylised contour motif
    import math
    c.setStrokeColor(colors.HexColor("#2E4153")); c.setLineWidth(0.8)
    for r in range(8, 160, 11):
        p = c.beginPath()
        for k in range(0, 361, 6):
            a = math.radians(k)
            rr = r * (1 + 0.12 * math.sin(3 * a + r / 20))
            x, y = W - 40 * mm + rr * math.cos(a), H - 55 * mm + rr * 0.7 * math.sin(a)
            p.moveTo(x, y) if k == 0 else p.lineTo(x, y)
        c.drawPath(p, stroke=1, fill=0)
    c.setFillColor(colors.HexColor("#7FC4DB")); c.setFont("Sans-B", 10)
    c.drawString(M, H - 34 * mm, "HOW-TO GUIDE  |  ARCGIS PRO")
    c.setFillColor(colors.white); c.setFont("Sans-B", 34)
    c.drawString(M, H - 52 * mm, "Cartography in")
    c.drawString(M, H - 66 * mm, "ArcGIS Pro Layouts")
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#C7D3DD"))
    c.drawString(M, H - 80 * mm, "Design, symbology and labelling tips for maps that read")
    c.drawString(M, H - 87 * mm, "well on paper and on screen")
    c.setFont("Sans", 9); c.setFillColor(colors.HexColor("#9FB0BF"))
    c.drawString(M, H - 106 * mm, "Compiled December 2026  |  Written against ArcGIS Pro 3.x")
    c.restoreState()


def on_page(c, doc):
    c.saveState()
    c.setStrokeColor(RULE); c.setLineWidth(0.5)
    c.line(M, H - 12 * mm, W - M, H - 12 * mm)
    c.setFont("Sans", 7.5); c.setFillColor(MUTED)
    c.drawString(M, H - 10 * mm, "Cartography in ArcGIS Pro Layouts")
    c.line(M, 12 * mm, W - M, 12 * mm)
    c.drawRightString(W - M, 8 * mm, f"{doc.page} / 10")
    c.restoreState()


class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4, leftMargin=M, rightMargin=M, topMargin=17 * mm, bottomMargin=16 * mm,
                         title="Cartography in ArcGIS Pro Layouts", author="Claude for Alex",
                         subject="Design, symbology and labelling tips for ArcGIS Pro layouts")
        cover_frame = Frame(M, 16 * mm, W - 2 * M, H - 118 * mm - 24 * mm, id="cover")
        body = Frame(M, 16 * mm, W - 2 * M, H - 33 * mm, id="body")
        self.addPageTemplates([PageTemplate("cover", [cover_frame], onPage=on_cover),
                               PageTemplate("body", [body], onPage=on_page)])

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "kicker":
            self.section = f.getPlainText().title()


def kicker(t): return P(t.upper(), "kicker")


story = []
# ================= PAGE 1: cover + contents
story += [Spacer(1, 6 * mm), P("What's inside", "h2")]
toc = [["2", "Core design principles", "Legibility, contrast, figure-ground, hierarchy, balance"],
       ["3", "Composing the layout", "Page setup, guides, grids, the map frame"],
       ["4", "Map surrounds", "Titles, legends, scale bars, north arrows, insets, credits"],
       ["5", "Symbology I - choosing a method", "Symbology types, classification, normalisation"],
       ["6", "Symbology II - colour and line work", "Colour schemes, CVD, basemaps, symbol layers"],
       ["7", "Labelling I - typography", "Fonts, conventions, size hierarchy, label classes"],
       ["8", "Labelling II - placement with Maplex", "Positions, weights, priorities, halos, annotation"],
       ["9", "Effects and efficient workflow", "Masking, blend modes, styles, templates, dynamic text"],
       ["10", "Export and final QA", "PDF settings, print vs screen, pre-flight checklist, sources"]]
story.append(grid_table([["Page", "Section", "Covers"]] + toc, [14 * mm, 62 * mm, W - 2 * M - 76 * mm]))
story += [Spacer(1, 6 * mm),
          box("How to use this guide", [
              "Each page is one topic: principle first, then the ArcGIS Pro controls that apply it. Ribbon paths are "
              "written as <b>Tab &gt; Group &gt; Command</b>. Exact menu names can shift between Pro releases, so if a "
              "button has moved, search for it with the Command Search box at the top of the Pro window.",
              "The single idea running through all of it: <b>the visual hierarchy of the map should match the "
              "importance of the information.</b> Almost every tip here is a way of turning something up or turning "
              "something down."]),
          Spacer(1, 4 * mm),
          box("Five-minute wins if you only read one thing", [
              "1. Make the map frame bigger and the surrounds smaller.  2. Mute or grey the basemap.  "
              "3. Use a colour scheme whose lightness follows your data order.  4. Limit yourself to one or two typefaces.  "
              "5. Round your scale bar to whole numbers.  6. Check it with the colour vision deficiency simulator before export."],
              bg=WARN_LT, edge=WARN),
          NextPageTemplate("body"), PageBreak()]

# ================= PAGE 2: principles
story += [kicker("Core design principles"), P("Design for the reader's eye, not the data model", "h1"),
          P("Esri's long-running guidance (from <i>Map Use</i> and the Mapping Center) frames map design around five "
            "complementary principles. They don't work in isolation: contrast is the lever that delivers most of the others.", "lede")]
story.append(grid_table([
    ["Principle", "What it means", "How to apply it in Pro"],
    ["Legibility", "Every symbol and word must be big and distinct enough to recognise at the final output size.",
     "Design at 100% zoom in layout view, not zoomed in. Body labels 7-8 pt minimum for print; lines at least 0.4 pt."],
    ["Visual contrast", "Differences in lightness, size, colour and texture separate features from each other and the background.",
     "Lightness contrast does the heavy lifting. Check by viewing the layout in greyscale (CVD simulator or export a grey PNG)."],
    ["Figure-ground", "The area of interest should read as a 'figure' that sits in front of the background.",
     "Lighten or desaturate surrounding land; use a soft shadow, vignette or mask to lift the study area forward."],
    ["Visual hierarchy", "The most important information is noticed first, the least important last.",
     "Rank every layer and element (see below), then set weight, size and saturation to match that rank."],
    ["Balance", "Elements are arranged so the page feels stable, with no corner overloaded or empty.",
     "Use the map's own shape: put the legend and inset in the 'empty' parts of the frame, align to guides."],
], [27 * mm, 66 * mm, W - 2 * M - 93 * mm]))
story += [H2("Build the hierarchy before you style anything"),
          P("A useful definition of good basic design is that the <b>visual</b> hierarchy reflects the <b>intellectual</b> "
            "hierarchy. Monmonier's ordering, from most to least important, is a good default:"),
          d_hierarchy(),
          P("Write this list for your map before touching symbology. Then work through it: anything at level 3-5 "
            "that competes with level 1 must be lightened, thinned, shrunk or removed.", "small"),
          Spacer(1, 3 * mm),
          box("Quick test: the squint check", [
              "Step back from the screen and squint (or blur a screenshot). The first thing you can still see should be "
              "your thematic data. If it's the legend box, the basemap roads or a heavy neatline, your hierarchy is upside down."]),
          PageBreak()]

# ================= PAGE 3: layout composition
left3 = [H2("Set up the page first"),
         B("Decide the output before you design: A4/A3 report figure, A0 poster, or 16:9 screen. Set it in "
           "<b>Layout &gt; Page Setup</b> and don't resize late, as text sizes and line weights won't scale with you."),
         B("Choose orientation from the shape of the area of interest. A north-south road corridor wants portrait; "
           "a wide estuary wants landscape."),
         B("Turn on rulers and add <b>guides</b> (right-click a ruler &gt; Add Guides) for margins, a column split "
           "and a baseline for the title. Elements snap to guides, which keeps everything consistent."),
         B("Use consistent margins (typically 8-15 mm on A4/A3) and the same gutter between every element."),
         H2("Give the map the space"),
         B("The map frame is the content. Aim for it to take the majority of the page; everything else is support."),
         B("Leave breathing room around the area of interest inside the frame, so it isn't jammed against the edge."),
         B("Consider a <b>full-bleed</b> map frame (edge to edge) with surrounds floating on top. It reads modern and "
           "maximises map area. Embed elements in quiet parts of the map instead of boxing them off in a side panel."),
         B("Lock the map frame's scale (<b>Map Frame &gt; Properties &gt; Display options / constraints</b>) once composed, "
           "so an accidental scroll doesn't shift the extent.")]
right3 = [Spacer(1, 6 * mm), d_layout_grid(), P("A simple two-zone grid: frame plus a support column, all on guides.", "cap"),
          Spacer(1, 3 * mm),
          box("Arrange tab essentials", [
              "<b>Align</b> and <b>Distribute</b> (Arrange tab) line up selected elements to each other or the page.",
              "<b>Group</b> elements that move together (e.g. legend plus its heading).",
              "Use the Element pane's <b>Placement</b> to type exact X/Y, width and height, which beats dragging."],
              width=(W - 2 * M - 6 * mm) * 0.42)]
story += [kicker("Composing the layout"), P("Composition: structure first, decoration never", "h1"),
          P("Most weak layouts aren't caused by bad symbols. They come from a cramped map, randomly placed surrounds and "
            "inconsistent spacing. Fix structure first.", "lede"),
          two_col(left3, right3, lw=0.58),
          Spacer(1, 3 * mm),
          box("Common composition faults", [
              "Map frame shrunk to make room for a giant legend.  Boxes around every element (extra neatlines add visual "
              "noise; use alignment and whitespace instead).  Elements floating at slightly different offsets from the "
              "margin.  A big empty corner on one side and crowding on the other."], bg=WARN_LT, edge=WARN),
          PageBreak()]

# ================= PAGE 4: surrounds
story += [kicker("Map surrounds"), P("Surrounds: simplify every one", "h1"),
          P("Each surround should earn its place. John Nelson's layout-redesign series for Esri comes back to the same "
            "advice again and again: remove, shrink, simplify, or merge.", "lede")]
story.append(grid_table([
    ["Element", "Do", "Avoid"],
    ["Title", "Key words only, in the largest text on the page. Put context (place, date, project) in a smaller "
              "pre-title or subtitle to create a two-level hierarchy.",
     "'Map of...', full sentences, and titles that restate the legend."],
    ["Legend", "Show only layers that need explaining. Rename to plain English (rename in Contents or the Symbology "
               "class labels, since some legend text comes from the map). Use <b>Legend &gt; Fitting strategy</b> and "
               "columns to control shape. Consider a title-integrated legend ('Roads <i>under</i> / <i>over</i> capacity').",
     "Field names (RD_CLS_CD), 'Legend' as a heading, basemap layers in the legend, default patch sizes."],
    ["Scale bar", "Whole numbers and logical divisions (0-5-10 km). Set units and division values explicitly in the "
                  "Element pane. Use a simple line or alternating style, sized small.",
     "Odd endpoints like 0-3.7 km, oversized bars, scale bars on maps where scale varies a lot across the frame."],
    ["North arrow", "Small (smaller than your thumb at print size) and simple. Omit if north is up and obvious, "
                    "or the graticule shows orientation.",
     "Ornate compass roses that out-weigh the data."],
    ["Inset / overview", "A simple regional polygon with no basemap, plus an extent indicator "
                         "(<b>Insert &gt; Extent Indicator</b>) that updates automatically.",
     "A second detailed map competing with the main one."],
    ["Credits / sources", "Professional attribution at small size: data sources, projection, author, date. "
                          "Use <b>dynamic text</b> for date and coordinate system so it never goes stale.",
     "Large blocks of body copy, or leaving off the copyright notices your data licences require."],
], [26 * mm, 92 * mm, W - 2 * M - 118 * mm]))
story += [Spacer(1, 3 * mm),
          two_col(box("Legend tips that save time", [
              "Right-click a legend item &gt; <b>Properties</b> to show or hide headings, layer names and labels per item.",
              "Turn on <b>Only show features visible in the map extent</b> to drop classes not in view.",
              "Set a fixed patch size and consistent spacing so legends match across a series."], width=(W - 2 * M - 6 * mm) / 2),
                  box("Hierarchical title example", [
                      "<font size='7.5' color='#5B6875'>OXFORDSHIRE RESILIENT NETWORK  |  2026</font>",
                      "<para leading='20'><font name='Sans-B' size='15'>Routes at Risk of Flooding</font></para>",
                      "<font size='8' color='#5B6875'>Pre-title gives context, the title gives the message.</font>"],
                      width=(W - 2 * M - 6 * mm) / 2)),
          two_col([H2("Scale bars and north arrows in Pro"),
                   B("In the Element pane, set <b>Fitting strategy</b> to <i>Adjust divisions</i> or <i>Fixed segment</i> "
                     "so the bar keeps round numbers when the frame scale changes."),
                   B("Set division value, number of divisions and subdivisions explicitly; one subdivision on the first "
                     "segment is plenty."),
                   B("Match scale bar font and size to the legend text, so they read as one family."),
                   B("For a map series or scale-varying projection, consider a scale text ('1:25,000 at A3') instead of a bar, "
                     "or both.")],
                  [H2("Frames, backgrounds and logos"),
                   B("Remove default neatlines around the legend, scale bar and inset; use whitespace and alignment to group them."),
                   B("If an element floats over the map, give it a white background with 80-90% opacity rather than a hard border."),
                   B("Keep logos small and in one corner. Organisation branding belongs in the title block, not competing with the data."),
                   B("Save the finished title block, credits and logo arrangement in a layout template (page 9).")], lw=0.5),
          PageBreak()]

# ================= PAGE 5: symbology methods
story += [kicker("Symbology I"), P("Pick the symbology method that matches the data", "h1"),
          P("The first decision isn't colour; it's which visual variable suits the data's level of measurement. "
            "Get that right and the colour choices become much easier.", "lede")]
story.append(grid_table([
    ["Data you have", "Pro symbology", "Notes"],
    ["Categories (road class, land use)", "Unique Values", "Group minor classes into 'Other'. More than ~8-10 hues stops being distinguishable."],
    ["Rates, densities, % (normalised)", "Graduated Colors (choropleth)", "Only for normalised values, never raw counts on areas of different size."],
    ["Counts / totals", "Graduated or Proportional Symbols", "Symbol area should grow with value. Proportional is unclassed and reads as true magnitude."],
    ["Continuous surface or smooth gradient", "Unclassed Colors / raster stretch", "Shows true variation without class breaks; harder to read exact values."],
    ["Two related variables", "Bivariate Colors", "Max 3x3 classes or nobody can decode it. Always include the grid legend."],
    ["Many points, show concentration", "Heat Map / binning", "Heat maps are scale dependent; state the search radius or switch to hex bins."],
    ["Extra attribute on the same symbol", "Vary symbology by attribute", "Add transparency, rotation or size driven by a second field."],
], [48 * mm, 50 * mm, W - 2 * M - 98 * mm]))
story += [H2("Classification: be deliberate"),
          grid_table([
              ["Method", "Use when", "Watch out"],
              ["Natural Breaks (Jenks)", "Default for exploring clustered data.", "Breaks are data-specific, so they can't be compared across maps."],
              ["Quantile", "Ranking: equal numbers of features per class.", "Can put very different values in one class."],
              ["Equal Interval", "Familiar ranges (0-10, 10-20%) and comparison.", "Skewed data leaves most features in one class."],
              ["Manual / defined interval", "Thresholds that mean something (design standards, policy targets).", "Document your reasoning in the legend or notes."],
              ["Standard Deviation", "Showing departure from the mean, with a diverging scheme.", "Readers need the mean stated."],
          ], [38 * mm, 70 * mm, W - 2 * M - 108 * mm]),
          Spacer(1, 3 * mm),
          B("Use <b>5-7 classes</b>; more and readers can't match colours to the legend."),
          B("Check the histogram on the Symbology pane's <b>Histogram</b> tab before accepting breaks, and drag breaks to sensible values."),
          B("Round class labels on the <b>Classes</b> tab (Format labels) and fix overlapping ranges like 10.0-20.0 / 20.0-30.0 into 10-19 / 20-29 where data is integer."),
          B("Use the <b>Normalization</b> field (e.g. divide by area or population) rather than calculating new fields where you can."),
          PageBreak()]

# ================= PAGE 6: colour & line work
story += [kicker("Symbology II"), P("Colour, basemaps and line work", "h1"),
          P("Colour is the strongest and most abused visual variable. Match the scheme type to the data, keep the "
            "background quiet and make line networks join cleanly.", "lede"),
          d_color_schemes(),
          two_col([H2("Colour rules that hold up"),
                   B("Ordered data: sequential (one direction) or diverging (meaningful midpoint such as 0, the mean or a target)."),
                   B("Categorical data: qualitative hues of similar lightness, so none shouts louder than the others."),
                   B("In the ArcGIS Colors style, search the <b>color blind safe</b> tag. Viridis, Magma, Inferno and Plasma "
                     "were designed to minimise misreading caused by colour."),
                   B("Use <b>View &gt; Accessibility &gt; Color Vision Deficiency Simulator</b> to preview the layout "
                     "for protanopia, deuteranopia and tritanopia."),
                   B("Use conventional colours where they exist: blue water, green vegetation, red for hazard or loss."),
                   B("Edit a scheme with <b>Color scheme properties</b> and save it to <b>Favorites</b> so it's reusable in every project.")],
                  [H2("Quiet the background"),
                   B("Use muted or light-grey vector basemaps (Light Gray Canvas, Human Geography) or your own simplified OS/Landgate base."),
                   B("Set basemap transparency to 30-50%, or mute a hillshade by reducing contrast in its colour scheme."),
                   B("Set your data's thematic layers to full saturation and context layers to greys."),
                   H2("Line networks"),
                   B("Enable <b>symbol layer drawing</b> (Symbology pane &gt; Symbol layer drawing) so road casings draw beneath all fills and junctions merge cleanly."),
                   d_road_casing()], lw=0.5),
          Spacer(1, 2 * mm),
          two_col([H2("Point symbols"),
                   B("Simple shapes (circles, squares) read faster than pictorial icons at small sizes; save icons for POIs that need them."),
                   B("Give point symbols a thin white or dark outline so they separate from any background."),
                   B("Proportional symbols: use semi-transparent fills and draw large symbols beneath small ones "
                     "(<b>Symbology &gt; Advanced symbology options &gt; Feature drawing order</b>) so small ones stay visible."),
                   B("Size points in points (pt) on the layout, not map units, unless they must scale with the map.")],
                  [H2("Polygons and edges"),
                   B("Thin, light outlines (0.3-0.5 pt, darker shade of the fill) or no outline at all for choropleths; heavy black outlines dominate small units."),
                   B("Use an inner glow or thick semi-transparent inner line to highlight a study area boundary without hiding what's beneath."),
                   B("Hatched or dotted fills signal uncertainty, proposals or overlapping designations without adding another colour."),
                   B("Draw order matters: points over lines over polygons over imagery, with labels on top of all.")], lw=0.5),
          Spacer(1, 2 * mm),
          box("Tip: hierarchy in line weights", [
              "Step line widths in clear increments (e.g. 0.4 / 0.8 / 1.5 / 2.5 pt for minor to motorway). "
              "Readers can only tell widths apart if each step is clearly bigger than the last, so a small change looks like noise."]),
          PageBreak()]

# ================= PAGE 7: typography
story += [kicker("Labelling I"), P("Typography: the half of the map people actually read", "h1"),
          P("Typography is one of the most important elements in map design. Good type follows convention so readers "
            "decode it without thinking, and uses size and weight to reinforce the hierarchy.", "lede"),
          d_type_conventions(),
          Spacer(1, 2 * mm),
          two_col([H2("Font choice"),
                   B("Use one sans-serif family for cultural features and surrounds; optionally one serif (italic) for "
                     "physical and water features. Two families maximum."),
                   B("Choose a family with several weights and a true italic (e.g. Tahoma, Segoe UI, Source Sans, Avenir). "
                     "Pro's default label font is Tahoma 10 pt Regular, which is a sensible starting point."),
                   B("Use weight, size, case and letter spacing to create hierarchy, not more fonts."),
                   B("Use <b>text symbol styles</b> from the Pro style gallery, which already follow cartographic conventions."),
                   H2("Size hierarchy (print guide)"),
                   grid_table([["Use", "Size"], ["Title", "18-28 pt"], ["Major places / area names", "10-12 pt"],
                               ["Minor places, roads, water", "7-9 pt"], ["Legend text", "8-9 pt"], ["Credits", "6-7 pt"]],
                              [50 * mm, 25 * mm])],
                  [H2("Label classes"),
                   B("Split a layer into label classes (Labeling tab &gt; Class &gt; <b>Create label class</b> with an SQL query) "
                     "so motorways, A-roads and minor roads each get their own style, priority and scale range."),
                   B("Use <b>List By Labeling</b> in the Contents pane to see every label class, reorder them and copy "
                     "properties between them. Ctrl+click toggles all."),
                   B("Set label <b>visibility ranges</b> so detail appears only as you zoom in, which matters for map series."),
                   H2("Formatting with Arcade"),
                   B("Use Arcade text formatting tags for multi-line labels with different styles per line, e.g. a bold name with a smaller attribute underneath:"),
                   P("<font name='Sans' size='8' color='#1F6F8B'>\"&lt;BOL&gt;\" + $feature.NAME + \"&lt;/BOL&gt;\" + TextFormatting.NewLine + "
                     "\"&lt;FNT size='7'&gt;\" + Round($feature.LEN_KM,1) + \" km&lt;/FNT&gt;\"</font>", "body"),
                   B("Use <b>Proper()</b>, <b>Upper()</b> and conditional logic to clean messy attribute text at label time rather than editing source data.")], lw=0.5),
          Spacer(1, 2 * mm),
          box("Letter-spacing area labels", [
              "For large areas (regions, ranges, water bodies) use caps with added character spacing so the label spans the feature. "
              "Pro's Maplex <b>Spread characters</b> / spread words options and the text symbol's <b>Character spacing</b> both do this. "
              "Never spread lower-case text, as it falls apart visually."]),
          PageBreak()]

# ================= PAGE 8: placement
story += [kicker("Labelling II"), P("Placement with the Maplex Label Engine", "h1"),
          P("Pro uses the Maplex Label Engine by default. It's far more capable than the Standard engine, but its "
            "defaults are generic. A few targeted settings per feature type make most maps look hand-placed.", "lede"),
          two_col([H2("Points"),
                   B("Use the cartographic preference order: above-right first, then below-right, above-left, below-left (see figure). "
                     "In Maplex this is <b>Best position</b> with the zone priorities."),
                   B("Keep a small, consistent offset from the symbol. Don't label points on top of themselves."),
                   B("Labels for coastal or riverside places go on the land or water side consistently, not both."),
                   H2("Lines"),
                   B("Roads: <b>Curved</b> or <b>Parallel</b> along the line; for road names use the <b>Street placement</b> style. Repeat at intervals on long features."),
                   B("Rivers: curved, offset slightly above the line, in blue italic, following its curve."),
                   B("Contours: <b>Contour placement</b> keeps labels upright and ladder-stacked on the slope."),
                   H2("Polygons"),
                   B("Horizontal for small polygons; <b>Straight</b> or <b>Curved</b> for long, thin ones (lakes, valleys)."),
                   B("Allow labels to sit outside small polygons with a leader if needed, but cap the distance.")],
                  [Spacer(1, 4 * mm), d_point_positions(), Spacer(1, 3 * mm),
                   H2("Resolve conflicts"),
                   B("<b>Labeling &gt; More &gt; Priorities</b>: rank label classes so the important ones place first."),
                   B("<b>Weights</b>: give feature layers a feature weight so labels avoid covering them (a weight of 1000 blocks labels entirely)."),
                   B("Turn on <b>View Unplaced</b> to see what Maplex dropped, then relax settings, allow overruns or shrink the font range."),
                   B("Use <b>abbreviation dictionaries</b> (Street to St, Road to Rd) to fit names in tight spaces, and stack long labels on two lines."),
                   B("Draft Quality speeds up placement while you work but places fewer labels; turn it off before export.")],
                  lw=0.56),
          Spacer(1, 2 * mm),
          two_col([H2("Halos versus masks"),
                   P("Halos are the default fix for labels on busy backgrounds, but thick white halos look like stickers. "
                     "Use a thin halo (0.5-1 pt) in a background colour, give the halo some transparency, or mask the "
                     "underlying lines instead so the text sits <i>in</i> the map.")],
                  [d_halo_vs_mask()], lw=0.5),
          box("Finalise with annotation", [
              "Dynamic labels are ideal while designing and for map series. For a one-off publication map, convert labels to annotation "
              "(right-click layer &gt; <b>Convert Labels to Annotation</b>) and nudge the last few by hand. "
              "<b>Lock</b> labels on the Labeling tab freezes positions temporarily without converting."]),
          PageBreak()]

# ================= PAGE 9: effects & workflow
story += [kicker("Effects and efficient workflow"), P("Finishing effects and working smarter", "h1"),
          P("Pro has a set of effects that once meant exporting to Illustrator. Used sparingly, they add polish and "
            "figure-ground; overdone, they become decoration that competes with the data.", "lede"),
          two_col([H2("Masking"),
                   B("Masking hides one layer's symbols where they overlap the polygons of a mask layer, while leaving the geometry intact. "
                     "Classic uses: contours hidden behind their labels, or admin boundaries hidden over water."),
                   B("Create mask polygons with <b>Cartography Tools &gt; Masking</b> (e.g. Feature Outline Masks), then on the masked layer "
                     "use <b>Feature Layer &gt; Drawing &gt; Masking</b> and tick the mask layer. Keep the mask layer in the map but unchecked."),
                   B("<b>Advanced masking</b> (needs symbol layer drawing on) masks only selected symbol layers, e.g. road casings but not fills."),
                   B("Label masks: annotation can generate its own masks. For dynamic labels, use halos or feature weights instead."),
                   H2("Layer blend modes and transparency"),
                   B("Set a hillshade's layer blend to <b>Multiply</b> (Appearance tab &gt; Effects) over a coloured layer to add relief without washing the colour out."),
                   B("Use transparency on context layers instead of choosing lighter colours, which keeps them consistent with the theme."),
                   H2("Polish effects"),
                   B("Feathered or vignette edges around a full-bleed map to focus the eye on the centre."),
                   B("Subtle drop shadows or glows on the study-area polygon to lift it off the background."),
                   B("Hatched fills and dotted boundaries for uncertain or proposed features.")],
                  [H2("Consistency through styles"),
                   B("Save symbols, colour schemes, text symbols and legend formats to a project or shared <b>.stylx</b> style. "
                     "This is the single biggest win for a team producing many maps."),
                   B("Save <b>layer files (.lyrx)</b> for layers you symbolise the same way each time."),
                   H2("Templates and automation"),
                   B("Save a finished layout as a <b>layout file (.pagx)</b> and import it as a template with margins, guides, title block and logos already set."),
                   B("Use <b>dynamic text</b> (Insert &gt; Dynamic Text) for date exported, coordinate system, map scale, page number and data source metadata."),
                   B("Use <b>Map Series</b> for corridor or grid map books; combine with page-query definition queries so only the current page's features show."),
                   B("Use <b>Map Frame layer visibility overrides</b> to show different layers in two frames driven by one source map, rather than duplicating maps."),
                   B("Script repetitive exports with <b>arcpy.mp</b>: loop layouts, update text elements and export to PDF in one go.")], lw=0.52),
          Spacer(1, 3 * mm),
          box("arcpy.mp snippet: batch export every layout in a project", [
              "<font name='Sans' size='8' color='#1F6F8B'>import arcpy<br/>"
              "aprx = arcpy.mp.ArcGISProject(\"CURRENT\")<br/>"
              "for lyt in aprx.listLayouts():<br/>"
              "&nbsp;&nbsp;&nbsp;&nbsp;lyt.exportToPDF(rf\"C:\\out\\{lyt.name}.pdf\", resolution=300, embed_fonts=True)</font>"]),
          PageBreak()]

# ================= PAGE 10: export & QA
story += [kicker("Export and final QA"), P("Export settings and a pre-flight checklist", "h1"),
          P("A carefully designed layout can still be ruined at export. Set the format for the destination and check the "
            "output file, not just the layout view.", "lede"),
          two_col([H2("PDF export (Share &gt; Export Layout)"),
                   grid_table([["Setting", "Recommendation"],
                               ["Resolution (vector)", "300 dpi for print; 150 dpi is usually fine for screen-only."],
                               ["Raster resample", "Normal (1:1) for print. Lower it only to shrink file size."],
                               ["Embed fonts", "Always on, so text renders as designed on other machines."],
                               ["Compress vector graphics", "Leave on."],
                               ["Layers and attributes", "Layers only, or layers + attributes for interactive PDFs (only visible fields export)."],
                               ["Georeference info", "On if the PDF will be used in the field (Avenza and similar apps)."],
                               ["Output as image", "Only for huge vertex-dense layers; it drops vector features."],
                               ["Accessibility", "Tag the PDF and add alt text to map frames for screen readers."]],
                              [34 * mm, (W - 2 * M - 6 * mm) * 0.55 - 34 * mm]),
                   Spacer(1, 2 * mm),
                   H2("Print versus screen"),
                   B("Print: CMYK-safe colours, nothing lighter than ~10% tint, thin lines at least 0.25 pt, check on paper."),
                   B("Screen and slides: PNG at 150-200 dpi, bolder lines and larger text, test at the size it will be shown."),
                   B("Export a proof early and print it. Problems that hide on a monitor become obvious on paper.")],
                  [H2("Pre-flight checklist"),
                   box("Content", ["- Title states the message, subtitle gives context",
                                   "- Legend lists only what needs explaining, in plain English",
                                   "- Sources, date, projection and author present",
                                   "- Spelling checked on labels and text elements"], width=(W - 2 * M - 6 * mm) * 0.45),
                   Spacer(1, 2 * mm),
                   box("Design", ["- Squint test: thematic data reads first",
                                  "- Colour scheme matches data type; CVD simulator checked",
                                  "- No more than two typefaces",
                                  "- Elements aligned to guides, consistent margins",
                                  "- Scale bar in round numbers; north arrow small or omitted"], width=(W - 2 * M - 6 * mm) * 0.45),
                   Spacer(1, 2 * mm),
                   box("Technical", ["- No unplaced labels that matter (View Unplaced)",
                                     "- Draft Quality off, map frame scale locked",
                                     "- Fonts embedded; file opened and checked at 100%",
                                     "- Printed proof reviewed at final size"], width=(W - 2 * M - 6 * mm) * 0.45)], lw=0.55),
          Spacer(1, 3 * mm),
          P("Sources and further reading", "h2"),
          P("Esri ArcGIS Blog: <i>Primary design principles for cartography</i> and <i>Design principles for cartography</i> (A. Buckley); "
            "<i>Layout advice bonanza</i> and <i>ArcGIS Pro Layout Redesign</i> (J. Nelson); <i>Taming typography with ArcGIS Pro</i> (K. Field); "
            "<i>Take your map to the next cartographic level</i> (H. Smith); <i>Five storytelling principles to make your research poster sing</i>. "
            "ArcGIS Pro documentation: Labeling basics, Graduated colors, Work with color schemes, Mask features, Export to PDF. "
            "Learn ArcGIS: <i>Finish and export a layout</i>, <i>Cartographic creations</i> series. ArcUser: <i>Label like a Pro with ArcGIS Pro</i>. "
            "Esri Support FAQ on accentuating labels with label classes. Monmonier, <i>How to Lie with Maps</i> (hierarchy ordering).", "small"),
          ]

doc = Doc("Cartography_in_ArcGIS_Pro_Layouts.pdf")
doc.build(story)
print("built")
