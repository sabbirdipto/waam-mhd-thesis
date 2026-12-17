// Droplet deposition -- Edit 4.  Zhao et al. (2021), assumption 1 and Eq. 30.
//
// CALLED ONCE PER TIMESTEP, BEFORE the PIMPLE loop. That placement is not
// stylistic: alphaEqnSubCycle.H resets alpha1 to alpha1.prevIter() on every
// outer iteration after the first, so anything written to alpha1 inside the
// loop is thrown away without a word.
//
// Mass and enthalpy are placed as a sphere. Momentum is a body force on the
// same metal, because UEqn solves for U and a patched velocity would simply
// be overwritten. The two are matched: the impulse delivered over one impact
// integrates to exactly m_drop * v_impact.
{
    // droplet_mass timeAveraged: this sphere path is OFF; updateDropletMassTA.H
    // adds the mass instead (dropTA_ false: unchanged).
    if (dropOn && !dropTA_ && !dropNone_)
    {
        dropletForce.primitiveFieldRef() = vector::zero;

        const scalar tNow = runTime.value();
        const scalar dt   = runTime.deltaTValue();

        // The torch position, from THE SAME expression the arc uses. If these
        // two ever disagree the metal lands away from the hot spot and every
        // result downstream is quietly wrong.
        const scalar xc = arc_x0_ + arcV_*tNow;
        const scalar yc = arc_y0_;

        const vectorField& Cc = mesh.C().primitiveField();
        const scalarField& Vc = mesh.V();
        scalarField& a1 = alpha1.primitiveFieldRef();
        scalarField& Tf = T.primitiveFieldRef();
        scalarField& e1 = epsilon1.primitiveFieldRef();

        // THE OLD-TIME FIELDS TOO, and this is not optional.
        //
        // primitiveFieldRef() calls storeOldTimes(), which snapshots the
        // CURRENT values as old-time BEFORE returning write access. So the
        // three lines above have already recorded "this cell is argon at
        // 300 K" as the state at the start of the timestep. Every equation
        // then restarts from that:
        //
        //     advector.advect()  ->  alpha1 = alpha1.oldTime() - dt*fluxes
        //     fvm::ddt(rhoCp,T)  ->  anchored on T.oldTime()
        //
        // Writing only the current field is therefore erased within the same
        // timestep, silently. Measured before this fix: three droplets
        // injected, 18000.0 mm^3 of metal before and after, to the last digit,
        // and a temperature field bit-identical to a run with no droplets.
        //
        // Euler ddt uses exactly one old-time level, so one is enough. With
        // CrankNicolson a second level would also need setting.
        //
        // Note this works only because TEqn is written non-conservatively:
        //     fvm::ddt(rhoCp,T) - fvm::Sp(fvc::ddt(rhoCp), T)
        //       ==  rhoCp_old * (T - T_old) / dt
        // so the OLD heat capacity is the coefficient and T_old is the
        // anchor. In a conservative form the rhoCp jump from argon (832) to
        // aluminium (2.49e6) on the injection step would have driven T to
        // about 0.5 K instead.
        scalarField& a1o = alpha1.oldTime().primitiveFieldRef();
        scalarField& Tfo = T.oldTime().primitiveFieldRef();
        scalarField& e1o = epsilon1.oldTime().primitiveFieldRef();

        // AND the two DERIVED old-time fields, or the run aborts on the
        // injection step with a floating-point exception.
        //
        // rho and rhoCp are recomputed from alpha and T inside the PIMPLE
        // loop, so their CURRENT values look after themselves. Their old-time
        // values do not, and two terms in TEqn read them:
        //
        //   TRHS = LatentHeat*(fvc::ddt(rho, epsilon1) + ...)
        //        = 358000 * (rho*eps - rho_old*eps_old)/dt
        //        = 358000 * (2650*1 - 1.6*1)/1e-5   =  9.5e13 W/m^3
        //   the arc, for scale,                     =  7.6e9  W/m^3
        //
        // a heat SINK 12,000 times the arc, acting against a coefficient of
        // rhoCp_old = 832 (argon) instead of 2.49e6 (aluminium):
        //
        //   dT = -9.5e13 * 1e-5 / 832  =  -1.1e6 K
        //
        // T goes hugely negative, pow(2*pi*Mm*R*T, 0.5) in the vaporisation
        // term takes the root of a negative number, and trapFpe aborts.
        // Measured: signal 8 at the exact timestep droplet 1 was injected.
        //
        // Setting both to their metal values makes ddt(rho, eps) vanish in
        // those cells -- which is correct, because nothing about that metal
        // is changing between the two time levels; it simply is there.
        scalarField& rhoo   = rho.oldTime().primitiveFieldRef();
        scalarField& rhoCpo = rhoCp.oldTime().primitiveFieldRef();
        const scalar rhoDrop   = rho1.value();
        // dropTinj_: the injection temperature, == dropT_ unless
        // droplet_T_inject_K is set (cavity option C; createFields.H).
        const scalar rhoCpDrop = rhoDrop*cpMetal(dropTinj_);
        // Specific enthalpy of the injected metal relative to TRef, in the
        // solver's own terms: int polycp_m dT + latent (TEqn releases it
        // through epsilon1). The SAME expression createFields.H uses for Hd.
        const scalar hDrop =
            cpMetalIntegral(TRef.value(), dropTinj_) + LatentHeat1.value();

        // ---- is a droplet due? ------------------------------------------
        // Accumulate owed volume rather than firing on a clock, so that
        // quantisation of the sphere onto the mesh cannot bias the mass flow.
        dropOwed_ += dropVdot_*dt;

        if (dropOwed_ >= dropVdrop_)
        {
            // Free surface under the torch: the highest metal within one
            // droplet radius of the axis. Reduced across processors, because
            // the column can straddle a decomposition boundary.
            scalar zTop = -GREAT;
            forAll(Cc, celli)
            {
                const scalar dx = Cc[celli].x() - xc;
                const scalar dy = Cc[celli].y() - yc;
                if (dx*dx + dy*dy <= dropR_*dropR_ && a1[celli] > 0.5)
                {
                    zTop = Foam::max(zTop, Cc[celli].z());
                }
            }
            reduce(zTop, maxOp<scalar>());
            if (zTop < -GREAT/2) { zTop = arc_z0_; }   // nothing there yet

            // Clear of existing metal by a gap, so the sphere never creates
            // mass inside material that is already there -- that would be a
            // straight volume error, not an approximation.
            dropZc_ = zTop + dropGap_ + dropR_;
            dropXc_ = xc;
            dropYc_ = yc;

            scalar placed = 0.0, hNew = 0.0, hClip = 0.0;
            label  nCell  = 0;
            forAll(Cc, celli)
            {
                const scalar dx = Cc[celli].x() - dropXc_;
                const scalar dy = Cc[celli].y() - dropYc_;
                const scalar dz = Cc[celli].z() - dropZc_;
                if (dx*dx + dy*dy + dz*dz <= dropR_*dropR_)
                {
                    // Only the argon fraction is new volume. Counting the
                    // whole cell would over-report whenever a sphere clips
                    // metal that was already present.
                    placed += (1.0 - a1[celli])*Vc[celli];
                    // Energy bookkeeping, BEFORE the cell is overwritten.
                    hNew += (1.0 - a1[celli])*Vc[celli]*rhoDrop*hDrop;
                    hClip += a1[celli]*Vc[celli]*rhoDrop
                           *(
                                cpMetalIntegral(Tf[celli], dropTinj_)
                              + LatentHeat1.value()*(1.0 - e1[celli])
                            );
                    a1[celli]  = 1.0;   a1o[celli]  = 1.0;
                    Tf[celli]  = dropTinj_; Tfo[celli] = dropTinj_;
                    e1[celli]  = 1.0;   e1o[celli]  = 1.0;
                    rhoo[celli]   = rhoDrop;
                    rhoCpo[celli] = rhoCpDrop;
                    // Both levels, every time. Setting only the current field
                    // is the bug this patch was rewritten to fix: epsilon1
                    // also matters because UEqn reads it for Darcy damping
                    // BEFORE TEqn recomputes it from T.
                    nCell++;
                }
            }
            reduce(placed, sumOp<scalar>());
            reduce(nCell,  sumOp<label>());
            reduce(hNew,   sumOp<scalar>());
            reduce(hClip,  sumOp<scalar>());
            dropHinj_  += hNew;
            dropHclip_ += hClip;

            dropOwed_ -= placed;
            dropImpactEnd_ = tNow + dropTau_;
            dropNum_++;

            alpha1.correctBoundaryConditions();
            T.correctBoundaryConditions();
            epsilon1.correctBoundaryConditions();

            Info<< "Droplet " << dropNum_ << " at t=" << tNow
                << "  centre (" << dropXc_*1e3 << " " << dropYc_*1e3
                << " " << dropZc_*1e3 << ") mm"
                << "  " << nCell << " cells"
                << "  placed " << placed*1e9 << " mm^3"
                << " of " << dropVdrop_*1e9 << " nominal"
                << "  (carried " << dropOwed_*1e9 << " mm^3)" << endl;
            {
                // Running mean over the whole run, scaled to the FULL arc so
                // it compares with Hd directly. It converges on Hd as the
                // owed-volume carry becomes small against the total.
                const scalar span = tNow - dropT0_;
                Info<< "Droplet energy: " << hNew << " J new metal, "
                    << hClip << " J reheating overlapped metal";
                if (span > SMALL)
                {
                    Info<< "  | run mean " << dropHinj_/arcSym_/span
                        << " W new (+" << dropHclip_/arcSym_/span
                        << " W overlap)";
                    if (arcHd_ > SMALL)
                    {
                        Info<< " vs Hd " << arcHd_ << " W subtracted from"
                            << " the arc";
                    }
                }
                Info<< endl;
            }

            // ZERO cells is a blocked spawn, not a resolution problem
            // (2026-12-06). The old single message said "the mesh cannot
            // resolve a 2.21 mm droplet" for both cases and sent three
            // investigations the wrong way. In case A all 7,158 zero-cell
            // lines were retries: spatter frozen at the domain ceiling
            // (z = 4.25-4.75 mm) sat within dropR_ of the torch axis, so zTop
            // was the ceiling and the centre landed at z = 6.355 mm, outside
            // the 5 mm domain. The owed volume carries; nothing is lost.
            if (nCell == 0)
            {
                const scalar zDomTop = mesh.bounds().max().z();
                Info<< "Droplet: spawn BLOCKED, retrying next step (not a"
                    << " resolution problem; owed volume carries over)."
                    << " Highest metal within " << 1000.0*dropR_
                    << " mm of the torch axis is at z = " << 1000.0*zTop
                    << " mm, so the centre z = " << 1000.0*dropZc_ << " mm ";
                if (dropZc_ - dropR_ >= zDomTop)
                {
                    Info<< "puts the sphere wholly above the domain top (z = "
                        << 1000.0*zDomTop << " mm): detached metal under the"
                        << " torch, typically spatter at the ceiling.";
                }
                else
                {
                    Info<< "leaves no cell centre inside the sphere.";
                }
                Info<< endl;
            }
            else if (nCell < 4)
            {
                Info<< "Droplet: WARNING only " << nCell << " cells in the"
                    << " sphere -- the mesh cannot resolve a "
                    << 2000.0*dropR_ << " mm droplet. Refine, or switch to"
                    << " the smooth-source form." << endl;
            }
        }

        // ---- momentum, during the impact window -------------------------
        // Spread over dropTau_ = d/v, the time the droplet takes to pass its
        // own diameter into the pool. The centre tracks downward at v_impact
        // so the force follows the droplet instead of staying where it was
        // born -- over 2.5 ms at 0.9 m/s it travels a full diameter.
        // Skipped in pressure mode: updateDropletPressure.H carries the
        // momentum there, time-averaged, and both would count it twice.
        if (!dropPressure_ && tNow < dropImpactEnd_ && dropTau_ > SMALL)
        {
            const scalar tSince = tNow - (dropImpactEnd_ - dropTau_);
            const scalar zc = dropZc_ - dropV_*tSince;

            // Weight by the metal actually present, so the force acts on
            // liquid and not on argon.
            scalar wsum = 0.0;
            scalarField w(Cc.size(), 0.0);
            forAll(Cc, celli)
            {
                const scalar dx = Cc[celli].x() - dropXc_;
                const scalar dy = Cc[celli].y() - dropYc_;
                const scalar dz = Cc[celli].z() - zc;
                if (dx*dx + dy*dy + dz*dz <= dropR_*dropR_)
                {
                    w[celli] = Foam::max(Foam::min(a1[celli], 1.0), 0.0)
                             * Vc[celli];
                    wsum += w[celli];
                }
            }
            reduce(wsum, sumOp<scalar>());

            if (wsum > SMALL)
            {
                // Total force over the window integrates to m_drop*v_impact.
                const scalar Ftot = dropMass_*dropV_/dropTau_;
                vectorField& fI = dropletForce.primitiveFieldRef();
                forAll(fI, celli)
                {
                    if (w[celli] > 0.0)
                    {
                        fI[celli] =
                            vector(0, 0, -1)*Ftot*w[celli]/(wsum*Vc[celli]);
                    }
                }
            }
        }

        dropletForce.correctBoundaryConditions();
    }
}
