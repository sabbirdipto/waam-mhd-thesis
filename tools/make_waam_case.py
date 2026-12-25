#!/usr/bin/env python3
"""Build ONE runnable WAAM arc case by hand. Task A1.

WHY THIS EXISTS
    templates/modelP holds only a mesh and a controlDict, so no generated case
    can start and the Goldak arc source -- written, compiled and verified
    arithmetically -- has never actually fired. This builds a single concrete
    case so that can be tested, before any of it is generalised back into the
    template (task A2).

WHAT IT DOES NOT DO
    No @tokens@. Every value is a real number. Debugging the physics setup and
    the token substitution at the same time is how you end up unable to tell
    which one is broken.

DONOR
    cases/00-tutorials/Plate2D-mhd. Proven on this build: Gate B ran it 6906
    steps with MHD, melting, latent heat, Darcy damping, VOF and Marangoni all
    active, holding div(muH) at 1e-12. fvSchemes and fvSolution are COPIED
    UNCHANGED from it -- those are validated settings and re-deriving them
    would be inventing risk.

THE PATCH PROBLEM THIS SOLVES
    The donor is 2D with patches  lowerWall / atmosphere / rightWall /
    leftWall / frontAndBack, two of them 'empty'. The modelP mesh is a 3D half
    domain with  inlet / outlet / symmetry / walls. Copying the donor's field
    files onto the modelP mesh fails on every single field. Every boundaryField
    below is therefore written fresh against the modelP patch names.

USAGE
    python3 make_waam_case.py            # build
    python3 make_waam_case.py --force    # overwrite an existing case
"""
import os, re, shutil, sys
from pathlib import Path

# ============================================================ parameters
HOME   = Path.home()
DONOR  = HOME / "thesis/cases/00-tutorials/Plate2D-mhd"
MATS   = HOME / "thesis/materials/transportProperties"
CASE   = HOME / "thesis/cases/00-tutorials/waam-arc-01"

# --- arc, from caseMatrix.csv row R00-SPSL-paper --------------------------
ARC_I, ARC_U = 135.0, 16.0
ETA_TOTAL    = 0.85   # TOTAL arc efficiency. Zhu [32] states 0.60-0.85 for
                      # GMAW; Zhao Table 4 [29] picks 0.70, the BOTTOM of that
                      # band. MEASURED 2026-09-16: at 0.70 the fused substrate
                      # is 0.75-1.63 mm wide (pool_width.py, A2) and no cell
                      # ever reaches the liquidus, against the 8.2 mm bead
                      # Zhao reports. Closing that needs a 3.24x convection
                      # enhancement; Marangoni gives 1.5-2.5x. At 0.85 the
                      # conduction-only fusion zone is 4.58 mm and the needed
                      # factor is 1.79x -- ordinary.
                      # GMAW belongs at the top of the band: the electrode is
                      # consumed, so wire-melting energy is not lost to the
                      # process, it enters the workpiece as droplet enthalpy.
                      # 0.70 is a GTAW-like figure, where it is lost.
                      # It is NOT the Goldak coefficient.

# --- Goldak source power: eta_1 = eta - eta_2, Zhu [32] Eqs. 8 and 9 -------
# Zhao Eq. 27 calls eta "the arc efficiency for heating molten pool, excluding
# heating droplets ... described in detail in Ref. [32]" and then sets it to
# 0.7. But Ref. [32] defines eta as the TOTAL:
#     eta_1 = eta - eta_2                                              (Eq. 8)
#     eta_2 = 4*pi*r_d^3*rho*[Cs(Ts-T0)+Cl(Td-Tl)+h_sl]*f_d / (3*U*I)  (Eq. 9)
# "eta_1 is the arc efficiency for heating the molten pool. The TOTAL arc
#  efficiency eta ranges from 0.60 to 0.85 for GMAW process"
# "eta_2 represents the percentage of arc heat absorbed by the droplets"
#
# Using 0.7 as eta_1 double-counts: the droplets ALREADY carry their enthalpy
# in as mass at 1506 K, so the workpiece received 1512 + 722 = 2234 W against
# U*I = 2160 W. 103%. Impossible, and it is why A1' reached a 3.25 mm pool in
# a 4 mm plate with 'bottom' at 810 K against an 815 K solidus, where Zhao
# reports ~1 mm penetration.
#
# eta_2 is BOOKKEEPING, not an input. It records what the arc had to spend to
# turn wire at T0 = 300 K into a 1506 K droplet. The reference is the WIRE, so
# a hotter substrate does not change it; what slows as the plate heats is
# conduction OUT of the pool, which the solution already captures.
#
# H_d IS THE SOLVER'S OWN ENTHALPY INTEGRAL, ON BOTH PATHS (2026-12-06):
#     H_d = rho * Vdot * [ int_TRef^Td poly_cp dT + LatentHeat ]
# read from the materials file the case uses (see _metal_props below). Until
# then the Goldak path used Zhu Eq. 9 with hand constants,
#     1050*(815-300) + 1180*(1506-906) + 3.58e5 = 1.6068 MJ/kg  ->  722 W,
# which has NO sensible heat across the 815-906 K freezing range (104.5 kJ/kg).
# The droplets the solver injects carry 1.6958 MJ/kg -> 762 W, so every Goldak
# case to date subtracted 40 W too little: the workpiece received
# 1113.7 + 762.3 = 1876 W = 0.8685*U*I, not 0.85. Two enthalpy calculations in
# one generator was the trap; there is now one.
AF, AR, BB, CC    = 0.003, 0.006, 0.004, 0.004
TRAVEL            = 0.02                 # m/s  = 120 cm/min

# --- which arc heat source ------------------------------------------------
# "goldak"  Zhao Eq. 27 volumetric double ellipsoid: AF, AR, BB, CC above,
#           power eta_1*U*I with eta_1 = ETA_TOTAL - eta_2 (Zhu Eqs. 8-9).
# "ou"      Ou 2018 Eq. 4 / Ou 2021 Eq. 6 surface Gaussian:
#               Jh = (I*U*eta - Hd)/(2*pi*rb^2) * exp(-r^2/(2*rb^2))
#           one shape parameter, ARC_RB, and NO depth distribution -- C1-c1p6
#           showed the Goldak depth c alone decides whether a liquid pool
#           exists. Hd is the droplet enthalpy rate (P_DROP below).
# The solver refuses a case with both sets of keys, so only one is written.
ARC_MODEL         = "goldak"
ARC_RB            = 1.633e-3  # m. Set 2026-12-06 for the Al-5Mg swap (case A),
                            # TWO anchors (docs/analysis/caseA-ou-swap-al.md):
                            # (1) energy-equivalent to Goldak's TRANSVERSE profile:
                            #     exp(-3y^2/b^2) = exp(-y^2/(2rb^2)) needs
                            #     rb = b/sqrt(6) = 4/2.449 = 1.633 mm, so the
                            #     lateral footprint is held and only the depth
                            #     distribution changes. b = 4 mm was ZHAO'S CHOICE,
                            #     not a measurement -- this anchor inherits it.
                            # (2) independent check: measured GMAW arc flux radii
                            #     at 100-200 A are ~1.5-3 mm; 1.633 is low but in.
                            # Goldak is asymmetric in x (af 3 / ar 6 mm, i.e.
                            # sigma 1.22 / 2.45 mm); Ou is circular. The swap
                            # removes the depth distribution AND symmetrises the
                            # footprint along travel.
                            # For the Ou STEEL validation rb is instead the one
                            # free parameter, fitted on Fig. 8c only.
ARC_ETA_OU        = None    # None -> ETA_TOTAL, the SAME total efficiency the
                            # Goldak path uses, so swapping the source cannot
                            # change the energy budget. 0.67 (Ou 2018, decided
                            # 2026-12-06) is for Ou's OWN steel conditions ONLY
                            # and must be set explicitly there: the generator
                            # refuses an OU_CONDITION case without it. Left at
                            # 0.67 on aluminium it silently halves the arc.

# --- mushy-zone Darcy damping: Carman-Kozeny, set 2026-12-06 -------------
# The solver's sink is  darcy_A*(1-fl)^2/(fl^3 + darcy_q)  (UEqn.H), and the
# Carman-Kozeny constant for a dendritic mush of primary/secondary spacing d is
#     darcy_A = 180*mu/d^2
# mu = nu*rho of the metal in MATS (Al-5Mg: 4.71698e-7*2650 = 1.25e-3 Pa.s).
#   1e6  (solver/upstream default) -> d = sqrt(180*1.25e-3/1e6) = 474 um:
#        the CELL SIZE, not a microstructure. Not a physical choice.
#   1e7  (M3's other value)        -> d = 150 um. Also structureless.
#   WAAM Al SDAS 5-20 um           -> 9.0e9 .. 5.6e8.
#   d = 15 um                      -> 180*1.25e-3/(15e-6)^2 = 1.0e9   <- chosen
# A SINGLE-VARIABLE CHANGE, kept out of the default build: None writes no
# entry, so the generator's output is byte-identical to before and the solver
# uses 1e6. Cases B and C (docs/analysis/caseA-ou-swap-al.md) set
# DARCY_A = DARCY_A_CK, and the entry is then written EXPLICITLY, arithmetic
# included. Never folded into the heat-source swap.
DARCY_D_M  = 15e-6
DARCY_A_CK = 1.0e9     # 180*1.25e-3/(15e-6)^2 = 1.0e9 (rounded from 0.99999976e9)
DARCY_A    = None

# --- filler droplets, Edit 4 ----------------------------------------------
# The arc alone saturates at ~832 K: 17 K past the solidus, 74 K short of the
# liquidus. No pool. In GMAW the melting energy arrives inside superheated
# droplets, and these are the numbers that describe them.
#
# Radius and frequency are NOT free: Zhao Eq. 30 fixes them from mass
# conservation given the wire feed,
#     r = cbrt( 3*Vw*Rw^2 / (4*fd) ) = cbrt(3*0.15*(0.6e-3)^2/(4*30))
#       = 1.105 mm,  against 1.114 mm simulated in the paper, 0.88% error.
#
# v_impact is 0.9 m/s, NOT the 0.15 m/s wire feed. The paper measures it
# directly: the droplet is at ~0.3 m/s before necking and reaches 0.9 m/s
# after separation, accelerated by an electromagnetic pinch of order
# 1e6 N/m^3. Using the feed speed understates the impingement momentum 6x.
# It is the one number here imported rather than derived, so it deserves a
# sensitivity sweep: 0.15 / 0.9 / 1.5 m/s. Bead VOLUME cannot depend on it --
# mass conservation fixes that -- so the 8.5 mm^2 validation target is
# untouched and the sweep is free of side effects.
DROPLETS          = True
WIRE_D            = 1.2e-3               # m, ER5356
WIRE_V            = 0.15                 # m/s = 900 cm/min
DROP_R            = 1.105e-3             # Zhao Eq. 30
DROP_V            = 0.9                  # m/s, measured in the paper
DROP_T            = 1506.0               # K, Zhao Table 3 inlet
# Droplet momentum. "impulse": m*v as a body force over 2r/v per droplet
# (every case to date). "pressure": Ou 2021 Eq. 9 in momentum-flux form,
# m_dot*v/(pi r^2), time-averaged, on the disc r <= r_d; the impulse is then
# off. The printed Eq. 9 lacks the droplet volume and is not a pressure.
DROP_MOMENTUM     = "impulse"
DROP_GAP          = 0.5e-3               # standoff above the free surface,
                                         # one cell: the sphere must not be
                                         # created inside existing metal

# --- Ou 2018 Fig. 8 validation conditions (ARC_MODEL "ou" only) -----------
# I and V back-solved from Fig. 8's 1800/3000/4400 W and Table 2's ranges;
# travel 5 mm/s (Table 2). The DEPOSIT AREA is MEASURED from Ou's own
# macrographs (docs/analysis/ou-fig8-deposit-areas.md, Erratum 5): Table 2's
# fixed 63 mm/s wire feed holds for 8a only. Mass conservation gives the wire
# volume rate directly as A_d*U_S, and the implied feed is printed:
#     8a 60-62, 8b 89-108, 8c 94-100 mm/s
# 8c is the EXPERIMENTAL deposit, not Ou's computed section (which implies
# ~123 mm/s, Erratum 7): the feed mismatch is what explains Ou's own +22-31%
# area overprediction at 8c, and we match the experiment, not Ou's simulation.
# 8b is a bracket (crown hidden by a ruler) and the weakest target.
#
# FIG. 7 (2026-12-07, user): the validation moved to Fig. 7 -- one current,
# three travel speeds, so r_b fitted on 7a carries to 7b/7c at the SAME arc.
# 7a IS 8c: the same photograph and the same computed contour (Erratum 7
# note), so it carries 8c's measured A_d. 7b/7c A_d are measured from their
# macrographs (docs/analysis/ou-fig7-deposit-areas.md); None until then, and
# the generator refuses to build them.
#
# Droplet radius and velocity per current: Kumar & Bhaduri PIT radius and the
# full K&B velocity chain at Ou's current and 1.2 mm wire
# (docs/analysis/droplet-model-derivation.md sec. 5, rows "Ou 200 A H13" and
# "Ou 150 A H13"; radius branch validated to 3% on K&B Weld B, velocity branch
# NOT validated). Ou 2021's own 0.3 mm "(estimated)" droplet CANNOT be used on
# this mesh: a 0.3 mm sphere centred droplet_standoff + R above a 0.5 mm-cell
# crown contains no cell centre for any torch position, so every spawn is
# blocked and no metal is ever deposited (ou-fig7-validation-setup.md sec. 3).
_KB200 = dict(drop_R=0.873e-3, drop_V=0.575)
_KB150 = dict(drop_R=0.928e-3, drop_V=0.49)
OU_CONDITIONS = {
    "8a": dict(I=100.0, U=18.0, US=5.0e-3,  Ad_mm2=(13.5, 14.0)),
    "8b": dict(I=150.0, U=20.0, US=5.0e-3,  Ad_mm2=(20.2, 24.4), **_KB150),
    "8c": dict(I=200.0, U=22.0, US=5.0e-3,  Ad_mm2=(21.2, 22.7), **_KB200),
    "7a": dict(I=200.0, U=22.0, US=5.0e-3,  Ad_mm2=(21.2, 22.7), **_KB200,
               w_sub_mm=(6.88, 6.83, 6.88)),
    # 7b/7c MEASURED 2026-12-07 (ou-fig7-validation-setup.md sec. 6): range =
    # blind face-only .. outer outline, two readings. wf 95.8-97.6 / 130.9-138.6.
    # w_sub_mm = (adopted, lo, hi): width at the substrate line, the target for
    # pool_width.py 'w fuse max' (sec. 6 table; 7b's +-0.05 is the stated band,
    # 7c's range is face-only 6.39 .. reading 1 6.51).
    # 7b target REVISED 2026-12-08 (user): full fused width at d = 0.25 mm below
    # the plate surface = the w fuse plane, 7.10 +- 0.12 (surface value 7.40;
    # ou-fig7-validation-setup.md sec. 8.4). 7a/7c still carry SURFACE widths.
    "7b": dict(I=200.0, U=22.0, US=8.3e-3,  Ad_mm2=(13.06, 13.30), **_KB200,
               w_sub_mm=(7.10, 6.98, 7.22)),
    "7c": dict(I=200.0, U=22.0, US=11.7e-3, Ad_mm2=(12.65, 13.40), **_KB200,
               w_sub_mm=(6.51, 6.39, 6.51)),
    # NOT an Ou condition: Yu et al. 2026 (Weld. World 70:5495) Table 3, IN625 GMAW-WAAM (user, 2026-12-25;
    # docs/analysis/in625-sources-review.md sec. 15). 35 cm/min; Ad = pi*0.6^2*(324/35) mm2, i.e. their 324 cm/min
    # wire feed, NOT a measured section. Droplet: the K&B chain at 140 A, gamma 1.8, rho 8440, L_a 5 mm. 10 mm plate.
    "yu26": dict(I=140.0, U=18.0, US=0.35/60, Ad_mm2=(10.469582,)*2, drop_R=0.962e-3, drop_V=0.469, plate_mm=10.0),
}
OU_CONDITION      = None    # "8a" | "8b" | "8c". r_b is fitted on 8c ONLY.
OU_AD_PICK        = "mid"   # where in the measured A_d range: lo | mid | hi.
                            # A chosen point, not a measured one -- record it.
