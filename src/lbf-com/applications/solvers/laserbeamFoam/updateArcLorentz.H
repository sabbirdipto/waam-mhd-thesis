// Electromagnetic body force from the arc current -- Zhao Eqs. 22-24, in
// their DERIVED form. See patch_lorentz.py for the derivation and for the six
// signatures showing the printed radial and axial expressions are transposed.
//
//   F_r = -(mu0 I^2)/(2 pi^2 sj^2 r) E (1-E) f^2        inward  (pinch)
//   F_z = -(mu0 I^2)/(4 pi^2 L r^2)    (1-E)^2 f        downward
//   E   = exp(-r^2/sj^2),   f = 1 - d/L,   d = z0 - z clamped to [0, L]
//
// J and B are stored separately so Phase 3 can cross the same current with an
// applied field. Gated on alpha.metal: current flows in metal, not argon.
{
    if (lorentzOn)
    {
        const scalar tNow = runTime.value();
        const scalar xc   = arc_x0_ + arcV_*tNow;

        const vectorField& Cc = mesh.C().primitiveField();
        const scalarField& a1 = alpha1.primitiveField();
        vectorField& Jf = Jarc.primitiveFieldRef();
        vectorField& Bf = Bself.primitiveFieldRef();
        vectorField& Ff = arcLorentz.primitiveFieldRef();

        const scalar mu0 = 4.0*M_PI*1.0e-7;
        const scalar I   = lorentzI_;
        const scalar sj2 = lorentzSj_*lorentzSj_;
        const scalar L   = lorentzL_;

        forAll(Ff, celli)
        {
            Jf[celli] = vector::zero;
            Bf[celli] = vector::zero;
            Ff[celli] = vector::zero;

            const scalar d = arc_z0_ - Cc[celli].z();
            if (d < 0.0 || d > L) continue;          // outside the slab

            const scalar aM = max(min(a1[celli], 1.0), 0.0);
            if (aM < SMALL) continue;                // no current in argon

            const scalar dx = Cc[celli].x() - xc;
            const scalar dy = Cc[celli].y() - arc_y0_;
            const scalar r2 = dx*dx + dy*dy;
            const scalar r  = Foam::sqrt(r2);
            const scalar fz = 1.0 - d/L;

            const scalar E  = Foam::exp(-r2/sj2);
            const scalar Em = 1.0 - E;

            // axial current, downward (-z)
            const scalar jz = -(I/(M_PI*sj2))*E*fz;
            // radial spreading current, outward, finite at r -> 0
            const scalar jr = (r > SMALL) ? (I/(2.0*M_PI*L*r))*Em : 0.0;
            // self-field, azimuthal, negative sense because J points in -z
            const scalar Bt = (r > SMALL) ? -(mu0*I/(2.0*M_PI*r))*Em*fz : 0.0;

            const scalar ex = (r > SMALL) ? dx/r : 0.0;   // r_hat
            const scalar ey = (r > SMALL) ? dy/r : 0.0;

            Jf[celli] = aM*vector(jr*ex, jr*ey, jz);
            Bf[celli] = aM*vector(-Bt*ey, Bt*ex, 0.0);    // th_hat = (-y,x,0)/r
        }

        // Phase 3: the welding current SOLVED as a potential problem (createFields.H,
        // arc_current_solve). Replaces the prescribed slab current above entirely.
        if (arcCurrentSolve)
        {
            const scalarField& Vc = mesh.V().field();

            // 1. conductivity, alpha-weighted
            sigmaE.primitiveFieldRef() =
                arcSigmaG_ + (arcSigmaM_ - arcSigmaG_)*max(min(a1, scalar(1)), scalar(0));
            sigmaE.correctBoundaryConditions();

            // 2. injection cells: per column, the topmost cell joined to the plate by
            //    contiguous metal (alpha >= 0.5 from the bottom of the scan window)
            scalarField slotA(injNcol*injNz, 0.0);
            forAll(injCell, n) { slotA[injSlot[n]] = a1[injCell[n]]; }
            reduce(slotA, sumOp<scalarField>());
            labelList kInj(injNcol, injNz - 1);
            for (label ci = 0; ci < injNcol; ++ci)
            {
                for (label k = 0; k < injNz; ++k)
                {
                    if (slotA[ci*injNz + k] < 0.5) { kInj[ci] = max(k - 1, 0); break; }
                }
            }
            scalarField& Sc = arcCurrentSrc.primitiveFieldRef();
            Sc = 0.0;
            scalar Itot = 0.0, Iabove = 0.0;
            forAll(injCell, n)
            {
                const label ci = injSlot[n]/injNz;
                if (injLevel[n] != kInj[ci]) continue;
                const label c = injCell[n];
                const scalar dx = Cc[c].x() - xc;
                const scalar dy = Cc[c].y() - arc_y0_;
                const scalar Icol =
                    (I/(M_PI*sj2))*Foam::exp(-(dx*dx + dy*dy)/sj2)*injColArea[n];
                Sc[c] = Icol/Vc[c];
                Itot += Icol;
                if (injLevel[n] >= injLevelZ0) Iabove += Icol;
            }
            reduce(Itot, sumOp<scalar>());
            reduce(Iabove, sumOp<scalar>());
            if (Itot > SMALL) { Sc *= I/Itot; Iabove *= I/Itot; }

            // 3. solve div(sigma grad phiE) + S = 0, harmonic face conductivity
            const surfaceScalarField sigmaEf
            (
                "sigmaEf", 1.0/fvc::interpolate(1.0/sigmaE)
            );
            fvScalarMatrix phiEEqn
            (
                fvm::laplacian(sigmaEf, phiE) + arcCurrentSrc
            );
            SolverPerformance<scalar> phiESP;
            if (mesh.solution().solversDict().found("phiE"))
            {
                phiESP = phiEEqn.solve();
            }
            else
            {
                dictionary sd;
                sd.add("solver", "GAMG");
                sd.add("smoother", "GaussSeidel");
                sd.add("tolerance", 1e-9);
                sd.add("relTol", 0.0);
                sd.add("maxIter", 1000);
                phiESP = phiEEqn.solve(sd);
            }

            // 4. J from the face currents (conservative), B_self analytic everywhere
            const surfaceScalarField Iflux
            (
                "Iflux", -sigmaEf*fvc::snGrad(phiE)*mesh.magSf()
            );
            Jf = fvc::reconstruct(Iflux)().primitiveField();
            forAll(Bf, c)
            {
                const scalar d = arc_z0_ - Cc[c].z();
                const scalar g = (d <= 0.0) ? 1.0 : ((d < L) ? 1.0 - d/L : 0.0);
                const scalar dx = Cc[c].x() - xc;
                const scalar dy = Cc[c].y() - arc_y0_;
                const scalar r2 = dx*dx + dy*dy;
                const scalar r  = Foam::sqrt(r2);
                if (r < SMALL || g <= 0.0) { Bf[c] = vector::zero; continue; }
                const scalar Bt = -(mu0*I/(2.0*M_PI*r))*(1.0 - Foam::exp(-r2/sj2))*g;
                Bf[c] = vector(-Bt*dy/r, Bt*dx/r, 0.0);
            }

            // 5. checks, first step and every write
            static bool p3First = true;
            if (p3First || runTime.writeTime())
            {
                p3First = false;
                const label gp = mesh.boundaryMesh().findPatchID(arcGroundPatch);
                const scalar Iground = -gSum(Iflux.boundaryField()[gp]);
                // current down through the plane z = z0 (internal faces)
                scalar Iz0 = 0.0;
                const vectorField& Cf = mesh.Cf().primitiveField();
                const vectorField& Sf = mesh.Sf().primitiveField();
                forAll(Cf, f)
                {
                    if (mag(Cf[f].z() - arc_z0_) < 1e-9 && mag(Sf[f].z()) > 0.99*mag(Sf[f]))
                    {
                        Iz0 -= Iflux[f]*sign(Sf[f].z());
                    }
                }
                reduce(Iz0, sumOp<scalar>());
                // largest |J| in metal NOT joined to the plate (airborne)
                scalar Jdet = 0.0, Jmax = 0.0;
                forAll(injCell, n)
                {
                    const label c = injCell[n];
                    if (a1[c] >= 0.5 && injLevel[n] > kInj[injSlot[n]/injNz] + 1)
                    {
                        Jdet = max(Jdet, mag(Jf[c]));
                    }
                }
                forAll(Jf, c) { Jmax = max(Jmax, mag(Jf[c])); }
                reduce(Jdet, maxOp<scalar>());
                reduce(Jmax, maxOp<scalar>());
                Info<< "Phase3 t " << runTime.value()
                    << ": phiE " << phiESP.nIterations() << " it, res "
                    << phiESP.finalResidual()
                    << " | injected " << gSum(Sc*Vc) << " A (" << Iabove
                    << " above z0) | down through z0 " << Iz0
                    << " | out of " << arcGroundPatch << " " << Iground
                    << " A | max |J| " << Jmax << ", in airborne metal " << Jdet
                    << " A/m2 | max phiE " << gMax(phiE.primitiveField()) << " V" << endl;
            }
        }

        // F = J x (B_self + B_applied). One expression serves both phases; with
        // lorentzBext_ zero this reduces exactly to the boxed F_r, F_z above.
        arcLorentz = Jarc ^ (Bself + dimensionedVector("Bext", Bself.dimensions(), lorentzBext_));

        if (arcJouleOn)
        {
            if (arcCurrentSolve)
            {
                arcJoule.primitiveFieldRef() =
                    magSqr(Jarc.primitiveField())/sigmaE.primitiveField();
            }
            else
            {
                arcJoule.primitiveFieldRef() = magSqr(Jarc.primitiveField())/arcSigmaM_;
            }
            arcJoule.correctBoundaryConditions();
        }

        if (arcCurrentSolve || arcJouleOn || mag(lorentzBext_) > 0)
        {
            static bool p3fFirst = true;
            if (p3fFirst || runTime.writeTime())
            {
                p3fFirst = false;
                scalar Fmax = 0, Fdep = 0;
                forAll(Cc, celli)
                {
                    Fmax = max(Fmax, mag(Ff[celli]));
                    if (Cc[celli].z() > arc_z0_) Fdep = max(Fdep, mag(Ff[celli]));
                }
                reduce(Fmax, maxOp<scalar>());
                reduce(Fdep, maxOp<scalar>());
                const scalar Pj =
                    arcJouleOn ? gSum(arcJoule.primitiveField()*mesh.V().field()) : 0.0;
                Info<< "Phase3 t " << runTime.value()
                    << ": max |F| " << Fmax << " N/m3 (above z0 " << Fdep << ")"
                    << " | Joule " << Pj << " W" << endl;
            }
        }

        if (!lorentzReported_)
        {
            lorentzReported_ = true;
            scalar fmax = 0.0;
            forAll(Ff, celli) fmax = max(fmax, mag(Ff[celli]));
            reduce(fmax, maxOp<scalar>());
            const scalar pr = mu0*I*I/(2.0*M_PI*M_PI*sj2*lorentzSj_);
            const scalar pz = mu0*I*I/(4.0*M_PI*M_PI*L*sj2);
            Info<< "Arc Lorentz: Zhao Eqs. 22-24, derived (radial/axial"
                << " transposition and Eq.23 factor 2 corrected)" << nl
                << "     I=" << I << " A  sigma_j=" << lorentzSj_*1e3
                << " mm  L=" << L*1e3 << " mm" << nl
                << "     analytic peaks  F_r " << 0.3515*pr
                << "  F_z " << 0.4070*pz << " N/m^3"
                << "   (expect 5.10e4 and 1.48e4 at 135 A, 2 mm, 4 mm)" << nl
                << "     mesh max |F| " << fmax << " N/m^3" << endl;
        }
    }
}
