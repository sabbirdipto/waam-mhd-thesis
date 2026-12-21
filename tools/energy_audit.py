#!/usr/bin/env python3
"""Close the energy budget of a waam-arc-01 run in the SOLVER'S OWN TERMS.

WHY THIS EXISTS (2026-12-06, case A)

    pool_stats_waam.py's 'E kept' is metal enthalpy as a percentage of
    arc + droplet power. It is not a budget: it has no loss terms, it uses a
    constant cp = 940 instead of poly_cp, and its droplet power is the old
    Zhu Eq. 9 constant (722 W) that omits the mushy sensible heat. It cannot
    say whether energy is conserved. This script can.

WHAT IT DOES, at every written time
    stored    E(t) = sum V [ alpha rho1 (H1(T) - H1(TRef))          metal sensible, int poly_cp dT
                           + (1-alpha) rho2 cp2 (T - TRef)           argon sensible
                           + rho_mix L_mix epsilon1 ]                latent, as TEqn's TRHS releases it
    in        arc:      sum(arcSource * V)        (the field the solver wrote, so the
                                                   renormalised value, not the nominal)
              droplets: cumulative 'J new metal' from log.laserbeamFoam
                        (the solver's own int poly_cp dT + L of each injected volume)
    out       walls:    h (T_face - Ta) |Sf| on substrateBottom and farField
                        (externalWallHeatFluxTemperature, h and Ta read from 0.orig/T)
              interface: [h_conv (T - TRef) + SB em (T^4 - TRef^4) + Qv] |grad alpha| damper V
                        -- the exact TEqn.H terms, with gradAlpha = Gauss linear of
                        alpha.metal and damper = 2 rho cp / (rho1 cp1(T) + rho2 cp2)
              in/out:   sum phi rho2 cp2 (T_face - TRef) over inlet and outlet faces
                        (argon enthalpy leaving; inflow enters at TRef and contributes 0)
                        PLUS conduction kappa (T_cell - T_face)/d |Sf| on the same faces
                        PLUS metal enthalpy phi+ alpha rho1 (H1(T) + L eps) on outflow faces

    Rates are integrated by the trapezoid rule between writes. The residual

        R(t) = [E(t) - E(0)] - [ int(arc) + sum(droplet J) - int(losses) ]

    is reported as a percentage of the cumulative input. Trapezoid integration
    of a rate sampled every 0.02 s is the main approximation; the arc rate is
    constant to 1e-6, so it is exact for the input and approximate only for
    the losses.

USAGE  (inside a reconstructed case; needs 0/Cx Cy Cz V from Allrun)
    python3 ~/thesis/tools/energy_audit.py
"""
import gzip, math, re, sys
from pathlib import Path
import numpy as np

CASE = Path.cwd()
SB = 5.670374419e-8
_HDROP = None


def slurp(p):
    p = Path(p)
    if p.exists():
        return p.read_text()
    g = Path(str(p) + ".gz")
    if g.exists():
        with gzip.open(g, "rt") as f:
            return f.read()
    return None


def _list_after(txt, pos, kind="scalar"):
    """Parse 'N ( ... )' starting at pos. Returns np array."""
    m = re.compile(r"\s*(\d+)\s*\(").match(txt, pos)
    n = int(m.group(1))
    body = txt[m.end():]
    if kind == "scalar":
        return np.array(body.split(None, n)[:n], float)
    toks = body.split(None, 3*n)[:3*n]
    return np.array([float(t.strip("()")) for t in toks]).reshape(n, 3)


def internal(txt, n, kind="scalar"):
    m = re.search(r"internalField\s+nonuniform\s+List<\w+>", txt)
    if m:
        return _list_after(txt, m.end(), kind)
    m = re.search(r"internalField\s+uniform\s+([^;]+);", txt)
    v = m.group(1).strip()
    if v.startswith("("):
        return np.tile(np.array(v.strip("()").split(), float), (n, 1))
    return np.full(n, float(v))


