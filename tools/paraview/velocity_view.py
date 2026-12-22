# ParaView (6.x) script: melt-pool velocity field of an Ou 7b Phase 3 case.
#
# In the ParaView GUI:  View > Python Shell > Run Script  (or File > Load State, pick this .py)
# In batch (renders PNGs next to the case):  pvbatch.exe velocity_view.py --save [--case=PATH] [--t=2]
#
# Builds, at one write time (default 2.0 s):
#   metal surface      alpha.metal = 0.5 isosurface, coloured by T, semi-transparent
#   liquid pool        cells with alpha.metal > 0.5 and T >= liquidus (wireframe outline)
#   velocity arrows    on the liquid cells, length and colour = |U| (m/s)
#   streamlines        traced through the METAL ONLY (gas cut away first), seeded in the pool, tubes coloured by |U|
#   arc axis           vertical black line at x = arc_x0 + U_S t, y = 0
# Units: metres, m/s, K. Edit CASE / T_WRITE / TL below to switch case (e.g. the field-off run) or time.
import sys, os
from paraview.simple import *

WSL = r"\\wsl.localhost\Ubuntu-22.04\home\sabbirdipto\thesis\cases\ou-steel"
CASE = os.path.join(WSL, "ou7b-cloud-p3-exaca-Bz50mT", "case.foam")      # field ON (H13, Bz +50 mT)
# CASE = os.path.join(WSL, "ou7b-H13enh-eta0p77-rb2-p3-exaca", "case.foam")  # field OFF
T_WRITE = 2.0
TL, TS = 1725.0, 1585.0            # H13 liquidus / solidus (IN625: 1623.15 / 1563.15)
ARC_X0, US = -0.005, 0.0083        # caseParameters arc_x0_m, travel_speed_m_s

if "CASE_OVERRIDE" in globals():     # set by velocity_view_off.py (GUI Run Script cannot pass arguments)
    CASE = CASE_OVERRIDE
for a in sys.argv[1:]:
    if a.startswith("--case="): CASE = a.split("=", 1)[1]
    if a.startswith("--t="): T_WRITE = float(a.split("=", 1)[1])
SAVE = "--save" in sys.argv
XA = ARC_X0 + US * T_WRITE


def preset(lut, *names):
    for n in names:
        try:
            lut.ApplyPreset(n, True); return
        except RuntimeError:
            pass
label = os.path.basename(os.path.dirname(CASE))

# ---------------------------------------------------------------- reader at the chosen write
rd = OpenFOAMReader(registrationName=label, FileName=CASE)
rd.MeshRegions = ["internalMesh"]
rd.CellArrays = ["U", "T", "alpha.metal"]
rd.UpdatePipelineInformation()
scene = GetAnimationScene(); scene.UpdateAnimationUsingDataTimeSteps(); scene.AnimationTime = T_WRITE

view = GetActiveViewOrCreate("RenderView")
view.ViewSize = [1600, 900]
view.Background = [1, 1, 1]
try:
    view.UseColorPaletteForBackground = 0
except AttributeError:
    pass
view.OrientationAxesVisibility = 1

# region of interest: 22 mm behind to 6 mm ahead of the arc, |y| < 7 mm, z -4.5 .. +5 mm (cuts the far plate)
roi = ExtractCellsByRegion(registrationName="pool region", Input=rd)
roi.IntersectWith = "Box"
roi.IntersectWith.Position = [XA - 0.022, -0.007, -0.0045]
roi.IntersectWith.Length = [0.028, 0.014, 0.0095]
roi.Extractintersected = 1
pts = CellDatatoPointData(registrationName="point data", Input=roi)

# ---------------------------------------------------------------- metal surface coloured by T
surf = Contour(registrationName="metal surface (alpha 0.5)", Input=pts)
surf.ContourBy = ["POINTS", "alpha.metal"]; surf.Isosurfaces = [0.5]
surf.ComputeScalars = 1
surf.PointMergeMethod = "Uniform Binning"
sd = Show(surf, view)
ColorBy(sd, ("POINTS", "T"))
tlut = GetColorTransferFunction("T"); preset(tlut, "Inferno", "Inferno (matplotlib)"); tlut.AutomaticRescaleRangeMode = "Never"; tlut.RescaleTransferFunction(300.0, 2100.0)
sd.Opacity = 0.3
sd.SetScalarBarVisibility(view, True)
tbar = GetScalarBar(tlut, view); tbar.Title = "T (K)"; tbar.ComponentTitle = ""; tbar.WindowLocation = "Any Location"
tbar.Position = [0.90, 0.08]; tbar.ScalarBarLength = 0.35; tbar.TitleColor = tbar.LabelColor = [0, 0, 0]
tbar.RangeLabelFormat = "{:.0f}"

# ---------------------------------------------------------------- liquid pool (cells)
metal = Threshold(registrationName="metal cells", Input=roi)
metal.Scalars = ["CELLS", "alpha.metal"]; metal.LowerThreshold = 0.5; metal.UpperThreshold = 1.0
liq = Threshold(registrationName="liquid pool (T >= liquidus)", Input=metal)
liq.Scalars = ["CELLS", "T"]; liq.LowerThreshold = TL; liq.UpperThreshold = 1.0e5
# liquidus isosurface inside the metal = the pool boundary (translucent blue)
mpts = CellDatatoPointData(registrationName="metal point data", Input=metal)
liqs = Contour(registrationName="liquidus isosurface", Input=mpts)
liqs.ContourBy = ["POINTS", "T"]; liqs.Isosurfaces = [TL]
ld = Show(liqs, view); ld.ColorArrayName = ["POINTS", ""]
ld.AmbientColor = ld.DiffuseColor = [0.35, 0.6, 1.0]; ld.Opacity = 0.25