OU_MATERIAL       = None    # "H13" | "AISI1040". THE SOLVER HAS ONE METAL
                            # PHASE: Ou deposits H13 wire on a 1040 plate and a
                            # case can hold only one. A decision; no default.
OU_WIRE_R         = 0.6e-3  # m, Ou 2018 Table 2 (1.2 mm wire)
OU_DROP_T         = 2673.0  # K. FIXED, NOT A FREE PARAMETER (CLAUDE.md,
                            # 2026-12-06): Yang & DebRoy 1999's value, from a
                            # 405 A streaming-transfer measurement, applied at
                            # 100-200 A as an extrapolation.
# Droplet radius and velocity at Ou's conditions -- and whether droplets are
# resolved at all or time-averaged as Ou does -- are an OPEN DECISION
# (CLAUDE.md). The generator refuses an Ou case until both are set. H_d does
# not depend on them: it is mass rate x enthalpy only.
OU_DROP_R         = None    # m    (None -> the condition's K&B value)
OU_DROP_V         = None    # m/s  (None -> the condition's K&B value)

# --- command-line selection of an Ou steel case (2026-12-07) --------------
#     make_waam_case.py --ou 7a [--eta 0.77] [--material AISI1040]
#                       [--rb 2.0e-3] [--end 6.0] [--case DIR]
# --ou switches on ARC_MODEL "ou", the Fig. 7 decisions (user, 2026-12-07,
# docs/analysis/ou-fig7-validation-setup.md) and the NEW MESH (MESH_V2):
#   eta 0.77 (sensitivity 0.70 / 0.86, Haelsig's measured eta_eff band);
#   AISI1040 (substrate solidus 1745 K sets width at the substrate line;
#     H13 is the sensitivity pair); OU_AD_PICK mid (a CHOSEN point);
#   droplet_momentum pressure (Ou Eq. 9, time-averaged momentum ONLY --
#     mass and enthalpy are still discrete spheres);
#   darcy_A Carman-Kozeny at d = 15 um from the case's own viscosity;
#   arc Lorentz + arc pressure with ONE column radius (= r_b), no gas jet.
# Without --ou nothing below changes and the Al-5Mg build is as before.
def _argval(flag, cast=str):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 >= len(sys.argv):
            sys.exit(f"ERROR: {flag} needs a value")
        return cast(sys.argv[i + 1])
    return None

MESH_V2  = False
ARC_X0   = -0.010
CASE_CLI = _argval("--case", Path)
# --zhao (user, 2026-12-19; docs/analysis/zhao-production-transfer.md): the 7b
# PRODUCTION MODEL, unchanged, on Zhao 2021's SPSL condition as a TRANSFER test
# (nothing tuned). Production's model: Ou surface Gaussian r_b 2.0 mm, eta 0.77,
# droplet_momentum pressure, arc pressure + Lorentz with one column radius
# (sigma_p = r_b, sigma_j = sqrt(2) r_b, ungated), no gas jet, free-surface
# h_conv 8 (CORRECTED 2026-12-20: production DOES write h_conv_Wm2K 8; the Zhao case
# now writes Zhao's 80, AMENDMENT 5), MESH_V2 topology (plateEnds wall), 0.5 mm. Zhao's inputs: Al-5Mg (plain
# k/mu, Table 4), 135 A / 16 V / 20 mm/s / 150 mm/s, droplets 1.105 mm (Eq. 30)
# at 1506 K, the 50 x 30 x 4 mm coupon, h 80 on its walls (Eq. 29), 7 mm air,
# 40 mm track. darcy_A Carman-Kozeny with Al-5Mg's mu at 15 um (user). Droplet
# velocity 0.711 m/s = the K&B chain at 135 A (production's method;
# droplet-model-derivation.md sec. 5); Zhao's 0.9 is internal circulation.
ZHAO_PROD = "--zhao" in sys.argv
if ZHAO_PROD:
    if _argval("--ou") is not None:
        sys.exit("ERROR: --zhao and --ou are exclusive")
    ARC_MODEL     = "ou"
    # r_b: production's 2.0 mm for run 1 (the transfer test). --rb METRES for the
    # pre-registered r_b CALIBRATION on Zhao penetration (user 2026-12-19, AMENDMENT 2,
    # docs/analysis/zhao-production-transfer.md): interval 1.0-3.0 mm, at most 3 runs.
    ARC_RB        = _argval("--rb", float) or 2.0e-3
    if not 1.0e-3 - 1e-12 <= ARC_RB <= 3.0e-3 + 1e-12:
        sys.exit(f"ERROR: --zhao --rb {ARC_RB:g} m is outside the pre-registered 1.0-3.0 mm "
                 f"(metres, e.g. 0.0015)")
    ARC_ETA_OU    = 0.77        # production's eta (user 2026-12-19)
    # --eta (AMENDMENT 8, user 2026-12-21, option b): total efficiency for the calibration runs,
    # restricted to the decided Haelsig band 0.70-0.86 (eta-haelsig-decision.md). Default 0.77
    # leaves every existing --zhao case byte-identical; a non-default value tags the case name.
    if _argval("--eta") is not None:
        ARC_ETA_OU = _argval("--eta", float)
        if not 0.70 - 1e-12 <= ARC_ETA_OU <= 0.86 + 1e-12:
            sys.exit(f"ERROR: --zhao --eta {ARC_ETA_OU:g} is outside the decided band 0.70-0.86")
    DROP_MOMENTUM = "pressure"
    DARCY_A       = "CK"        # 180*mu/d^2, Al-5Mg mu, d = 15 um -> 1.0e9
    DROP_V        = 0.711
    MESH_V2       = True
# --phase3 (user 2026-12-21; docs/analysis/phase3-current-model.md): the welding current
# SOLVED as a potential problem through plate AND deposit (arc_current_solve), its Joule
# heating (arc_joule), the arc Lorentz force as a BODY force (arc_lorentz_bodyforce; it was
# doubled by the CSF damper). --bfield Bx,By,Bz (tesla) sets the constant applied field
# (default 0). Solver: the last commit touching the solver source, as binary
# $FOAM_USER_APPBIN/p3<hash> (refused if the source is not committed or the binary is missing).
PHASE3 = "--phase3" in sys.argv
BFIELD = (0.0, 0.0, 0.0)
P3_COMMIT = None
if PHASE3:
    if not ZHAO_PROD and _argval("--ou") is None:   # Ou added 2026-12-21 (user: Ou Phase 3 pair)
        sys.exit("ERROR: --phase3 is implemented for --zhao and --ou only")
    if _argval("--bfield") is not None:
        BFIELD = tuple(float(v) for v in _argval("--bfield").split(","))
        if len(BFIELD) != 3 or max(abs(b) for b in BFIELD) > 1.0:
            sys.exit("ERROR: --bfield Bx,By,Bz in TESLA, each |B| <= 1 (e.g. 0,0,0.05)")
    import subprocess as _sp
    _srcdirs = ["src/lbf-com/applications/solvers/laserbeamFoam", "src/lbf-com/src"]
    _root = Path(__file__).resolve().parent.parent
    if _sp.run(["git", "diff", "--quiet", "HEAD", "--"] + _srcdirs, cwd=_root).returncode:
        sys.exit("ERROR: --phase3: the solver source has uncommitted changes; commit first")
    P3_COMMIT = _sp.run(["git", "log", "-1", "--format=%h", "--"] + _srcdirs, cwd=_root,
                        capture_output=True, text=True, check=True).stdout.strip()
if _argval("--ou") is not None:
    ARC_MODEL     = "ou"
    OU_CONDITION  = _argval("--ou")
    ARC_ETA_OU    = _argval("--eta", float) or 0.77
    OU_MATERIAL   = _argval("--material") or "AISI1040"
    ARC_RB        = _argval("--rb", float) or 2.0e-3   # first 7a run (user)
    if not 2e-4 <= ARC_RB <= 2e-2:   # 2026-12-08: '--rb 2.0' built a case with r_b = 2 m
        sys.exit(f"ERROR: --rb is in METRES (e.g. 0.002 for 2 mm); got {ARC_RB:g}")
    OU_AD_PICK    = _argval("--ad") or "mid"
    DROP_MOMENTUM = "pressure"
    DARCY_A       = "CK"          # 180*mu/DARCY_D_M^2 from the case's metal
    if _argval("--darcy") not in (None, "CK"):       # explicit value, e.g. Ou 2021's 1.6e11
        DARCY_A = float(_argval("--darcy"))
    MESH_V2       = True
    if OU_CONDITION in OU_CONDITIONS:
        OU_DROP_R = OU_DROP_R or OU_CONDITIONS[OU_CONDITION].get("drop_R")
        OU_DROP_V = OU_DROP_V or OU_CONDITIONS[OU_CONDITION].get("drop_V")

# Ou SOURCE vs Ou STEEL VALIDATION. ARC_MODEL "ou" alone swaps the heat source
# and keeps every Zhao/Al-5Mg condition (case A). Setting OU_CONDITION also
# switches to Ou 2018's steel conditions, material and droplets.
OU_STEEL = ARC_MODEL == "ou" and OU_CONDITION is not None
_ETA_OU  = ETA_TOTAL if ARC_ETA_OU is None else ARC_ETA_OU
if OU_STEEL and ARC_ETA_OU is None:
    sys.exit("ERROR: an OU_CONDITION (steel) case needs ARC_ETA_OU set "
             "explicitly -- 0.67 is the decided value (Ou 2018). It does not "
             "default, because the default (ETA_TOTAL) is the aluminium one.")
if OU_STEEL:
    for _k, _v in (("OU_CONDITION", OU_CONDITION), ("OU_MATERIAL", OU_MATERIAL),
                   ("OU_DROP_R", OU_DROP_R), ("OU_DROP_V", OU_DROP_V)):
        if _v is None:
            sys.exit(f"ERROR: ARC_MODEL 'ou' needs {_k} set explicitly. "
                     f"See the comment above OU_CONDITIONS for why each is a "
                     f"decision rather than a default.")
    if OU_CONDITION not in OU_CONDITIONS:
        sys.exit(f"ERROR: OU_CONDITION must be one of {sorted(OU_CONDITIONS)}")
    if OU_AD_PICK not in ("lo", "mid", "hi"):
        sys.exit("ERROR: OU_AD_PICK must be 'lo', 'mid' or 'hi'")
    _c = OU_CONDITIONS[OU_CONDITION]
    if _c["Ad_mm2"] is None:
        sys.exit(f"ERROR: {OU_CONDITION} has no measured deposit area yet. Measure "
                 f"it from the macrograph (tools/macrograph_area.py + a blind "
                 f"check) and enter it in OU_CONDITIONS; Table 2's range is "
                 f"not a value.")
    _lo, _hi = _c["Ad_mm2"]
    OU_AD = {"lo": _lo, "mid": 0.5*(_lo + _hi), "hi": _hi}[OU_AD_PICK]*1e-6  # m2
    # Everything the Zhao/Goldak path sets, overridden for the Ou condition.
    ARC_I, ARC_U, TRAVEL = _c["I"], _c["U"], _c["US"]
    MATS    = HOME / f"thesis/materials/transportProperties.{OU_MATERIAL}"
    WIRE_D  = 2.0*OU_WIRE_R
    WIRE_V  = OU_AD*TRAVEL/(3.141592653589793*OU_WIRE_R**2)   # implied feed
    DROP_R, DROP_V, DROP_T = OU_DROP_R, OU_DROP_V, OU_DROP_T
    # GUARD (2026-12-10). droplet_T_K is NOT only the droplets' temperature: the
    # solver DERIVES the arc power from it at runtime (createFields.H Ou block:
    # Hd = rho*Vdot*[int cp dT (TRef -> droplet_T_K) + L], arcPower_ = I*U*eta - Hd).
    # Its two cross-checks (arc_Hd_W, arc_power_W) only compare the case against
    # that same derivation. Hand-editing droplet_T_K trips them and aborts loudly;
    # REGENERATING with a different T_d writes matching arc_Hd_W/arc_power_W, both
    # checks pass, and the run proceeds silently with the wrong arc power: at
    # T_d = 1725 K (the liquidus) Hd falls 1648.2 -> 981.7 W and the arc rises
    # 1739.8 -> 2406.3 W, +38 %. T_d 2673 K is FIXED (CLAUDE.md). To inject the
    # spheres at another temperature use a SEPARATE key (droplet_T_inject_K, cavity
    # option C, docs/analysis/cavity-source-design.md sec. 6/7), which leaves T_d,
    # Hd and the arc power -- and so the existing guard -- untouched.
    OU_TD_DECIDED = 2673.0
    if OU_DROP_T != OU_TD_DECIDED and os.environ.get("OU_TD_OVERRIDE") != f"{OU_DROP_T:g}":
        sys.exit(f"ERROR: OU_DROP_T = {OU_DROP_T:g} K, not the decided {OU_TD_DECIDED:g} K. "
                 f"droplet_T_K sets H_d and therefore the ARC POWER (I*U*eta - Hd); "
                 f"regenerating would rewrite arc_power_W past the solver's cross-check. "
                 f"To move the injection temperature use droplet_T_inject_K. If a new "
                 f"T_d is really decided, set OU_TD_OVERRIDE={OU_DROP_T:g} and record "
                 f"the decision and the new arc power in the case PROVENANCE.")
