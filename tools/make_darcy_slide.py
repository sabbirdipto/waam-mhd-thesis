#!/usr/bin/env python3
"""One-slide deck: how the Darcy (Carman-Kozeny) mushy-zone constant was obtained.

    python3 tools/make_darcy_slide.py   ->  docs/report/progress-2026-12/darcy-constant-slide.pptx

Sources: Ou et al. 2021 sec. 2.1 (C = 1.6e11 N s m^-4, B = 1e-10; Carman-Kozeny equation cited to their
ref. [23], Voller & Prakash 1987); Ou 2018 Table 1 (H13 enhanced viscosity 0.105 Pa s, molecular 5.7e-3);
production case constant/transportProperties (darcy_A 1.6e11, d = 10.9 um comment); solver default 1e6
(createFields.H). Chart: the damping coefficient C (1 - f_l)^2 / (f_l^3 + B) across the mushy range
1585-1725 K, f_l linear in T (Ou 2021), native editable chart with a log10 value axis.
"""
import math, os
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION, XL_AXIS_CROSSES
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs/report/progress-2026-12/darcy-constant-slide.pptx")
HEAD, BODY = "Cambria", "Calibri"
INK, MUTED, TINT, GRID = RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x59, 0x59, 0x59), RGBColor(0xEE, 0xF2, 0xF6), RGBColor(0xD9, 0xD9, 0xD9)
OURS = RGBColor(0x00, 0x70, 0xC0)

C, B_REG, TS, TL = 1.6e11, 1e-10, 1585.0, 1725.0
MU_ENH, MU_MOL = 0.105, 5.7e-3
d_enh = math.sqrt(180 * MU_ENH / C) * 1e6          # 10.9 um
d_mol = math.sqrt(180 * MU_MOL / C) * 1e6          # 2.5 um
d_def = math.sqrt(180 * MU_ENH / 1e6) * 1e3        # 4.3 mm at the solver default

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
s = prs.slides.add_slide(prs.slide_layouts[6])


def tb(x, y, w, h, paras, size=15, color=INK, font=BODY, bold=False, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, after=6):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.space_after = Pt(after)
        bullet = isinstance(para, tuple) and para[0] == "BULLET"
        runs = para[1] if bullet else para
        if isinstance(runs, str):
            runs = [(runs, {})]
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.25)))); pPr.set("indent", str(-Emu(Inches(0.25))))
            etree.SubElement(pPr, qn("a:buChar")).set("char", "•")
        for text, o in runs:
            r = p.add_run(); r.text = text
            f = r.font; f.name = o.get("font", font); f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False); f.color.rgb = o.get("color", color)
    return box


def card(x, y, w, h):
    r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.fill.solid(); r.fill.fore_color.rgb = TINT; r.line.fill.background(); r.adjustments[0] = 0.06; r.shadow.inherit = False


def B(*runs):
    return ("BULLET", [(r, {}) if isinstance(r, str) else r for r in runs])


