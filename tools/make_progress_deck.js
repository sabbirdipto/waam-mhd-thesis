// Progress report deck, Dec 2026: Gaussian heat source + Ou 2018 Fig. 7b comparison.
// Every number is copied from docs/report/progress-2026-12/REPORT-DATA.md; figures from its fig/.
//   NODE_PATH=<dir with pptxgenjs> node tools/make_progress_deck.js <apply_theme.js path>
// Output: docs/report/progress-2026-12/progress-report-2026-12.pptx
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);

const ROOT = path.resolve(__dirname, "..");
const PACK = path.join(ROOT, "docs/report/progress-2026-12");
const FIG = (f) => path.join(PACK, "fig", f);
const OUT = path.join(PACK, "progress-report-2026-12.pptx");

const THEME = {
  name: "WAAM progress",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "191919", lt1: "FFFFFF", dk2: "1F2A33", lt2: "EEF2F6",
    accent1: "257DE0", accent2: "F47230", accent3: "00B894", accent4: "F2A600",
    accent5: "6A4CE2", accent6: "666666", hlink: "257DE0", folHlink: "6A4CE2",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "CFD model of GMAW-WAAM: Gaussian heat source and comparison with Ou et al. (2018)";
const C = pres.SchemeColor;
const W = 13.333;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.5, w: 11.7, h: 2.4, fontFace: THEME.headFontFace,
        fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.15, w: 11.7, h: 1.6, fontFace: THEME.bodyFontFace,
        fontSize: 20, color: C.background2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  slideNumber: { x: 12.1, y: 7.0, w: 0.6, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 10, color: C.accent6, align: "right" },
  objects: [
    { text: { text: "Ou 2018 Fig. 7b comparison  ·  progress report, December 2026",
        options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 10, color: C.accent6, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontFace: THEME.headFontFace,
        fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "DARK_CONTENT",
  background: { color: C.text2 },
  slideNumber: { x: 12.1, y: 7.0, w: 0.6, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 10, color: C.background2, align: "right" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontFace: THEME.headFontFace,
        fontSize: 32, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
});

// ------------------------------------------------------------------ helpers
const bullets = (items, size = 16, color = C.text1) =>
  items.map((t, i) => ({ text: t, options: { bullet: { indent: 18 }, fontSize: size, color, breakLine: i < items.length - 1, paraSpaceAfter: 10 } }));
function card(slide, name, x, y, w, h, fill = C.background2) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: name });
}
function img(slide, f, x, y, w, ratio, name) {
  slide.addImage({ path: FIG(f), x, y, w, h: w / ratio, objectName: name, altText: name });
}
function numRow(slide, n, x, y, head, body) {
  slide.addShape(pres.shapes.OVAL, { x, y: y + 0.02, w: 0.5, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `step ${n}` });
  slide.addText(String(n), { x, y: y + 0.02, w: 0.5, h: 0.5, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, margin: 0, isTextBox: true });
  slide.addText([{ text: head, options: { bold: true, fontSize: 17, color: C.text1, breakLine: true } },
                 { text: body, options: { fontSize: 15, color: C.text1 } }],
                { x: x + 0.75, y, w: 6.3, h: 1.05, valign: "top", margin: 0, isTextBox: true });
}

// ------------------------------------------------------------------ 1 title
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
s.addText("CFD model of GMAW-WAAM: Gaussian heat source and comparison with Ou et al. (2018)", { placeholder: "title" });
s.addText([{ text: "Ou 2018 Fig. 7b condition: 200 A, 22 V, travel 8.3 mm/s, H13 wire, η = 0.77", options: { breakLine: true } },
           { text: "Progress report, December 2026", options: { fontSize: 16 } }], { placeholder: "body" });
s.addNotes("Scope: the heat-source change (Goldak to Ou surface Gaussian) and the comparison of the H13 production run with Ou 2018 Fig. 7b. Source: REPORT-DATA.md sec. 1.");