# --- half or full domain --------------------------------------------------
# "half"  y from 0 to +25 mm, a symmetryPlane at y = 0. Half the cells, so
#         half the cost. VALID ONLY for B = 0 or B along y.
# "full"  y from -25 to +25 mm, no symmetry plane, both y faces farField.
#         71,808 -> 143,616 cells. Required for any field direction that
#         breaks the mirror, which is longitudinal (x) or vertical (z).
#
# THE TRAP THIS EXISTS TO AVOID: a half domain with a symmetry-breaking field
# does not fail. It produces a smooth, plausible, completely wrong answer, and
# nothing in the output says so. The guard below refuses instead.
#
# The solver reads 'sym' from caseParameters and halves the arc power itself,
# so this one word also decides whether 756 W or 1512 W is delivered. Getting
# it wrong is a factor of two in the only energy input the model has.
SYM               = "full"
B_DIRECTION       = None                 # None, "x", "y" or "z" -- see guard

# Decomposition, pinned in the case rather than typed on a command line. It
# perturbs the arithmetic -- different summation order at every processor
# boundary -- and on a chaotic system that is a real perturbation, so an
# accidentally different -np is a silent extra variable in every comparison.
# Split along x: the torch travels in x over 60 mm, while y is where the pool
# sits, so splitting y would put a processor boundary through it.
# HPC: raise this. 143,616 cells wants ~20-50k per core, so 4 to 8 ranks on a
# laptop and (16 1 1) or (16 2 1) on a cluster node.
DECOMP            = (6, 1, 1)

# --- domain: sized from the physics, for a 0.5 s run ----------------------
# A truncated boundary must sit far enough out that the far field is
# undisturbed, or the answer is set by the boundary condition rather than by
# the arc. From the measured properties:
#
#   thermal diffusivity  a = k/(rho*cp) = 155/(2650*940) = 6.22e-5 m^2/s
#   diffusion length     L = sqrt(4*a*t) = 11.2 mm at 0.5 s   (22.3 mm at 2 s)
#
# The torch runs x = 0 -> 10 mm in 0.5 s and the Goldak ellipsoid spans
# [-ar, +af] = [-6, +3] mm about it, so the heated region is x in [-6, 13] mm.
# Boundaries are placed ~25 mm beyond that, a little over two diffusion
# lengths, and the zeroGradient / fixedValue-300 pair should then agree.
#
# z is DIFFERENT IN KIND. 6 mm is the substrate's real thickness, so the
# bottom is a physical surface, not a truncation -- it cannot be pushed
# further away, and its condition is a modelling choice rather than a
# convergence question. Adiabatic is defensible over 0.5 s; over a 2 s run
# the fixture contact matters and Zhao Table 3 should settle it.
CELL      = 0.5e-3          # FINE cell, through the pool. Production 0.25e-3.
X0, X1    = -0.015, 0.035   # 50 mm -- Zhao's coupon length
# y is mirrored for the full domain. The far boundary is Zhao's REAL plate
# edge: his coupon is 50 x 30 x 4 mm, so the long edges sit 15 mm from the
# bead. The previous 25 mm was chosen for domain independence, which is the
# right target when a boundary is an artificial truncation of a larger body
# and the wrong one when the boundary is the physical edge of the workpiece.
# Converging to the infinite-plate answer converges to a different experiment.
# The boundary IS thermally live at 15 mm, which is why Eq. 29 (h = 80) now
# sits on farField -- that condition is not a cost of trimming, it is what
# Zhao Table 3 specifies regardless of domain size.
# Consequence for reading pool_stats_waam.py: 'far met' is no longer a
# domain-size gate. It is a physical plate edge and is EXPECTED to warm. The
# gate is now that it stays well below the 815 K solidus.
Y1        =  0.015          # 30 mm full width -- Zhao's coupon
FY1       =  0.006          # fine to +-6 mm, one diffusion length sqrt(a*t)
Y0        = -Y1  if SYM == "full" else 0.0
FY0       = -FY1 if SYM == "full" else 0.0
# 4 mm substrate, 5 mm argon.
# SUBSTRATE: 4 mm is Zhao's actual baseplate. This is not a cost-saving. The
# conduction penetration depth over the ~0.7 s between the arc passing a
# cross-section and that metal freezing is sqrt(alpha*t) = 5.9 mm, so at 4 mm
# the bottom face is INSIDE the thermally active region and sets the local
# cooling rate during the window that decides bead height. At 6 mm the plate
# was 50% too heavy a heat sink. It also sets L in Zhao Eqs. 22-24.
# ARGON: multilayer is out of scope (SPSL only), so the 14 mm a five-layer
# wall would need is irrelevant. A ~2 mm bead plus a 1.1 mm droplet radius
# plus 0.5 mm standoff needs 3.6 mm of clearance; 5 mm leaves margin.
Z0, Z1    = -0.004, 0.005

# Region held at CELL. Everything outside grades away from it, so the mesh is
# fine where the pool is and coarse where only diffusion happens. Uniform
# 0.5 mm over this box would be 108,000 cells and uniform 0.25 mm 864,000;
# grading gives 53,856.
FX0, FX1  = -0.012, 0.032   # the WHOLE 40 mm bead, not just the pool.
                            # Was [-10,+20]: the arc reaches x = +30 mm over a
                            # 2.0 s pass, so the bead end and the arc-off
                            # collapse sat in 1.0-1.6 mm cells -- and that is
                            # exactly where 'deposit length' is measured
                            # (Zhao Table 5, 42.47 mm). Invisible until now
                            # because every run stopped at t <= 0.5 s, where
                            # the arc has only reached x = 0.
                            # FY0 / FY1 are set above, with the y extent, so
                            # the half/full mirror is decided in one place
EXPAND    = 2.0             # coarsest/finest cell within a graded section.
                            # Was 4.0. Trimming leaves only 3 mm of graded
                            # margin in x, and 4.0 over 3 cells means adjacent
                            # cells growing 2.0x, well past the ~1.2 guideline.
                            # 2.0 gives 1.19x adjacent for ~17k extra cells.

END_TIME, WRITE_EVERY, DT = 0.5, 0.02, 1e-5

# --- NEW MESH (MESH_V2), 2026-12-07: the Ou steel validation ---------------
# Spec: docs/analysis/ti64-start.md "New mesh", applied to Ou 2018 Fig. 7.
#  * HEADROOM: top at +12 mm (24 cells of 0.5 mm). Case A froze spatter at
#    its +5 mm ceiling and the spawns under it were blocked; a steel crown of
#    3.7-3.8 mm (Fig. 7a = 8c, measured) plus standoff 0.5 plus a 1.75 mm
#    K&B droplet already reaches ~6 mm.
#  * PLATE ENDS on their own WALL patch (plateEnds). The substrate's x-end
#    faces used to belong to 'outlet', where inletOutlet T/alpha flip on
#    round-off phi: a 300 K sink (~125 W late in case A, its largest loss)
#    and a metal leak (16.7 mm3 by 1.2 s). Two blocks stacked at z = 0 so
#    the end faces split exactly at the substrate surface; 'outlet' keeps
#    only the gas above it.
#  * SUBSTRATE 4 mm: Ou's plate (250 x 150 x 4 mm AISI 1040).
#  * ARC START clear of the ends: >= 3*r_b + pool length (ti64-start.md).
#    Arc -5 -> +25 mm over 6 s at 5 mm/s; x-ends 15 mm beyond both, i.e.
#    5 r_b at r_b = 3 mm (the pre-registered upper bound).
#  * y +-15 mm, fine to +-6 mm: Ou's widest section (7a computed) is 9.5 mm.
#    The y and x faces are TRUNCATIONS of Ou's 250 x 150 mm plate, not its
#    edges, so they carry Ou 2021's domain-boundary h = 8.4 W/m2K.
H_WALL = 80.0                  # Zhao Table 3 Eq. 29 (Al-5Mg cases)
if MESH_V2 and ZHAO_PROD:
    # Zhao's coupon on the MESH_V2 topology: x[-15,35] y[-15,15] z[-4,+7] mm.
    # These faces are the coupon's REAL edges (Zhao Eq. 29, h 80), not Ou's
    # truncations, and the plate ends are walls (no outlet leak). Air 7 mm is
    # Zhao's (sec. 3). Arc -10 -> +30 mm over 2.0 s = Zhao X 5 -> 45 (arc-on
    # X 5.00, zhao-fig11-measured.md), 5 mm run-out as in the experiment, so
    # the 10 mm end guard of the Ou path does not apply.
    X0, X1   = -0.015, 0.035
    FX0, FX1 = -0.012, 0.032
    Z0, Z1   = -0.004, 0.007
    ZFINE    = 0.004
    LORENTZ_L = 0.004
    ARC_X0   = -0.010
    END_TIME = _argval("--end", float) or 2.0
    # 0.016 s puts Zhao's Fig. 11 time (0.832 s = 52 x 0.016) and 2.0 s on grid.
    WRITE_EVERY = 0.016
    # AMENDMENT 3 (gas jet) / AMENDMENT 4 (open ceiling): new directory names; the no-gas stub
    # zhao-spsl-prod and the closed-ceiling zhao-spsl-gas-rb2 (crashed 1.0435 s) are kept.
    # AMENDMENT 5 (user 2026-12-20): upwind latent advection + free-surface h 80, restart from 0;
    # zhao-spsl-gasopen-rb2 (linear scheme, h 0, crashed 0.9104 s) is kept.
    # AMENDMENT 6 (user 2026-12-21): marangoni_mushy ON; zhao-spsl-a5-rb2 (off) stopped at 0.30 s, kept.
    _et = "" if abs(ARC_ETA_OU - 0.77) < 1e-12 else f"-eta{ARC_ETA_OU:g}".replace(".", "p")
    CASE = HOME / "thesis/cases/zhao-al" / (f"zhao-spsl-a6-rb{ARC_RB*1e3:g}".replace(".", "p") + _et)
    if PHASE3:   # AMENDMENT 7 (user 2026-12-21): the Phase 3 current model
        _bt = "".join(f"-B{c}{abs(b)*1e3:g}mT{'n' if b < 0 else ''}"
                      for c, b in zip("xyz", BFIELD) if b != 0.0)
        CASE = HOME / "thesis/cases/zhao-al" / (
            f"zhao-spsl-p3-rb{ARC_RB*1e3:g}".replace(".", "p") + _et + _bt)
elif MESH_V2:
    X0, X1   = -0.020, 0.040
    FX0, FX1 = -0.012, 0.033
    Z0, Z1   = -0.004, 0.012
    # --plate MM (2026-12-12, setup doc sec. 23.14): substrate thickness. Default 4 mm,
    # Ou's coupon. Below -ZFINE the substrate block is GRADED (first cell = CELL at
    # -ZFINE, geometric ratio <= 1.3 per cell); -ZFINE..+Z1 stays uniform CELL. The
    # arc-Lorentz slab (substrate_L_m) stays the 4 mm COUPON: it is the current path,
    # not the thermal backing, and changing it would add a second variable.
    PLATE_CLI = _argval("--plate", float)
    if PLATE_CLI is not None:
        Z0 = -PLATE_CLI*1e-3
    _need = OU_CONDITIONS.get(OU_CONDITION, {}).get("plate_mm")
    if _need and PLATE_CLI != _need:
        sys.exit(f"ERROR: condition {OU_CONDITION} needs --plate {_need:g}")
    ZFINE = (_argval("--zfine", float) or -Z0*1e3)*1e-3
    if not 0 < ZFINE <= -Z0 + 1e-12:
        sys.exit(f"ERROR: --zfine {ZFINE*1e3:g} mm must be in (0, plate {-Z0*1e3:g} mm]")
    LORENTZ_L = -Z0 if _need else 0.004     # yu26: the current exits the 10 mm plate's bottom
    ARC_X0   = -0.005
    H_WALL   = 8.4             # Ou 2021 Sec. 2.1, domain boundary
    # The arc has no off-switch: endTime DEFINES the track. Fix the TRACK
    # (30 mm), not the time, so 7b/7c at 8.3/11.7 mm/s stay on the plate.
    TRACK    = 0.030
    END_TIME = _argval("--end", float) or round(TRACK/TRAVEL, 3)
    if ARC_X0 + TRAVEL*END_TIME > X1 - 0.010:
        sys.exit(f"ERROR: arc ends at x = {1e3*(ARC_X0 + TRAVEL*END_TIME):.1f} mm, "
                 f"within 10 mm of the plate end at {1e3*X1:g} mm.")
    WRITE_EVERY = 0.1
    _tag = lambda v: f"{v:g}".replace(".", "p")
    CASE = (HOME / "thesis/cases/ou-steel" /
            f"ou{OU_CONDITION}-{OU_MATERIAL}-eta{_tag(ARC_ETA_OU)}-rb{_tag(ARC_RB*1e3)}")
    if PHASE3:   # Ou Phase 3 pair (user 2026-12-21): field-off baseline and field-on case
        CASE = CASE.with_name(CASE.name + "-p3" + "".join(
            f"-B{c}{abs(b)*1e3:g}mT{'n' if b < 0 else ''}" for c, b in zip("xyz", BFIELD) if b != 0.0))
    if "--exaca" in sys.argv:
        CASE = CASE.with_name(CASE.name + "-exaca")
if CASE_CLI is not None:
    CASE = CASE_CLI.resolve()

SIGMA_E_GAS = 3.65             # metal 3.65e6 * the 1e-6 baseline ratio
if OU_STEEL:                   # same 1e-6 ratio, against the steel's own value
    SIGMA_E_GAS = 1e-6*float(re.search(
        r"Elec_conductivity\s+([-+0-9.eE]+)\s*;", MATS.read_text()).group(1))