def patch_value(txt, patch, nf):
    """The 'value' entry of a patch in boundaryField, or None."""
    bf = txt[txt.index("boundaryField"):]
    m = re.search(r"\n\s*" + re.escape(patch) + r"\s*\n\s*\{", bf)
    if not m:
        return None
    depth, i = 1, m.end()
    while depth:
        c = bf[i]
        depth += (c == "{") - (c == "}")
        i += 1
    blk = bf[m.end():i]
    mv = re.search(r"\n\s*value\s+nonuniform\s+List<scalar>", blk)
    if mv:
        return _list_after(blk, mv.end())
    mv = re.search(r"\n\s*value\s+uniform\s+([0-9eE+.-]+)\s*;", blk)
    if mv:
        return np.full(nf, float(mv.group(1)))
    return None


def foam_list(path, kind):
    txt = (CASE/"constant"/"polyMesh"/path).read_text()
    txt = txt[txt.index("FoamFile"):]
    txt = txt[txt.index("}")+1:]
    m = re.search(r"\n\s*(\d+)\s*\n\s*\(", txt)
    n = int(m.group(1))
    body = txt[m.end():]
    if kind == "label":
        return np.array(body.split(None, n)[:n], int)
    if kind == "point":
        toks = body.split(None, 3*n)[:3*n]
        return np.array([float(t.strip("()")) for t in toks]).reshape(n, 3)
    if kind == "face":
        out = []
        for ln in body.splitlines():
            ln = ln.strip()
            if not ln or ln == ")":
                if len(out) == n:
                    break
                continue
            k, rest = ln.split("(", 1)
            out.append([int(v) for v in rest.rstrip(")").split()])
            if len(out) == n:
                break
        return np.array(out, int)


def mesh():
    pts = foam_list("points", "point")
    faces = foam_list("faces", "face")
    own = foam_list("owner", "label")
    nei = foam_list("neighbour", "label")
    p = pts[faces]                                     # (F,4,3)
    Sf = 0.5*np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    Cf = p.mean(axis=1)
    btxt = (CASE/"constant"/"polyMesh"/"boundary").read_text()
    patches = {}
    for m in re.finditer(r"\n\s*(\w+)\s*\n\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);", btxt):
        patches[m.group(1)] = (int(m.group(3)), int(m.group(2)))
    return Sf, Cf, own, nei, patches


def read_props():
    tp = (CASE/"constant"/"transportProperties").read_text()
    tp = re.sub(r"/\*.*?\*/", "", tp, flags=re.S)
    tp = re.sub(r"//[^\n]*", "", tp)

    def block(name):
        m = re.search(r"^\s*" + name + r"\s*\{(.*?)\}", tp, re.M | re.S)
        return m.group(1)

    def num(txt, key):
        return float(re.search(r"\b" + key + r"\s+([0-9eE+.-]+)\s*;", txt).group(1))

    def poly(txt):
        return np.array(re.search(r"\bpoly_cp\s*\(([^)]*)\)", txt).group(1).split(), float)

    met, gas = block("metal"), block("gas")

    def polyk(txt, key):
        m = re.search(r"\b" + key + r"\s*\(([^)]*)\)", txt)
        return np.array(m.group(1).split(), float) if m else None

    # TWO-BRANCH cp (solver 28a5eb3): poly_cp_solid / poly_cp_liquid blended by
    # the T-derived liquid fraction between the metal's Tsolidus and Tliquidus,
    # exactly as createFields.H cpMetal(). Legacy single poly_cp otherwise.
    cpS, cpL = polyk(met, "poly_cp_solid"), polyk(met, "poly_cp_liquid")
    if cpS is not None:
        cp1 = (cpS, cpL, num(met, "Tsolidus"), num(met, "Tliquidus"))
    else:
        cp1 = poly(met)
    d = dict(rho1=num(met, "rho"), L1=num(met, "LatentHeat"), cp1=cp1,
             rho2=num(gas, "rho"), L2=num(gas, "LatentHeat"), cp2=poly(gas),
             emS=num(tp, "emS"), emL=num(tp, "emL"),
             hconv=num(tp, "h_conv_Wm2K") if re.search(r"\bh_conv_Wm2K\b", tp) else 0.0,
             TRef=float(re.search(r"\bTRef\b[^;]*?([0-9eE+.-]+)\s*;", tp).group(1)))
    for d0 in ("0.orig", "initial", "0"):                 # Ou cases keep initial/
        if (CASE/d0/"T").exists() or (CASE/d0/"T.gz").exists():   # .gz: cloud cases
            t0 = slurp(CASE/d0/"T")
            break
    walls = {}
    for w in ("substrateBottom", "farField", "plateEnds"):
        m = re.search(w + r"\s*\{([^}]*)\}", t0)
        if m and "externalWallHeatFlux" in m.group(1):
            # 'uniform 8.4' (hand-written initial/) or 'constant 8.4' (the Function1
            # form OpenFOAM writes back, e.g. setFields' 0/T in the cloud bundles)
            walls[w] = (float(re.search(r"\bh\s+(?:uniform|constant)\s+([0-9eE+.-]+)", m.group(1)).group(1)),
                        float(re.search(r"\bTa\s+(?:uniform|constant)\s+([0-9eE+.-]+)", m.group(1)).group(1)))
    return d, walls