// ------------------------------------------------------------------ 2 why Goldak was replaced
pres.addSection({ title: "Heat source" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Heat source" });
s.addText("Why the Goldak heat source was replaced", { placeholder: "title" });
s.addText(bullets([
  "Four coupled shape parameters (a_f, a_r, b, c), none published for this arc",
  "The depth semi-axis c alone decides whether a liquid pool forms",
  "The prefactor holds a_f·b·c, so changing the depth also changes the surface intensity",
  "One cross-section cannot identify the semi-axes",
]), { x: 0.6, y: 1.5, w: 6.6, h: 3.8, valign: "top", margin: 0, isTextBox: true });
card(s, "C1 result card", 7.75, 1.5, 4.95, 3.8);
s.addText("+27 %", { x: 8.05, y: 1.7, w: 4.4, h: 1.2, fontFace: THEME.headFontFace, fontSize: 60, bold: true, color: C.accent2, margin: 0, isTextBox: true });
s.addText("melted width at the plate surface, from changing only c (4.0 → 1.6 mm), same 1113.7 W (C1 test, Al-5Mg)",
  { x: 8.05, y: 2.95, w: 4.4, h: 1.0, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
s.addText("The pool went from intermittent and mostly mushy to present at every write; plate underside about 35 K cooler.",
  { x: 8.05, y: 4.05, w: 4.4, h: 1.0, fontSize: 14, color: C.accent6, valign: "top", margin: 0, isTextBox: true });
s.addText("Goldak, front quadrant (Zhao 2021 Eq. 27):  q_f = 6√3 f_f ηUI / (a_f b c π√π) · exp(−3x²/a_f² − 3y²/b² − 3z²/c²)",
  { x: 0.6, y: 5.75, w: 12.1, h: 0.5, fontSize: 14, italic: true, color: C.accent6, margin: 0, isTextBox: true });
s.addNotes("Sources: docs/analysis/C1-goldak-depth-c1p6.md (C1 vs G1, only goldak_c_m changed); goldak-parameters-literature.md sec. 5 (coupling; Monash 2024 on cross-section identifiability). REPORT-DATA.md sec. 2.");

// ------------------------------------------------------------------ 3 Ou surface Gaussian
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Heat source" });
s.addText("The Ou surface Gaussian: one parameter", { placeholder: "title" });
card(s, "formula card", 0.6, 1.4, 12.1, 0.95);
s.addText("J_h = (I·U·η − H_d) / (2π r_b²) · exp(−(x² + y²) / 2r_b²)      [W/m², applied at the free surface]",
  { x: 0.85, y: 1.4, w: 11.6, h: 0.95, fontFace: THEME.headFontFace, fontSize: 24, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
s.addText(bullets([
  "One parameter: r_b = 2.0 mm (unpublished by Ou; not tuned)",
  "Applied by projected area: a droplet receives πR², not 4πR²",
  "The same r_b sets arc pressure (σ_p = r_b) and current spread (σ_j = √2·r_b)",
  "r_b = b/√6 = 1.633 mm reproduces Goldak's lateral spread",
], 15), { x: 0.6, y: 2.75, w: 4.5, h: 3.9, valign: "top", margin: 0, isTextBox: true });
img(s, "fig1_heat_source.png", 5.35, 2.75, 7.35, 2.285, "Goldak vs Gaussian flux figure");
s.addText("Same arc power (1739.8 W). Illustrative: Goldak was never run on the 7b condition.",
  { x: 5.35, y: 6.05, w: 7.35, h: 0.35, fontSize: 11, color: C.accent6, margin: 0, isTextBox: true });
s.addNotes("Formula from the solver header updateArcSource.H (Ou 2018 Eq. 4 / Ou 2021 Eq. 6). Projected-area weight max(-dalpha/dz,0): docs/references/ou-tables-reference.md heat-source note. r_b = b/sqrt(6): caseA-ou-swap-al.md. REPORT-DATA.md sec. 3.");

// ------------------------------------------------------------------ 4 energy split
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Heat source" });
s.addText("Energy split for the 7b condition", { placeholder: "title" });
const boxes = [
  ["η·U·I", "3388 W", "0.77 × 22 V × 200 A", C.text1],
  ["Droplets, H_d", "1648.2 W", "wire melted and superheated to 2673 K", C.accent2],
  ["Arc surface flux", "1739.8 W", "Gaussian J_h, r_b = 2.0 mm", C.accent1],
];
boxes.forEach(([h, v, sub, col], i) => {
  const x = 0.6 + i * 4.25;
  card(s, `energy card ${i + 1}`, x, 1.55, 3.6, 2.2);
  s.addText(h, { x: x + 0.3, y: 1.7, w: 3.0, h: 0.45, fontSize: 17, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addText(v, { x: x + 0.3, y: 2.15, w: 3.1, h: 0.9, fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: col, margin: 0, isTextBox: true });
  s.addText(sub, { x: x + 0.3, y: 3.07, w: 3.1, h: 0.6, fontSize: 14, color: C.accent6, margin: 0, isTextBox: true });
});
s.addText("=", { x: 4.2, y: 2.2, w: 0.65, h: 0.8, align: "center", fontSize: 36, bold: true, color: C.text1, margin: 0, isTextBox: true });
s.addText("+", { x: 8.45, y: 2.2, w: 0.65, h: 0.8, align: "center", fontSize: 36, bold: true, color: C.text1, margin: 0, isTextBox: true });
const fD = 1648.209 / 3388.0, barW = 12.1;
s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 4.25, w: barW * fD - 0.02, h: 0.55, fill: { color: C.accent2 }, line: { color: C.accent2 }, objectName: "bar droplets" });
s.addShape(pres.shapes.RECTANGLE, { x: 0.6 + barW * fD + 0.02, y: 4.25, w: barW * (1 - fD) - 0.02, h: 0.55, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "bar arc" });
s.addText("droplets 48.6 %", { x: 0.75, y: 4.25, w: 4, h: 0.55, fontSize: 14, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
s.addText("arc surface flux 51.4 %", { x: 0.6 + barW * fD + 0.17, y: 4.25, w: 4, h: 0.55, fontSize: 14, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
s.addText(bullets([
  "H_d is computed by the solver from the droplets it injects (∫cp dT + latent heat), so arc + droplets = η·U·I by construction",
  "Droplets: radius 0.873 mm, impact 0.575 m/s (Kim & Basu); T_d = 2673 K fixed (Yang & DebRoy 1999)",
], 15), { x: 0.6, y: 5.15, w: 12.1, h: 1.5, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Production constant/caseParameters: arc_power_W 1739.791 (= I*U*eta - Hd), arc_Hd_W 1648.209. Shares: 1648.209/3388 = 48.6 %, 1739.791/3388 = 51.4 %. REPORT-DATA.md sec. 4.");

// ------------------------------------------------------------------ 5 how measured
pres.addSection({ title: "Ou comparison" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ou comparison" });
s.addText("How the comparison is measured", { placeholder: "title" });
numRow(s, 1, 0.6, 1.5, "Target", "the Ou 2018 Fig. 7b macrograph (the experiment)");
numRow(s, 2, 0.6, 2.75, "Benchmark", "Ou's own computed section; its error on each metric is the bar to beat");
numRow(s, 3, 0.6, 4.0, "Plane", "bead midpoint x = 10 mm (planes 9.25–10.75); each cell's peak temperature; fused boundary 1585 K (H13 solidus)");
numRow(s, 4, 0.6, 5.25, "Width", "bead width at the plate surface; penetration and d/w judged on both sides (overshoot counts)");
s.addShape(pres.shapes.RECTANGLE, { x: 8.0, y: 1.5, w: 4.7, h: 4.9, fill: { color: C.background2 }, line: { color: C.accent6, width: 1, dashType: "dash" }, objectName: "macrograph slot" });
s.addText("Paste Ou 2018 Fig. 7b macrograph here (kept out of the repo: copyright)", { x: 8.3, y: 3.4, w: 4.1, h: 1.1, align: "center", valign: "middle", fontSize: 14, color: C.accent6, margin: 0, isTextBox: true });
s.addNotes("Setup doc secs. 23.6 (bars = Ou's computed-section error), 23.9 (envelopes), 23.16 (midpoint plane), 23.26-23.28 (solidus penetration, surface width, two-sided). REPORT-DATA.md sec. 5.");

// ------------------------------------------------------------------ 6 comparison table
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ou comparison" });
s.addText("Ou comparison: 3 of 5 within Ou's error", { placeholder: "title" });
s.addText("Production run, bead midpoint x = 10 mm, t = 3.614 s. Bar = Ou's computed section vs the macrograph.",
  { x: 0.6, y: 1.25, w: 12.1, h: 0.4, fontSize: 14, color: C.accent6, margin: 0, isTextBox: true });
const hdr = (t, col = C.text1) => ({ text: t, options: { bold: true, color: col, fill: { color: C.background2 } } });
const miss = (t) => ({ text: t, options: { bold: true } });
const rows = [
  [hdr("Metric"), hdr("Macrograph"), hdr("Ou computed"), hdr("Ou error (bar)"), hdr("Ours", C.accent1), hdr("Our error", C.accent1)],
  ["Bead width at plate surface (mm)", "7.42 ± 0.10", "7.66", "+3.2 %", miss("8.255"), miss("+11.3 %")],
  ["Penetration at 1585 K (mm)", "2.80 (lower bound)", "3.12", "+11.4 %", miss("3.237"), miss("+15.6 %")],
  ["Crown height (mm)", "2.76 ± 0.05", "2.69", "−2.5 %", "2.810", "+1.8 %"],
  ["Deposit area above plate (mm²)", "13.43", "15.30", "+13.9 %", "13.368", "−0.5 %"],
  ["d/w (penetration / surface width)", "0.3774", "0.4073", "+7.9 %", "0.392", "+3.9 %"],
];
s.addTable(rows, { x: 0.6, y: 1.85, w: 12.1, colW: [3.5, 2.05, 1.5, 1.7, 1.55, 1.8], fontFace: THEME.bodyFontFace, fontSize: 15,
  color: C.text1, border: { type: "solid", pt: 0.75, color: "D9D9D9" }, rowH: 0.52, valign: "middle", margin: [0, 6, 0, 6] });
card(s, "outcome card", 0.6, 5.35, 12.1, 1.15);
s.addText([{ text: "Width and penetration are outside Ou's error (2 documented misses, in bold). ", options: { bold: true } },
           { text: "Supervisor (21 Dec 2026): satisfactory to proceed to Phase 3." }],
  { x: 0.85, y: 5.35, w: 11.6, h: 1.15, fontSize: 16, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
s.addNotes("Setup doc sec. 23.28 table and sec. 23.6 bars (re-derived 2026-12-13); photo values re-measured on the native PDF image (sec. 25, 25.1). d/w ours = 3.237/8.255. Do not call this 'validated'. REPORT-DATA.md sec. 6.");

// ------------------------------------------------------------------ 7 cross-section
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ou comparison" });
s.addText("Bead shape above and below the plate", { placeholder: "title" });
img(s, "fig2_section_midpoint.png", 0.6, 1.45, 8.3, 2.158, "midpoint cross-section figure");
s.addText("x = 10 mm, t = 3.614 s. Blue: ours (solid 1585 K fused boundary, dashed 1725 K). Circles: macrograph. Squares: Ou computed.",
  { x: 0.6, y: 5.4, w: 8.3, h: 0.6, fontSize: 11, color: C.accent6, margin: 0, isTextBox: true });
s.addText(bullets([
  "Bead 0.75–1.25 mm above the plate: within 1 % of the photo (Ou computed: +15–25 %)",
  "The extra surface width is a spread foot in the bottom 0.5 mm of the bead",
  "Below the plate ours is a full bowl; the photo shows a wide dish over a narrow finger",
], 15), { x: 9.25, y: 1.5, w: 3.45, h: 4.9, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Figure: tools/report_figs_progress.py fig2 (envelope T over 83 writes, planes 9.25-10.75 averaged; markers from setup doc sec. 25.2). REPORT-DATA.md secs. 6-7.");

// ------------------------------------------------------------------ 8 width at every height
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ou comparison" });
s.addText("Width at every height", { placeholder: "title" });
img(s, "fig3_width_vs_height.png", 0.6, 1.4, 6.1, 1.23, "width vs height figure");
s.addText("Bead width at four planes (mm)", { x: 7.1, y: 1.45, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true });
const r2 = [
  [hdr("Plane"), hdr("Photo"), hdr("Ou"), hdr("Ours", C.accent1)],
  ["0.75 mm above", "6.17", "7.09 (+14.9 %)", "6.209 (+0.6 %)"],
  ["0.25 mm above", "7.03", "7.46 (+6.1 %)", "7.573 (+7.7 %)"],
  ["plate surface", "7.42", "7.66 (+3.2 %)", miss("8.255 (+11.3 %)")],
  ["0.25 mm below, 1585 K", "7.10", "7.33 (+3.2 %)", "7.801 (+9.9 %)"],
];
s.addTable(r2, { x: 7.1, y: 1.95, w: 5.6, colW: [1.7, 0.7, 1.55, 1.65], fontFace: THEME.bodyFontFace, fontSize: 13,
  color: C.text1, border: { type: "solid", pt: 0.75, color: "D9D9D9" }, rowH: 0.5, valign: "middle", margin: [0, 5, 0, 5] });
s.addText(bullets([
  "Above the plate ours follows the photo; Ou's computed bead is too wide",
  "0.75–1.25 mm below the plate both are fuller than the photo: Ou +36 to +44 %, ours +55 to +81 %",
  "The surface value is extrapolated across one 0.5 mm cell, so it is mesh-sensitive",
], 14), { x: 7.1, y: 4.7, w: 5.6, h: 2.0, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Setup doc sec. 25 (four-plane table) and 25.2 (full profile; photo below z = -2 mm hidden by the scale-bar inset). REPORT-DATA.md secs. 6-7.");

// ------------------------------------------------------------------ 9 penetration growth
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Ou comparison" });
s.addText("Penetration keeps growing along the track", { placeholder: "title" });
card(s, "stat 2.0 s", 0.6, 1.45, 2.3, 1.55);
s.addText([{ text: "2.59 mm", options: { fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: C.accent1, breakLine: true } },
           { text: "2.0 s, x = 2.75–3.75", options: { fontSize: 13, color: C.text1 } }],
  { x: 0.75, y: 1.5, w: 2.05, h: 1.45, valign: "middle", margin: 0, isTextBox: true });
card(s, "stat 3.614 s", 3.15, 1.45, 2.3, 1.55);
s.addText([{ text: "3.24 mm", options: { fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: C.accent1, breakLine: true } },
           { text: "3.614 s, midpoint", options: { fontSize: 13, color: C.text1 } }],
  { x: 3.3, y: 1.5, w: 2.05, h: 1.45, valign: "middle", margin: 0, isTextBox: true });
s.addText(bullets([
  "The 60 × 30 × 4 mm model plate loses almost no heat: 84 J of 12,228 J",
  "Heat builds up behind the arc; the experiment's plate was 250 × 150 × 4 mm",
  "Width is settled by 2.0 s (8.25 → 8.26 mm); depth is not",
], 15), { x: 0.6, y: 3.35, w: 4.85, h: 3.3, valign: "top", margin: 0, isTextBox: true });
img(s, "fig4_penetration_along_bead.png", 5.75, 1.45, 6.95, 1.756, "penetration along the bead figure");
s.addNotes("results/ou7b-H13enh-prod.protocol.t2p0.txt and .t3p614.txt (1585 K depth envelope per plane); heat-sink audit setup doc sec. 23.13; plate sizes Erratum 11. REPORT-DATA.md sec. 8.");

// ------------------------------------------------------------------ 10 limitations and next
pres.addSection({ title: "Outlook" });
s = pres.addSlide({ masterName: "DARK_CONTENT", sectionTitle: "Outlook" });
s.addText("Limitations and next steps", { placeholder: "title" });
s.addText("Limitations of this comparison", { x: 0.6, y: 1.45, w: 6.0, h: 0.5, fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true });
s.addText(bullets([
  "The photo's depth, 2.80 mm, is a lower bound: its field of view ends there",
  "The model is all-H13; the real plate is AISI 1040 (melts from ~1745 K)",
  "r_b is unpublished and cannot fix both: r_b 2.0 → 3.0 moves width −1.7 %, depth −26 %",
  "Measurement rules were fixed in dated steps, some after results were seen",
], 15, C.background1), { x: 0.6, y: 2.1, w: 6.0, h: 4.4, valign: "top", margin: 0, isTextBox: true });
s.addText("Next", { x: 7.3, y: 1.45, w: 5.4, h: 0.5, fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true });
s.addText(bullets([
  "Phase 3: welding current solved through the metal; axial field 50 mT on vs off (running)",
  "ExaCA: grain-structure input from the H13 pair, as a demonstration",
  "Final runs on IN625",
], 15, C.background1), { x: 7.3, y: 2.1, w: 5.4, h: 4.4, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Erratum 18 (setup doc sec. 25.1); all-H13 decision sec. 23.1 / STATUS sec. 6; r_b test sec. 23.21; rule history secs. 23.24-23.28. REPORT-DATA.md secs. 9-10.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