# Solve the magnetic module, or not. WRITTEN EXPLICITLY, NEVER OMITTED.
#
# The materials file had no 'electromagnetics' entry at all, so the solver fell
# back on an internal default -- and that default is TRUE. Measured from the
# log of the run this comment was written during:
#
#     Solving for T        1 per timestep     the energy equation
#     Solving for p_rgh    3 per timestep     pressure
#     Solving for Hx/y/z   3 each             induction equation
#     Solving for pH       6 per timestep     magnetic divergence cleaning
#                         ---
#                          19 solves, 15 of them magnetic = 79%
#
# pH is elliptic, so two thirds of the EXPENSIVE solves were cleaning the
# divergence of a field that is identically zero. Phase 1 measured the cost of
# switching electromagnetics on at 2.7x, and that is what was being paid.
#
# It was left on originally for a good reason -- an inert MHD run that diverges
# is worth discovering before a field is ever applied. That question is now
# answered: it ran 12,531 steps at B = 0 alongside VOF, melting and Marangoni
# without diverging. So stop paying for the answer.
#
# With B = 0 the Lorentz force and Joule heating are identically zero, so this
# cannot change the physics. It will NOT be bit-identical -- removing 15 solves
# per step changes the arithmetic and this system amplifies that -- but it must
# agree within the noise floor, and that is checkable.
#
# Track B sets this true. So does Phase 7. It is a case-matrix column now.
ELECTROMAGNETICS = False

HEAD = """/*--------------------------------*- C++ -*----------------------------------*\\
  waam-arc-01 -- built by make_waam_case.py. Concrete values, no tokens.
\\*---------------------------------------------------------------------------*/
FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    location    "{loc}";
    object      {obj};
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

"""

SYMM = {"type": "symmetryPlane"}


def symm():
    """The symmetry patch entry, or nothing at all on a full domain.

    Written as a splat (**symm()) into each field's patch dict rather than as
    a fixed key, so a full-domain case simply has no 'symmetry' patch instead
    of having one that names a face which no longer exists. blockMesh would
    reject the latter, but only after the case had been built.
    """
    return {} if SYM == "full" else {"symmetry": SYMM}


def walls(body):
    """The two halves of the old 'walls' patch, given the same condition.

    substrateBottom (z = z_min) is the plate's REAL underside: heat reaches it
    and its condition is a physical modelling choice. farField (y = y_max) is a
    TRUNCATION: nothing is there, the plate continues, and if the domain is big
    enough its condition should not matter.

    They shared one patch until now, which made the domain-independence check
    impossible -- varying the far side also varied the bottom, and the two
    effects landed in the same number with no way to separate them. Only T
    distinguishes them; every other field treats them alike.
    """
    w = {"substrateBottom": dict(body), "farField": dict(body)}
    if MESH_V2:
        w["plateEnds"] = dict(body)
    return w


def vol(obj, cls, dims, internal, patches, loc="0"):
    s = HEAD.format(cls=cls, loc=loc, obj=obj)
    s += f"dimensions      {dims};\n\ninternalField   uniform {internal};\n\n"
    s += "boundaryField\n{\n"
    for name, bodyd in patches.items():
        s += f"    {name}\n    {{\n"
        for k, v in bodyd.items():
            s += f"        {k:<16}{v};\n"
        s += "    }\n"
    s += "}\n\n// ************************************************************* //\n"
    return s


# ============================================================ fields
# Dimensions taken from the donor's own initial/ files, not guessed.
FIELDS = {
 "alpha.metal": vol("alpha.metal", "volScalarField", "[0 0 0 0 0 0 0]", "0", {
     # inletOutlet for the same reason as T. Academic (metal never reaches
     # z = +5 mm) but kept consistent so the patch is not two-way in one
     # field and clamped in another.
     "inlet":    {"type": "inletOutlet", "inletValue": "uniform 0",
                  "value": "uniform 0"},
     "outlet":   {"type": "inletOutlet", "inletValue": "uniform 0",
                  "value": "uniform 0"},
     **symm(),
     **walls({"type": "zeroGradient"})}),

 # inlet was fixedValue (0 0 0), which is hydrodynamically a LID: zero
 # velocity means zero through-flow, so the buoyant argon plume rises, cannot
 # leave, spreads along the roof and reaches farField -- a no-slip wall it
 # also cannot pass. That is why 'far gas' kept climbing even after gravity
 # was put on the correct axis. pressureInletOutletVelocity lets the plume
 # out while still admitting inflow where the pressure field wants it.
 # This is the MINIMUM fix. Zhao's actual top boundary (Table 3, Eq. 28) is a
 # 20 L/min annular argon jet directed downward between the wire and the
 # nozzle, which sweeps the plume out through the side pressure outlets.
 "U": vol("U", "volVectorField", "[0 1 -1 0 0 0 0]", "(0 0 0)", {
     "inlet":    {"type": "pressureInletOutletVelocity",
                  "value": "uniform (0 0 0)"},
     "outlet":   {"type": "pressureInletOutletVelocity",
                  "value": "uniform (0 0 0)"},
     **symm(),
     **walls({"type": "noSlip"})}),

 # Both substrateBottom and farField are now PHYSICAL surfaces of Zhao's
 # 50 x 30 x 4 mm coupon, exposed to air. Neither is a truncation any more,
 # so zeroGradient -- a perfect insulator -- is no longer defensible for
 # either. Zhao Table 3 puts Eq. 29 on every wall patch:
 #     -k dT/dn = h(T - Ta) + eps*sigma*(T^4 - Ta^4)
 # with h = 80 W/m2K. Note that 80 is high for natural convection off a small
 # plate (5-15 W/m2K would be typical); it is a lumped coefficient absorbing
 # the conduction path into the clamp and workbench. Say so in the writeup
 # rather than presenting it as a convection coefficient.
 # Magnitude: 21.4 cm2 of wall at dT = 300 K loses 51 W, which is 128 J over a
 # 2.5 s pass against 5402 J in -- about 2%. Locally under the arc it is
 # 0.032 W/mm2 against 30 W/mm2 arriving, a factor of 1000. So this will not
 # transform the SPSL answer; it is here because it is what the paper does and
 # because an adiabatic wall 15 mm from the bead reflects heat that should be
 # leaving.
 # kappaMethod lookup works only because patch_kappa_bc.py gave kappa real
 # boundary conditions; without that this fails at construction.
 "T": vol("T", "volScalarField", "[0 0 0 1 0 0 0]", "300", {
     # inletOutlet, NOT fixedValue. U here is now
     # pressureInletOutletVelocity, so the patch permits OUTFLOW and the
     # buoyant plume leaves through it. fixedValue would clamp that outgoing
     # gas to 300 K -- an artificial heat sink that also kills the buoyancy
     # driving the plume these runs are measuring. inletOutlet is zeroGradient
     # on outflow, 300 K on inflow: the correct partner for a two-way velocity
     # condition, and what 'outlet' has always used for that reason.
     "inlet":    {"type": "inletOutlet", "inletValue": "uniform 300",
                  "value": "uniform 300"},
     "outlet":   {"type": "inletOutlet", "inletValue": "uniform 300",
                  "value": "uniform 300"},
     **symm(),
     # written separately, not via walls(), because they remain independently
     # variable for sensitivity runs even though both now carry Eq. 29
     # h = H_WALL: 80 (Zhao Eq. 29) on the Al mesh; 8.4 (Ou 2021 domain
     # boundary) on MESH_V2, where these faces are truncations of Ou's plate.
     **{k: {"type": "externalWallHeatFluxTemperature",
            "mode": "coefficient", "h": f"uniform {H_WALL:g}",
            "Ta": "uniform 300", "kappaMethod": "lookup",
            "kappa": "kappa", "value": "uniform 300"}
        for k in (("substrateBottom", "farField", "plateEnds") if MESH_V2
                  else ("substrateBottom", "farField"))}}),

 "p_rgh": vol("p_rgh", "volScalarField", "[1 -1 -2 0 0 0 0]", "0", {
     "inlet":    {"type": "totalPressure", "p0": "uniform 0",
                  "value": "uniform 0"},
     "outlet":   {"type": "totalPressure", "p0": "uniform 0",
                  "value": "uniform 0"},
     **symm(),
     **walls({"type": "fixedFluxPressure", "value": "uniform 0"})}),

 # B = 0 for this test. The magnetic module stays active and must still behave
 # -- an inert MHD run that diverges is worth knowing about before a field is
 # ever applied.
 "H": vol("H", "volVectorField", "[0 -1 0 0 0 0 0]", "(0 0 0)", {
     "inlet":    {"type": "fixedValue", "value": "uniform (0 0 0)"},
     "outlet":   {"type": "fixedValue", "value": "uniform (0 0 0)"},
     **symm(),
     **walls({"type": "fixedValue", "value": "uniform (0 0 0)"})}),

 # Divergence cleaning. MUST be pinned somewhere (the fixedValue on outlet) or
 # the pressure-like system for pH is singular and the solve will not converge.
 "pH": vol("pH", "volScalarField", "[2 2 -5 0 0 0 0]", "0", {
     "inlet":    {"type": "zeroGradient"},
     "outlet":   {"type": "fixedValue", "value": "uniform 0"},
     **symm(),
     **walls({"type": "zeroGradient"})}),

 # Ray-tracer orientation marker: +1 atmosphere side, -1 metal side. The laser
 # object is constructed unconditionally even at zero power, so this must exist.
 "Laser_boundary": vol("Laser_boundary", "volScalarField", "[0 0 0 0 0 0 0]",
                       "0", {
     "inlet":    {"type": "fixedValue", "value": "uniform 1.0"},
     "outlet":   {"type": "zeroGradient"},
     **symm(),
     **walls({"type": "fixedValue", "value": "uniform -1.0"})}),
}

# ============================================================ constant/
import math as _math
WIRE_VDOT = _math.pi*(WIRE_D/2.0)**2*WIRE_V      # 1.696e-7 m3/s, full domain
if OU_STEEL:
    WIRE_VDOT = OU_AD*TRAVEL     # rho*A_d*U_S is the mass rate; identical to
                                 # pi*rw^2*wf by construction of WIRE_V above


def _metal_props(path):
    """rho, LatentHeat, poly_cp and TRef as the SOLVER will read them: from the
    metal { } block and the top level of the case's transportProperties."""
    txt = re.sub(r"/\*.*?\*/", "", Path(path).read_text(), flags=re.S)
    txt = re.sub(r"//[^\n]*", "", txt)
    i = re.search(r"^\s*metal\s*\{", txt, re.M).end() - 1; d, j = 1, i + 1
    while d:
        d += {"{": 1, "}": -1}.get(txt[j], 0); j += 1
    metal, top = txt[i:j], txt[:i] + txt[j:]
    num = lambda key, src: float(re.search(rf"\b{key}\s+([-+0-9.eE]+)\s*;", src).group(1))
    poly = lambda key: [float(x) for x in
                        re.search(rf"\b{key}\s*\(([^)]*)\)", metal).group(1).split()]
    tref = float(re.search(r"\bTRef\s+TRef\s+\[[^]]*\]\s*([-+0-9.eE]+)", top).group(1))
    P = lambda c: (lambda T: sum(ck*T**k for k, ck in enumerate(c)))
    Pint = lambda c: (lambda a, b: sum(ck*(b**(k + 1) - a**(k + 1))/(k + 1)
                                       for k, ck in enumerate(c)))
    if not re.search(r"\bpoly_cp_solid\s*\(", metal):
        cp = poly("poly_cp")              # legacy single polynomial
        return num("rho", metal), num("LatentHeat", metal), Pint(cp), tref
    # TWO-BRANCH cp, exactly as createFields.H cpMetalIntegral: solid and
    # liquid pieces analytic, the mushy blend eL*cpL + (1-eL)*cpS by 5-point
    # Gauss-Legendre (exact to degree 9). Until 2026-12-07 this function read
    # only poly_cp and crashed on every two-branch file, so the Ou steel H_d
    # path had never run from the generator.
    cs, cl = poly("poly_cp_solid"), poly("poly_cp_liquid")
    TS, TL = num("Tsolidus", metal), num("Tliquidus", metal)
    gxw = ((-0.9061798459386640, 0.2369268850561891),
           (-0.5384693101056831, 0.4786286704993665),
           ( 0.0,                0.5688888888888889),
           ( 0.5384693101056831, 0.4786286704993665),
           ( 0.9061798459386640, 0.2369268850561891))
    def integral(a, b):
        sgn = -1.0 if b < a else 1.0
        lo, hi = min(a, b), max(a, b)
        tot = 0.0
        if lo < TS:
            tot += Pint(cs)(lo, min(hi, TS))
        if hi > TL:
            tot += Pint(cl)(max(lo, TL), hi)
        m0, m1 = max(lo, TS), min(hi, TL)
        if m1 > m0:
            hm, cm = 0.5*(m1 - m0), 0.5*(m1 + m0)
            for x, w in gxw:
                T = cm + hm*x
                eL = min(max((T - TS)/(TL - TS), 0.0), 1.0)
                tot += hm*w*(eL*P(cl)(T) + (1.0 - eL)*P(cs)(T))
        return sgn*tot
    return num("rho", metal), num("LatentHeat", metal), integral, tref

# --- eta_2 and the Goldak power, from Zhu Eq. 9 ---------------------------
# Zhu writes the eta_2 numerator as droplet volume x frequency. There is no
# frequency constant in this file because updateDropletSource.H accumulates
# OWED VOLUME rather than firing on a clock -- so the mass rate IS the wire
# feed, and mesh quantisation cannot bias it. Derive the implied frequency
# and cross-check it against Zhao's 30 Hz rather than assuming.
_DROP_VOL = 4.0/3.0*_math.pi*DROP_R**3
_DROP_F   = WIRE_VDOT/_DROP_VOL                  # Hz; Zhao Eq. 30 gives 30
if ARC_MODEL != "ou" and abs(_DROP_F - 30.0) > 1.0:   # Zhao's 30 Hz; not Ou
    sys.exit(f"ERROR: implied droplet frequency {_DROP_F:.2f} Hz is not Zhao's "
             f"30 Hz. Zhao Eq. 30 ties r_d to the wire feed; check DROP_R, "
             f"WIRE_D, WIRE_V.")

_rho, _L, _cpint, _tref = _metal_props(MATS)
T_AMB  = _tref
H_DROP = _cpint(_tref, DROP_T) + _L                                 # J/kg
P_DROP = _rho*WIRE_VDOT*H_DROP                                      # W
ETA_2     = P_DROP/(ARC_U*ARC_I)
ETA_1     = ETA_TOTAL - ETA_2
if ETA_1 <= 0.0:
    sys.exit(f"ERROR: eta_1 = eta - eta_2 = {ETA_TOTAL} - {ETA_2:.3f} = "
             f"{ETA_1:.3f} <= 0. The droplets alone would exceed the total arc "
             f"efficiency. Check DROP_T, WIRE_V or ETA_TOTAL.")
ARC_POWER = ETA_1*ARC_U*ARC_I              # Al-5Mg: 1073.7 W (was 1113.7, Zhu H_d)

