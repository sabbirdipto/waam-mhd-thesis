"""Choose the degree of a poly_cp fit under two HARD constraints (2026-12-06).

The solver takes cp as ONE Polynomial<8>. Real cp is piecewise with a kink at
the liquidus; polynomials oscillate near kinks and, outside the fit range,
follow their leading term and can cross zero. Negative cp means adding energy
LOWERS temperature: the enthalpy-temperature relation reverses sign and the
cell runs away. With vaporisation off nothing caps T.

Rules, applied to degrees 1-7:
  1. REJECT any polynomial with a real root in (0, 5000) K.
  2. REJECT if the integral int_TRef^Td cp dT -- the sensible part of the
     droplet enthalpy H_d -- is off the exact piecewise integral by >= 0.1%.
  3. Of those that pass, take the LOWEST degree.
Local error at the kink is reported but does not decide: the energy balance
sees the integral.

The root is NOT monotonic in degree (H13: 4 and 5 clean, 6 and 7 not; the old
Al-5Mg degree 5 crosses zero at 2583 K), so a sweep is needed, not a rule of
thumb.
"""
import numpy as np

T_ROOT_MAX = 5000.0
INT_TOL = 1e-3


def _exact_integral(f, a, b, n=400001):
    t = np.linspace(a, b, n)
    return np.trapezoid(f(t), t)


def select(f, T, Td, fit, Tref=300.0, degrees=range(1, 8)):
    """f: exact cp(T) (vectorised). T: fit grid. Td: droplet temperature.
    fit(T, y, d) -> ascending coefficients. Returns (coeffs, deg, rows)."""
    y = f(T)
    h_ex = _exact_integral(f, Tref, Td)
    tt = np.linspace(max(400.0, Tref), Td, 300)
    hc = np.array([_exact_integral(f, Tref, x, 20001) for x in tt])
    rows, chosen = [], None
    for d in degrees:
        c = np.asarray(fit(T, y, d), float)
        p = np.polynomial.Polynomial(c)
        P = p.integ()
        loc = np.abs(p(T) - y)/y
        ie = (P(Td) - P(Tref))/h_ex - 1.0
        hcur = np.abs((P(tt) - P(Tref))/hc - 1.0).max()
        roots = sorted(z.real for z in p.roots()
                       if abs(z.imag) <= 1e-6*max(1.0, abs(z)) and 0.0 < z.real < T_ROOT_MAX)
        ok = not roots and abs(ie) < INT_TOL
        rows.append(dict(deg=d, max_local=loc.max(), T_local=T[loc.argmax()],
                         int_err=ie, max_hcurve=hcur,
                         root=roots[0] if roots else None, ok=ok, coeffs=c))
        if ok and chosen is None:
            chosen = rows[-1]
    if chosen is None:
        raise SystemExit("cp fit: NO degree 1-7 passes (no real root below "
                         f"{T_ROOT_MAX:.0f} K and integral error < {100*INT_TOL:g}%). "
                         "Refusing to write a dictionary.")
    return chosen["coeffs"], chosen["deg"], rows


def table(rows, name, Tref, Td):
    out = [f"{name}: poly_cp degree sweep (int err = int cp dT {Tref:.0f}->{Td:.0f} K)",
           f"  {'deg':>3} {'max local':>10} {'at':>7} {'int err':>9} {'max H(T) err':>12} "
           f"{'first root <5000 K':>19}  verdict"]
    first = True
    for r in rows:
        v = "PASS" if r["ok"] else "reject"
        if r["ok"] and first:
            v, first = "PASS  <- chosen (lowest passing)", False
        out.append(f"  {r['deg']:3d} {100*r['max_local']:9.2f}% {r['T_local']:6.0f}K "
                   f"{100*r['int_err']:+8.3f}% {100*r['max_hcurve']:11.2f}% "
                   f"{('%.0f K' % r['root']) if r['root'] else 'none':>19}  {v}")
    return "\n".join(out)
