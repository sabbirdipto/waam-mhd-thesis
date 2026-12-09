{
    // The METAL's solidus/liquidus in every cell (2026-12-10). The old
    // alpha1-blend plus 'alpha1 > 0.05 -> metal values' switch gave gas a
    // dummy 1-10 K range (eps = 1, so Darcy left argon free) and put a cliff at
    // alpha1 = 0.05 that flipped eps 0 <-> 1 at constant T. Gas is now kept free
    // by eps_m in Darcy (UEqn.H) and the latent source is alpha-gated (TEqn.H).
    TSolidus = Tsolidus1;
    TLiquidus = Tliquidus1;

    if (mthd.valid())
    {
        mthd->correctIncompressibleProperties
        (
            alpha1,
            transportPropertiesMetal,
            transportPropertiesGas
        );
    }

    beta = alpha1*beta1 + (1.0 - alpha1)*beta2;
    // Metal-only Boussinesq, alpha-gated (2026-12-10). With the gas beta2
    // (3.33e-3) the old form gave cold argon rhok ~ 0.004 and hot argon a
    // NEGATIVE weight (2000 K: -5.66). Gas is now 1 (Ou 2021: gas stationary).
    rhok = (1.0 - max(alpha1*epsilon1*beta1*(T - TSolidus), 0.0));

    scalarField& alpha1I = alpha1;

    TSolidus.correctBoundaryConditions();
    TLiquidus.correctBoundaryConditions();
    beta.correctBoundaryConditions();  // ADDED
    rhok.correctBoundaryConditions();  // ADDED

    #include "updateKappaCp.H"

    const vectorField& CI = mesh.C();
    metalaverage = fvc::average(alpha1);
    metalaverage.correctBoundaryConditions();  // ADDED

    alpha_filtered = volScalarField("alpha_filtered", alpha1);
    alpha_filtered.correctBoundaryConditions();
    scalarField& alpha_filteredI = alpha_filtered;
    // alpha_filteredI.correctBoundaryConditions();
    forAll(CI, celli)
    {
        if (alpha1I[celli] > 0.99)
        {
            alpha_filteredI[celli] = 1.0;
        }
        else
        {
            if (alpha1I[celli] < 0.01)
            {
                alpha_filteredI[celli] = 0.0;
            }
            else
            {
                alpha_filteredI[celli] = alpha1I[celli];
            }
        }
    }

    // Access the boundary fields
    volScalarField::Boundary& alpha_filteredBf = alpha_filtered.boundaryFieldRef();
    const volScalarField::Boundary& alpha1Bf = alpha1.boundaryField();

    // Loop through all boundary patches
    forAll(alpha_filteredBf, patchi)
    {
        // Get references to the patch fields
        scalarField& alpha_filteredPatch = alpha_filteredBf[patchi];
        const scalarField& alpha1Patch = alpha1Bf[patchi];

        // Apply the same logic to each face in the patch
        forAll(alpha_filteredPatch, facei)
        {
            if (alpha1Patch[facei] > 0.99)
            {
                alpha_filteredPatch[facei] = 1.0;
            }
            else if (alpha1Patch[facei] < 0.01)
            {
                alpha_filteredPatch[facei] = 0.0;
            }
            else
            {
                alpha_filteredPatch[facei] = alpha1Patch[facei];
            }
        }
    }

    alpha_filtered.correctBoundaryConditions();

    alpha_smoothed = fvc::average(alpha1);

    LatentHeat =
        alpha_filtered*LatentHeat1 + (1.0 - alpha_filtered)*LatentHeat2;

    // gradepsilon1 = fvc::grad(epsilon1);
    // gradepsilon1.correctBoundaryConditions();

    {
        const volVectorField gradAlphaFiltered(fvc::grad(alpha_filtered));
        n_filtered = gradAlphaFiltered/(mag(gradAlphaFiltered) + deltaN);
    }

    // Powder-path Darcy mask, built from the METAL-WEIGHTED liquid fraction
    // eps_m = 1 - alpha1 (1 - eps) like the main Darcy term (UEqn.H), so gas
    // counts as liquid and is not damped.
    const volScalarField epsM(1.0 - alpha1*(1.0 - epsilon1));
    e1temp = fvc::average(epsM);

    const scalarField& e1tempI = e1temp;
    const scalarField& epsilon1I = epsM;
    scalarField& epsilon1maskI = epsilon1mask;
    forAll(CI, celli)
    {
        if (e1tempI[celli] <= 0.95)
        {
            epsilon1maskI[celli] = 0.0;
        }
        else
        {
            epsilon1maskI[celli] = epsilon1I[celli];
        }
    }

    epsilon1mask.correctBoundaryConditions();

    // e2temp = fvc::average(epsilon1mask);
    // epsilon1mask2 *= 0.0;

    // const scalarField& e2tempI = e2temp;
    // scalarField& epsilon1mask2I = epsilon1mask2;
    // forAll(CI, celli)
    // {
    //     if (e2tempI[celli] <= 0.95)
    //     {
    //         epsilon1mask2I[celli] = 0.0;
    //     }
    //     else
    //     {
    //         epsilon1mask2I[celli] = epsilon1maskI[celli];
    //     }

    // }

    // epsilon1mask2.correctBoundaryConditions();

    if (laser.powderSim())
    {
        gh = epsilon1mask*(g & mesh.C());
        ghf = fvc::interpolate(epsilon1mask)*(g & mesh.Cf());
    }
    else{
        gh = (g & mesh.C());
        ghf = (g & mesh.Cf());
    }
}