if ARC_MODEL == "ou":
    if ARC_RB is None or ARC_RB <= 0.0:
        sys.exit("ERROR: ARC_MODEL 'ou' needs ARC_RB > 0. It is unpublished; "
                 "set it explicitly and record where the value came from.")
    # Ou: the TOTAL efficiency less the droplet enthalpy, which the droplets
    # carry in as mass. ETA_TOTAL and ETA_1 belong to the Goldak path only.
    #
    # Hd is an ACCOUNTING IDENTITY over the droplets actually injected, not an
    # imported constant: the solver places metal at droplet_T_K at the rate
    # wire_volume_rate_m3_s with density rho, and its energy equation carries
    # that metal as int(poly_cp dT) + LatentHeat above TRef. So
    #     Hd = rho * Vdot * [ int_TRef^Td poly_cp dT + LatentHeat ]
    # from the SAME dictionary the solver reads -- the staged integral
    # (CLAUDE.md decision), evaluated on the solver's own cp. The solver
    # recomputes this and refuses arc_Hd_W if it differs by more than 0.1%.
    # P_DROP above is the same integral; the Goldak path now uses it too, so
    # the two sources give the same surface power by construction.
    if OU_STEEL:
        print(f"  Ou {OU_CONDITION}: I {ARC_I:g} A, U {ARC_U:g} V, US {TRAVEL*1e3:g} mm/s, "
              f"A_d {OU_AD*1e6:.2f} mm2 ({OU_AD_PICK} of {OU_CONDITIONS[OU_CONDITION]['Ad_mm2']}) "
              f"-> wf {WIRE_V*1e3:.1f} mm/s, {_rho*WIRE_VDOT*1e3:.4f} g/s")
    print(f"            material {OU_MATERIAL or MATS.name}: Hd = rho*Vdot*[int cp dT "
          f"{_tref:g}->{DROP_T:g} K + L] = {_rho:g} x {WIRE_VDOT:.4e} x "
          f"{H_DROP/1e6:.4f} MJ/kg = {P_DROP:.1f} W")
    ARC_POWER = ARC_I*ARC_U*_ETA_OU - P_DROP
    if ARC_POWER <= 0.0:
        sys.exit(f"ERROR: I*U*eta - Hd = {ARC_I*ARC_U*_ETA_OU:.0f} - "
                 f"{P_DROP:.0f} W <= 0.")
elif ARC_MODEL != "goldak":
    sys.exit(f"ERROR: ARC_MODEL must be 'goldak' or 'ou', got {ARC_MODEL!r}")
if DROP_MOMENTUM not in ("impulse", "pressure"):
    sys.exit(f"ERROR: DROP_MOMENTUM must be 'impulse' or 'pressure', "
             f"got {DROP_MOMENTUM!r}")

print(f"  energy    U*I {ARC_U*ARC_I:.0f} W  ->  droplets (eta_2 {ETA_2:.3f}) "
      f"{P_DROP:.0f} W as mass at {DROP_T:.0f} K")
if ARC_MODEL == "goldak":
    print(f"            arc source (eta_1 {ETA_1:.3f}) {ARC_POWER:.0f} W, "
          f"unmodelled losses {(1-ETA_TOTAL)*ARC_U*ARC_I:.0f} W")
else:
    print(f"            arc source Ou: I*U*eta {ARC_I*ARC_U*_ETA_OU:.0f} W "
          f"(eta {_ETA_OU}) - Hd {P_DROP:.0f} W = {ARC_POWER:.0f} W, "
          f"rb {ARC_RB*1e3:g} mm")

_DC = (("Zhao Eq. 30 from the wire feed",
        "K&B chain at 135 A (droplet-model-derivation.md sec. 5); Zhao's 0.9 is internal circulation",
        "Zhao Table 3 velocity-inlet", "pi*(d/2)^2*Vw, halved by 'sym'")
       if ZHAO_PROD else
       ("Zhao Eq. 30 from the wire feed", "measured after separation, not fed",
        "Zhao Table 3 velocity-inlet", "pi*(d/2)^2*Vw, halved by 'sym'")
       if not OU_STEEL else
       ("K&B PIT radius at this current (droplet-model-derivation.md sec. 5)",
        "K&B velocity chain, NOT validated (ibid. sec. 7); momentum only via pressure",
        "2673 K FIXED (Y&D 1999; not a free parameter)",
        (f"Yu 2026 Table 3: 324 cm/min of 1.2 mm wire; halved by 'sym'" if OU_CONDITION == "yu26" else
         f"A_d*U_S, A_d measured {OU_AD*1e6:.2f} mm2 ({OU_CONDITION}, {OU_AD_PICK}); halved by 'sym'")))
DROPLET_BLOCK = f"""
// Droplets -- Edit 4. The PRESENCE of droplet_radius_m switches them on, the
// same convention the arc uses. Delete these five lines and the case runs
// arc-only, bit-comparably with everything before this edit.
droplet_radius_m       {DROP_R};        // {_DC[0]}
droplet_v_impact_m_s   {DROP_V};        // {_DC[1]}
droplet_T_K            {DROP_T};        // {_DC[2]}
wire_volume_rate_m3_s  {WIRE_VDOT:.6g};   // {_DC[3]}
droplet_standoff_m     {DROP_GAP};        // clear of existing metal
droplet_momentum       {DROP_MOMENTUM};   // impulse | pressure (Ou Eq. 9, m_dot*v/(pi r^2))
""" if DROPLETS else ""

ARC_BLOCK = (f"""arc_power_W       {ARC_POWER:.1f};    // eta_1*U*I, NOT eta*U*I.
                                    // Zhu [32] Eq. 8: eta_1 = eta - eta_2.
                                    // eta_total {ETA_TOTAL} (Zhao Table 4),
                                    // eta_2 {ETA_2:.3f} (Zhu Eq. 9) is the share
                                    // the droplets already carry in as mass at
                                    // {DROP_T:.0f} K. Was {ETA_TOTAL*ARC_U*ARC_I:.0f} W, which
                                    // put 103% of U*I into the workpiece.
goldak_af_m       {AF};             // forward semi-axis, narrow
goldak_ar_m       {AR};             // rear semi-axis, wide (torch is moving)
goldak_b_m        {BB};             // half width, y
goldak_c_m        {CC};             // depth, z -- HALF ellipsoid below surface
""" if ARC_MODEL == "goldak" else f"""arc_power_W       {ARC_POWER:.3f};  // I*U*eta - Hd. The solver recomputes it
                                    // and refuses a mismatch > 0.1%.
arc_rb_m          {ARC_RB};         // Ou Eq. 6 radius. UNPUBLISHED: free
                                    // parameter, calibrated on one Ou 2018
                                    // Fig. 7-8 condition, then held fixed.
arc_eta           {_ETA_OU};             // total efficiency, REQUIRED. Default
                                    // ETA_TOTAL (the Goldak path's); 0.67 only
                                    // as an explicit override on Ou's steel.
arc_voltage_V     {ARC_U:g};
arc_Hd_W          {P_DROP:.3f};    // CHECK VALUE ONLY. The solver computes Hd itself
                                    // = rho*Vdot*[int poly_cp dT + L], TRef {T_AMB:.0f} K
                                    // -> droplet_T_K {DROP_T:.0f} K, and refuses this
                                    // if it differs by > 0.1%.
""")

CASE_PARAMS = HEAD.format(cls="dictionary", loc="constant",
                          obj="caseParameters") + f"""// Read by createFields.H with READ_IF_PRESENT. The presence of goldak_af_m
// (Goldak) or arc_rb_m (Ou surface Gaussian) is what switches the arc on --
// never both; without this file arcSource stays identically
// zero and the run is bit-identical to stock laserbeamFoam.

{ARC_BLOCK}travel_speed_m_s  {TRAVEL};
arc_x0_m          -0.010;           // torch start. Domain is x[-15,+35]
                                      // (50 mm, Zhao coupon); a 40 mm bead at
                                      // 20 mm/s runs -10 -> +30, leaving 5 mm
                                      // lead-in and 5 mm run-out as Zhao has.
                                      // Was 0, which put arc-off at +40 mm --
                                      // 5 mm PAST the plate edge.
arc_y0_m          0;                // on the symmetry plane
arc_z0_m          0;                // substrate top surface

// Arc pressure, Zhao Eq. 25:  P = mu0*I^2/(8*pi*sp^2) * exp(-r^2/(2*sp^2))
// Peak {5e-8*ARC_I*ARC_I/0.002**2:.1f} Pa (mu0/(8*pi) = 5e-8). Surface integral
// 2*pi*sp^2*peak = mu0*I^2/4 = {_math.pi*1e-7*ARC_I*ARC_I*1e3:.2f} mN (corrected 2026-12-08;
// this line used to state mu0*I^2/(4*pi), pi x too small). = Ou 2021 Eq. 8 with
// its two typos fixed (Erratum 12).
// Omit arc_current_A, or set it to 0, to switch the term off entirely.
arc_current_A     {ARC_I:g};            // A, Zhao Table 2
sigma_p_m         0.002;            // arc pressure distribution radius [est.]
arc_p_zmax_m      0.003;            // applied below arc_z0 + this. Keeps the
                                    // term off free-flying droplets, which
                                    // already carry a prescribed velocity --
                                    // 228 Pa is ~6x a droplet's own weight.
sym               {SYM};            // {SYM} domain -> target {ARC_POWER*(0.5 if SYM=="half" else 1.0):g} W
{DROPLET_BLOCK}"""

if MESH_V2:
    # Ou steel (user, 2026-12-07): ONE arc-column radius for heat, pressure
    # and current, so the fit keeps one free parameter. No shielding-gas jet
    # (Ou has no gas phase; its gas cooling is folded into h_c). Each scalar
    # below is rewritten from r_b, so arc pressure and Lorentz MOVE when r_b
    # is fitted; both scale as I^2, 2.2x Zhao's 135 A at 200 A.
    #
    # CONVENTIONS DIFFER, so "same radius" means the same Gaussian SIGMA:
    #   heat      exp(-r^2/(2 rb^2))   updateArcSource.H     -> sigma = rb
    #   pressure  exp(-r^2/(2 sp^2))   updateArcPressure.H   -> sp = rb
    #   current   exp(-r^2/sj^2)       updateArcLorentz.H    -> sj = sqrt(2) rb
    _SP = ARC_RB
    _SJ = _math.sqrt(2.0)*ARC_RB
    _mech_old = CASE_PARAMS[CASE_PARAMS.index("arc_x0_m"):CASE_PARAMS.index("sym ")]
    _mech_new = f"""arc_x0_m          {ARC_X0};           // torch start. Domain x[{X0*1e3:g},{X1*1e3:g}] mm; the arc
                                    // runs {ARC_X0*1e3:g} -> {(ARC_X0+TRAVEL*END_TIME)*1e3:g} mm over {END_TIME:g} s.
                                    // NO OFF-SWITCH: endTime sets the track.
arc_y0_m          0;
arc_z0_m          0;                // substrate top surface

// Arc pressure, Zhao Eq. 25:  P = mu0*I^2/(8*pi*sp^2) * exp(-r^2/(2*sp^2))
// sp = r_b. Peak {5e-8*ARC_I*ARC_I/_SP**2:.1f} Pa; surface integral mu0*I^2/4 = {_math.pi*1e-7*ARC_I*ARC_I*1e3:.2f} mN
// (corrected 2026-12-08: was stated as mu0*I^2/(4*pi)). = Ou 2021 Eq. 8, typos fixed (Erratum 12).
arc_current_A     {ARC_I:g};
sigma_p_m         {_SP:.6g};        // = arc_rb_m (one column radius, user 2026-12-07)
arc_p_zmax_m      {Z1:g};           // UNGATED within the domain. The 3 mm gate
                                    // of the Al cases would cut the pressure
                                    // off a 3.8 mm steel crown, and no fixed z
                                    // separates crown from droplet (droplets
                                    // spawn 0.5 mm above the crown). Cost: an
                                    // airborne droplet feels the pressure for
                                    // ~10 ms of each ~25 ms cycle (~5% of the
                                    // arc force, recorded in PROVENANCE).

// Arc Lorentz force, Zhao Eqs. 22-24 (derived form), in the SUBSTRATE slab
// z0-L .. z0 only (updateArcLorentz.H): none in the deposit above z = 0.
arc_lorentz       true;
sigma_j_m         {_SJ:.6g};        // = sqrt(2)*arc_rb_m: same sigma as the heat
substrate_L_m     {LORENTZ_L:g};          // {"plate thickness: self-field slab depth" if LORENTZ_L != 0.004 else "Ou's 4 mm coupon: the current slab (sec. 23.14: NOT the plate thickness when --plate is set)"}
// No gas_* keys: no shielding-gas jet (Ou has no gas phase).
"""
    if ZHAO_PROD:
        _mech_new = _mech_new.replace(
            "// No gas_* keys: no shielding-gas jet (Ou has no gas phase).\n",
            "// Shielding gas: Zhao Eq. 28 jet, gas_* keys at the end of this file\n"
            "// (AMENDMENT 3, user 2026-12-19; production itself has no gas jet).\n")
    if PHASE3:
        _anc = "// No gas_* keys"
        if _mech_new.count(_anc) != 1 and _mech_new.count("// Shielding gas: Zhao Eq. 28") != 1:
            sys.exit("ERROR: cannot place the Phase 3 keys in caseParameters")
        _p3 = (
            "// PHASE 3 current model (user 2026-12-21, AMENDMENT 7; docs/analysis/phase3-current-model.md).\n"
            "// The current is SOLVED (div(sigma grad phiE) = -S) through plate AND deposit; the slab text\n"
            "// above describes only the self-field's g(z) now (substrate_L_m is its slab depth).\n"
            "arc_current_solve     true;\n"
            + ("arc_ground_patch      substrateBottom;   // Zhao's analytic current also exits the plate bottom\n"
               if ZHAO_PROD else
               "arc_ground_patch      substrateBottom;   // the current exits the plate bottom (Ou: no published ground; assumed)\n") +
            "arc_joule             true;              // |J|^2/sigma in TEqn\n"
            "arc_lorentz_bodyforce true;              // no CSF damper on a body force (it doubled it)\n"
            f"B_applied_T           ({BFIELD[0]:g} {BFIELD[1]:g} {BFIELD[2]:g});   // constant applied field, tesla\n")
        _key = _anc if _mech_new.count(_anc) == 1 else "// Shielding gas: Zhao Eq. 28"
        _mech_new = _mech_new.replace(_key, _p3 + _key)
    CASE_PARAMS = CASE_PARAMS.replace(_mech_old, _mech_new)
    if ZHAO_PROD:
        # Zhao Eq. 28 shielding gas (user 2026-12-19, AMENDMENT 3): the SAME boundary
        # condition text as tools/patch_shieldgas.py (used by G1, C1, case A), applied
        # here because that script accepts only Goldak cases with a 0.orig/ directory.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import patch_shieldgas as _psg
        CASE_PARAMS = CASE_PARAMS.rstrip() + "\n" + _psg.PARAMS_BLOCK.replace(
            "0.orig/U", "initial/U").format(q=_psg.Q_DEFAULT, qlpm=_psg.Q_DEFAULT*6e4,
                                           rn=_psg.RN_DEFAULT, rw=_psg.RW_DEFAULT)

