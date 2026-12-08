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