tb(0.6, 0.35, 12.1, 0.85, ["Darcy constant for the mushy zone"], size=32, font=HEAD, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# equation
card(0.6, 1.35, 7.2, 1.0)
tb(0.85, 1.35, 6.8, 1.0, ["S = − C · (1 − f_l)² / (f_l³ + B) · u"], size=26, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
tb(0.6, 2.5, 7.3, 1.45, [
    B("Momentum sink that stops flow as the metal solidifies (mush treated as a porous medium)"),
    B("f_l = liquid fraction, linear from 0 at 1585 K (solidus) to 1 at 1725 K (liquidus)"),
    B("B = 10⁻¹⁰ only prevents division by zero; u = velocity"),
], size=14)

# how C was obtained
tb(0.6, 4.0, 7.3, 0.4, ["How C was obtained"], size=17, bold=True)
tb(0.6, 4.4, 7.3, 1.95, [
    B(("Value adopted from Ou et al. (2021): ", {"bold": True}), ("C = 1.6 × 10¹¹ N s m⁻⁴. Ou (2018) gives no value.", {})),
    B(("Checked with Carman–Kozeny: ", {"bold": True}), ("C = 180 μ / d², with d the spacing of the solid network", {})),
    B(f"With H13's enhanced viscosity μ = 0.105 Pa s (Ou 2018): d = √(180 μ / C) = {d_enh:.1f} µm, of the order of a dendrite arm spacing"),
    B(f"The solver default, 10⁶, would give d = {d_def:.1f} mm: larger than a mesh cell, almost no resistance"),
], size=14)

# chart: damping across the mushy range (native, log axis)
cd = XyChartData(); ser = cd.add_series("Damping coefficient")
for k in range(0, 28):          # to 1720 K: the liquidus value is 0, which a log axis cannot show
    T = TS + 5 * k
    f = (T - TS) / (TL - TS)
    ser.add_data_point(T, C * (1 - f) ** 2 / (f ** 3 + B_REG))
gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(8.1), Inches(1.3), Inches(4.6), Inches(4.45), cd)
ch = gf.chart
ch.has_legend = False
ch.font.name, ch.font.size, ch.font.color.rgb = BODY, Pt(11), INK
sr = ch.plots[0].series[0]
sr.smooth = False; sr.marker.style = XL_MARKER_STYLE.NONE
sr.format.line.color.rgb = OURS; sr.format.line.width = Pt(2)
xa, ya = ch.category_axis, ch.value_axis
xa.minimum_scale, xa.maximum_scale, xa.major_unit = 1580, 1730, 30
ya.minimum_scale, ya.maximum_scale = 1e8, 1e22
ya.tick_labels.number_format, ya.tick_labels.number_format_is_linked = "0E+0", False
xa.tick_labels.number_format, xa.tick_labels.number_format_is_linked = "0", False
scal = ya._element.find(qn("c:scaling"))
lb = etree.Element(qn("c:logBase")); lb.set("val", "10"); scal.insert(0, lb)        # log10 value axis
for ax, title in ((xa, "Temperature (K)"), (ya, "C (1 − f_l)² / (f_l³ + B)  (N s m⁻⁴)")):
    ax.has_major_gridlines = True
    ax.major_gridlines.format.line.color.rgb = GRID; ax.major_gridlines.format.line.width = Pt(0.75)
    ax.format.line.color.rgb = MUTED
    ax.tick_labels.font.size = Pt(11)
    ax.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ax.has_title = True; ax.axis_title.text_frame.text = title
    r = ax.axis_title.text_frame.paragraphs[0].runs[0]; r.font.size, r.font.bold, r.font.name = Pt(12), False, BODY
xa.crosses = XL_AXIS_CROSSES.MINIMUM
ya.crosses = XL_AXIS_CROSSES.MINIMUM
tb(8.1, 5.8, 4.6, 0.6, ["From 1.6 × 10²¹ at the solidus (C/B) to zero at the liquidus"], size=12, color=MUTED)

# references
card(0.6, 6.45, 12.1, 0.75)
tb(0.8, 6.5, 11.7, 0.65, [
    [("Equation: ", {"bold": True}), ("V.R. Voller, C. Prakash, A fixed grid numerical modelling methodology for convection-diffusion mushy region "
      "phase-change problems, Int. J. Heat Mass Transfer 30 (8) (1987) 1709–1719 (cited by Ou 2021 as ref. [23]). ", {}),
     ("Value: ", {"bold": True}), ("Ou et al. (2021), sec. 2.1.", {})],
], size=11, after=0, anchor=MSO_ANCHOR.MIDDLE)

s.notes_slide.notes_text_frame.text = (
    f"C = 1.6e11 N s m^-4 and B = 1e-10: Ou 2021 sec. 2.1 ('Carman-Kozeny equation [23]'). Ou 2018 states only that the "
    f"mushy-zone term follows Zhang et al. [31] and Mundra et al. [34], with no value. Back-calculated spacing: d = sqrt(180*mu/C): "
    f"enhanced mu 0.105 Pa s -> {d_enh:.1f} um; molecular mu 5.7e-3 -> {d_mol:.1f} um; solver default 1e6 -> {d_def*1e3:.0f} um. "
    "That Ou 2018 used the same C is an inference (same group, same H13 property source). The factor 180 is the Kozeny-Carman "
    "constant for flow through a packed bed. Production case: darcy_A 1.6e11 in constant/transportProperties. Our solver uses B = 1e-12 (DarcyConstantsmall) instead of Ou 1e-10; both only prevent division by zero at f_l = 0.")
prs.save(OUT)
print("wrote", OUT, f"d_enh {d_enh:.2f} um, d_mol {d_mol:.2f} um, d_default {d_def:.2f} mm")