G_DICT = HEAD.format(cls="uniformDimensionedVectorField", loc="constant",
                     obj="g") + """// WRITTEN, NOT COPIED, and that distinction is the point of this file.
//
// This was copied verbatim from the donor, and the donor is Plate2D-mhd: a
// TWO-DIMENSIONAL x-y case in which y is vertical, so its g is (0 -9.81 0).
//
// This mesh is z-up and travel is +x. Everything else already agrees:
//     setFieldsDict          fills z < 0 with metal, argon above
//     caseParameters         arc_z0_m 0 is "substrate top surface"
//     blockMeshDict          inlet is the z-max face, substrateBottom z-min
//     updateArcSource.H      skips cells with (Cc.z() - arc_z0_) > 0
//     updateDropletSource.H  applies the impact force along (0 0 -1)
//
// Copying the donor's g pointed gravity along -y, HORIZONTAL here. It reaches
// the momentum equation through ghf*fvc::snGrad(rho*rhok) in UEqn.H, so the
// failure was not a crash but a plausible-looking wrong answer: the crown
// drifted off the centreline, Boussinesq buoyancy drove the argon plume 25 mm
// sideways into farField instead of upward, and the deposit never spread
// under its own weight.
//
// Re-meshed on a different vertical axis? Edit this. Do not make it a copy.

dimensions      [0 1 -2 0 0 0 0];
value           (0 0 -9.81);

// ************************************************************* //
"""

LASER_OFF = HEAD.format(cls="dictionary", loc="constant",
                        obj="LaserProperties") + """// WAAM is heated by the arc, not a laser. The laser object is constructed
// unconditionally by the solver, so this dictionary must exist -- but every
// power in timeVsLaserPower is zero.
radialPolarHeatSource no;

lasers
(
    laser0
    {
        timeVsLaserPosition
        {
            file            "$FOAM_CASE/constant/timeVsLaserPosition";
            outOfBounds     clamp;
        }
        timeVsLaserPower
        {
            file            "$FOAM_CASE/constant/timeVsLaserPower";
            outOfBounds     clamp;
        }
        V_incident      (0 0 -1);   // straight down; irrelevant at zero power
        laserRadius     0.0005;
        wavelength       1.064e-6;
        e_num_density   5.83e29;
    }
);
"""

# ============================================================ system/
def _graded_n(L, d0, R):
    """Cells to span L, starting at d0, with last/first cell ratio R."""
    n = 2
    while n < 1000:
        q = R**(1.0/(n - 1))
        span = d0*(q**n - 1)/(q - 1) if abs(q - 1) > 1e-12 else d0*n
        if span >= L:
            return n
        n += 1
    sys.exit(f"ERROR: cannot grade {L*1e3:g} mm from {d0*1e3:g} mm at ratio {R}")


def blockmesh():
    Lx, Ly, Lz = X1 - X0, Y1 - Y0, Z1 - Z0

    n_xl = _graded_n(FX0 - X0, CELL, EXPAND)
    n_xf = round((FX1 - FX0)/CELL)
    n_xr = _graded_n(X1 - FX1, CELL, EXPAND)
    # y: two sections on a half domain (fine at the symmetry plane, grading
    # out), three on a full one (grading in, fine, grading out) -- exactly the
    # x pattern mirrored, so the mesh is symmetric about y = 0 to the last bit.
    # That symmetry matters: on a full domain with B = 0 the SOLUTION must be
    # mirror-symmetric too, and any asymmetry is accumulated numerical error.
    # An asymmetric mesh would make that check meaningless.
    n_yl = _graded_n(FY0 - Y0, CELL, EXPAND) if SYM == "full" else 0
    n_yf = round((FY1 - FY0)/CELL)
    n_yc = _graded_n(Y1 - FY1, CELL, EXPAND)
    nx, ny, nz = n_xl + n_xf + n_xr, n_yl + n_yf + n_yc, round(Lz/CELL)

    # multiGrading on a single block: each triple is
    #   (fraction of edge length, fraction of cells, last/first cell ratio)
    # The leading x section runs from the COARSE end toward the fine region,
    # so its ratio is 1/EXPAND -- cells shrink along it.
    gx = (f"( ({(FX0-X0)/Lx:.6g} {n_xl/nx:.6g} {1/EXPAND:g}) "
          f"({(FX1-FX0)/Lx:.6g} {n_xf/nx:.6g} 1) "
          f"({(X1-FX1)/Lx:.6g} {n_xr/nx:.6g} {EXPAND:g}) )")
    if SYM == "full":
        gy = (f"( ({(FY0-Y0)/Ly:.6g} {n_yl/ny:.6g} {1/EXPAND:g}) "
              f"({(FY1-FY0)/Ly:.6g} {n_yf/ny:.6g} 1) "
              f"({(Y1-FY1)/Ly:.6g} {n_yc/ny:.6g} {EXPAND:g}) )")
    else:
        gy = (f"( ({(FY1-Y0)/Ly:.6g} {n_yf/ny:.6g} 1) "
              f"({(Y1-FY1)/Ly:.6g} {n_yc/ny:.6g} {EXPAND:g}) )")
    gz = "1"

    # On a full domain the y = y_min face is no longer a mirror -- it is the
    # same kind of truncation as y = y_max, so both join farField and the
    # symmetryPlane patch disappears entirely.
    if SYM == "full":
        ysym = ""
        yfar = "((3 2 6 7) (0 1 5 4))"
    else:
        ysym = "    symmetry        { type symmetryPlane; faces ((0 1 5 4)); }\n"
        yfar = "((3 2 6 7))"

    if MESH_V2:
        return _blockmesh_v2(nx, ny, gx, gy, ysym)

    s = HEAD.format(cls="dictionary", loc="system", obj="blockMeshDict")
    s += f"""convertToMeters 1;

vertices
(
    ({X0} {Y0} {Z0})
    ({X1} {Y0} {Z0})
    ({X1} {Y1} {Z0})
    ({X0} {Y1} {Z0})
    ({X0} {Y0} {Z1})
    ({X1} {Y0} {Z1})
    ({X1} {Y1} {Z1})
    ({X0} {Y1} {Z1})
);

blocks
(
    hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz})
    simpleGrading
    (
        {gx}
        {gy}
        {gz}
    )
);

edges ();

boundary
(
    inlet           {{ type patch;         faces ((4 5 6 7)); }}
    outlet          {{ type patch;         faces ((0 3 7 4) (1 2 6 5)); }}
{ysym}    substrateBottom {{ type wall;          faces ((0 1 2 3)); }}
    farField        {{ type wall;          faces {yfar}; }}
);

mergePatchPairs ();

// ************************************************************* //
"""
    return s, nx*ny*nz, (nx, ny, nz)


def _blockmesh_v2(nx, ny, gx, gy, ysym):
    """MESH_V2: two blocks stacked at z = 0, identical x/y grading so the
    shared face is conformal. The split exists only so the substrate's x-end
    faces (z < 0) can be the WALL patch plateEnds while the gas above them
    stays on the open 'outlet'. Uniform CELL in z throughout."""
    if SYM != "full":
        sys.exit("ERROR: MESH_V2 is written for the full domain only.")
    nzf, nzu = round(ZFINE/CELL), round(Z1/CELL)
    if abs(nzf*CELL - ZFINE) > 1e-12 or abs(nzu*CELL - Z1) > 1e-12:
        sys.exit("ERROR: MESH_V2 needs ZFINE and Z1 on whole cells.")
    Lg = -Z0 - ZFINE                       # graded substrate below -ZFINE
    if Lg < 1e-12:
        nzg, zgrade, gnote = 0, "1", "uniform"
    else:
        # fewest cells with ratio <= 1.3: CELL*(r^n - 1)/(r - 1) = Lg, first cell CELL at -ZFINE
        def _ratio(n):
            lo, hi = 1.0 + 1e-9, 3.0
            for _ in range(200):
                r = 0.5*(lo + hi)
                lo, hi = (r, hi) if CELL*(r**n - 1)/(r - 1) < Lg else (lo, r)
            return 0.5*(lo + hi)
        nzg = next(n for n in range(1, 200) if _ratio(n) <= 1.3)
        r = _ratio(nzg)
        big = CELL*r**(nzg - 1)
        # blockMesh expansion = last/first cell along +z: the large cell is at Z0 (first)
        zgrade = (f"( ({Lg/-Z0:.6g} {nzg/(nzg + nzf):.6g} {1/r**(nzg - 1):.6g}) "
                  f"({ZFINE/-Z0:.6g} {nzf/(nzg + nzf):.6g} 1) )")
        gnote = (f"graded {Z0*1e3:g}..{-ZFINE*1e3:g} mm: {nzg} cells, ratio {r:.4f}/cell, "
                 f"{CELL*1e3:g} -> {big*1e3:.2f} mm; uniform {CELL*1e3:g} mm above {-ZFINE*1e3:g} mm")
    nzl = nzg + nzf
    s = HEAD.format(cls="dictionary", loc="system", obj="blockMeshDict")
    s += f"""convertToMeters 1;

// MESH_V2 (make_waam_case.py, 2026-12-07): substrate block z[{Z0*1e3:g},0] mm
// and gas block z[0,{Z1*1e3:g}] mm. plateEnds = substrate x-ends (wall).
// substrate z: {gnote}
vertices
(
    ({X0} {Y0} {Z0})
    ({X1} {Y0} {Z0})
    ({X1} {Y1} {Z0})
    ({X0} {Y1} {Z0})
    ({X0} {Y0} 0)
    ({X1} {Y0} 0)
    ({X1} {Y1} 0)
    ({X0} {Y1} 0)
    ({X0} {Y0} {Z1})
    ({X1} {Y0} {Z1})
    ({X1} {Y1} {Z1})
    ({X0} {Y1} {Z1})
);

blocks
(
    hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nzl})
    simpleGrading
    (
        {gx}
        {gy}
        {zgrade}
    )
    hex (4 5 6 7 8 9 10 11) ({nx} {ny} {nzu})
    simpleGrading
    (
        {gx}
        {gy}
        1
    )
);

edges ();

boundary
(
    inlet           {{ type patch; faces ((8 9 10 11)); }}
    outlet          {{ type patch; faces ((4 7 11 8) (5 6 10 9)); }}
    plateEnds       {{ type wall;  faces ((0 3 7 4) (1 2 6 5)); }}
    substrateBottom {{ type wall;  faces ((0 1 2 3)); }}
    farField        {{ type wall;  faces ((3 2 6 7) (0 1 5 4) (7 6 10 11) (4 5 9 8)); }}
);

mergePatchPairs ();

// ************************************************************* //
"""
    return s, nx*ny*(nzl + nzu), (nx, ny, nzl + nzu)


SETFIELDS = HEAD.format(cls="dictionary", loc="system", obj="setFieldsDict") + """// Everything starts as argon; every cell below z = 0 becomes metal. The box is
// deliberately larger than the domain in x and y so the substrate is complete.
defaultFieldValues
(
    volScalarFieldValue alpha.metal 0
);

regions
(
    boxToCell
    {
        box (-1 -1 -1) (1 1 0);
        fieldValues
        (
            volScalarFieldValue alpha.metal 1
        );
    }
);

// ************************************************************* //
"""

# 4 subdomains split along x only. NOT a free choice: every comparison in this
# study is between runs that must differ in exactly one thing, and the
# decomposition perturbs the arithmetic (different summation order at every
# processor boundary). On a system where a 1-ULP difference amplifies to tens
# of percent, that is a real perturbation, so it is pinned here in the case
# rather than typed on a command line where it can silently change between
# runs. Split along x because the arc travels in x over a 60 mm domain; y is
# only 25 mm and all the physics sits against the symmetry plane, so splitting
# y would put a processor boundary through the pool.
# .format() is used on this, so every literal brace is doubled. The FoamFile
# header's braces are literal; only {NPROC} and {DX}/{DY}/{DZ} are fields.
DECOMPOSE_T = """FoamFile
{{
    version     2.0;
    format      ascii;
    class       dictionary;
    location    "system";
    object      decomposeParDict;
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

numberOfSubdomains  {NPROC};

method              simple;

simpleCoeffs
{{
    n               ({DX} {DY} {DZ});
    delta           0.001;
}}

// ************************************************************* //
"""

ALLRUN = """#!/bin/sh
cd "${0%/*}" || exit 1
. $WM_PROJECT_DIR/bin/tools/RunFunctions

# The fields are written to initial/, not 0/, so that a re-run always starts
# from a pristine copy instead of from whatever the last run left behind.
# THIS COPY IS NOT OPTIONAL AND NOT COSMETIC. Without it:
#   setFields  warns "Field alpha.metal not found" and does nothing, so the
#              whole domain stays argon and the arc finds no metal to heat
#   postProcess falls back to writing into constant/ instead of 0/, and
#              pool_stats_waam.py -- which only looks in time directories --
#              then reports no mesh at all
# Both failures are warnings, not errors, so the case runs and produces
# confident nonsense. Use this script rather than typing the steps by hand.
# REFUSE BEFORE DESTROYING. runApplication skips any stage whose log already
# exists, so on a second invocation the stages below all decline -- but the
# rm above them had already deleted 0/ and the processor directories. The
# case was left wiped AND unrun, which is the worst of both. Check first.
# -f FIRST. Previously the guard below ran first and rejected everything,
# including the -f that exists to get past it, so the flag was unreachable.
if [ "$1" = "-f" ]; then
    echo "Cleaning: time directories, processor*, 0/ and logs"
    foamListTimes -rm > /dev/null 2>&1
    rm -rf 0 processor* log.*
fi

if ls log.* >/dev/null 2>&1; then
    echo "ERROR: this case has already been run -- log.* files are present."
    echo "  NOTHING HAS BEEN TOUCHED."
    echo
    echo "  To re-run it from scratch (deletes 0/, processor*/, log.* and"
    echo "  every time directory):"
    echo "      ./Allrun -f"
    echo
    echo "  To keep this run, copy the case aside first."
    exit 1
fi

echo "Copying 'initial' to 0"
rm -rf 0 processor*
cp -r initial 0

runApplication blockMesh
runApplication setFields
runApplication decomposePar
runParallel laserbeamFoam
runApplication reconstructPar

# Cell centres and volumes LAST. writeCellCentres also writes a field called
# 'C', and C is the mesh cell-centre symbol in OpenFOAM; putting it into 0/
# before decomposePar means decomposing a field with a reserved name. The
# reference run generated these after the solve and is proven, so keep that
# order. They describe the mesh, so once per mesh is enough.
runApplication -s cellCentres postProcess -func writeCellCentres -time 0
runApplication -s cellVolumes postProcess -func writeCellVolumes -time 0
"""