TA_LAST = []      # last 'Droplet mass TA energy' line: t, carried, sink, gas (J)


def droplet_energy_log(hdrop=None):
    """(t, cumulative J) at each injection, from the solver log.

    Uses the solver's 'Droplet energy: X J new metal' lines (fad9b1b on).
    Logs older than that have only 'Droplet N at t=.. placed V mm^3'; then
    J = V * rho1 * hdrop, hdrop = int poly_cp dT (TRef -> droplet_T_K) + L,
    the same expression the newer solver prints. ENV LOG overrides the name."""
    import os
    log = CASE/os.environ.get("LOG", "log.laserbeamFoam")
    out, t, cum = [], 0.0, 0.0
    gz = log.with_name(log.name + ".gz")
    if not log.exists() and gz.exists():   # finished runs' logs are gzipped (2026-12-21)
        log = gz
    if not log.exists():
        print("  WARNING: no log.laserbeamFoam -- droplet input counted as ZERO")
        return out
    with (gzip.open(log, "rt") if log.suffix == ".gz" else open(log)) as f:
        for ln in f:
            if ln.startswith("Time = "):
                t = float(ln.split()[2])
            elif ln.startswith("Droplet mass TA energy:"):
                # droplet_mass timeAveraged (2026-12-13, sec. 23.22): cumulative,
                # restart-persistent. Net input of the mass path = metal enthalpy
                # carried - the equal sink - argon enthalpy destroyed (~ -gas).
                f = ln.split()
                car, snk, gas = float(f[5]), float(f[8]), float(f[11])
                TA_LAST[:] = [t, car, snk, gas]
                out.append((t, car - snk - gas))
            elif ln.startswith("Droplet energy:"):
                j = float(ln.split()[2])
                if j != 0.0:
                    cum += j
                    out.append((t, cum))
            elif hdrop is not None and re.match(r"Droplet \d+ at t=", ln):
                v = float(re.search(r"placed ([0-9.eE+-]+) mm\^3", ln).group(1))
                if v != 0.0:
                    cum += v*1e-9*hdrop
                    out.append((t, cum))
    if hdrop is None and not out and "Droplet" in log.read_text()[:10**7]:
        return droplet_energy_log(hdrop=_HDROP)
    return out


