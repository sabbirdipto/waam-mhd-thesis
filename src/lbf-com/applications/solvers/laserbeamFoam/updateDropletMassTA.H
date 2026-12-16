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
//   * POOL GATE (user 2026-12-17; Ou 2021 sec. 2.3, "surface height change
//     occurs only on cells in the molten pool"): a column takes volume only if
//     its receiving cell is at T >= T_liquidus, and the disc's volume is shared
//     over the QUALIFYING columns only (weights renormalised). Inside a column,
//     filling stops at the first cell below T_liquidus. What is not placed
//     stays owed (carried over).
//   * BACKLOG CAP (implementation choice, sec. 23.22.3): a step places at most
//     2*Vdot*dt, i.e. a backlog drains at no more than the wire rate. Without
//     it the volume owed before the pool exists (start-up) would be dumped in
//     ONE step into the first few molten columns as a tower.
//   * Heat, SCHEME C (user 2026-12-17; replaces the 2026-12-13 mass-at-T_a
//     scheme, whose full sink put cold metal on the plate). The argon fraction
//     becomes metal at the cell's OWN T and epsilon1 (alpha and the derived
//     old-time fields rho, rhoCp set on BOTH time levels, so TEqn's ddt terms
//     see no jump). The new metal must enter AT THE LIQUIDUS, so a correction
//         dropletMassSink = -rho1*dV*[h(T_cell) - h(T_liq)]/(V*dt),
//         h(T) = int_TRef^T cpMetal dT + L1*epsilon1   (the audit's own h),
//         h(T_liq) = dropHliq_ = int_TRef^Tliq cpMetal dT + L1,
//     in the same cell leaves it exactly rho1*dV*h(T_liq) (adiabatic mixing at
//     T_liq; the gate makes T_cell >= T_liq, so it is a small removal). The
//     cavity carries P_cav = H_d - mdot*h(T_liq) (createFields.H).
//     I*U*eta = P_arc + mdot*h(T_liq) + P_cav, to the last digit.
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

        const scalarField& Tf = T.primitiveField();
        scalarField& a1  = alpha1.primitiveFieldRef();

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
            // Pool gate: the column's receiving cell (the one below the first
            // alpha < 0.5 cell, as in the fill loop) must be at T >= T_liq.
            const labelList& col = cavCols_[k];
            label ks = col.size();
            forAll(col, j)
            {
                if (a1[col[j]] < 0.5) { ks = j; break; }
            }
            const label cr = col[max(ks - 1, label(0))];
            if (Tf[cr] < TliquidusMetal) { continue; }
            const scalar w = (inside/64.0)*cavColDx_[k]*cavColDy_[k];
            kk.append(k);
            ww.append(w);
            W += w;
        }
        reduce(W, sumOp<scalar>());

        scalar placed = 0.0, hm = 0.0, hc = 0.0, hg = 0.0, crS = 0.0, crL = 0.0;
        label nCol = 0, nCell = 0;
        // Backlog cap: at most 2*Vdot*dt this step (see the header).
        const scalar toPlace = min(dropOwed_, 2.0*dropVdot_*dt);

        scalarField& a1o = alpha1.oldTime().primitiveFieldRef();
        scalarField& rhoo   = rho.oldTime().primitiveFieldRef();
        scalarField& rhoCpo = rhoCp.oldTime().primitiveFieldRef();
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
                    // Pool gate inside the column: never into a cell below
                    // the liquidus; the rest of this column's share stays owed.
                    if (Tf[c] < TliquidusMetal) { break; }
                    const scalar cap = max(1.0 - a1[c], 0.0)*Vc[c];
                    if (cap <= 0.0) { continue; }
                    const scalar dV = min(cap, want);
                    want -= dV;
                    const scalar an = min(a1[c] + dV/Vc[c], 1.0);

                    // Enthalpy the new metal brings at the cell's T, BEFORE
                    // anything changes, and the correction to h(T_liq).
                    const scalar h =
                        cpMetalIntegral(TR, Tf[c]) + L1*e1[c];
                    const scalar Em = r1*dV*h;
                    const scalar Ec = Em - r1*dV*dropHliq_;
                    snk[c] -= Ec/(Vc[c]*dt);
                    hm += Em;
                    hc += Ec;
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
        reduce(hc, sumOp<scalar>());
        reduce(hg, sumOp<scalar>());
        reduce(crS, sumOp<scalar>());
        reduce(crL, sumOp<scalar>());
        reduce(nCol, sumOp<label>());
        reduce(nCell, sumOp<label>());

        const scalar due = dropVdot_*dt;
        dropTAnStep_ += 1.0;
        if (placed <= 0.0) { dropTAnNone_ += 1.0; }
        else if (placed < (1.0 - 1e-9)*min(toPlace, dropOwed_))
        {
            dropTAnPart_ += 1.0;
        }
        dropTAlate_ += max(placed - due, 0.0);
        dropOwed_ -= placed;
        dropTAowedMax_ = max(dropTAowedMax_, dropOwed_);
        dropTAvol_  += placed;
        dropTAh_    += hm;
        dropTAsink_ += hc;      // the sink removes exactly hc this step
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
                << xc*1e3 << " mm), owed " << dropOwed_*1e9 << " mm^3;"
                << " molten footprint " << W*1e6 << " mm^2 of the disc's "
                << M_PI*R2*1e6 << nl
                << "        step correction " << hc << " J (carried at T_cell "
                << hm << " J, at T_liq " << hm - hc << " J), sink field "
                << -fsum << " J (diff " << hc + fsum << " J)" << nl
                << "        carry-over: steps " << dropTAnStep_ << ", placed"
                << " none " << dropTAnNone_ << ", placed part "
                << dropTAnPart_ << ", volume placed late "
                << dropTAlate_*1e9 << " mm^3 ("
                << (dropTAvol_ > 0.0 ? 100.0*dropTAlate_/dropTAvol_ : 0.0)
                << " % of placed), max owed " << dropTAowedMax_*1e9
                << " mm^3" << nl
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
            // Scheme C closure, this run: mass at T_liq + cylinder vs H_d.
            if (span > 0.0)
            {
                // arcSym_ scales an in-domain volume to the full domain
                // (cavP_ and arcHd_ are full-domain powers).
                const scalar Pm =
                    r1*(dropTAvol_ - taVol0)*dropHliq_/(span*arcSym_);
                Info<< "Droplet mass TA scheme C: mass at T_liq "
                    << Pm << " W (this run, placed) + cylinder " << cavP_
                    << " W = " << Pm + cavP_ << " W vs H_d " << arcHd_
                    << " W (rel " << (Pm + cavP_)/arcHd_ - 1.0
                    << "); due rate " << r1*(dropVdot_/arcSym_)*dropHliq_ << " W"
                    << endl;
            }
            taFirst = false;
        }
    }
}
