"""Choose the degree of a poly_cp fit under two HARD constraints (2026-12-06).

The solver takes cp as ONE Polynomial<8>. Real cp is piecewise with a kink at
the liquidus; polynomials oscillate near kinks and, outside the fit range,
follow their leading term and can cross zero. Negative cp means adding energy
LOWERS temperature: the enthalpy-temperature relation reverses sign and the
cell runs away. With vaporisation off nothing caps T.

PREFERRED (2026-12-06): TWO-BRANCH cp, poly_cp_solid + poly_cp_liquid, as Ou
publishes it. A source-given branch is written EXACTLY; branch_roots() checks
each branch only on the range where it acts. select() below is then used
only to FIT a tabulated branch (e.g. a datasheet's solid cp), or for the
legacy single poly_cp.

Rules, applied to degrees 1-7 (revised 2026-12-06):
  1. REJECT any polynomial with a real root in (0, 5000) K.
  2. REJECT if the integral int_TRef^Td cp dT -- the sensible part of the
     droplet enthalpy H_d -- is off the exact piecewise integral by >= 0.1%.
  2b. REJECT if the worst LOCAL error over the visited range is >= 2%
     (LOCAL_TOL). Without it a Ti-6Al-4V fit 25% wrong at the solidus could
     pass whenever its integral happened to line up.
  3. Among those that pass, take the BEST ACCURACY over the VISITED range
     (worst local cp error over [TRef, T_visit]), preferring the LOWER degree
     when comparable: within 10% (relative) of the best.
The first version took the lowest passing degree outright; for Al-5Mg that was
degree 3 (3.20% worst local error over 300-1600 K) where degree 7 passes with
1.35% and a smaller integral error.

The root is NOT monotonic in degree (H13: 4 and 5 clean, 6 and 7 not; the old
Al-5Mg degree 5 crosses zero at 2583 K), so a sweep is needed, not a rule of
thumb.
"""
import numpy as np

T_ROOT_MAX = 5000.0
INT_TOL = 1e-3
LOCAL_TOL = 0.02     # added 2026-12-06: worst local error over the visited range


def branch_roots(cps, cpl, TS, TL):
    """TWO-BRANCH cp (poly_cp_solid / poly_cp_liquid, blended by the T-derived
    liquid fraction in the solver). Each branch only ever acts on its own
    range: the solid on (0, TL], the liquid on [TS, T_ROOT_MAX). Returns the
    real roots of each inside its active range (both lists must be empty)."""
    def rr(p, lo, hi):
        return sorted(z.real for z in np.polynomial.Polynomial(p).roots()
                      if abs(z.imag) <= 1e-6*max(1.0, abs(z)) and lo < z.real < hi)
    return rr(cps, 0.0, TL), rr(cpl, TS, T_ROOT_MAX)


def _exact_integral(f, a, b, n=400001):
    t = np.linspace(a, b, n)
    return np.trapezoid(f(t), t)


COMPARABLE = 1.10


def select(f, T, Td, fit, Tref=300.0, T_visit=None, degrees=range(1, 8)):
    """f: exact cp(T) (vectorised). T: fit grid. Td: droplet temperature.
    T_visit: top of the temperature range the solution visits (default Td).
    fit(T, y, d) -> ascending coefficients. Returns (coeffs, deg, rows)."""
    T_visit = Td if T_visit is None else T_visit
    Tv = np.linspace(Tref, T_visit, 20001)
    yv = f(Tv)
    y = f(T)
    h_ex = _exact_integral(f, Tref, Td)
    tt = np.linspace(max(400.0, Tref), Td, 300)
    hc = np.array([_exact_integral(f, Tref, x, 20001) for x in tt])
    rows, chosen = [], None
    for d in degrees:
        c = np.asarray(fit(T, y, d), float)
        p = np.polynomial.Polynomial(c)
        P = p.integ()
        loc = np.abs(p(Tv) - yv)/yv
        ie = (P(Td) - P(Tref))/h_ex - 1.0
        hcur = np.abs((P(tt) - P(Tref))/hc - 1.0).max()
        roots = sorted(z.real for z in p.roots()
                       if abs(z.imag) <= 1e-6*max(1.0, abs(z)) and 0.0 < z.real < T_ROOT_MAX)
        ok = not roots and abs(ie) < INT_TOL and loc.max() < LOCAL_TOL
        rows.append(dict(deg=d, max_local=loc.max(), T_local=Tv[loc.argmax()],
                         int_err=ie, max_hcurve=hcur,
                         root=roots[0] if roots else None, ok=ok, coeffs=c))
    passing = [r for r in rows if r["ok"]]
    if passing:
        best = min(r["max_local"] for r in passing)
        chosen = min((r for r in passing if r["max_local"] <= COMPARABLE*best),
                     key=lambda r: r["deg"])
    if chosen is None:
        raise SystemExit("cp fit: NO degree 1-7 passes (no real root below "
                         f"{T_ROOT_MAX:.0f} K, integral error < {100*INT_TOL:g}%, "
                         f"local error < {100*LOCAL_TOL:g}%). "
                         "Refusing to write a dictionary.")
    return chosen["coeffs"], chosen["deg"], rows


def table(rows, name, Tref, Td, T_visit=None, chosen_deg=None):
    T_visit = Td if T_visit is None else T_visit
    out = [f"{name}: poly_cp degree sweep (local error over {Tref:.0f}-{T_visit:.0f} K, "
           f"int err = int cp dT {Tref:.0f}->{Td:.0f} K)",
           f"  {'deg':>3} {'max local':>10} {'at':>7} {'int err':>9} {'max H(T) err':>12} "
           f"{'first root <5000 K':>19}  verdict"]
    for r in rows:
        v = "PASS" if r["ok"] else "reject"
        if r["deg"] == chosen_deg:
            v = "PASS  <- chosen (best visited-range accuracy, lower degree if within 10%)"
        out.append(f"  {r['deg']:3d} {100*r['max_local']:9.2f}% {r['T_local']:6.0f}K "
                   f"{100*r['int_err']:+8.3f}% {100*r['max_hcurve']:11.2f}% "
                   f"{('%.0f K' % r['root']) if r['root'] else 'none':>19}  {v}")
    return "\n".join(out)