# ============================================================ build
def main():
    global DARCY_A        # "CK" is resolved against the case's own viscosity
    force = "--force" in sys.argv

    # A half domain is a mirror about y = 0. A field along x or z is not
    # mirror-symmetric, so imposing one on a half domain silently solves a
    # different problem -- and the result is smooth and plausible, which is
    # what makes it dangerous. Refuse rather than assume.
    if SYM == "half" and B_DIRECTION in ("x", "z"):
        sys.exit(f"ERROR: B along {B_DIRECTION} breaks the mirror at y = 0, so "
                 f"a half domain cannot represent it.\n"
                 f"  Set SYM = \"full\". The answer would look completely "
                 f"reasonable and be wrong.")
    if SYM not in ("half", "full"):
        sys.exit(f"ERROR: SYM is {SYM!r}; it must be \"half\" or \"full\". "
                 f"The solver reads it to decide whether to deliver "
                 f"{ARC_POWER*0.5:g} W or {ARC_POWER:g} W.")
    for p, what in ((DONOR, "donor case"), (MATS, "property set")):
        if not p.exists():
            sys.exit(f"ERROR: {p} not found ({what})")
    if CASE.exists():
        if not force:
            sys.exit(f"ERROR: {CASE} exists. Re-run with --force to replace it.")
        # --force is MORE destructive than Allrun -f: that only clears 0/,
        # processor*/, log.* and the time directories, while this removes the
        # whole case. It has already eaten one completed run (A1' at 1512 W,
        # archived after the rebuild, so the copy held dictionaries only).
        # Any solver log counts, gzipped or renamed (finished runs' logs were
        # gzipped 2026-12-21; older cases carry log.laserbeamFoam.C1 etc.).
        if any(CASE.glob("log.laserbeamFoam*")):
            sys.exit(f"REFUSING: {CASE} holds results (log.laserbeamFoam*).\n"
                     f"  --force calls shutil.rmtree on the WHOLE case.\n"
                     f"  Copy it aside first:\n"
                     f"      cp -r {CASE} {CASE}-archive\n"
                     f"  then re-run with --force.")
        shutil.rmtree(CASE)

    (CASE / "initial").mkdir(parents=True)
    (CASE / "constant").mkdir()
    (CASE / "system").mkdir()

    if ZHAO_PROD:
        # AMENDMENT 3: inlet U -> Zhao Eq. 28 codedFixedValue jet, inlet p_rgh ->
        # fixedFluxPressure (patch_shieldgas.py's own entries, unchanged).
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import patch_shieldgas as _psg
        import shieldgas_open as _sgo   # AMENDMENT 4 (user 2026-12-20): open ceiling outside the nozzle
        for _f, _entry, _was in (("U", _sgo.U_ENTRY, "pressureInletOutletVelocity"),
                                 ("p_rgh", _sgo.PRGH_ENTRY, "totalPressure")):
            _t = FIELDS[_f]
            _a, _b = _psg.patch_block(_t, "inlet")
            if _was not in _t[_a:_b]:
                sys.exit(f"ERROR: initial/{_f} inlet is not {_was}; refusing to add the gas jet")
            FIELDS[_f] = _t[:_a] + _entry + _t[_b + 1:].lstrip("\n")
    for name, text in FIELDS.items():
        (CASE / "initial" / name).write_text(text)

    # --- properties: substitute the one token the file still carries ---------
    props = MATS.read_text()
    if "@sigma_e_gas@" in props:
        props = props.replace("@sigma_e_gas@", str(SIGMA_E_GAS))
    elif "@" in props:
        sys.exit("ERROR: transportProperties still holds an unexpected @token@. "
                 "Substitute it before this case can run.")

    # --- the magnetic switch, written explicitly ----------------------------
    # Omitting it is not the same as setting it false: the solver defaults to
    # TRUE and silently spends 79% of its linear solves on a zero field. This
    # writes the entry whether or not the materials file carries one, and
    # verifies afterwards, because "I assumed it was off" is how 100 minutes
    # went into divergence-cleaning a field that does not exist.
    em = "true" if ELECTROMAGNETICS else "false"
    if re.search(r"^\s*electromagnetics\s+\S+;", props, re.M):
        props = re.sub(r"^\s*electromagnetics\s+\S+;",
                       f"electromagnetics {em};", props, count=1, flags=re.M)
        how = "replaced in the materials file"
    else:
        # Insert after the FoamFile header's separator rather than appending,
        # so it reads as a deliberate setting and not as an afterthought.
        m = re.search(r"^//\s*\*.*$", props, re.M)
        line = f"\nelectromagnetics {em};   // Track A: no field. Track B sets true.\n"
        if m:
            props = props[:m.end()] + "\n" + line + props[m.end():]
            how = "inserted after the header"
        else:
            props = props.rstrip() + "\n" + line
            how = "appended (no header separator found)"

    n = len(re.findall(r"^\s*electromagnetics\s+\S+;", props, re.M))
    if n != 1:
        sys.exit(f"ERROR: transportProperties ended up with {n} "
                 f"'electromagnetics' entries. Refusing to write a dictionary "
                 f"whose most expensive switch is ambiguous.")

    if DARCY_A is not None and re.search(r"^\s*darcy_A\s", props, re.M):
        # 2026-12-22: a materials file may carry its own sourced darcy_A (IN625: Wang 2021,
        # d 27 um). The generator's DEFAULT Carman-Kozeny ("CK", d = DARCY_D_M) then yields
        # to it; an EXPLICIT --darcy value is still refused as ambiguous.
        if DARCY_A != "CK":
            sys.exit("ERROR: the materials file already sets darcy_A; refusing "
                     "to write a second, ambiguous entry (--darcy given).")
        print("    darcy_A    kept from the materials file: "
              + re.search(r"^\s*darcy_A\s+(\S+);", props, re.M).group(1))
        DARCY_A = None
    if DARCY_A is not None:
        _nu = float(re.search(r"\bnu\s+([-+0-9.eE]+)\s*;", props).group(1))
        _rho = float(re.search(r"\brho\s+([-+0-9.eE]+)\s*;", props).group(1))
        _mu = _nu*_rho
        if DARCY_A == "CK":       # Carman-Kozeny at DARCY_D_M, this metal's mu
            DARCY_A = 180.0*_mu/DARCY_D_M**2
        _d = (180.0*_mu/DARCY_A)**0.5
        props = props.rstrip() + f"""

// Carman-Kozeny mushy-zone damping, written by make_waam_case.py (DARCY_A).
//   darcy_A = 180*mu/d^2, mu = nu*rho = {_nu:g}*{_rho:g} = {_mu:.4g} Pa.s
//   {DARCY_A:.3g} -> d = sqrt(180*{_mu:.4g}/{DARCY_A:.3g}) = {_d*1e6:.1f} um
//   (solver default 1e6 -> {(180*_mu/1e6)**0.5*1e6:.0f} um, the cell size.)
darcy_A           {DARCY_A:.6g};
"""
        print(f"    darcy_A    {DARCY_A:.3g} explicit (d = {_d*1e6:.1f} um, mu {_mu:.4g})")
    # MARANGONI IN THE MUSHY ZONE: ON FOR EVERY CASE (user 2026-12-21: "always set marangoni
    # mushy on for every run"). Removes upstream's hard zero below the liquidus; the force keeps
    # its liquid-fraction (epsilon1) ramp. Zhao 2021 sec. 4.2: in Al-5Mg's 815-906 K range "the
    # velocity field still exists". TOP LEVEL of transportProperties (a key inside metal { } is
    # silently ignored, createFields.H).
    if re.search(r"^\s*marangoni_mushy\s", props, re.M):
        sys.exit("ERROR: the materials file already sets marangoni_mushy")
    props = props.rstrip() + """

// Marangoni force kept in the mushy zone, ramped by the liquid fraction (no hard zero below the
// liquidus). Project rule, user 2026-12-21: ON in every case (make_waam_case.py).
marangoni_mushy     true;
"""
    if ZHAO_PROD:
        # AMENDMENT 5 (user 2026-12-20): free-surface convection = Zhao's 80 (Eq. 29: "not only on the
        # wall boundaries but also on the free surface of molten pool and droplets"; Table 4: h 80).
        # Before this the Zhao cases wrote NO key, so the solver default 0 applied (production: 8).
        if re.search(r"^\s*h_conv_Wm2K\s", props, re.M):
            sys.exit("ERROR: the materials file already sets h_conv_Wm2K")
        props = props.rstrip() + """

// Free-surface convection (TEqn: h*(T - TRef) on the metal-gas interface), Zhao 2021 Eq. 29 /
// Table 4: h 80 W/m2K. AMENDMENT 5, user 2026-12-20 (production uses 8; earlier Zhao cases had 0).
h_conv_Wm2K         80;
"""
    (CASE / "constant" / "transportProperties").write_text(props)

    (CASE / "constant" / "caseParameters").write_text(CASE_PARAMS)
    (CASE / "constant" / "LaserProperties").write_text(LASER_OFF)
    (CASE / "constant" / "timeVsLaserPower").write_text("(\n(0    0)\n(1000 0)\n)\n")
    (CASE / "constant" / "timeVsLaserPosition").write_text(
        "(\n(0    (0 0 1))\n(1000 (0 0 1))\n)\n")

    # constant/g is WRITTEN, never copied: the donor is 2D and y-up, this mesh
    # is z-up, and copying its g put gravity on a horizontal axis in every WAAM
    # case this script built. Only geometry-FREE settings may be copied below.
    (CASE / "constant" / "g").write_text(G_DICT)

    # --- proven settings: copied, never re-derived ---------------------------
    # NOTHING GEOMETRY-DEPENDENT IN THIS TUPLE. Re-adding "constant/g" here is
    # the specific mistake this comment exists to prevent.
    copied = []
    for rel in ("constant/turbulenceProperties",
                "system/fvSchemes", "system/fvSolution"):
        src = DONOR / rel
        if not src.exists():
            sys.exit(f"ERROR: {src} missing -- cannot proceed without it")
        shutil.copy2(src, CASE / rel); copied.append(rel)
    # LATENT-HEAT ADVECTION UPWIND (user 2026-12-20, every case built from now on;
    # docs/analysis/crash-root-cause-latent-scheme.md). The donor's (upstream's)
    # 'Gauss linear' lets a solid trace-metal cell export latent heat it never had
    # (eps clamped at 0, argon heat capacity) until T < 0 and sigFpe: both Zhao crashes.
    _fvs = (CASE / "system/fvSchemes").read_text()
    _pat = re.compile(r"^(\s*div\(rhoPhi,epsilon1\)\s+)Gauss\s+\w+;.*$", re.M)
    if len(_pat.findall(_fvs)) != 1:
        sys.exit("ERROR: expected exactly one div(rhoPhi,epsilon1) line in the donor fvSchemes")
    _fvs = _pat.sub(r"\1Gauss upwind;   // was Gauss linear (upstream): crash-root-cause-latent-scheme.md", _fvs)
    (CASE / "system/fvSchemes").write_text(_fvs)

    bm, ncells, dims = blockmesh()
    (CASE / "system" / "blockMeshDict").write_text(bm)

    # controlDict is COPIED from the donor and edited, never written fresh.
    # Rewriting it is how adjustTimeStep / maxCo / maxAlphaCo / maxDeltaT went
    # missing on the first attempt: they sit at the bottom of the donor's file,
    # they are easy to overlook, and omitting maxAlphaCo aborts the run on the
    # first timestep. Same principle as fvSchemes and fvSolution -- if the donor
    # has a working version, copy it.
    ctrl = (DONOR / "system/controlDict").read_text()
    for key, val in (("endTime", END_TIME), ("writeInterval", WRITE_EVERY),
                     ("deltaT", DT), ("maxDeltaT", DT)):
        pat = re.compile(rf"^{key}\s+\S+;", re.M)
        if len(pat.findall(ctrl)) != 1:
            sys.exit(f"ERROR: expected exactly one '{key}' line in the donor "
                     f"controlDict, found {len(pat.findall(ctrl))}")
        ctrl = pat.sub(f"{key:<15} {val};", ctrl, count=1)
    for must in ("adjustTimeStep", "maxCo", "maxAlphaCo", "maxDeltaT"):
        if must not in ctrl:
            sys.exit(f"ERROR: donor controlDict has no '{must}' -- the solver "
                     f"needs it and this script will not invent one")
    # libs: externalWallHeatFluxTemperature (Zhao Eq. 29) is NOT in
    # laserbeamFoam's default patchField table. VERIFIED on this machine:
    # log.laserbeamFoam gave "Unknown patchField type
    # externalWallHeatFluxTemperature for patch type wall", and the printed
    # table of valid types had zero entries matching 'external' or
    # 'wallHeatFlux'. The BC lives in
    #   src/thermoTools/derivedFvPatchFields/externalWallHeatFluxTemperature/
    # and ships as libthermoTools.so, which loads cleanly at run time.
    # MUST be written here, not added by hand: --force rewrites controlDict
    # from the donor, so a hand-added libs line vanishes on the next rebuild
    # and the run dies at startup. Exactly the constant/g failure mode.
    if "libs" not in ctrl:
        pat = re.compile(r"^application\s+\S+;", re.M)
        if len(pat.findall(ctrl)) != 1:
            sys.exit("ERROR: expected exactly one 'application' line in the "
                     "donor controlDict to anchor the libs entry")
        ctrl = pat.sub('libs            ("libthermoTools.so");\n\n'
                       + pat.findall(ctrl)[0], ctrl, count=1)

    if "--exaca" in sys.argv:   # user 2026-12-21: runs ready for ExaCA (per-step recorder, TL = the case metal's liquidus)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import pool_width as _pw
        _ts, _tl = _pw.case_melt_range(CASE)
        if _tl is None:
            sys.exit("ERROR: --exaca: no Tliquidus in the case's metal block")
        if re.search(r"^functions", ctrl, re.M):
            sys.exit("ERROR: --exaca: donor controlDict already has a functions block")
        _rec = (Path(__file__).resolve().parent / "exacaRecorder.template").read_text().replace("@TL@", f"{_tl:g}")
        if "@" in _rec.split("codeExecute", 1)[1].split("const scalar dTcr")[0]:
            sys.exit("ERROR: --exaca: unfilled placeholder")
        m = re.search(r"\n//\s\*+\s//\s*$", ctrl)
        blk = "\nfunctions\n{\n" + _rec + "}\n"
        ctrl = (ctrl[:m.start()] + "\n" + blk + ctrl[m.start():]) if m else (ctrl.rstrip() + "\n" + blk)
    if False:   # AMENDMENT 4: gasFlux (= -Q only under a closed ceiling) dropped; the open-ceiling BC prints its own split
        if re.search(r"^functions", ctrl, re.M):
            sys.exit("ERROR: donor controlDict already has a functions block; add gasFlux by hand")
        m = re.search(r"\n//\s\*+\s//\s*$", ctrl)
        blk = "\nfunctions\n{\n" + _psg.FUNC_ENTRY + "}\n"
        ctrl = (ctrl[:m.start()] + "\n" + blk + ctrl[m.start():]) if m else (ctrl.rstrip() + "\n" + blk)
    (CASE / "system" / "controlDict").write_text(ctrl)
    (CASE / "system" / "setFieldsDict").write_text(SETFIELDS)
    (CASE / "system" / "decomposeParDict").write_text(
        DECOMPOSE_T.format(NPROC=DECOMP[0]*DECOMP[1]*DECOMP[2],
                           DX=DECOMP[0], DY=DECOMP[1], DZ=DECOMP[2]))
    _allrun = ALLRUN
    if ZHAO_PROD:   # production's solver build on THIS case's PATH only (zhao-production-transfer.md)
        _pin = (
            '# ZHAO (docs/analysis/zhao-production-transfer.md): PRODUCTION\'s solver, commit 4a019a1, plus the\n'
            '# diagnostic tools/diag/twatch.H (min-T watchdog, PRINT ONLY, physics identical; AMENDMENT 5),\n'
            '# as a SEPARATE binary on THIS case\'s PATH only.\n'
            'export PATH="$FOAM_USER_APPBIN/prod4a019a1tw:$PATH"\n'
            '[ "$(command -v laserbeamFoam)" = "$FOAM_USER_APPBIN/prod4a019a1tw/laserbeamFoam" ] '
            '|| { echo "ERROR: 4a019a1+twatch binary not first on PATH"; exit 1; }\n\n')
        _anchor = 'echo "Copying \'initial\' to 0"'
        if _allrun.count(_anchor) != 1:
            sys.exit("ERROR: cannot place the 4a019a1 PATH pin in Allrun")
        if PHASE3:
            _bin = f"p3{P3_COMMIT}"
            if not (Path(os.environ.get("FOAM_USER_APPBIN", "/nonexistent")) / _bin / "laserbeamFoam").exists():
                sys.exit(f"ERROR: --phase3: binary $FOAM_USER_APPBIN/{_bin}/laserbeamFoam not built "
                         f"(build commit {P3_COMMIT} into it first)")
            _pin = (
                f'# PHASE 3 (AMENDMENT 7, docs/analysis/phase3-current-model.md): solver commit {P3_COMMIT}\n'
                f'# (Phase 3 current model + print-only twatch), as a SEPARATE binary on THIS case\'s PATH only.\n'
                f'export PATH="$FOAM_USER_APPBIN/{_bin}:$PATH"\n'
                f'[ "$(command -v laserbeamFoam)" = "$FOAM_USER_APPBIN/{_bin}/laserbeamFoam" ] '
                f'|| {{ echo "ERROR: {_bin} binary not first on PATH"; exit 1; }}\n\n')
        _allrun = _allrun.replace(_anchor, _pin + _anchor)
        (CASE / "SOLVER_COMMIT").write_text(
            f"{P3_COMMIT} (Phase 3 current model + print-only twatch)\n" if PHASE3
            else "4a019a1 + tools/diag/twatch.H (print only)\n")
    elif PHASE3:    # Ou Phase 3 pair (user 2026-12-21): the same p3 binary as the Zhao Phase 3 runs
        _bin = f"p3{P3_COMMIT}"
        if not (Path(os.environ.get("FOAM_USER_APPBIN", "/nonexistent")) / _bin / "laserbeamFoam").exists():
            sys.exit(f"ERROR: --phase3: binary $FOAM_USER_APPBIN/{_bin}/laserbeamFoam not built "
                     f"(build commit {P3_COMMIT} into it first)")
        _anchor = 'echo "Copying \'initial\' to 0"'
        if _allrun.count(_anchor) != 1:
            sys.exit("ERROR: cannot place the Phase 3 PATH pin in Allrun")
        _allrun = _allrun.replace(_anchor, (
            f'# PHASE 3 (docs/analysis/phase3-current-model.md): solver commit {P3_COMMIT}\n'
            f'# (Phase 3 current model + print-only twatch), as a SEPARATE binary on THIS case\'s PATH only.\n'
            f'export PATH="$FOAM_USER_APPBIN/{_bin}:$PATH"\n'
            f'[ "$(command -v laserbeamFoam)" = "$FOAM_USER_APPBIN/{_bin}/laserbeamFoam" ] '
            f'|| {{ echo "ERROR: {_bin} binary not first on PATH"; exit 1; }}\n\n') + _anchor)
        (CASE / "SOLVER_COMMIT").write_text(f"{P3_COMMIT} (Phase 3 current model + print-only twatch)\n")
    run = CASE / "Allrun"; run.write_text(_allrun); run.chmod(0o755)

    # The validation target, in the case's own record, where pool_width.py
    # reads it (it used to compare every case with Zhao's 8.2 mm Al bead).
    # Written first; the hand-written provenance goes BELOW it (append).
    if OU_STEEL and OU_CONDITIONS[OU_CONDITION].get("w_sub_mm"):
        w, lo, hi = OU_CONDITIONS[OU_CONDITION]["w_sub_mm"]
        # Fit isotherm = the CASE METAL's solidus (user, 2026-12-11, setup doc
        # sec. 23.1; supersedes 1745 K of 2026-12-08). The solver has one metal:
        # in an all-H13 case 1585/1725 K is the only melting range it knows, so
        # 1585 K is fitted and 1745 K (the 1040 plate's solidus, where the real
        # plate melted) is reported alongside as the single-material offset.
        # An all-AISI1040 case fits its own solidus, 1745 K.
        _iso = "isotherm 1585 K, also 1745 K" if OU_MATERIAL.startswith("H13") \
            else "isotherm 1745 K, also 1585 K"
        (CASE / "PROVENANCE.txt").write_text(
            f"VALIDATION TARGET: w_fuse_max {w:.2f} mm, range {lo:.2f}-{hi:.2f} mm, "
            f"{_iso} "
            f"(Ou 2018 Fig. {OU_CONDITION}, macrograph width, see OU_CONDITIONS w_sub_mm for the plane, "
            f"tools/macrograph_area.py; ou-fig7-validation-setup.md sec. 6)\n")
    if PHASE3 and not ZHAO_PROD:
        with open(CASE / "PROVENANCE.txt", "a") as _f:
            _f.write(f"PHASE 3 (user 2026-12-21): the Ou {OU_CONDITION} Phase 3 pair (field-off baseline / field-on). Welding "
                     f"current SOLVED through plate and deposit (arc_current_solve, ground substrateBottom: assumed, Ou "
                     f"publishes none), Joule heating, arc Lorentz as a body force. Solver {P3_COMMIT}. B_applied_T "
                     f"({BFIELD[0]:g} {BFIELD[1]:g} {BFIELD[2]:g}) T. Differs from ou7b-H13enh-rb2-prod (4a019a1) also in "
                     f"marangoni_mushy true and div(rhoPhi,epsilon1) Gauss upwind (generator defaults since 2026-12-20/21): "
                     f"compare field-on ONLY with its own field-off pair, never with production. "
                     f"docs/analysis/phase3-current-model.md\n")

    if ZHAO_PROD:
        (CASE / "PROVENANCE.txt").write_text(
            "VALIDATION TARGET (Zhao 2021 Table 5, SPSL EXPERIMENT; bar 15 %, user 2026-12-19): "
            "deposit height 1.80 mm at Zhao X = 25 mm = our x = +10 mm (1.53-2.07); "
            "deposit length 43.28 mm (36.79-49.77). Pre-registration: "
            "docs/analysis/zhao-production-transfer.md\n"
            "AMENDMENT 1 (user 2026-12-19 ~22:20, before the run): + bead width at the plate surface 7.23 mm (6.15-8.31, bead_toe.py) "
            "and penetration 1.0 mm at 815 K (0.85-1.15, envelope, section_shape.py --midpoint --levels=815), both from Zhao Fig. 18a "
            "(docs/analysis/zhao-fig18a-measured.md). Four metrics, all must pass.\n"
            f"AMENDMENT 2 (user 2026-12-19): r_b CALIBRATED on penetration (1.0 mm, fit band 0.85-1.15), interval 1.0-3.0 mm, "
            f"at most 3 runs; width/height/length are the predictions. This case: r_b {ARC_RB*1e3:g} mm.\n"
            "AMENDMENT 3 (user 2026-12-19 ~23:00, before any result): Zhao Eq. 28 shielding-gas jet ADDED "
            "(20 L/min argon, annulus Rw 0.6 / Rn 10 mm, patch_shieldgas.py BC text); production has no gas.\n"
            "AMENDMENT 4 (user 2026-12-20, before any result of an open-ceiling run): the ceiling OUTSIDE the nozzle is OPEN "
            "(tools/shieldgas_open.py: as the no-gas top, pressureInletOutletVelocity / totalPressure p0 0, face by face); the jet "
            "inside r < Rn is unchanged. Reason: the closed-ceiling run zhao-spsl-gas-rb2 grew ceiling spatter from droplet 3 "
            "(0.0996 s) and crashed at 1.0435 s; matched no-gas runs (M2, steel prod) have no detached metal.\n"
            "AMENDMENT 5 (user 2026-12-20, before any metric was read): (a) div(rhoPhi,epsilon1) Gauss UPWIND (was upstream's "
            "linear; root cause of both crashes, docs/analysis/crash-root-cause-latent-scheme.md); (b) free-surface h_conv_Wm2K 80 "
            "(Zhao Eq. 29 / Table 4; earlier Zhao cases had none = 0, production has 8); (c) solver 4a019a1 + tools/diag/twatch.H "
            "(print-only min-T watchdog). Restart from t = 0; zhao-spsl-gasopen-rb2 (crashed 0.9104 s) is superseded.\n"
            "AMENDMENT 6 (user 2026-12-21, before any metric of run 1): marangoni_mushy true (project rule: every run). "
            "Run 1 restarted from t = 0; zhao-spsl-a5-rb2 (off) stopped at ~0.30 s, superseded. Calibration runs 2-3 carry it too.\n"
            + (f"AMENDMENT 7 (user 2026-12-21, before any metric of run 1 was read): the PHASE 3 current model, so the calibrated "
               f"baseline IS the Phase 3 field-off case: welding current SOLVED through plate and deposit (arc_current_solve, "
               f"ground substrateBottom), Joule heating (arc_joule), arc Lorentz as a body force (arc_lorentz_bodyforce: the CSF "
               f"damper had doubled it in every earlier run). Solver {P3_COMMIT}. B_applied_T ({BFIELD[0]:g} {BFIELD[1]:g} "
               f"{BFIELD[2]:g}) T. zhao-spsl-a6-rb2 (old current model) keeps running locally as the comparison. "
               f"docs/analysis/phase3-current-model.md\n" if PHASE3 else "")
            + (f"AMENDMENT 8 (user 2026-12-21, option b, AFTER the interim look at run 1 old-model 1.648 s and the heat-budget "
               f"reconciliation; BEFORE any result at this eta): total efficiency eta {ARC_ETA_OU:g} (top of the decided "
               f"Haelsig band 0.70-0.86; was 0.77). The r_b fit sequence (AMENDMENT 2/2b) RESTARTS at this eta. "
               f"docs/analysis/zhao-production-transfer.md\n" if abs(ARC_ETA_OU - 0.77) > 1e-12 else ""))

    # Read the patch names back out of a field that was actually written,
    # rather than restating them. The hardcoded version of this line still
    # said "walls" after the patch split and reported a case that no longer
    # existed -- a summary that cannot be wrong is worth the three lines.
    plist = "/".join(re.findall(r"^    (\w+)$", FIELDS["U"], re.M))

    print(f"  built {CASE}")
    print(f"    initial/   {len(FIELDS)} fields, patches {plist}")
    print(f"    magnetic   electromagnetics {em}   ({how})")
    print(f"    constant/  transportProperties (sigma_e_gas = {SIGMA_E_GAS}), "
          f"caseParameters, laser OFF")
    print(f"    gravity    (0 0 -9.81) written, NOT copied -- mesh is z-up")
    print(f"    copied     {', '.join(copied)}")
    print(f"    mesh       {ncells:,} cells  {dims[0]}x{dims[1]}x{dims[2]}  graded, {CELL*1e3:g} mm through the pool")
    print(f"    arc        {ARC_POWER:g} W, {SYM} domain "
          f"-> target {ARC_POWER*(0.5 if SYM=='half' else 1.0):g} W")
    print(f"    system/    decomposeParDict  {DECOMP[0]*DECOMP[1]*DECOMP[2]} subdomains, simple {DECOMP}")
    print(f"""
  Run it -- USE Allrun, do not type the steps by hand. It copies initial/ to
  0/ first; skipping that makes setFields a no-op and the whole domain stays
  argon, with nothing but a warning to say so.
      of2506
      cd {CASE}
      ./Allrun

  GATE -- what to check in log.laserbeamFoam:
    1.  {"Arc (Ou, rb ...)" if ARC_MODEL == "ou" else '"Arc: Goldak double ellipsoid"  with af=3mm ar=6mm b=4mm c=4mm'}
    2.  "Arc: ... W in metal below the surface, renormalised x..."
        raw should be NEAR 100% of target. Well below means the ellipsoid is
        hanging off the plate -- widen the domain, do not adjust the power.
    3.  "Metal kappa: two-branch"  -- confirms Edit 1 is live
    4.  max(T) climbing but staying under ~1600 K. Vaporisation is disabled
        (Tvap = 1e6) so runaway temperature has nowhere to go but up.
    5.  It reaches {END_TIME} s without the timestep collapsing.""")


if __name__ == "__main__":
    main()
