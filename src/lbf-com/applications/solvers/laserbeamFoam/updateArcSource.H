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
// a continuum-surface-force delta weighted by PROJECTED area:
//
//     arcSource = Jh * max(-d(alpha)/dz, 0) * clip(alpha, 0, 1)
//
//   * Why projected, not true, area. Ou 2021's symbol list defines A as the
//     "top-surface area of control volume", and Eq. 5 applies the flux as
//     Jh*A/V. For a Cartesian cell A/V = 1/dz, so the power entering a
//     column is Jh*dx*dy whatever the tilt of the surface -- a projected
//     area. The CSF weight that reproduces this is -d(alpha)/dz: along any
//     vertical line through a single-valued surface
//         integral of -d(alpha)/dz dz = alpha(below) - alpha(above) = 1,
//     so the weight integrates to the column's projected area dx*dy. The
//     true-area delta |grad alpha| (what TEqn.H uses for radiation and
//     convection, which DO scale with true area) would over-weight tilted
//     surfaces by 1/cos(tilt) -- the flanks of the bead and the sides of a
//     droplet.
//   * max(., 0) keeps only upward-facing interface (metal below, gas above).
//     Downward-facing interface -- the underside of a droplet or of an
//     overhang -- gets nothing, rather than a negative source.
//   * A droplet in flight therefore intercepts its projected disc, pi*R^2,
//     not its full surface 4*pi*R^2. It is not excluded: its upper cap is an
//     upward-facing surface, so a column through a droplet integrates to 2
//     (cap + pool), not 1. 'intercepted' rising above ~100% of target while a
//     droplet crosses the column is that signature.
//   * No height gate. One was tried (arc_q_zmax_m, commit cc489ec) and
//     removed: the droplet spawn height tracks the bead crown, so no fixed
//     height separates the crown from droplets in flight.
//   * gradAlpha is current: UEqn.H recomputes it every outer iteration
//     (outside the momentumPredictor block, so it runs).
//   * clip(alpha) is the metal gate carried over from Goldak: argon (rho 1.6,
//     cp 520) must not receive arc power.
//   * Renormalised to the target, raw fractions reported. Two are printed:
//     'intercepted' (un-gated CSF integral) should be ~100% of target for a
//     flat, resolved surface under the arc -- well below means the Gaussian
//     is off the metal or the interface is under-resolved. 'metal side' is
//     the gated integral and is ~50% even when everything is right, because
//     the gate takes the metal half of a symmetric interface band.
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
            const scalar dx = Cc[celli].x() - xc;
            const scalar dy = Cc[celli].y() - arc_y0_;
            const scalar e  = (dx*dx + dy*dy)/den;
            if (e > 30.0) { q[celli] = 0.0; continue; }   // exp(-30) ~ 1e-13

            // Projected-area weight; see the header comment.
            const scalar qCSF = kJ*Foam::exp(-e)*Foam::max(-gA[celli].z(), 0.0);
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
