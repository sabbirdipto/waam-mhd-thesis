// Droplet impact pressure -- Ou et al. (2021) Eq. 9, MOMENTUM-FLUX form.
// Active only with   droplet_momentum pressure;   in caseParameters. The
// default ('impulse') keeps the discrete body force in updateDropletSource.H
// and leaves this field identically zero.
//
// THE PRINTED FORM IS NOT A PRESSURE.
//
//     p_d = rho * v_d * f_d / (pi r_d^2)       as printed
//     [kg/m3][m/s][1/s]/[m2] = kg m^-4 s^-2    -- a pressure is kg m^-1 s^-2
//
// It is short by m^3: it holds only if f_d is a VOLUMETRIC rate. With f_d a
// frequency, the droplet volume is missing. The dimensionally correct form is
// the time-averaged momentum flux of the droplet stream through its own
// cross-section:
//
//     p_d = rho * (4/3 pi r_d^3) * f_d * v_d / (pi r_d^2)
//         = m_dot * v_d / (pi r_d^2)                                [Pa]
//
// and because rho * V_d * f_d is the mass rate, it is the WIRE FEED -- fixed by
// volume conservation, independent of how the stream is cut into droplets.
// So f_d does not appear here at all, and the unresolved 30 Hz vs ~53 Hz
// question (droplet-model-derivation.md sec. 6) cannot reach this term:
//
//     m_dot = rho * wire_volume_rate_m3_s
//
// Shape: uniform over the disc r <= r_d under the torch, as Ou's pi r_d^2
// denominator implies. It is applied as a pressure through phig in pEqn.H,
// the same CSF path as pArc and pVap (momentumPredictor is off, so the UEqn
// route never runs).
//
// RENORMALISED, as the arc source is. The force phig actually delivers is the
// CSF integral of p * grad(alpha), and on a 0.5 mm mesh a disc of radius
// ~0.3-0.9 mm covers only 1-10 cell centres, so the raw integral is a
// quantisation of pi r_d^2, not pi r_d^2. The disc is scaled so that the NET
// vertical force,
//
//     integral of p * (-d(alpha)/dz) dV  =  m_dot * v_d,
//
// is exact. The integrand is SIGNED, not clipped: along a vertical line the
// signed integral is alpha(below) - alpha(above) = 1 whatever crosses it, and
// a droplet in flight inside the disc contributes +1 at its cap and -1 at its
// underside. Uniform pressure on a closed surface exerts no net force, which
// is what phig applies to it too. So no height gate is needed.
//
// Time-averaged, by construction. The impulse model delivers m*v in a window
// of 2 r_d / v; this delivers the same momentum per second continuously. The
// discrete impulse is therefore OFF in this mode (updateDropletSource.H), or
// the momentum would be counted twice. Mass and enthalpy still arrive as
// discrete spheres.
{
    if (dropOn && dropPressure_)
    {
        const scalar tNow = runTime.value();
        const scalar xc   = arc_x0_ + arcV_*tNow;
        const scalar r2   = dropR_*dropR_;

        const vectorField& Cc = mesh.C().primitiveField();
        const vectorField& gA = gradAlpha.primitiveField();
        const scalarField& Vc = mesh.V();
        scalarField& pd = pDrop.primitiveFieldRef();

        // Full-domain value: dropVdot_ was halved by arcSym_ in a half domain,
        // and so is the disc, so p0 is the same either way.
        const scalar p0 = dropPmdot_*dropV_/(M_PI*r2);

        scalar raw = 0.0;     // net vertical force of the un-scaled disc, N
        forAll(pd, celli)
        {
            const scalar dx = Cc[celli].x() - xc;
            const scalar dy = Cc[celli].y() - arc_y0_;
            pd[celli] = (dx*dx + dy*dy <= r2) ? p0 : 0.0;
            raw += pd[celli]*(-gA[celli].z())*Vc[celli];
        }
        reduce(raw, sumOp<scalar>());

        // The force this domain should receive (halved in a half domain).
        const scalar target = dropPmdot_*arcSym_*dropV_;
        if (raw > SMALL)
        {
            const scalar scale = target/raw;
            forAll(pd, celli) { pd[celli] *= scale; }

            if (runTime.outputTime() || tNow < SMALL)
            {
                Info<< "Droplet pressure (Ou Eq. 9, momentum flux): nominal "
                    << p0 << " Pa over r_d " << dropR_*1e3 << " mm; raw force "
                    << raw << " N, renormalised x" << scale << " to "
                    << target << " N" << endl;
            }
        }
        else
        {
            pd = 0.0;
            Info<< "Droplet pressure: WARNING no metal surface in the disc at t="
                << tNow << " -- term is zero" << endl;
        }

        pDrop.correctBoundaryConditions();
    }
}