def main():
    d, walls = read_props()
    if isinstance(d["cp1"], tuple):
        cS, cL, Ts, Tl = d["cp1"]
        cS, cL = np.polynomial.Polynomial(cS), np.polynomial.Polynomial(cL)

        def cp1(T):
            eL = np.clip((np.asarray(T, float) - Ts)/(Tl - Ts), 0.0, 1.0)
            return eL*cL(T) + (1.0 - eL)*cS(T)
        Tg = np.arange(100.0, 6000.0, 0.05)
        cg = cp1(Tg)
        Ig = np.concatenate([[0.0], np.cumsum(0.5*(cg[1:] + cg[:-1])*np.diff(Tg))])

        def P1(T):
            return np.interp(T, Tg, Ig)
        print(f"  metal cp TWO-BRANCH, blended over {Ts:g}-{Tl:g} K (cpMetal)")
    else:
        P1 = np.polynomial.Polynomial(d["cp1"]).integ()
        cp1 = np.polynomial.Polynomial(d["cp1"])
    # Latent storage. LATENT=mixed: rho_mix * (alpha_f L1 + (1-alpha_f) L2) * eps,
    # what TEqn released BEFORE 7928529 (alpha applied twice: ~alpha^2 rho1 L1).
    # LATENT=metal: rho_mix * L1 * eps, what TEqn releases from 7928529 on
    # (~alpha rho1 L1, the metal mass times its latent heat).
    # LATENT=alpha: alpha rho1 L1 * eps, EXACTLY what TEqn releases from the
    # 2026-12-10 solver on (L1 rho1 [ddt(alpha, eps) + div(alphaPhi, eps)]);
    # gas-cell eps (now the T-implied value, meaningless) carries no weight.
    # Default: mixed, so older audits reproduce.
    import os
    latent = os.environ.get("LATENT", "mixed")
    assert latent in ("mixed", "metal", "alpha"), "LATENT must be mixed, metal or alpha"
    print(f"  latent storage formulation: LATENT={latent}")
    cp2 = d["cp2"][0]
    TR = d["TRef"]
    Sf, Cf, own, nei, patches = mesh()
    nI = len(nei)
    z0 = CASE/"0"
    V = internal(slurp(z0/"V"), 1)
    n = len(V)
    C = np.stack([internal(slurp(z0/c), n) for c in ("Cx", "Cy", "Cz")], axis=1)
    magSf = np.linalg.norm(Sf, axis=1)
    nf = Sf/magSf[:, None]
    o, nb = own[:nI], nei
    w = np.einsum("ij,ij->i", nf[:nI], C[nb] - Cf[:nI]) / \
        np.einsum("ij,ij->i", nf[:nI], C[nb] - C[o])

    global _HDROP
    cpar = (CASE/"constant"/"caseParameters").read_text()
    mt = re.search(r"^\s*droplet_T_K\s+([0-9eE+.-]+)", cpar, re.M)
    _HDROP = d["rho1"]*(P1(float(mt.group(1))) - P1(TR) + d["L1"]) if mt else 0.0
    drops = droplet_energy_log()

    def drop_cum(t):
        c = 0.0
        for td, cj in drops:
            if td <= t + 1e-12:
                c = cj
        return c

    import os
    tmax = float(os.environ.get("MAXT", "1e30"))
    times = sorted((float(p.name), p) for p in CASE.iterdir()
                   if p.is_dir() and re.fullmatch(r"[0-9.eE+-]+", p.name)
                   and ((p/"T").exists() or (p/"T.gz").exists()))
    print(f"  metal rho {d['rho1']:g}, L {d['L1']:g}; gas rho {d['rho2']:g} cp {cp2:g}; "
          f"TRef {TR:g}; h_conv {d['hconv']:g}; walls {walls}")
    if TA_LAST:
        print(f"  droplet_mass timeAveraged: at t = {TA_LAST[0]:g} carried {TA_LAST[1]:.4f} J, "
              f"sink {TA_LAST[2]:.4f} J, argon destroyed {TA_LAST[3]:.4f} J; the 'P drop' column "
              f"is carried - sink - argon (net mass-path input)")
    print(f"  droplets injected (log): {len(drops)}, {drops[-1][1] if drops else 0:.2f} J total\n")
    hdr = (f"  {'t':>5} {'E stored':>9} {'arc':>8} {'P drop':>7} {'walls':>7} {'iface':>7} "
           f"{'in/out':>7} {'losses':>7} {'cum in':>9} {'cum out':>8} {'residual':>9} {'res/in':>7}")
    print(hdr)
    print(f"  {'s':>5} {'J':>9} {'W':>8} {'J':>7} {'W':>7} {'W':>7} {'W':>7} {'W':>7} "
          f"{'J':>9} {'J':>8} {'J':>9} {'%':>7}")
    rows, E0, Eb0 = [], None, None
    prev = None
    cum_arc = cum_loss = cum_arc_b = cum_loss_b = 0.0
    zrows = []
    cav_rows = []
    below = C[:, 2] < 0.0                    # plate side of the original surface
    fbelow = Cf[:, 2] < 0.0
    for t, p in times:
        if t > tmax + 1e-9:
            break
        T = internal(slurp(p/"T"), n)
        a = np.clip(internal(slurp(p/"alpha.metal"), n), 0.0, 1.0)
        e1t = slurp(p/"epsilon1")
        e1 = internal(e1t, n) if e1t else np.zeros(n)        # t = 0: not yet written
        af = np.where(a > 0.99, 1.0, np.where(a < 0.01, 0.0, a))
        rho = a*d["rho1"] + (1 - a)*d["rho2"]
        Lmix = af*d["L1"] + (1 - af)*d["L2"] if latent == "mixed" else d["L1"]
        lat = a*d["rho1"]*d["L1"]*e1 if latent == "alpha" else rho*Lmix*e1
        ecell = V*(a*d["rho1"]*(P1(T) - P1(TR)) + (1 - a)*d["rho2"]*cp2*(T - TR) + lat)
        E = np.sum(ecell)
        E_b = float(np.sum(ecell[below]))
        if E0 is None:
            E0 = E
        arcf = slurp(p/"arcSource")
        P_arc = float(np.sum(internal(arcf, n)*V)) if arcf else float("nan")
        P_arc_b = float(np.sum((internal(arcf, n)*V)[below])) if arcf else float("nan")
        # Cavity source (option C, 2026-12-10): a written volumetric input exactly
        # like arcSource, so it is integrated the same way and folded into the
        # 'arc' column (heat INPUTS other than droplets); listed separately below.
        cavf = slurp(p/"cavitySource")
        if cavf and arcf:
            qc = internal(cavf, n)*V
            P_cav = float(np.sum(qc))
            P_arc += P_cav
            P_arc_b += float(np.sum(qc[below]))
            cav_rows.append((t, P_cav))
        # walls
        Ttxt = slurp(p/"T")
        P_wall = P_wall_b = 0.0
        for wname, (h, Ta) in walls.items():
            s, k = patches[wname]
            Tb = patch_value(Ttxt, wname, k)
            q = h*(Tb - Ta)*magSf[s:s+k]
            P_wall += float(np.sum(q)); P_wall_b += float(np.sum(q[fbelow[s:s+k]]))
        # interface terms
        atxt = slurp(p/"alpha.metal")
        af_face = np.empty(len(own))
        af_face[:nI] = w*a[o] + (1 - w)*a[nb]
        for pname, (s, k) in patches.items():
            bv = patch_value(atxt, pname, k)
            af_face[s:s+k] = bv if bv is not None else a[own[s:s+k]]
        G = np.zeros((n, 3))
        np.add.at(G, own, af_face[:, None]*Sf)
        np.add.at(G, nb, -af_face[:nI, None]*Sf[:nI])
        G /= V[:, None]
        magG = np.linalg.norm(G, axis=1)
        cpm = a*cp1(T) + (1 - a)*cp2
        damper = 2*rho*cpm/(d["rho1"]*cp1(T) + d["rho2"]*cp2)
        em = e1*d["emL"] + (1 - e1)*d["emS"]
        qv = slurp(p/"Qv")
        Qv = internal(qv, n) if qv else 0.0
        qif = (d["hconv"]*(T - TR) + SB*em*(T**4 - TR**4) + Qv)*magG*damper*V
        P_if = float(np.sum(qif)); P_if_b = float(np.sum(qif[below]))
        # outflow of argon enthalpy
        ftxt = slurp(p/"phi")
        P_out = P_out_b = 0.0
        for pname in (("inlet", "outlet") if ftxt else ()):
            s, k = patches[pname]
            ph = patch_value(ftxt, pname, k)
            Tb = patch_value(Ttxt, pname, k)
            q = ph*d["rho2"]*cp2*(Tb - TR)
            P_out += float(np.sum(q)); P_out_b += float(np.sum(q[fbelow[s:s+k]]))
        # conduction through inlet/outlet faces. inletOutlet T switches to
        # fixedValue 300 K wherever phi < 0, and on the substrate's x-ends
        # phi is round-off (+-1e-10), so parts of the plate end act as a
        # 300 K Dirichlet wall. Found on case A: ~74 W from the x-min metal.
        ktxt = slurp(p/"kappa")
        P_cond = 0.0
        if ktxt:
            kap = internal(ktxt, n)
            for pname in ("inlet", "outlet"):
                s, k = patches[pname]
                oc = own[s:s+k]
                Tb = patch_value(Ttxt, pname, k)
                dn = np.abs(np.einsum("ij,ij->i", nf[s:s+k], Cf[s:s+k] - C[oc]))
                q = kap[oc]*(T[oc] - Tb)/dn*magSf[s:s+k]
                P_cond += float(np.sum(q)); P_out_b += float(np.sum(q[fbelow[s:s+k]]))
        P_out += P_cond
        # METAL enthalpy advected out (added 2026-12-06, after case A).
        # inletOutlet brings alpha = 0 on inflow, so metal only ever LEAVES;
        # upwind alpha, T, epsilon1 of the owner cell on outflow faces. This
        # is a write-time sample of a flickering flux: see the bound in
        # docs/analysis/caseA-results-verification.md sec. 3 before trusting it.
        P_met = 0.0
        if ftxt:
            for pname in ("inlet", "outlet"):
                s, k = patches[pname]
                oc = own[s:s+k]
                ph = np.maximum(patch_value(ftxt, pname, k), 0.0)
                hm = (P1(T[oc]) - P1(TR)) + d["L1"]*np.where(a[oc] > 0.05, e1[oc], 0.0)
                q = ph*a[oc]*d["rho1"]*hm
                P_met += float(np.sum(q)); P_out_b += float(np.sum(q[fbelow[s:s+k]]))
        P_out += P_met
        loss = P_wall + P_if + P_out
        loss_b = P_wall_b + P_if_b + P_out_b
        if prev is not None:
            dt = t - prev[0]
            pa0 = prev[1] if math.isfinite(prev[1]) else P_arc   # no arcSource at t = 0
            cum_arc += 0.5*(P_arc + pa0)*dt
            cum_loss += 0.5*(loss + prev[2])*dt
            pb0 = prev[4] if math.isfinite(prev[4]) else P_arc_b
            cum_arc_b += 0.5*(P_arc_b + pb0)*dt
            cum_loss_b += 0.5*(loss_b + prev[3])*dt
        if Eb0 is None:
            Eb0 = E_b
        prev = (t, P_arc, loss, loss_b, P_arc_b)
        Jd = drop_cum(t)
        cin = cum_arc + Jd
        res = (E - E0) - (cin - cum_loss)
        rows.append((t, E - E0, P_arc, Jd, P_wall, P_if, P_out, loss, cin, cum_loss, res))
        zrows.append((t, E_b - Eb0, (E - E0) - (E_b - Eb0), cum_arc, cum_arc_b, Jd, cum_loss_b,
                      (E_b - Eb0) + cum_loss_b - cum_arc_b))
        print(f"  {t:5.2f} {E-E0:9.2f} {P_arc:8.2f} {Jd:7.1f} {P_wall:7.2f} {P_if:7.2f} "
              f"{P_out:7.2f} {loss:7.2f} {cin:9.2f} {cum_loss:8.2f} {res:9.2f} "
              f"{(100*res/cin if cin else float('nan')):7.2f}")
    if cav_rows:
        print("\n  cavitySource present: the 'arc' column above = arcSource + cavitySource."
              "\n  cavity alone (W): " + "  ".join(f"{t:g}: {w:.2f}" for t, w in cav_rows))
    if os.environ.get("ZSPLIT"):
        # Where the energy went relative to the ORIGINAL plate surface z = 0
        # (user, 2026-12-10: how much droplet enthalpy crossed z = 0). Heat is
        # not tagged by source: Q_down is the NET energy that crossed z = 0
        # downward (conduction + metal advected down), from the plate-side
        # balance  Q_down = dE_below + int(losses below) - int(arc below).
        # Droplets all enter above z = 0. Same write-time trapezoids as above.
        print("\n  SPLIT AT z = 0 (ZSPLIT=1): Q_down = dE_below + losses_below - arc_below")
        print(f"  {'t':>5} {'dE above':>9} {'dE below':>9} {'cum arc':>9} {'arc below':>9} "
              f"{'cum drop':>9} {'loss bel':>8} {'Q_down':>9} {'Q/drop':>7} {'Q/in_above':>10}")
        for t, eb, ea, ca, cab, jd, clb, qd in zrows:
            ina = ca - cab + jd
            print(f"  {t:5.2f} {ea:9.2f} {eb:9.2f} {ca:9.2f} {cab:9.2f} {jd:9.2f} {clb:8.2f} {qd:9.2f} "
                  f"{(qd/jd if jd else float('nan')):7.3f} {(qd/ina if ina else float('nan')):10.3f}")
        print("  dE above/below: stored-energy change of all cells above/below z = 0 (J)\n"
              "  arc below: cumulative arc power deposited in cells below z = 0 (J)\n"
              "  Q/drop: Q_down over cumulative droplet enthalpy; Q/in_above: over all\n"
              "  energy entering above z = 0 (arc above + droplets)")
    return rows


if __name__ == "__main__":
    main()
