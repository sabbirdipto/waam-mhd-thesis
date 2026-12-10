// Cavity heat source S_V -- K&B 1995 / Ou 2018 App. A, option C
// (docs/analysis/cavity-source-design.md; setup in createFields.H).
//
// Recomputed where the arc is (every outer iteration, from the current
// alpha), and added to TEqn beside arcSource.
//
//   * Axis: (arc_x0_ + arcV_*t, arc_y0_) -- the SAME expression the arc and
//     the droplets use.
//   * Per column: the top of the PLATE-CONNECTED metal z_s (first cell with
//     alpha < 0.5 scanning UP from the substrate bottom; z_s = its lower face
//     + alpha*dz). The slab z_s - h <= z <= z_s is heated. On a flat surface
//     this is K&B's cylinder; on the deformed one every column still gets
//     depth h below its OWN surface, and droplets in flight are excluded.
//   * Weight per cell: f_xy (8x8 sub-sample of the column footprint inside
//     r) * f_z (overlap of the cell with the slab / dz) * clip(alpha), then
//     renormalised to exactly P_cav (this domain). The pre-gate volume and
//     the metal fraction are logged; the slab sits in metal by construction,
//     so the metal fraction should be ~1.
//   * Energy: cavE_ accumulates the delivered energy once per time step
//     (first outer iteration); 'closure' in the log compares it with
//     P_cav*(t - t0). Undelivered energy (no metal under the arc) is counted
//     in cavLost_ and WARNED, never silently dropped.
//   * cavity_anchor_z_m (optional): z_s is that value in every column (the
//     flat-plate cylinder, z_anchor - h .. z_anchor); the scan is skipped.
{
    if (cavOn)
    {
        scalarField& q = cavitySource.primitiveFieldRef();
        q = 0.0;

        const scalar tNow = runTime.value();
        const scalar dtNow = runTime.deltaTValue();
        const scalar xc = arc_x0_ + arcV_*tNow;
        const scalar yc = arc_y0_;
        const scalarField& a1 = alpha1.primitiveField();
        const scalarField& Vc = mesh.V();
        const vectorField& Cc = mesh.C().primitiveField();
        const scalar R2 = cavR_*cavR_;

        scalar geo = 0.0, raw = 0.0;
        label nCol = 0, nCell = 0;

        if (cavP_ > 0.0)
        {
            forAll(cavCols_, k)
            {
                const scalar hx = 0.5*cavColDx_[k], hy = 0.5*cavColDy_[k];
                if
                (
                    mag(cavColX_[k] - xc) > cavR_ + hx
                 || mag(cavColY_[k] - yc) > cavR_ + hy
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
                        const scalar py =
                            cavColY_[k] - hy + (j + 0.5)*hy/4.0 - yc;
                        if (px*px + py*py <= R2) { inside++; }
                    }
                }
                if (inside == 0) { continue; }
                const scalar fxy = inside/64.0;

                const labelList& col = cavCols_[k];
                scalar zs = cavZmax_[col.last()];       // full column of metal
                if (cavPin_)
                {
                    zs = cavPinZ_;                      // cavity_anchor_z_m
                }
                else
                {
                    forAll(col, i)
                    {
                        const label c = col[i];
                        if (a1[c] < 0.5)
                        {
                            zs = cavZmin_[c]
                               + max(a1[c], 0.0)*(cavZmax_[c] - cavZmin_[c]);
                            break;
                        }
                    }
                }
                const scalar zb = zs - cavH_;
                nCol++;

                forAll(col, i)
                {
                    const label c = col[i];
                    const scalar ov =
                        min(cavZmax_[c], zs) - max(cavZmin_[c], zb);
                    if (ov <= 0.0) { continue; }
                    const scalar w = fxy*ov/(cavZmax_[c] - cavZmin_[c]);
                    geo  += w*Vc[c];
                    q[c]  = w*max(min(a1[c], 1.0), 0.0);
                    raw  += q[c]*Vc[c];
                    nCell++;
                }
            }
        }
        reduce(geo, sumOp<scalar>());
        reduce(raw, sumOp<scalar>());
        reduce(nCol, sumOp<label>());
        reduce(nCell, sumOp<label>());

        const scalar target = cavP_*arcSym_;
        scalar delivered = 0.0;
        if (raw > SMALL*SMALL)
        {
            const scalar scale = target/raw;
            q *= scale;
            delivered = target;
        }
        else if (cavP_ > 0.0)
        {
            Info<< "Cavity: WARNING no metal in the cavity slab at t=" << tNow
                << " -- " << target << " W undelivered this step" << endl;
        }

        if (pimple.firstIter())
        {
            cavE_ += delivered*dtNow;
            if (cavP_ > 0.0 && delivered == 0.0) { cavLost_ += target*dtNow; }
        }

        if (runTime.outputTime() || tNow - cavT0_ < 1.5*dtNow)
        {
            vector cs = Zero;
            scalar ws = 0.0, qmax = 0.0;
            forAll(q, c)
            {
                if (q[c] > 0.0)
                {
                    cs += q[c]*Vc[c]*Cc[c];
                    ws += q[c]*Vc[c];
                    qmax = max(qmax, q[c]);
                }
            }
            reduce(cs, sumOp<vector>());
            reduce(ws, sumOp<scalar>());
            reduce(qmax, maxOp<scalar>());
            const scalar span = tNow - cavT0_;
            Info<< "Cavity: " << delivered << " W of " << target << " W;"
                << " slab on mesh " << geo*1e9 << " mm^3 (pi r^2 h = "
                << M_PI*R2*cavH_*arcSym_*1e9 << "), metal "
                << (geo > 0.0 ? 100.0*raw/geo : 0.0) << "%; " << nCol
                << " columns, " << nCell << " cells; peak " << qmax
                << " W/m^3" << nl
                << "        centroid ("
                << (ws > 0.0 ? cs.x()/ws*1e3 : 0.0) << " "
                << (ws > 0.0 ? cs.y()/ws*1e3 : 0.0) << " "
                << (ws > 0.0 ? cs.z()/ws*1e3 : 0.0) << ") mm, axis x "
                << xc*1e3 << " mm" << nl
                << "        energy " << cavE_ << " J, P_cav*(t - t0) "
                << target*span << " J";
            if (span > SMALL && target > 0.0)
            {
                Info<< ", closure " << cavE_/(target*span) - 1.0;
            }
            Info<< ", undelivered " << cavLost_ << " J" << endl;
        }

        cavitySource.correctBoundaryConditions();
    }
}
