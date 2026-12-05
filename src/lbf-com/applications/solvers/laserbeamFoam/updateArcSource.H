// Arc heat source. ONE of two models, chosen in createFields.H by which key is
// in constant/caseParameters: goldak_af_m (first block) or arc_rb_m (second).
//
// Goldak double-ellipsoid arc heat source -- Zhao et al. (2021) Eq. 27.
// Recomputed once per timestep from the torch position x0 + V*t.
//
// Three corrections the bare formula needs in a VOF free-surface domain:
//   * dz > 0 skipped -- Goldak is a HALF ellipsoid in depth. The 6*sqrt(3)
//     normalisation with ff+fr=2 integrates to eta*U*I only below the
//     surface; applied symmetrically it delivers exactly TWICE that.
//   * gated on alpha.metal -- otherwise power lands in argon (rho 1.6,
//     cp 520), which would reach absurd temperatures.
//   * renormalised to the target, with the raw fraction reported. A small
//     correction is the ellipsoid tail leaving the metal; a large one means
//     the arc is mostly off the workpiece.
{
    if (arcGoldak)
    {
        const scalar tNow = runTime.value();
        const scalar xc = arc_x0_ + arcV_*tNow;

        const vectorField& Cc = mesh.C().primitiveField();
        const scalarField& a1 = alpha1.primitiveField();
        scalarField& q = arcSource.primitiveFieldRef();

        const scalar kf = 6.0*Foam::sqrt(3.0)*arc_ff_*arcPower_
                        /(arc_af_*arc_b_*arc_c_*M_PI*Foam::sqrt(M_PI));
        const scalar kr = 6.0*Foam::sqrt(3.0)*arc_fr_*arcPower_
                        /(arc_ar_*arc_b_*arc_c_*M_PI*Foam::sqrt(M_PI));

        forAll(q, celli)
        {
            const scalar dz = Cc[celli].z() - arc_z0_;
            if (dz > 0.0) { q[celli] = 0.0; continue; }   // above the surface

            const scalar dx = Cc[celli].x() - xc;
            const scalar dy = Cc[celli].y() - arc_y0_;
            const scalar a  = (dx > 0.0) ? arc_af_ : arc_ar_;
            const scalar k  = (dx > 0.0) ? kf : kr;

            const scalar e = 3.0*( dx*dx/(a*a)
                                 + dy*dy/(arc_b_*arc_b_)
                                 + dz*dz/(arc_c_*arc_c_) );
            if (e > 30.0) { q[celli] = 0.0; continue; }   // exp(-30) ~ 1e-13

            q[celli] = Foam::max(Foam::min(a1[celli], 1.0), 0.0)
                     * k * Foam::exp(-e);
        }

        // What the mesh actually holds, before any correction.
        scalar raw = 0.0;
        forAll(q, celli) { raw += q[celli]*mesh.V()[celli]; }
        reduce(raw, sumOp<scalar>());

        const scalar target = arcPower_*arcSym_;
        if (raw > SMALL)
        {
            const scalar scale = target/raw;
            forAll(q, celli) { q[celli] *= scale; }

            if (runTime.outputTime() || tNow < SMALL)
            {
                Info<< "Arc: " << raw << " W in metal below the surface, "
                    << "renormalised x" << scale << " to " << target << " W"
                    << " (raw " << 100.0*raw/target << "% of target)" << endl;
            }
        }
        else
        {
            Info<< "Arc: WARNING no metal under the arc at t=" << tNow
                << " -- source is zero" << endl;
        }

        arcSource.correctBoundaryConditions();
    }
}


