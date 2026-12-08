IOdictionary solutionDict
(
    IOobject
    (
        "fvSolution",
        runTime.system(),
        runTime,
        IOobject::MUST_READ
    )
);

dictionary& meltingDict = solutionDict.subDict("MELTING");

const label minTCorr(readLabel(meltingDict.lookup("minTempCorrector")));

const label maxTCorr(readLabel(meltingDict.lookup("maxTempCorrector")));

const dimensionedScalar epsilonTol
(
    readScalar(meltingDict.lookup("epsilonTolerance"))
);

const dimensionedScalar epsilonRel
(
    readScalar(meltingDict.lookup("epsilonRelaxation"))
);

const bool damperSwitch =
    meltingDict.lookupOrDefault<bool>("damperSwitch", false);

// Latent-heat corrector diagnostic (2026-12-08). OFF unless epsilonDiagStart
// is set: no effect on any normal run. When on, for every epsilonDiagEvery-th
// step among the first epsilonDiagSteps steps at or after epsilonDiagStart,
// TEqn.H prints the LAST 5 corrector passes for the cell holding the max
// epsilon1 residual: state, mixed properties, and every term reaching it.
const scalar epsDiagStart =
    meltingDict.lookupOrDefault<scalar>("epsilonDiagStart", GREAT);
const label epsDiagSteps =
    meltingDict.lookupOrDefault<label>("epsilonDiagSteps", 100);
const label epsDiagEvery =
    meltingDict.lookupOrDefault<label>("epsilonDiagEvery", 10);

// Latent heat in TEqn (2026-12-08). DEFAULT = the pure-metal LatentHeat1 in
// BOTH the TRHS source and the epsilon1 update. TRHS multiplies by the
// MIXTURE rho (alpha1 rho1 + alpha2 rho2), so the old alpha-weighted
// LatentHeat field applied alpha twice: alpha^2 rho1 L1 where the physics is
// alpha rho1 L1. latentHeatMixed true restores the old form (verification
// only). docs/analysis/ou-fig7-validation-setup.md sec. 13.
const bool latentHeatMixed =
    meltingDict.lookupOrDefault<bool>("latentHeatMixed", false);

// Per-cell relaxation GUARD (not the fix): rel = min(epsilonRelaxation,
// 0.9/(1 + cp (TLiquidus - TSolidus)/L)), keeping the Voller gain above
// +0.1 wherever beta = cp dTm/L is large. Expected never to bind once the
// latent heat is the metal's; when it does, the log says where (EPSGUARD).
const bool epsilonRelGuard =
    meltingDict.lookupOrDefault<bool>("epsilonRelGuard", true);