# ---------------------------------------------------------------- arrows on the liquid cells
cc = CellCenters(registrationName="pool cell centres", Input=liq); cc.VertexCells = 1
gl = Glyph(registrationName="velocity arrows", Input=cc, GlyphType="Arrow")
gl.OrientationArray = ["POINTS", "U"]; gl.ScaleArray = ["POINTS", "U"]
gl.ScaleFactor = 0.004            # 0.25 m/s -> 1 mm arrow
gl.GlyphMode = "All Points"
gd = Show(gl, view)
ColorBy(gd, ("POINTS", "U", "Magnitude"))
ulut = GetColorTransferFunction("U"); preset(ulut, "Viridis", "Viridis (matplotlib)"); ulut.AutomaticRescaleRangeMode = "Never"; ulut.RescaleTransferFunction(0.0, 0.25)
gd.SetScalarBarVisibility(view, True)
ubar = GetScalarBar(ulut, view); ubar.Title = "|U| (m/s)"; ubar.ComponentTitle = ""; ubar.WindowLocation = "Any Location"
ubar.Position = [0.90, 0.55]; ubar.ScalarBarLength = 0.35; ubar.TitleColor = ubar.LabelColor = [0, 0, 0]
ubar.RangeLabelFormat = "{:.2f}"

# ---------------------------------------------------------------- streamlines through the metal only
st = StreamTracer(registrationName="streamlines (metal only)", Input=mpts, SeedType="Point Cloud")
st.Vectors = ["POINTS", "U"]
st.SeedType.Center = [XA - 0.0025, 0.0, -0.0004]
st.SeedType.Radius = 0.0028
st.SeedType.NumberOfPoints = 250
st.IntegrationDirection = "BOTH"
st.MaximumStreamlineLength = 0.06
tb = Tube(registrationName="streamline tubes", Input=st); tb.Radius = 0.00004
sdt = Show(tb, view); ColorBy(sdt, ("POINTS", "U", "Magnitude")); sdt.SetScalarBarVisibility(view, True)
Hide(tb, view)                    # off by default: toggle the eye icon (arrows OR streamlines reads best)

# ---------------------------------------------------------------- arc axis
arc = Line(registrationName="arc axis", Point1=[XA, 0.0, 0.0065], Point2=[XA, 0.0, 0.0])
ad = Show(arc, view); ad.LineWidth = 3.0; ad.AmbientColor = ad.DiffuseColor = [0, 0, 0]; ad.ColorArrayName = ["POINTS", ""]

txt = Text(registrationName="label", Text=f"{label}   t = {T_WRITE:g} s   arc x = {XA*1e3:.1f} mm   travel +x")
td = Show(txt, view); td.FontSize = 14; td.Color = [0, 0, 0]; td.WindowLocation = "Upper Left Corner"

# ---------------------------------------------------------------- cameras
cx = XA - 0.004


def cam_iso():
    view.CameraPosition = [cx - 0.010, -0.015, 0.012]; view.CameraFocalPoint = [cx, 0.0, -0.0005]
    view.CameraViewUp = [0.0, 0.0, 1.0]; view.CameraParallelProjection = 0; view.CameraViewAngle = 30


def cam_top():
    view.CameraPosition = [cx, 0.0, 0.05]; view.CameraFocalPoint = [cx, 0.0, 0.0]
    view.CameraViewUp = [1.0, 0.0, 0.0]; view.CameraParallelProjection = 1; view.CameraParallelScale = 0.0065
    view.CameraViewUp = [0.0, 1.0, 0.0]


# fixed colour ranges (same in every case, so field on / off compare directly): re-applied after every
# ColorBy, which rescales to the data
for _lut, _lo, _hi in ((ulut, 0.0, 0.25), (tlut, 300.0, 2100.0)):
    _lut.AutomaticRescaleRangeMode = "Never"; _lut.RescaleTransferFunction(_lo, _hi)
    GetOpacityTransferFunction("U" if _lut is ulut else "T").RescaleTransferFunction(_lo, _hi)
Render(view)          # the first render resets the camera: set ours after it
cam_iso()
Render(view)

if SAVE:
    out = os.path.dirname(CASE)
    stem = os.path.join(out, f"pv-velocity-t{T_WRITE:g}")
    SaveScreenshot(stem + "-iso-arrows.png", view, ImageResolution=[1600, 900])
    cam_top(); SaveScreenshot(stem + "-top-arrows.png", view, ImageResolution=[1600, 900])
    Hide(gl, view); Show(tb, view); sdt.SetScalarBarVisibility(view, True); sd.Opacity = 0.12; cam_iso(); SaveScreenshot(stem + "-iso-streamlines.png", view, ImageResolution=[1600, 900])
    cam_top(); SaveScreenshot(stem + "-top-streamlines.png", view, ImageResolution=[1600, 900])
    print("saved", stem + "-*.png")
