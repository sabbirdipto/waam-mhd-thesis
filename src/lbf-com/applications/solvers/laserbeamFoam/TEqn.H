{
    int iter = 0;
    scalarField residual(epsilon1.primitiveField().size(), 1.0);
    scalar maxResidual = 1.0;
    scalar meanResidual = 1.0;
    //scalar Tresidual = 1.0;

    TRHS *= 0.0;

    rhoCp = rho*cp;
    rhoCp.correctBoundaryConditions();

    rhophicp = fvc::interpolate(cp)*rhoPhi;

    em = (epsilon1*emL) + ((1.0 - epsilon1)*emS);

    // --- latent-heat corrector diagnostic (readControls.H; OFF by default)
    static label epsDiagFirst = -1;
    if (epsDiagFirst < 0 && runTime.value() >= epsDiagStart)
    {
        epsDiagFirst = runTime.timeIndex();
    }
    const label epsDiagK =
        (epsDiagFirst < 0) ? -1 : runTime.timeIndex() - epsDiagFirst;
    const bool epsDiagOn =
        epsDiagK >= 0 && epsDiagK < epsDiagSteps
     && (epsDiagK % max(epsDiagEvery, label(1))) == 0;
    DynamicList<string> epsDiagLines;

    // --- latent heat used by TRHS and the epsilon1 update (readControls.H)
    volScalarField Leff("Leff", LatentHeat);
    if (!latentHeatMixed)
    {
        Leff = LatentHeat1;
    }

    // --- per-cell relaxation guard
    volScalarField epsRelF
    (
        IOobject("epsRelF", runTime.timeName(), mesh),
        mesh,
        dimensionedScalar("epsRelF", dimless, epsilonRel.value())
    );
    {
        static scalar guardBetaMaxSinceWrite = 0;
        static label guardBindSinceWrite = 0;
        static label guardStepsBound = 0;
        scalarField& relI = epsRelF.primitiveFieldRef();
        const scalarField& cpI = cp;
        const scalarField& LI = Leff;
        const scalarField& TLI = TLiquidus;
        const scalarField& TSI = TSolidus;
        label nBind = 0, cMax = -1;
        scalar betaMax = -1;
        forAll(relI, c)
        {
            const scalar beta = cpI[c]*(TLI[c] - TSI[c])/LI[c];
            if (beta > betaMax) { betaMax = beta; cMax = c; }
            if (epsilonRelGuard)
            {
                const scalar g = 0.9/(1.0 + beta);
                if (g < relI[c]) { relI[c] = g; ++nBind; }
            }
        }
        // beta max over cells that can actually change phase is what
        // matters; report it with alpha1 so gas cells are recognisable.
        const scalar betaMaxG = returnReduce(betaMax, maxOp<scalar>());
        const label nBindG = returnReduce(nBind, sumOp<label>());
        guardBetaMaxSinceWrite = max(guardBetaMaxSinceWrite, betaMaxG);
        guardBindSinceWrite += nBindG;
        if (nBindG > 0)
        {
            ++guardStepsBound;
            label owner =
                (cMax >= 0 && betaMax >= betaMaxG)
              ? Pstream::myProcNo() : Pstream::nProcs();
            reduce(owner, minOp<label>());
            List<string> lines(Pstream::nProcs());
            if (Pstream::myProcNo() == owner)
            {
                OStringStream os;
                os  << "EPSGUARD binds t " << runTime.value()
                    << " cells " << nBindG << " betaMax " << betaMax
                    << " at xyz_mm " << 1e3*mesh.C()[cMax].x() << ' '
                    << 1e3*mesh.C()[cMax].y() << ' ' << 1e3*mesh.C()[cMax].z()
                    << " alpha1 " << alpha1[cMax] << " T " << T[cMax]
                    << " cp " << cp[cMax] << " L " << Leff[cMax]
                    << " dTm " << TLiquidus[cMax] - TSolidus[cMax];
                lines[owner] = os.str();
            }
            Pstream::gatherList(lines);
            Info<< lines[min(owner, Pstream::nProcs() - 1)].c_str() << endl;
        }
        if (runTime.writeTime())
        {
            Info<< "EPSGUARD summary t " << runTime.value()
                << " latentHeat " << (latentHeatMixed ? "MIXED(old)" : "METAL")
                << " guard " << (epsilonRelGuard ? "on" : "off")
                << " betaMax(since last write) " << guardBetaMaxSinceWrite
                << " cell-binds(since last write) " << guardBindSinceWrite
                << " steps-bound(total) " << guardStepsBound << endl;
            guardBetaMaxSinceWrite = 0;
            guardBindSinceWrite = 0;
        }
    }

    // const volTensorField gradU(fvc::grad(U));
    // volTensorField tau
    // (
    //     ((mixture.mu()*gradU) + (mixture.mu()*gradU.T()))
    //   - ((2.0/3.0)*mixture.mu()*(fvc::div(phi))*I)
    // );

    do
    {
        epsilon1.storePrevIter();
        T.storePrevIter();
        TRHS =
            Leff*((fvc::ddt(rho, epsilon1) + fvc::div(rhoPhi, epsilon1)));

        TRHS.correctBoundaryConditions();

        Qv =
            0.82*LatentHeatVap*Mm*p0
           *Foam::exp(LatentHeatVap*Mm*((T - Tvap)/(R*T*Tvap)))
           /Foam::pow(2*M_PI*Mm*R*T,0.5);

        Qv.correctBoundaryConditions();

        const volScalarField Qrad_expl (SB*em*(Foam::pow(TRef,4) + 3*Foam::pow(T,4)));
        const volScalarField Qrad_inpl (-(4*SB*em*Foam::pow(T,3)));

        if (damperSwitch)
        {
            scalarField& thermalDamperI = thermalDamper;
            const scalarField& rhoCpI = rhoCp;
            const scalarField& TI = T;
            forAll(thermalDamperI, celli)
            {
                thermalDamperI[celli] =
                    2.0*rhoCpI[celli]
                   /(
                       (rho1.value()*cpMetal(TI[celli]))
                     + (rho2.value()*polycp_g.value(TI[celli]))
                   );
            }

            thermalDamper.correctBoundaryConditions();
        }

        const volScalarField gradAlphaDamper (mag(gradAlpha)*thermalDamper);
    const volScalarField& Joulesource =
        mthd.valid()
      ? mthd->Joulesource()
      : zeroJoulesource;

        fvScalarMatrix TEqn
        (
            fvm::ddt(rhoCp,T)
          + fvm::div(rhophicp, T)
          - fvm::Sp(fvc::ddt(rhoCp) + fvc::div(rhophicp), T)
          - fvm::laplacian(kappa, T)
          - fvm::Sp(Qrad_inpl*gradAlphaDamper, T)
          // Convective half of Eq. 29. Linear in T, so it goes in fully
          // implicit and exactly -- unlike the T^4 radiation beside it, which
          // has to be linearised. Zero unless h_conv_Wm2K is set.
          + fvm::Sp(hConvSurf*gradAlphaDamper, T)
          ==
            laser.deposition()
          + arcSource
          + Joulesource
          + (Qrad_expl - Qv)*gradAlphaDamper
          + hConvSurf*TRef*gradAlphaDamper
          - TRHS
        );

        TEqn.relax();

        TEqn.solve();

        T.correctBoundaryConditions();

        // T.relax();

        Tcorr = (TLiquidus - TSolidus)*epsilon1 + TSolidus;
        Tcorr.correctBoundaryConditions();

        epsilon1 =
            max
            (
                min
                (
                    epsilon1 + (epsRelF*cp/Leff)*(T - Tcorr),
                    scalar(1)
                ),
                scalar(0)
            );

        epsilon1.correctBoundaryConditions();

        residual =
            mag
            (
                epsilon1.primitiveField()
              - epsilon1.prevIter().primitiveField()
            );

        maxResidual = gMax(residual);

        meanResidual = gSum(residual*mesh.V())/gSum(mesh.V().field());

        //ddte1 = fvc::ddt(epsilon1);

        if (epsDiagOn)
        {
            // Collective field evaluations first (halo exchange on all ranks).
            const volScalarField epsDiagLap(fvc::laplacian(kappa, T));
            const volScalarField epsDiagConv
            (
                fvc::div(rhophicp, T) - fvc::div(rhophicp)*T
            );
            const scalar dtNow = runTime.deltaTValue();

            label lc = -1;
            scalar lmax = -1;
            label lHot = 0;
            forAll(residual, i)
            {
                if (residual[i] > lmax) { lmax = residual[i]; lc = i; }
                if (residual[i] > epsilonTol.value()) { ++lHot; }
            }
            const label nHot = returnReduce(lHot, sumOp<label>());
            label owner =
                (lc >= 0 && lmax >= maxResidual)
              ? Pstream::myProcNo() : Pstream::nProcs();
            reduce(owner, minOp<label>());

            List<string> lines(Pstream::nProcs());
            if (Pstream::myProcNo() == owner)
            {
                const label c = lc;
                const vector& X = mesh.C()[c];
                const scalar Tc = T[c];
                const scalar ep = epsilon1.prevIter()[c];
                const scalar unc =
                    ep + (epsRelF[c]*cp[c]/Leff[c])*(Tc - Tcorr[c]);
                const scalar gad = gradAlphaDamper[c];
                OStringStream os;
                os.precision(6);
                os  << "EPSDIAG t " << runTime.value()
                    << " step " << runTime.timeIndex()
                    << " pass " << iter + 1
                    << " maxRes " << maxResidual << " meanRes " << meanResidual
                    << " nCellsAboveTol " << nHot
                    << " proc " << owner << " cell " << c
                    << " xyz_mm " << 1e3*X.x() << ' ' << 1e3*X.y() << ' ' << 1e3*X.z()
                    << " | alpha1 " << alpha1[c]
                    << " alpha1_old " << alpha1.oldTime()[c]
                    << " alpha_f " << alpha_filtered[c]
                    << " | T " << Tc << " T_prevPass " << T.prevIter()[c]
                    << " T_old " << T.oldTime()[c]
                    << " Tcorr " << Tcorr[c] << " T-Tcorr " << Tc - Tcorr[c]
                    << " | eps_before " << ep << " eps_unclamped " << unc
                    << " eps_after " << epsilon1[c]
                    << " eps_old " << epsilon1.oldTime()[c]
                    << " | cp " << cp[c] << " L " << Leff[c] << " rel " << epsRelF[c]
                    << " TSol " << TSolidus[c] << " TLiq " << TLiquidus[c]
                    << " rhoCp " << rhoCp[c] << " rhoCp_old " << rhoCp.oldTime()[c]
                    << " kappa " << kappa[c]
                    << " | W/m3: storage " << rhoCp.oldTime()[c]*(Tc - T.oldTime()[c])/dtNow
                    << " conv " << epsDiagConv[c]
                    << " lap " << epsDiagLap[c]
                    << " arc " << arcSource[c]
                    << " laser " << laser.deposition()[c]
                    << " joule " << Joulesource[c]
                    << " radExpl " << Qrad_expl[c]*gad
                    << " radImpl " << Qrad_inpl[c]*gad*Tc
                    << " Qv " << Qv[c]*gad
                    << " hconv " << hConvSurf.value()*(TRef.value() - Tc)*gad
                    << " TRHS " << TRHS[c]
                    << " | gradAlphaDamper " << gad
                    << " magGradAlpha " << mag(gradAlpha[c])
                    << " thermalDamper " << thermalDamper[c];
                lines[owner] = os.str();
            }
            Pstream::gatherList(lines);
            if (Pstream::master())
            {
                epsDiagLines.append(lines[owner]);
            }
        }

        Info<< "Correcting epsilon1, mean residual = " << meanResidual
            << ", max residual = " << maxResidual
            << endl;
    }
    while
    (
        (
            ++iter < minTCorr
         // || (meanResidual > epsilonTol.value())
         || (maxResidual > epsilonTol.value())
        )
     && iter <= maxTCorr
    );

    if (epsDiagOn && Pstream::master())
    {
        const label n = epsDiagLines.size();
        Info<< "EPSDIAG step " << runTime.timeIndex() << " passes " << n
            << " (last 5 follow)" << nl;
        for (label k = max(n - 5, label(0)); k < n; ++k)
        {
            Info<< epsDiagLines[k].c_str() << nl;
        }
        Info<< endl;
    }

    gradT = fvc::grad(T);
    gradT.correctBoundaryConditions();  // ADDED - CRITICAL!
}
