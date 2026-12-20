// ---- TWATCH (diagnostic only, scratch build; physics untouched) ----
// After every T solve: global min T over cells. Running min per write interval
// printed at writes; full term breakdown of the min cell when min T < TWATCH_K.
{
    static scalar twRunMin = GREAT;
    static scalar twRunMinTime = 0;
    static label twRunMinPass = 0;
    static label twEvents = 0;
    const scalar TWATCH_K = 290.0;

    label lc = -1;
    scalar lmin = GREAT;
    label lBelow = 0;
    forAll(T, i)
    {
        if (T[i] < lmin) { lmin = T[i]; lc = i; }
        if (T[i] < 299.0) { ++lBelow; }
    }
    const scalar gmin = returnReduce(lmin, minOp<scalar>());
    const label nBelow = returnReduce(lBelow, sumOp<label>());
    if (gmin < twRunMin) { twRunMin = gmin; twRunMinTime = runTime.value(); twRunMinPass = iter + 1; }

    if (gmin < TWATCH_K)
    {
        ++twEvents;
        const volScalarField twLap(fvc::laplacian(kappa, T));
        const volScalarField twConv(fvc::div(rhophicp, T) - fvc::div(rhophicp)*T);
        const volScalarField twDdtRhoCp(fvc::ddt(rhoCp));
        const volScalarField twDivRhoPhiCp(fvc::div(rhophicp));
        const scalar dtNow = runTime.deltaTValue();
        label owner = (lc >= 0 && lmin <= gmin) ? Pstream::myProcNo() : Pstream::nProcs();
        reduce(owner, minOp<label>());
        List<string> lines(Pstream::nProcs());
        if (Pstream::myProcNo() == owner)
        {
            const label c = lc;
            const vector& X = mesh.C()[c];
            const scalar gad = gradAlphaDamper[c];
            OStringStream os;
            os.precision(6);
            os  << "TWATCH t " << runTime.value() << " step " << runTime.timeIndex()
                << " pass " << iter + 1 << " minT " << gmin << " nCells<299 " << nBelow
                << " proc " << owner << " cell " << c
                << " xyz_mm " << 1e3*X.x() << ' ' << 1e3*X.y() << ' ' << 1e3*X.z()
                << " | alpha1 " << alpha1[c] << " alpha1_old " << alpha1.oldTime()[c]
                << " | T_old " << T.oldTime()[c] << " T_prevPass " << T.prevIter()[c]
                << " | eps_prev " << epsilon1.prevIter()[c] << " eps " << epsilon1[c]
                << " eps_old " << epsilon1.oldTime()[c]
                << " | rhoCp " << rhoCp[c] << " rhoCp_old " << rhoCp.oldTime()[c]
                << " cp " << cp[c] << " kappa " << kappa[c] << " |U| " << mag(U[c])
                << " | W/m3: storage " << rhoCp.oldTime()[c]*(T[c] - T.oldTime()[c])/dtNow
                << " conv " << twConv[c] << " lap " << twLap[c]
                << " arc " << arcSource[c] << " TRHS " << TRHS[c]
                << " Qv " << Qv[c]*gad << " radExpl " << Qrad_expl[c]*gad
                << " radImpl " << Qrad_inpl[c]*gad*T[c]
                << " hconv " << hConvSurf.value()*(TRef.value() - T[c])*gad
                << " ddtRhoCp " << twDdtRhoCp[c] << " divRhoPhiCp " << twDivRhoPhiCp[c]
                << " | gad " << gad << " magGradAlpha " << mag(gradAlpha[c])
                << " damper " << thermalDamper[c] << " dt " << dtNow;
            // face neighbours (same rank)
            const labelList& cc = mesh.cellCells()[c];
            forAll(cc, k)
            {
                const label n = cc[k];
                os << "\n   nb " << 1e3*mesh.C()[n].x() << ' ' << 1e3*mesh.C()[n].y() << ' '
                   << 1e3*mesh.C()[n].z() << " a " << alpha1[n] << " a_old " << alpha1.oldTime()[n]
                   << " T " << T[n] << " T_old " << T.oldTime()[n] << " eps " << epsilon1[n]
                   << " rhoCp " << rhoCp[n] << " TRHS " << TRHS[n] << " arc " << arcSource[n];
            }
            lines[owner] = os.str();
        }
        Pstream::gatherList(lines);
        if (Pstream::master() && twEvents <= 2000) { Info<< lines[owner].c_str() << endl; }
    }
    if (runTime.writeTime() && iter == 0)
    {
        Info<< "TWATCH summary t " << runTime.value() << " runningMinT " << twRunMin
            << " at t " << twRunMinTime << " pass " << twRunMinPass
            << " events<" << TWATCH_K << " " << twEvents << endl;
        twRunMin = GREAT;
    }
}