// Ou surface-Gaussian arc heat source -- Ou et al. (2018) Eq. 4 and
// Ou et al. (2021) Eq. 6:
//
//     Jh = (I*U*eta - Hd)/(2*pi*rb^2) * exp(-(x^2 + y^2)/(2*rb^2))   [W/m2]
//
// A SURFACE flux, not a volumetric source. It enters arcSource (W/m3) through
// the continuum-surface-force delta, the same one pArc uses (snGrad(alpha1)
// on faces in pEqn.H) and that TEqn.H uses for radiation and convection
// (mag(gradAlpha), cell-centred):
//
//     arcSource = Jh * |grad alpha| * clip(alpha, 0, 1)
//
//   * |grad alpha| integrates to the interface AREA across a resolved band,
//     so the flux lands on whatever metal surface sits under the torch.
//     gradAlpha is current: UEqn.H recomputes it every outer iteration
//     (outside the momentumPredictor block, so it runs).
//   * clip(alpha) is the metal gate carried over from Goldak: argon (rho 1.6,
//     cp 520) must not receive arc power.
//   * Renormalised to the target, raw fractions reported. Two are printed:
//     'intercepted' (un-gated CSF integral) should be ~100% of target for a
//     flat, resolved surface under the arc -- well below means the Gaussian
//     is off the metal or the interface is under-resolved. 'metal side' is
//     the gated integral and is ~50% even when everything is right, because
//     the gate takes the metal half of a symmetric interface band.
//   * z GATE: applied only for z < arc_z0 + arc_q_zmax_m (default 3 mm, the
//     same height arc_p_zmax_m uses for arc pressure). This is NOT Goldak's
//     dz > 0 cut, which exists because Goldak is volumetric. It exists
//     because |grad alpha| is non-zero on EVERY interface, including a
//     droplet in flight, and the droplet falls straight down the arc axis
//     where Jh peaks. Without the gate, two things go wrong:
//       - DOUBLE-COUNTING. The droplet already enters at droplet_T_K
//         carrying Hd, and Hd is subtracted from I*U*eta for exactly that
//         reason. Flux on the droplet in flight heats it a second time.
//       - MODULATION. The source is renormalised to a FIXED target each
//         step, so whatever a droplet intercepts is taken from the pool.
//         |grad alpha| counts the droplet's whole surface, not its
//         projected area, so the pool's heat input would dip each time a
//         droplet crosses the column -- a modulation at the droplet
//         frequency that is an artefact of the CSF, not arc physics.
//     The gate is geometric. A droplet in its final approach below the
//     gate height still receives flux, and a bead crown taller than the
//     gate would lose it. Keep arc_q_zmax_m above the crown and below the
//     droplet spawn height.
//   * Ou's printed equation also carries radiation and convection loss terms.
//     They are deliberately NOT here: TEqn.H already applies both on the same
//     interface (Qrad_expl/Qrad_inpl, hConvSurf). Adding them would
//     double-count.
//   * rb (arc_rb_m) is UNPUBLISHED in both Ou papers. It is the one free
//     parameter, calibrated against Ou 2018 Figs. 7-8: fit one condition,
//     predict the rest.
{
    if (arcOu)
    {
        const scalar tNow = runTime.value();
        const scalar xc   = arc_x0_ + arcV_*tNow;
        const scalar den  = 2.0*arc_rb_*arc_rb_;
        const scalar kJ   = arcPower_/(M_PI*den);     // peak Jh, W/m2

        const vectorField& Cc = mesh.C().primitiveField();
        const scalarField& a1 = alpha1.primitiveField();
        const vectorField& gA = gradAlpha.primitiveField();
        scalarField& q = arcSource.primitiveFieldRef();

        scalar intercepted = 0.0;   // un-gated CSF integral, W
        scalar raw = 0.0;           // metal-gated, W
        forAll(q, celli)
        {
            // z gate -- droplets in flight; see the header comment.
            if (Cc[celli].z() - arc_z0_ > arcQzMax_) { q[celli] = 0.0; continue; }

            const scalar dx = Cc[celli].x() - xc;
            const scalar dy = Cc[celli].y() - arc_y0_;
            const scalar e  = (dx*dx + dy*dy)/den;
            if (e > 30.0) { q[celli] = 0.0; continue; }   // exp(-30) ~ 1e-13

            const scalar qCSF = kJ*Foam::exp(-e)*mag(gA[celli]);
            q[celli] = Foam::max(Foam::min(a1[celli], 1.0), 0.0)*qCSF;

            intercepted += qCSF*mesh.V()[celli];
            raw         += q[celli]*mesh.V()[celli];
        }
        reduce(intercepted, sumOp<scalar>());
        reduce(raw, sumOp<scalar>());

        const scalar target = arcPower_*arcSym_;
        if (raw > SMALL)
        {
            const scalar scale = target/raw;
            forAll(q, celli) { q[celli] *= scale; }

            if (runTime.outputTime() || tNow < SMALL)
            {
                Info<< "Arc (Ou, rb " << arc_rb_*1e3 << " mm uncalibrated): "
                    << "intercepted " << intercepted << " W ("
                    << 100.0*intercepted/target << "% of target), metal side "
                    << raw << " W (" << 100.0*raw/target << "%), "
                    << "renormalised x" << scale << " to " << target << " W"
                    << endl;
            }
        }
        else
        {
            Info<< "Arc: WARNING no metal surface under the arc at t=" << tNow
                << " -- source is zero" << endl;
        }

        arcSource.correctBoundaryConditions();
    }
}
