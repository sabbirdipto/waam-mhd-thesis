#!/usr/bin/env python3
"""Progress report deck, Dec 2026: the Gaussian heat source and the Ou 2018 Fig. 7b comparison.

    python3 tools/make_progress_deck.py        (needs python-pptx + xlsxwriter)

Reads docs/report/progress-2026-12/chart-data.json (tools/report_chart_data.py); numbers are those of
REPORT-DATA.md. Every chart is a NATIVE PowerPoint XY chart with its data in an embedded workbook: axis titles,
ranges and data can be edited in PowerPoint (right-click > Edit Data / Format Axis).
Output: docs/report/progress-2026-12/progress-report-2026-12.pptx
"""
import json, math, os, copy
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_MARKER_STYLE, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION, XL_AXIS_CROSSES
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "docs/report/progress-2026-12")
D = json.load(open(os.path.join(PACK, "chart-data.json")))
OUT = os.path.join(PACK, "progress-report-2026-12.pptx")

HEAD, BODY = "Cambria", "Calibri"
INK, MUTED, DARK, TINT, GRID = RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x59, 0x59, 0x59), RGBColor(0x1F, 0x2A, 0x33), \
    RGBColor(0xEE, 0xF2, 0xF6), RGBColor(0xD9, 0xD9, 0xD9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
EXP, OU, OURS = RGBColor(0x00, 0x00, 0x00), RGBColor(0xC0, 0x00, 0x00), RGBColor(0x00, 0x70, 0xC0)   # Office standard

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
N = [0]


# ------------------------------------------------------------------ text helpers
def tb(slide, x, y, w, h, paras, size=16, color=INK, font=BODY, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, bold=False):
    """paras: list of str or list of (text, dict) runs; a para may be ('BULLET', runs)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        bullet = isinstance(para, tuple) and para[0] == "BULLET"
        runs = para[1] if bullet else para
        if isinstance(runs, str):
            runs = [(runs, {})]
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.27)))); pPr.set("indent", str(-Emu(Inches(0.27))))
            bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", "•")
            p.space_after = Pt(9)
        for text, o in runs:
            r = p.add_run(); r.text = text
            f = r.font; f.name = o.get("font", font); f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False); f.color.rgb = o.get("color", color)
    return box


def B(*runs):
    return ("BULLET", [(r, {}) if isinstance(r, str) else r for r in runs])


def rect(slide, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, dash=False):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(1)
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.06
    s.shadow.inherit = False
    return s


def new_slide(title, dark=False):
    s = prs.slides.add_slide(BLANK)
    N[0] += 1
    if dark:
        s.background.fill.solid(); s.background.fill.fore_color.rgb = DARK
    tb(s, 0.6, 0.35, 12.1, 0.85, [title], size=32, font=HEAD, bold=True, color=WHITE if dark else INK, anchor=MSO_ANCHOR.MIDDLE)
    if not dark:
        tb(s, 0.6, 7.0, 8, 0.3, ["Ou 2018 Fig. 7b comparison  ·  progress report, December 2026"], size=10, color=MUTED)
    tb(s, 12.1, 7.0, 0.6, 0.3, [str(N[0])], size=10, color=MUTED if not dark else TINT, align=PP_ALIGN.RIGHT)
    return s


# ------------------------------------------------------------------ chart helpers
def xy_chart(slide, x, y, w, h, series, xax, yax, legend=True):
    """series: list of dict(name, pts, color, line=True, dash=False, marker=None, msize=7, mfill=True, width=2.0, legend=True)"""
    cd = XyChartData()
    for s in series:
        ser = cd.add_series(s["name"])
        for px, py in s["pts"]:
            ser.add_data_point(px, py)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.name, ch.font.size, ch.font.color.rgb = BODY, Pt(12), INK
    for s, ser in zip(series, ch.plots[0].series):
        ser.smooth = False
        ln = ser.format.line
        if s.get("line", True):
            ln.color.rgb = s["color"]; ln.width = Pt(s.get("width", 2.0))
            if s.get("dash"):
                ln.dash_style = MSO_LINE_DASH_STYLE.DASH
        else:
            ln.fill.background()
        m = s.get("marker")
        if m is None:
            ser.marker.style = XL_MARKER_STYLE.NONE
        else:
            ser.marker.style, ser.marker.size = m, s.get("msize", 7)
            ser.marker.format.line.color.rgb = s["color"]; ser.marker.format.line.width = Pt(1.5)
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = s["color"] if s.get("mfill", True) else WHITE
    for ax, spec in ((ch.category_axis, xax), (ch.value_axis, yax)):     # category_axis = the X value axis here
        ax.minimum_scale, ax.maximum_scale, ax.major_unit = spec["min"], spec["max"], spec["step"]
        ax.has_major_gridlines = spec.get("grid", True)
        if ax.has_major_gridlines:
            ax.major_gridlines.format.line.color.rgb = GRID; ax.major_gridlines.format.line.width = Pt(0.75)
        ax.format.line.color.rgb = MUTED
        ax.tick_labels.font.size, ax.tick_labels.font.color.rgb = Pt(12), INK
        ax.tick_labels.number_format, ax.tick_labels.number_format_is_linked = spec.get("fmt", "0"), False
        ax.tick_label_position = XL_TICK_LABEL_POSITION.LOW          # labels at the low edge, wherever the axis crosses
        ax.has_title = True
        ax.axis_title.text_frame.text = spec["title"]              # editable in PowerPoint
        r = ax.axis_title.text_frame.paragraphs[0].runs[0]
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(13), False, BODY, INK
    ch.category_axis.crosses = XL_AXIS_CROSSES.MINIMUM   # vertical axis at the left edge; horizontal axis stays at y = 0
    ch.has_legend = legend
    if legend:
        ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
        ch.legend.font.size = Pt(12)
        leg = ch.legend._element
        pos = leg.find(qn("c:legendPos"))
        for i, s in enumerate(series):
            if not s.get("legend", True):
                e = etree.Element(qn("c:legendEntry"))
                etree.SubElement(e, qn("c:idx")).set("val", str(i))
                etree.SubElement(e, qn("c:delete")).set("val", "1")
                pos.addnext(e)
    return ch


def manual_plot_area(ch, x, y, w, h):
    pa = ch._chartSpace.find(qn("c:chart")).find(qn("c:plotArea"))
    old = pa.find(qn("c:layout"))
    lay = etree.Element(qn("c:layout")); ml = etree.SubElement(lay, qn("c:manualLayout"))
    for tag, val in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"), ("x", x), ("y", y), ("w", w), ("h", h)):
        etree.SubElement(ml, qn("c:" + tag)).set("val", str(val))
    if old is not None:
        pa.replace(old, lay)
    else:
        pa.insert(0, lay)


def plain_table(slide, x, y, w, rows, colw, size=15, rowh=0.5, header_fill=TINT):
    gf = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(rowh * len(rows)))
    tbl = gf.table
    gf._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId")).text = "{5940675A-B579-460E-94D1-54222C63F5DA}"
    for j, cw in enumerate(colw):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(rowh)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid(); c.fill.fore_color.rgb = header_fill if i == 0 else WHITE
            tf = c.text_frame; tf.text = ""
            r = tf.paragraphs[0].add_run(); r.text = val
            r.font.name, r.font.size, r.font.color.rgb, r.font.bold = BODY, Pt(size), INK, i == 0
            tf.paragraphs[0].alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
    return tbl


# ================================================================== slides
# 1 title
s = prs.slides.add_slide(BLANK); N[0] += 1
s.background.fill.solid(); s.background.fill.fore_color.rgb = DARK
tb(s, 0.8, 1.5, 11.7, 2.4, ["CFD model of GMAW-WAAM: Gaussian heat source and comparison with Ou et al. (2018)"],
   size=40, font=HEAD, bold=True, color=WHITE, anchor=MSO_ANCHOR.BOTTOM)
tb(s, 0.8, 4.15, 11.7, 1.6, ["Ou 2018 Fig. 7b condition: 200 A, 22 V, travel 8.3 mm/s, H13 wire, η = 0.77",
                             [("Progress report, December 2026", {"size": 16})]], size=20, color=TINT)
s.notes_slide.notes_text_frame.text = "Scope: the heat source (Gaussian) and the comparison of the H13 production run with Ou 2018 Fig. 7b."

# 2 the Gaussian heat source
s = new_slide("Heat source: surface Gaussian heat flux")
tb(s, 0.6, 1.3, 12.1, 0.45, ["The Goldak double-ellipsoid source was replaced by the surface Gaussian of Ou et al. (2018, 2021)."],
   size=16, color=MUTED)
rect(s, 0.6, 1.95, 12.1, 1.05)
tb(s, 0.85, 1.95, 11.6, 1.05, ["J_h(x, y) = (η·U·I − H_d) / (2π r_b²) · exp[ −(x² + y²) / (2 r_b²) ]"], size=26, font=HEAD,
   anchor=MSO_ANCHOR.MIDDLE)
sym = [("J_h", "heat flux into the metal surface (W/m²)"),
       ("η·U·I", "arc power: 0.77 × 22 V × 200 A = 3388 W"),
       ("H_d", "heat carried in by the droplets: 1648.2 W"),
       ("r_b", "arc radius, the one parameter: 2.0 mm"),
       ("x, y", "distance from the arc axis along and across the track")]
tb(s, 0.6, 3.35, 5.6, 3.4, [[(a, {"bold": True, "font": HEAD}), ("   " + b, {})] for a, b in sym], size=15)
for p in s.shapes[-1].text_frame.paragraphs:
    p.space_after = Pt(10)
P_ARC, RB = 1739.791, 2.0
peak = P_ARC / (2 * math.pi * RB ** 2)
pts = [(r / 10, round(peak * math.exp(-(r / 10) ** 2 / (2 * RB ** 2)), 3)) for r in range(-60, 61, 2)]
xy_chart(s, 6.5, 3.2, 6.2, 3.65, [dict(name="J_h, r_b = 2.0 mm", pts=pts, color=OURS)],
         dict(min=-6, max=6, step=2, title="Distance from arc axis (mm)"),
         dict(min=0, max=80, step=20, title="Heat flux (W/mm²)"), legend=False)
s.notes_slide.notes_text_frame.text = ("Ou 2018 Eq. 4 / Ou 2021 Eq. 6, as coded in the solver (updateArcSource.H). "
    f"Chart: J_h(r) at 1739.8 W and r_b = 2.0 mm, peak {peak:.1f} W/mm². Source: REPORT-DATA.md secs. 3-4.")

# 3 how it is applied + energy split
s = new_slide("How the Gaussian heat flux is applied")
tb(s, 0.6, 1.45, 6.9, 5.2, [
    B("Heat enters at the metal surface only, not as a volume source"),
    B("Each surface column receives J_h × its plan area (dx·dy), whatever the surface slope; a droplet receives πR², its shadow"),
    B("The arc power is reduced by H_d, the heat the droplets bring in as superheated metal (2673 K)"),
    B("86 % of the flux falls within 4 mm (2 r_b) of the arc axis"),
    B("The same r_b sets the arc pressure (σ = r_b) and the current spread (σ = √2·r_b)"),
], size=16)
cards = [("Arc power, η·U·I", "3388 W", INK), ("Droplets, H_d", "1648.2 W", OU), ("Gaussian surface flux", "1739.8 W", OURS)]
for i, (h, v, col) in enumerate(cards):
    yy = 1.45 + i * 1.75
    rect(s, 8.1, yy, 4.6, 1.45)
    tb(s, 8.4, yy + 0.15, 4.0, 0.4, [h], size=16, bold=True)
    tb(s, 8.4, yy + 0.55, 4.0, 0.8, [v], size=34, font=HEAD, bold=True, color=col)
tb(s, 7.55, 3.0, 0.5, 0.6, ["="], size=30, bold=True, align=PP_ALIGN.CENTER)
tb(s, 7.55, 4.75, 0.5, 0.6, ["+"], size=30, bold=True, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = ("Projected-area weight max(-d alpha/dz, 0): docs/references/ou-tables-reference.md. "
    "86 %: 1 - exp(-2) = 0.865. Production caseParameters: arc_power_W 1739.791, arc_Hd_W 1648.209. REPORT-DATA.md secs. 3-4.")

# 4 how the comparison is measured
s = new_slide("How the comparison is measured")
steps = [("Target", "the Ou 2018 Fig. 7b macrograph (the experiment)"),
         ("Benchmark", "Ou's own computed section, compared with the same macrograph"),
         ("Section", "bead midpoint x = 10 mm (planes 9.25–10.75 mm), t = 3.614 s; each cell's peak temperature"),
         ("Boundaries", "fused zone = peak T ≥ 1585 K (H13 solidus); bead = metal fraction 0.5; widths at several heights")]
for i, (h, b) in enumerate(steps):
    yy = 1.5 + i * 1.25
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.6), Inches(yy), Inches(0.5), Inches(0.5))
    c.fill.solid(); c.fill.fore_color.rgb = OURS; c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame; tf.text = str(i + 1)
    r = tf.paragraphs[0].runs[0]; r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(16), True, WHITE, BODY
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    tb(s, 1.35, yy - 0.02, 6.2, 1.1, [[(h, {"bold": True, "size": 17})], b], size=15)
rect(s, 8.0, 1.5, 4.7, 4.9, fill=TINT, line=MUTED, shape=MSO_SHAPE.RECTANGLE, dash=True)
tb(s, 8.3, 3.4, 4.1, 1.1, ["Paste Ou 2018 Fig. 7b macrograph here (kept out of the repo: copyright)"], size=14, color=MUTED,
   align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
s.notes_slide.notes_text_frame.text = "Setup doc secs. 23.9 (envelopes), 23.16 (midpoint plane), 23.27 (surface width), 25 (width audit)."

# 5 comparison table (the user's table of 2026-12-21)
s = new_slide("Comparison with Ou 2018 Fig. 7b")
tb(s, 0.6, 1.25, 12.1, 0.4, ["Production run, bead midpoint x = 10 mm, t = 3.614 s. Errors are relative to the macrograph."], size=14, color=MUTED)
rows = [["Measure (mm)", "Macrograph", "Ou computed", "Ou error", "Ours", "Our error"],
        ["Bead width at the plate surface", "7.42", "7.66", "+3.2 %", "8.255", "+11.3 %"],
        ["Width 0.25 mm above the surface", "7.03", "7.46", "+6.1 %", "7.573", "+7.7 %"],
        ["Width 0.75 mm above the surface", "6.17", "7.09", "+14.9 %", "6.209", "+0.6 %"],
        ["Fused width 0.25 mm below the surface", "7.10", "7.33", "+3.2 %", "7.801", "+9.9 %"],
        ["Crown height", "2.76", "2.69", "−2.5 %", "2.810", "+1.8 %"],
        ["Depth (penetration)", "≥ 2.80", "3.12", "≤ +11.4 %", "3.237", "≤ +15.6 %"]]
plain_table(s, 0.6, 1.8, 12.1, rows, [4.1, 1.65, 1.65, 1.55, 1.45, 1.7], size=15, rowh=0.5)
tb(s, 0.6, 5.4, 12.1, 0.7, [
    "Below the surface, width is the 1585 K fused boundary. The photo's field of view ends 2.80 mm below the surface, "
    "so its depth is a lower bound and the depth errors are upper bounds."], size=13, color=MUTED)
rect(s, 0.6, 6.15, 12.1, 0.65)
tb(s, 0.85, 6.15, 11.6, 0.65, ["Supervisor (21 Dec 2026): satisfactory to proceed to Phase 3, with the surface width and depth differences documented."],
   size=15, anchor=MSO_ANCHOR.MIDDLE)
s.notes_slide.notes_text_frame.text = ("Values: setup doc sec. 25 (widths, re-measured on the native PDF image), 25.1 (crown, depth), 23.28. "
    "Ou error = Ou's computed section vs the macrograph.")

# 6 cross-section chart
s = new_slide("Cross-section at the bead midpoint")
sec = D["section"]
def clip(seg):
    return [(round(x, 3), round(z, 3)) for x, z in seg if -6 <= x <= 6]
ser = []
for i, seg in enumerate(sec["deposit_alpha05"]):
    ser.append(dict(name="Ours: bead outline", pts=clip(seg), color=INK, width=1.5, legend=i == 0))
for i, seg in enumerate(sec["fused_1585"]):
    ser.append(dict(name="Ours: fused boundary (1585 K)", pts=clip(seg), color=OURS, legend=i == 0))
for i, seg in enumerate(sec["liquidus_1725"]):
    ser.append(dict(name="Ours: liquidus (1725 K)", pts=clip(seg), color=OURS, dash=True, width=1.5, legend=i == 0))
ph = [(sgn * w["photo"] / 2, w["z"]) for w in D["widths"] if w["photo"] is not None for sgn in (-1, 1)]
ph.append((0.0, -D["penetration_depths"]["photo"]))
ouw = [(sgn * w["ou"] / 2, w["z"]) for w in D["widths"] for sgn in (-1, 1)] + [(0.0, -D["penetration_depths"]["ou"])]
ser.append(dict(name="Macrograph", pts=sorted(ph), color=EXP, line=False, marker=XL_MARKER_STYLE.CIRCLE, mfill=False))
ser.append(dict(name="Ou computed", pts=sorted(ouw), color=OU, line=False, marker=XL_MARKER_STYLE.SQUARE, msize=6))
ch = xy_chart(s, 0.6, 1.35, 8.2, 5.5, ser, dict(min=-6, max=6, step=1, title="y (mm)"),
              dict(min=-4, max=3.5, step=1, title="z (mm)", fmt="0"))
manual_plot_area(ch, 0.1, 0.03, 0.82, 0.72)       # inner plot ~ 6.7 x 3.96 in for 12 x 7.5 mm: near-equal scale
tb(s, 9.15, 1.45, 3.55, 5.2, [
    B("Above the plate the bead follows the macrograph; Ou's computed bead is wider"),
    B("The extra surface width is a spread foot in the lowest 0.5 mm of the bead"),
    B("Below the plate ours is a full bowl; the macrograph shows a wide dish over a narrow finger"),
], size=15)
s.notes_slide.notes_text_frame.text = ("Production at 3.614 s, planes 9.25-10.75 averaged; contours of the peak-temperature envelope "
    "(tools/report_chart_data.py). Markers: setup doc sec. 25.2 half-widths and depths. z = 0 is the plate surface.")

# 7 width at every height
s = new_slide("Width at every height")
W = D["widths"]
ser = [dict(name="Macrograph", pts=[(w["photo"], w["z"]) for w in W if w["photo"] is not None], color=EXP,
            marker=XL_MARKER_STYLE.CIRCLE, mfill=False),
       dict(name="Ou computed", pts=[(w["ou"], w["z"]) for w in W], color=OU, marker=XL_MARKER_STYLE.SQUARE, msize=6),
       dict(name="Ours", pts=[(w["ours"], w["z"]) for w in W], color=OURS, marker=XL_MARKER_STYLE.CIRCLE)]
xy_chart(s, 0.6, 1.35, 7.6, 5.5, ser, dict(min=0, max=9, step=1, title="Width (mm)"),
         dict(min=-3, max=2.5, step=0.5, title="Height above plate surface (mm)", fmt="0.0"))
tb(s, 8.6, 1.45, 4.1, 5.2, [
    B("Above the plate (0.75–1.25 mm) ours is within 1 % of the macrograph; Ou's computed bead is 15–25 % wider"),
    B("At the surface ours is 8.255 mm (+11.3 %), Ou 7.66 (+3.2 %)"),
    B("0.75–1.25 mm below the plate both are fuller than the macrograph: Ou +36 to +44 %, ours +55 to +81 %"),
    B("Below 2 mm the macrograph is covered by its scale bar"),
], size=15)
s.notes_slide.notes_text_frame.text = "Setup doc sec. 25.2 table. Ours: bead edge above the plate (3.614 s), 1585 K envelope below."

# 8 penetration along the track
s = new_slide("Penetration along the track")
pen = D["penetration"]
ser = [dict(name="Ours at 2.0 s", pts=pen["t2p0"], color=OURS, dash=True),
       dict(name="Ours at 3.614 s", pts=pen["t3p614"], color=OURS),
       dict(name="Macrograph, 2.80 (lower bound)", pts=[(-5, 2.80), (25, 2.80)], color=EXP, width=1.25),
       dict(name="Ou computed, 3.12", pts=[(-5, 3.12), (25, 3.12)], color=OU, width=1.25)]
xy_chart(s, 0.6, 1.35, 7.9, 5.5, ser, dict(min=-6, max=26, step=2, title="Distance along the track, x (mm)"),
         dict(min=0, max=4, step=0.5, title="Penetration (mm)", fmt="0.0"))
for i, (v, lab) in enumerate((("2.59 mm", "at 2.0 s, x = 2.75–3.75 mm"), ("3.24 mm", "at 3.614 s, x = 10 mm"))):
    rect(s, 8.85 + i * 2.0, 1.45, 1.85, 1.45)
    tb(s, 8.97 + i * 2.0, 1.55, 1.65, 1.3, [[(v, {"size": 26, "bold": True, "font": HEAD, "color": OURS})], lab], size=12)
tb(s, 8.85, 3.2, 3.85, 3.5, [
    B("The torch starts at x = −5 mm and moves at 8.3 mm/s"),
    B("Depth keeps growing along the bead; width is settled by 2.0 s (8.25 → 8.26 mm)"),
    B("The 60 × 30 × 4 mm model plate loses almost no heat (84 J of 12,228 J); the experiment's plate was 250 × 150 × 4 mm"),
], size=15)
s.notes_slide.notes_text_frame.text = ("1585 K depth envelope per x-plane: results/ou7b-H13enh-prod.protocol.t2p0.txt and .t3p614.txt. "
    "Heat-sink audit: setup doc sec. 23.13. Near the arc (right end of each curve) the pool is still deepening.")

# 9 limitations and next
s = new_slide("Limitations and next steps", dark=True)
tb(s, 0.6, 1.45, 6.0, 0.5, ["Limitations of this comparison"], size=20, bold=True, color=WHITE)
tb(s, 0.6, 2.1, 6.0, 4.4, [
    B("The macrograph's depth, 2.80 mm, is a lower bound: its field of view ends there"),
    B("The model is all-H13; the real plate is AISI 1040 (melts from ~1745 K)"),
    B("r_b is not published by Ou; changing it does not fix width and depth together"),
    B("The measurement rules were fixed in dated steps, some after results were seen"),
], size=15, color=WHITE)
tb(s, 7.3, 1.45, 5.4, 0.5, ["Next"], size=20, bold=True, color=WHITE)
tb(s, 7.3, 2.1, 5.4, 4.4, [
    B("Phase 3: welding current solved through the metal; axial field 50 mT on vs off (running)"),
    B("ExaCA: grain-structure input from the H13 pair, as a demonstration"),
    B("Final runs on IN625"),
], size=15, color=WHITE)
s.notes_slide.notes_text_frame.text = "Erratum 18 (setup doc 25.1); all-H13 (sec. 23.1); r_b test (sec. 23.21: width -1.7 %, depth -26 %)."

prs.save(OUT)
print("wrote", OUT, f"({N[0]} slides)")
