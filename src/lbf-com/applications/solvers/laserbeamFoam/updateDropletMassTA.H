// Time-averaged droplet MASS (droplet_mass timeAveraged; user 2026-12-13,
// docs/analysis/ou-fig7-validation-setup.md sec. 23.22, Ou Erratum 19).
//
// CALLED ONCE PER TIMESTEP, BEFORE the PIMPLE loop, for the same reason as
// updateDropletSource.H: alphaEqnSubCycle.H resets alpha1 to prevIter on outer
// iterations after the first.
//
// What it does, every step:
//   * Volume. dropOwed_ += Vdot*dt (dropOwed_ is the carried remainder,
//     persisted in dropletState). It is shared between the columns of the
//     cavity's column map in proportion to each column's projected area
//     inside the disc r <= droplet_mass_radius_m about the arc axis (8x8
//     sub-sample, as the cavity). Ou 2018 Eq. 10: the wire volume spreads over
//     W_d, half the pool width (W_d = 3.87 mm, half the model's own 2.0 s
//     width; user 2026-12-13).
//   * Where. In each column, the plate-connected free surface: the first cell
//     with alpha < 0.5 scanning up from the bottom (the cavity's test). The
//     cell BELOW it is filled first (the interface lies between the two),
//     then upwards, each to alpha = 1. What a column cannot take stays owed.
//   * Heat. The argon fraction becomes metal at the cell's OWN T and epsilon1
//     (alpha and the derived old-time fields rho, rhoCp are set on BOTH time
//     levels, so TEqn's ddt terms see no jump). A sink
//         dropletMassSink = -rho1*dV*h(T_cell)/(V*dt),
//         h = int_TRef^T cpMetal dT + L1*epsilon1   (the audit's own h)
//     in the same cell removes exactly the enthalpy the new metal brought, so
//     in effect it enters at TRef (Ou's T_a). The cavity carries ALL of H_d.
//     I*U*eta = P_arc + P_cav(= H_d) + 0, to the last digit.
//   * The argon enthalpy destroyed, rho2*dV*int_TRef^T cp_g dT, is logged as
//     its own (tiny, ~0.1 W) channel, never hidden.
//   * Crust diagnostic: the volume placed into cells below the solidus and
//     below the liquidus (cumulative).
{
    if (dropOn && dropTA_)
    {
        const scalar tNow = runTime.value();
        const scalar dt   = runTime.deltaTValue();
        const scalar xc = arc_x0_ + arcV_*tNow;
        const scalar yc = arc_y0_;
        const scalar R2 = dropMassR_*dropMassR_;

        scalarField& snk = dropletMassSink.primitiveFieldRef();
        snk = 0.0;

        dropOwed_ += dropVdot_*dt;

        // ---- pass 1: column weights (projected area inside the disc)
        DynamicList<label> kk;
        DynamicList<scalar> ww;
        scalar W = 0.0;
        forAll(cavCols_, k)
        {
            const scalar hx = 0.5*cavColDx_[k], hy = 0.5*cavColDy_[k];
            if
            (
                mag(cavColX_[k] - xc) > dropMassR_ + hx
             || mag(cavColY_[k] - yc) > dropMassR_ + hy
            )
            {
                continue;
            }
            label inside = 0;
            for (label i = 0; i < 8; i++)
            {
                const scalar px = cavColX_[k] - hx + (i + 0.5)*hx/4.0 - xc;
                for (label j = 0; j < 8; j++)
                {
                    const scalar py = cavColY_[k] - hy + (j + 0.5)*hy/4.0 - yc;
                    if (px*px + py*py <= R2) { inside++; }
                }
            }
            if (inside == 0) { continue; }
            const scalar w = (inside/64.0)*cavColDx_[k]*cavColDy_[k];
            kk.append(k);
            ww.append(w);
            W += w;
        }
        reduce(W, sumOp<scalar>());

        scalar placed = 0.0, hm = 0.0, hg = 0.0, crS = 0.0, crL = 0.0;
        label nCol = 0, nCell = 0;
        const scalar toPlace = dropOwed_;

        scalarField& a1  = alpha1.primitiveFieldRef();
        scalarField& a1o = alpha1.oldTime().primitiveFieldRef();
        scalarField& rhoo   = rho.oldTime().primitiveFieldRef();
        scalarField& rhoCpo = rhoCp.oldTime().primitiveFieldRef();
        const scalarField& Tf = T.primitiveField();
        const scalarField& e1 = epsilon1.primitiveField();
        const scalarField& Vc = mesh.V();
        const scalar r1 = rho1.value(), r2 = rho2.value();
        const scalar TR = TRef.value(), L1 = LatentHeat1.value();

        if (W > 0.0 && toPlace > 0.0)
        {
            forAll(kk, i)
            {
                const labelList& col = cavCols_[kk[i]];
                scalar want = toPlace*ww[i]/W;
                label ks = col.size();
                forAll(col, j)
                {
                    if (a1[col[j]] < 0.5) { ks = j; break; }
                }
                bool used = false;
                for (label j = max(ks - 1, label(0)); j < col.size(); j++)
                {
                    if (want <= 0.0) { break; }
                    const label c = col[j];
                    const scalar cap = max(1.0 - a1[c], 0.0)*Vc[c];
                    if (cap <= 0.0) { continue; }
                    const scalar dV = min(cap, want);
                    want -= dV;
                    const scalar an = min(a1[c] + dV/Vc[c], 1.0);

                    // Enthalpy the new metal brings, BEFORE anything changes.
                    const scalar h =
                        cpMetalIntegral(TR, Tf[c]) + L1*e1[c];
                    const scalar Em = r1*dV*h;
                    snk[c] -= Em/(Vc[c]*dt);
                    hm += Em;
                    hg += r2*dV*polycp_g.integral(TR, Tf[c]);
                    if (Tf[c] < TsolidusMetal)  { crS += dV; }
                    if (Tf[c] < TliquidusMetal) { crL += dV; }

                    a1[c]  = an;
                    a1o[c] = an;
                    rhoo[c] = an*r1 + (1.0 - an)*r2;
                    rhoCpo[c] = rhoo[c]
                       *(an*cpMetal(Tf[c]) + (1.0 - an)*polycp_g.value(Tf[c]));
                    placed += dV;
                    nCell++;
                    used = true;
                }
                if (used) { nCol++; }
            }
        }
        reduce(placed, sumOp<scalar>());
        reduce(hm, sumOp<scalar>());
        reduce(hg, sumOp<scalar>());
        reduce(crS, sumOp<scalar>());
        reduce(crL, sumOp<scalar>());
        reduce(nCol, sumOp<label>());
        reduce(nCell, sumOp<label>());

        dropOwed_ -= placed;
        dropTAvol_  += placed;
        dropTAh_    += hm;
        dropTAsink_ += hm;      // the sink removes exactly hm this step
        dropTAgas_  += hg;
        dropTAcrS_  += crS;
        dropTAcrL_  += crL;

        alpha1.correctBoundaryConditions();
        dropletMassSink.correctBoundaryConditions();

        // Segment start values (this solver run), for the rate check: the
        // cumulative totals are restart-persistent, the clock dropT0_ is not.
        static bool taFirst = true;
        static scalar taVol0 = dropTAvol_ - placed, taOwed0 = dropOwed_ + placed - dropVdot_*dt;
        if (runTime.outputTime() || taFirst)
        {
            // Independent path: the sink FIELD integrated over this step,
            // against the scalar sum hm.
            scalar fsum = 0.0;
            forAll(snk, c) { fsum += snk[c]*Vc[c]*dt; }
            reduce(fsum, sumOp<scalar>());
            const scalar span = tNow - dropT0_;
            Info<< "Droplet mass TA: t=" << tNow << " placed " << placed*1e9
                << " mm^3 this step in " << nCell << " cells / " << nCol
                << " columns (disc r " << dropMassR_*1e3 << " mm, axis x "
                << xc*1e3 << " mm), owed " << dropOwed_*1e9 << " mm^3" << nl
                << "        step enthalpy " << hm << " J, sink field "
                << -fsum << " J (diff " << hm + fsum << " J)" << nl
                << "        cumulative placed " << dropTAvol_*1e9
                << " mm^3; this run: placed + owed change "
                << (dropTAvol_ - taVol0 + dropOwed_ - taOwed0)*1e9
                << " mm^3 vs Vdot*(t - t0) " << dropVdot_*span*1e9
                << " mm^3 (t0 " << dropT0_ << ");"
                << " placed alone " << (dropTAvol_ - taVol0)*1e9
                << " mm^3; crust: below solidus "
                << (dropTAvol_ > 0.0 ? 100.0*dropTAcrS_/dropTAvol_ : 0.0)
                << " %, below liquidus "
                << (dropTAvol_ > 0.0 ? 100.0*dropTAcrL_/dropTAvol_ : 0.0)
                << " %" << endl;
            // One fixed-format line for tools/energy_audit.py (cumulative,
            // restart-persistent): net mass-path input = carried - sink - gas.
            Info<< "Droplet mass TA energy: carried " << dropTAh_ << " J sink "
                << dropTAsink_ << " J gas " << dropTAgas_ << " J" << endl;
            taFirst = false;
        }
    }
}
