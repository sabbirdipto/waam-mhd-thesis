#include "createRDeltaT.H"

const dimensionedScalar deltaN = 1e-8/pow(average(mesh.V()), 1.0/3.0);

Info<< "Reading field p_rgh\n" << endl;
volScalarField p_rgh
(
    IOobject
    (
        "p_rgh",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::AUTO_WRITE
    ),
    mesh
);

Info<< "Reading field U\n" << endl;
volVectorField U
(
    IOobject
    (
        "U",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::AUTO_WRITE
    ),
    mesh
);

Info<< "Reading field Temperature\n" << endl;
volScalarField T
(
    IOobject
    (
        "T",
        runTime.timeName(),
        mesh,
        IOobject::MUST_READ,
        IOobject::AUTO_WRITE
    ),
    mesh
);

#include "createPhi.H"


Info<< "Reading transportProperties\n" << endl;
immiscibleIncompressibleTwoPhaseMixture mixture(U, phi);

volScalarField& alpha1(mixture.alpha1());
volScalarField& alpha2(mixture.alpha2());

const dimensionedScalar& rho1 = mixture.rho1();
const dimensionedScalar& rho2 = mixture.rho2();


// Need to store rho for ddt(rho, U)
volScalarField rho
(
    IOobject
    (
        "rho",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT
    ),
    alpha1*rho1 + alpha2*rho2
);
rho.oldTime();


// Mass flux
surfaceScalarField rhoPhi
(
    IOobject
    (
        "rhoPhi",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    fvc::interpolate(rho)*phi
);


IOdictionary transportProperties
(
    IOobject
    (
        "transportProperties",
        runTime.constant(),
        mesh,
        IOobject::MUST_READ_IF_MODIFIED,
        IOobject::NO_WRITE
    )
);

const word interfaceTrackingScheme
(
    transportProperties.lookup("interfaceTrackingScheme")
);

if
(
    interfaceTrackingScheme != "MULES"
 && interfaceTrackingScheme != "isoAdvector"
)
{
    FatalErrorIn("laserbeamFoam.C")
        << "Unknown interface tracking scheme "
        << interfaceTrackingScheme
        << ". Available options are 'MULES' and 'isoAdvector'"
        << exit(FatalError);
}

dictionary& transportPropertiesMetal = transportProperties.subDict("metal");
dictionary& transportPropertiesGas = transportProperties.subDict("gas");


const dimensionedScalar Tsolidus1
(
    "Tsolidus",
    dimensionSet(0, 0, 0, 1, 0),
    transportPropertiesMetal//.lookup("Tsolidus")
);
// Info<<Tsolidus1<<endl;
const dimensionedScalar Tsolidus2
(
    "Tsolidus",
    dimensionSet(0, 0, 0, 1, 0),
    transportPropertiesGas//.lookup("Tsolidus")
);
// Info<<Tsolidus2<<endl;

const dimensionedScalar Tliquidus1
(
    "Tliquidus",
    dimensionSet(0, 0, 0, 1, 0),
    transportPropertiesMetal//.lookup("Tliquidus")
);

const dimensionedScalar Tliquidus2
(
    "Tliquidus",
    dimensionSet(0, 0, 0, 1, 0),
    transportPropertiesGas//.lookup("Tliquidus")
);

const dimensionedScalar LatentHeat1
(
    "LatentHeat",
    dimensionSet(0, 2, -2, 0, 0),
    transportPropertiesMetal//.lookup("LatentHeat")
);

const dimensionedScalar LatentHeat2
(
    "LatentHeat",
    dimensionSet(0, 2, -2, 0, 0),
    transportPropertiesGas//.lookup("LatentHeat")
);

const dimensionedScalar beta1
(
    "beta",
    dimensionSet(0, 0, 0, -1, 0),
    transportPropertiesMetal//.lookup("beta")
);

const dimensionedScalar beta2
(
    "beta",
    dimensionSet(0, 0, 0, -1, 0),
    transportPropertiesGas//.lookup("beta")
);

const dimensionedScalar Marangoni_Constant
(
    "Marangoni_Constant",
    dimensionSet(1, 0, -2, -1, 0),
    transportProperties//.lookup("dsigmadT")
);

const dimensionedScalar p0
(
    "p0",
    dimensionSet(1, -1, -2, 0, 0, 0, 0),
    transportProperties//.lookup("p0")
); // atmospheric pressure

const dimensionedScalar Tvap
(
    "Tvap",
    dimensionSet(0, 0, 0, 1, 0),
    transportProperties//.lookup("Tvap")
);

const dimensionedScalar Mm
(
    "Mm",
    dimensionSet(1, 0, 0, 0, -1),
    transportProperties//.lookup("Mm")
);

const dimensionedScalar LatentHeatVap
(
    "LatentHeatVap",
    dimensionSet(0, 2, -2, 0, 0),
    transportProperties//.lookup("LatentHeatVap")
);

const dimensionedScalar R
(
    "R",
    dimensionSet(1, 2, -2, -1, -1, 0, 0),
        8.314
);

volScalarField em
(
    IOobject
    (
        "em",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("zero", dimless, 0.0)
);

const dimensionedScalar SB
(
    "SB",
    dimensionSet(1, 0, -3, -4, 0, 0, 0),
    scalar(5.67e-8)
); // Stefan-Boltzmann Constant

[[maybe_unused]]const scalar emL(readScalar(transportProperties.lookup("emL")));
[[maybe_unused]]const scalar emS(readScalar(transportProperties.lookup("emS")));

// --- Marangoni in the mushy zone (WAAM-MHD thesis) -------------------------
// UEqn.H hard-zeroes the Marangoni force below the liquidus, which discards
// the epsilon1 ramp already built into the expression. For Al-5Mg, whose
// 815-906 K freezing range covers ~84% of the pool, that switches off the
// dominant width mechanism over most of the molten region and all of its
// outer edge.
//
// DEFAULT FALSE: the gate stays, upstream behaviour is reproduced exactly,
// and every existing case is bit-identical. That is what Gate A and Gate B
// check.
//
// TO ENABLE, put  marangoni_mushy true;  at the TOP LEVEL of
// constant/transportProperties, beside sigma -- NOT inside the metal { }
// sub-dictionary. The lookup below is on the top-level IOdictionary, so a key
// nested inside metal { } is not found, the default false applies, the run
// completes normally and the result looks like "removing the gate changed
// nothing". A null input that reads as a null result is the worst kind of
// failure, so it is spelled out here and again at the end of the patch.
const bool marangoniMushy =
    transportProperties.lookupOrDefault<bool>("marangoni_mushy", false);
const dimensionedScalar TRef ("TRef",transportProperties);

// --- Convective half of Zhao Eq. 29, free surface (WAAM-MHD thesis) --------
// The radiation half is already in TEqn.H via Qrad_expl / Qrad_inpl. This is
// the h(T - Ta) term, which was absent.
//
// DEFAULT ZERO: absent from transportProperties, the term vanishes and every
// existing case is bit-identical. That is what Gate A and Gate B check.
//
// Ta deliberately reuses TRef rather than introducing a second ambient
// temperature. Two names for one physical constant is how they drift apart.
const dimensionedScalar hConvSurf
(
    "hConvSurf",
    dimensionSet(1, 0, -3, -1, 0, 0, 0),
    transportProperties.lookupOrDefault<scalar>("h_conv_Wm2K", 0.0)
);

const Polynomial<8> polykappa_m(transportPropertiesMetal.lookup("poly_kappa"));
const Polynomial<8> polykappa_g(transportPropertiesGas.lookup("poly_kappa"));

// --- Two-branch metal conductivity (WAAM-MHD thesis addition) ---------------
// Aluminium's thermal conductivity halves on melting (162 -> 81 W/mK across a
// 91 K window). One Polynomial<8> cannot represent that step. These optional
// entries give the solid and liquid branches separately; updateKappaCp.H
// blends them by liquid fraction, derived from T via Zhao Eq. 8.
// Absent from the dictionary, both fall back to poly_kappa, so every existing
// case runs unchanged.
auto readMetalKappa = [&](const word& key) -> Polynomial<8>
{
    return transportPropertiesMetal.found(key)
         ? Polynomial<8>(transportPropertiesMetal.lookup(key))
         : polykappa_m;
};
const Polynomial<8> polykappa_mS(readMetalKappa("poly_kappa_solid"));
const Polynomial<8> polykappa_mL(readMetalKappa("poly_kappa_liquid"));

// --- Two-branch metal cp (WAAM-MHD thesis addition, 2026-12-06) ------------
// Ou 2021 Table 1 publishes SOLID and LIQUID cp separately for every alloy,
// and one Polynomial<8> cannot hold the step between them: for Ti-6Al-4V it
// is 525 -> 831 J/kg.K across 50 K and every single fit of degree 1-7 is
// 25-30% wrong at the solidus; for H13 the best passing fit is 5% wrong at
// the liquidus. poly_cp_solid / poly_cp_liquid are blended by the SAME
// T-derived liquid fraction as poly_kappa_solid/liquid (Zhao Eq. 8), so cp
// stays a pure function of T and int cp dT is path-independent. Every user
// of the metal cp goes through cpMetal / cpMetalIntegral below, so H_d
// (createFields Ou block, updateDropletSource.H) is the exact integral of
// what TEqn integrates.
// poly_cp_solid present: two-branch, and poly_cp is NOT read (an unpatched
// solver then fails loudly on the missing poly_cp instead of silently using
// a fit). Absent: the legacy single poly_cp, bit-identical to before.
const bool twoBranchCp = transportPropertiesMetal.found("poly_cp_solid");
const Polynomial<8> polycp_m
(
    twoBranchCp
  ? transportPropertiesMetal.lookup("poly_cp_solid")
  : transportPropertiesMetal.lookup("poly_cp")
);
const Polynomial<8> polycp_mL
(
    twoBranchCp
  ? transportPropertiesMetal.lookup("poly_cp_liquid")
  : transportPropertiesMetal.lookup("poly_cp")
);
const scalar cpTsol(readScalar(transportPropertiesMetal.lookup("Tsolidus")));
const scalar cpTliq(readScalar(transportPropertiesMetal.lookup("Tliquidus")));

// Metal cp at T. Legacy: polycp_m.value(T), exactly as before.
auto cpMetal = [=](const scalar Tc) -> scalar
{
    if (!twoBranchCp)
    {
        return polycp_m.value(Tc);
    }
    const scalar eL = max(min((Tc - cpTsol)/(cpTliq - cpTsol), 1.0), 0.0);
    return eL*polycp_mL.value(Tc) + (1.0 - eL)*polycp_m.value(Tc);
};

// int_a^b cpMetal dT. Solid and liquid pieces analytic; the mushy piece is
// eL(T)*cpL(T) + (1-eL(T))*cpS(T), a polynomial of degree <= 8, integrated
// EXACTLY by 5-point Gauss-Legendre (exact to degree 9).
auto cpMetalIntegral = [=](const scalar a, const scalar b) -> scalar
{
    if (!twoBranchCp)
    {
        return polycp_m.integral(a, b);
    }
    // Signed, like Polynomial::integral: updateDropletSource.H calls it with
    // a cell temperature that can exceed the droplet temperature.
    const scalar sgn = (b < a) ? -1.0 : 1.0;
    const scalar lo = min(a, b), hi = max(a, b);
    scalar sum = 0.0;
    // solid piece
    if (lo < cpTsol)
    {
        sum += polycp_m.integral(lo, min(hi, cpTsol));
    }
    // liquid piece
    if (hi > cpTliq)
    {
        sum += polycp_mL.integral(max(lo, cpTliq), hi);
    }
    // mushy piece
    const scalar m0 = max(lo, cpTsol), m1 = min(hi, cpTliq);
    if (m1 > m0)
    {
        static const scalar gx[5] =
            {-0.9061798459386640, -0.5384693101056831, 0.0,
              0.5384693101056831,  0.9061798459386640};
        static const scalar gw[5] =
            { 0.2369268850561891,  0.4786286704993665, 0.5688888888888889,
              0.4786286704993665,  0.2369268850561891};
        const scalar hm = 0.5*(m1 - m0), cm = 0.5*(m1 + m0);
        for (label i = 0; i < 5; ++i)
        {
            const scalar Tc = cm + hm*gx[i];
            const scalar eL = (Tc - cpTsol)/(cpTliq - cpTsol);
            sum += hm*gw[i]
                  *(eL*polycp_mL.value(Tc) + (1.0 - eL)*polycp_m.value(Tc));
        }
    }
    return sgn*sum;
};
Info<< "Metal cp: "
    << (twoBranchCp
        ? "two-branch (poly_cp_solid/poly_cp_liquid blended by liquid fraction)"
        : "single poly_cp (legacy)")
    << endl;

// --- Goldak arc heat source (WAAM-MHD thesis addition) ---------------------
// Read from constant/caseParameters, which generate_cases.py writes from
// caseMatrix.csv. Absent, or lacking goldak_af_m, the arc is simply off.
IOdictionary arcDict
(
    IOobject
    (
        "caseParameters",
        runTime.constant(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    )
);

// Two arc heat sources, selected by which key is PRESENT -- the convention
// droplet_radius_m also uses:
//   goldak_af_m  Goldak double ellipsoid, VOLUMETRIC (Zhao 2021 Eq. 27)
//   arc_rb_m     Ou surface Gaussian, a SURFACE flux (Ou 2018 Eq. 4 /
//                Ou 2021 Eq. 6), applied with CSF in updateArcSource.H
// Both present is an error rather than a silent choice.
const bool arcGoldak = arcDict.found("goldak_af_m");
const bool arcOu     = arcDict.found("arc_rb_m");
if (arcGoldak && arcOu)
{
    FatalErrorInFunction
        << "constant/caseParameters has both goldak_af_m and arc_rb_m."
        << nl << "Choose one arc heat source." << exit(FatalError);
}
const bool arcOn = arcGoldak || arcOu;

scalar arcPower_ = 0.0, arc_af_ = 1.0, arc_ar_ = 1.0, arc_b_ = 1.0,
       arc_c_ = 1.0, arc_ff_ = 1.0, arc_fr_ = 1.0, arcV_ = 0.0,
       arc_x0_ = 0.0, arc_y0_ = 0.0, arc_z0_ = 0.0, arcSym_ = 1.0,
       // Zhao Eq. 25 arc pressure. arcI_ = 0 switches it off entirely,
       // mirroring the way goldak_af_m switches the heat source on.
       arcI_ = 0.0, arcSigP_ = 0.002, arcPzMax_ = 0.003,
       // Ou surface Gaussian (arcOu only)
       arc_rb_ = 1.0, arc_eta_ = 0.77, arcU_ = 0.0, arcHd_ = 0.0;
// arc_pressure (Switch, default true; 2026-12-18, user, setup doc sec. 23.23):
// false keeps pArc identically zero while arc_current_A still sets the Ou arc
// power and the Lorentz force. R4 (the Ou 2018 replication fit) needs it: Ou
// 2018 sec. 2.3's momentum sources are buoyancy, heat-source motion,
// electromagnetic force and mushy friction only; P_a enters only the post-hoc
// surface fit (Eq. 6). Absent: unchanged.
bool arcPOn_ = true;

if (arcOn)
{
    if (arcGoldak)
    {
        arcPower_ = readScalar(arcDict.lookup("arc_power_W"));
        arc_af_   = readScalar(arcDict.lookup("goldak_af_m"));
        arc_ar_   = readScalar(arcDict.lookup("goldak_ar_m"));
        arc_b_    = readScalar(arcDict.lookup("goldak_b_m"));
        arc_c_    = readScalar(arcDict.lookup("goldak_c_m"));
    }
    arcV_     = readScalar(arcDict.lookup("travel_speed_m_s"));
    arc_x0_   = readScalar(arcDict.lookup("arc_x0_m"));
    arc_y0_   = readScalar(arcDict.lookup("arc_y0_m"));
    arc_z0_   = readScalar(arcDict.lookup("arc_z0_m"));

    // Arc pressure, Zhao Eq. 25. OPTIONAL: absent or zero current means the
    // term is never applied, so older cases stay bit-identical.
    arcI_     = arcDict.lookupOrDefault<scalar>("arc_current_A", 0.0);
    arcSigP_  = arcDict.lookupOrDefault<scalar>("sigma_p_m", 0.002);
    arcPzMax_ = arcDict.lookupOrDefault<scalar>("arc_p_zmax_m", 0.003);
    arcPOn_   = arcDict.lookupOrDefault<Switch>("arc_pressure", true);

    if (arcI_ > SMALL && !arcPOn_)
    {
        Info<< "Arc pressure: OFF (arc_pressure false; Ou 2018 sec. 2.3 has"
            << " no P_a in the momentum equation). arc_current_A still sets"
            << " the arc power and the Lorentz force." << endl;
    }
    else if (arcI_ > SMALL)
    {
        const scalar mu0_ = 4.0*M_PI*1.0e-7;
        Info<< "Arc pressure: Zhao Eq. 25, I=" << arcI_ << " A, sigma_p="
            << arcSigP_*1e3 << " mm" << nl
            << "     peak " << mu0_*arcI_*arcI_/(8.0*M_PI*arcSigP_*arcSigP_)
            << " Pa, total " << mu0_*arcI_*arcI_/(4.0*M_PI)*1e3 << " mN" << nl
            << "     applied for z < arc_z0 + " << arcPzMax_*1e3 << " mm"
            << endl;
    }
    else
    {
        Info<< "Arc pressure: OFF (arc_current_A absent or zero)" << endl;
    }

    // Goldak's front/rear split. ff + fr = 2 by construction.
    if (arcGoldak)
    {
        arc_ff_ = 2.0*arc_af_/(arc_af_ + arc_ar_);
        arc_fr_ = 2.0*arc_ar_/(arc_af_ + arc_ar_);
    }

    // A half domain holds half the arc, so it must receive half the power.
    word arcSymWord("full");
    if (arcDict.found("sym")) { arcDict.lookup("sym") >> arcSymWord; }
    arcSym_ = (arcSymWord == "half") ? 0.5 : 1.0;

    if (arcGoldak)
    {
        Info<< "Arc: Goldak double ellipsoid" << nl
            << "     af=" << arc_af_*1e3 << "mm  ar=" << arc_ar_*1e3
            << "mm  b=" << arc_b_*1e3 << "mm  c=" << arc_c_*1e3 << "mm" << nl
            << "     ff=" << arc_ff_ << "  fr=" << arc_fr_
            << "  travel=" << arcV_ << " m/s" << nl
            << "     power " << arcPower_ << " W, domain " << arcSymWord
            << " -> target " << arcPower_*arcSym_ << " W" << endl;
    }
    else
    {
        // Ou 2018 Eq. 4 / Ou 2021 Eq. 6:
        //     Jh = (I*U*eta - Hd)/(2*pi*rb^2) * exp(-(x^2+y^2)/(2*rb^2))
        //
        // Hd is SUBTRACTED from I*U*eta: the droplets carry Hd into the pool
        // as mass at droplet_T_K, so eta is the TOTAL arc efficiency and the
        // surface flux is what is left. Treating eta as pool-only counts Hd
        // twice -- errata 5 against Zhao.
        //
        // Hd IS AN ACCOUNTING IDENTITY, computed here from the droplets this
        // solver actually injects (2026-12-06). Before, it was arc_Hd_W, a
        // number imported from the generator; nothing tied it to what the
        // droplet block puts in the domain. Now:
        //     Hd = rho1 * wire_volume_rate * [int_TRef^Td poly_cp dT + L]
        // with every factor read from the same entries the droplet block and
        // TEqn use: the metal's rho, the injected volume rate (FULL domain),
        // the injection temperature droplet_T_K, the metal's own poly_cp
        // (the cp TEqn integrates) and LatentHeat (released through
        // epsilon1). Relative to TRef, this is exactly the energy the
        // injected metal carries in the solver's own energy equation, so
        // I*U*eta is conserved by construction: what the droplets bring is
        // what the surface flux gives up. It is the staged integral
        // (CLAUDE.md decision) on the solver's cp polynomial.
        // arc_Hd_W, if given, is now a CHECK and must agree within 0.1%.
        // With droplets off, Hd = 0 and the whole I*U*eta is surface flux.
        //
        // arc_rb_m HAS NO PUBLISHED VALUE in Ou 2018 or Ou 2021. It is the
        // one free parameter of this source. It is to be calibrated against
        // Ou 2018 Figs. 7-8 on ONE condition and then held fixed to predict
        // the others.
        arc_rb_  = readScalar(arcDict.lookup("arc_rb_m"));
        // REQUIRED, no default. DECIDED 0.77, sensitivity 0.67 (and 0.70/0.86):
        // Ou 2018's 0.67 lies below every calorimetric GMAW eta in its own
        // citation, and Haelsig 2015's measured band centres on 0.77
        // (docs/analysis/eta-haelsig-decision.md; Erratum 8). Comment corrected
        // 2026-12-10: it used to say "the decided value is 0.67", the opposite.
        arc_eta_ = readScalar(arcDict.lookup("arc_eta"));
        arcU_    = readScalar(arcDict.lookup("arc_voltage_V"));
        // REQUIRED here even though the pressure block treats it as optional:
        // the power cannot be formed without it.
        const scalar ouI = readScalar(arcDict.lookup("arc_current_A"));

        const bool ouDrops = arcDict.found("droplet_radius_m");
        scalar ouVdot = 0.0, ouTd = 0.0, ouHspec = 0.0;
        if (ouDrops)
        {
            // cpMetalIntegral: the SAME cp TEqn integrates (single poly_cp
            // or the two-branch blend), defined above.
            ouTd    = readScalar(arcDict.lookup("droplet_T_K"));
            ouVdot  = readScalar(arcDict.lookup("wire_volume_rate_m3_s"));
            ouHspec = cpMetalIntegral(TRef.value(), ouTd) + LatentHeat1.value();
            arcHd_  = rho1.value()*ouVdot*ouHspec;
        }
        else
        {
            arcHd_ = 0.0;
        }
        if (arcDict.found("arc_Hd_W"))
        {
            const scalar given = readScalar(arcDict.lookup("arc_Hd_W"));
            if
            (
                (!ouDrops && mag(given) > SMALL)
             || (ouDrops && mag(given - arcHd_) > 1e-3*arcHd_)
            )
            {
                FatalErrorInFunction
                    << "Ou arc: arc_Hd_W " << given << " W disagrees with the"
                    << " droplet enthalpy this solver injects, "
                    << arcHd_ << " W"
                    << (ouDrops ? "" : " (droplets are OFF)") << nl
                    << "    Hd = rho*Vdot*[int poly_cp dT + L] = "
                    << rho1.value() << " * " << ouVdot << " * " << ouHspec
                    << " J/kg (TRef " << TRef.value() << " K -> " << ouTd
                    << " K)" << nl
                    << "    Regenerate the case; do not edit arc_Hd_W by hand."
                    << exit(FatalError);
            }
        }

        arcPower_ = ouI*arcU_*arc_eta_ - arcHd_;

        if (arc_rb_ <= 0.0 || arcPower_ <= 0.0)
        {
            FatalErrorInFunction
                << "Ou arc: need arc_rb_m > 0 and I*U*eta - Hd > 0. Got rb="
                << arc_rb_ << " m, I*U*eta=" << ouI*arcU_*arc_eta_
                << " W, Hd=" << arcHd_ << " W" << exit(FatalError);
        }
        // arc_power_W is optional here. If present (tools/pool_stats_waam.py
        // reads it for E kept), it must agree with the computed power.
        if (arcDict.found("arc_power_W"))
        {
            const scalar given = readScalar(arcDict.lookup("arc_power_W"));
            if (mag(given - arcPower_) > 1e-3*arcPower_)
            {
                FatalErrorInFunction
                    << "Ou arc: arc_power_W " << given << " W disagrees with"
                    << " I*U*eta - Hd = " << arcPower_ << " W" << exit(FatalError);
            }
        }

        Info<< "Arc: Ou surface Gaussian (Ou 2018 Eq. 4 / Ou 2021 Eq. 6)" << nl
            << "     rb=" << arc_rb_*1e3 << "mm  [FREE PARAMETER -- unpublished,"
            << " calibrate against Ou 2018 Figs. 7-8]" << nl
            << "     I=" << ouI << " A  U=" << arcU_ << " V  eta=" << arc_eta_
            << "  travel=" << arcV_ << " m/s" << nl
            << (ouDrops
                ? "     Hd = rho*Vdot*[int poly_cp dT + L] (identity over the"
                  " injected droplets)"
                : "     Hd = 0: DROPLETS OFF, the whole I*U*eta is surface flux")
            << nl
            << "        = " << rho1.value() << " kg/m3 * " << ouVdot
            << " m3/s * " << ouHspec << " J/kg  (TRef " << TRef.value()
            << " K -> droplet_T_K " << ouTd << " K)  = " << arcHd_ << " W"
            << nl
            << "     power I*U*eta - Hd = " << arcPower_ << " W, domain "
            << arcSymWord << " -> target " << arcPower_*arcSym_ << " W" << nl
            << "     peak flux " << arcPower_/(2.0*M_PI*arc_rb_*arc_rb_)
            << " W/m2; radiation/convection NOT in Jh (TEqn.H applies them)"
            << nl
            << "     CSF weight max(-dalpha/dz, 0): projected area (Ou 2021"
            << " Eq. 5, A = top-surface area of the control volume)" << endl;
    }
}
else
{
    Info<< "Arc: none (no goldak_af_m or arc_rb_m in caseParameters)" << endl;
}

// ---------------------------------------------------------------- Edit 4
// Droplet deposition. Enabled by the PRESENCE of droplet_radius_m, the same
// convention the arc uses -- a case without these keys behaves exactly as it
// did before this patch existed.
const bool dropOn = arcDict.found("droplet_radius_m");

scalar dropR_ = 0.0, dropV_ = 0.0, dropT_ = 0.0, dropTinj_ = 0.0, dropGap_ = 0.0,
       dropVdot_ = 0.0, dropVdrop_ = 0.0, dropMass_ = 0.0, dropTau_ = 0.0,
       dropOwed_ = 0.0, dropImpactEnd_ = -1.0,
       dropXc_ = 0.0, dropYc_ = 0.0, dropZc_ = 0.0,
       dropPmdot_ = 0.0;   // FULL-domain mass rate, kg/s (pressure mode)
label dropNum_ = 0;
// Energy actually carried in by the droplets, this domain, since this solver
// started (not restart-persistent; diagnostic only). dropHinj_ is the new
// metal (argon fraction replaced at droplet_T_K), the quantity Hd accounts
// for. dropHclip_ is metal ALREADY THERE that a sphere overlapped and reset
// to droplet_T_K -- energy Hd does NOT account for; the standoff should keep
// it near zero, and the log says if it does not.
scalar dropHinj_ = 0.0, dropHclip_ = 0.0;
const scalar dropT0_ = runTime.value();
// Droplet momentum: 'impulse' (default) -- discrete body force over 2r/v,
// updateDropletSource.H. 'pressure' -- Ou 2021 Eq. 9 in momentum-flux form,
// time-averaged, updateDropletPressure.H. Exactly one is active.
bool dropPressure_ = false;
// droplet_mass (2026-12-13, user; setup doc sec. 23.22, Ou Erratum 19):
// 'discrete' (default) -- the spheres above, unchanged. 'timeAveraged' -- the
// wire volume is added continuously at the plate-connected free surface over
// the disc r <= droplet_mass_radius_m (Ou 2018 Eq. 10's W_d), ONLY into cells
// at or above the metal liquidus (Ou 2021 sec. 2.3: height change only in
// molten-pool cells). SCHEME C (user 2026-12-17, setup doc sec. 23.22.3): the
// new metal enters AT THE LIQUIDUS, carrying h(T_liq) = int_TRef^Tliq cp dT + L
// per unit mass; the cavity carries the rest, P_cav = H_d - mdot*h(T_liq).
// Because the new metal appears in a cell at that cell's T (>= T_liq after the
// gate), dropletMassSink removes the DIFFERENCE rho1*dV*[h(T_cell) - h(T_liq)]
// in the same cell (adiabatic mixing at T_liq; zero when T_cell = T_liq).
// It replaces the 2026-12-13 mass-at-T_a scheme, whose full sink placed cold
// metal (updateDropletMassTA.H).
bool dropTA_ = false;
scalar dropMassR_ = 0.0;
// droplet_mass none (2026-12-18, user, setup doc sec. 23.23, R4): NO wire
// volume enters the thermal domain at all -- no spheres, no time-averaged
// mass. The cavity cylinder carries ALL of H_d (Ou 2018 App. A, S_V = H_d,
// and Ou Erratum 19: that bookkeeping conserves energy only when no hot
// volume is added, which is exactly this mode). Ou 2018's flat thermal-solve
// surface (sec. 2.2). droplet_momentum none: no droplet momentum either
// (Ou 2018: P_d enters only the post-hoc surface fit, Eq. 6); allowed ONLY
// with droplet_mass none.
bool dropNone_ = false, dropMomNone_ = false;
// Cumulative, restart-persistent (dropletState): volume placed (m^3), metal
// enthalpy carried by it and the equal sink (J), argon enthalpy destroyed (J),
// volume placed into cells below the solidus / liquidus (m^3).
scalar dropTAvol_ = 0.0, dropTAh_ = 0.0, dropTAsink_ = 0.0, dropTAgas_ = 0.0,
       dropTAcrS_ = 0.0, dropTAcrL_ = 0.0;
// Scheme C (2026-12-17): h(T_liq) per kg (set below once cp is known), and the
// carry-over statistics, all restart-persistent: steps taken, steps that owed
// volume and placed NONE, steps that placed only part of what was due, the
// volume delivered LATE (placed beyond the step's own Vdot*dt, i.e. carried
// over from an earlier step), and the largest owed volume seen (m^3).
scalar dropHliq_ = 0.0;
scalar dropTAnStep_ = 0.0, dropTAnNone_ = 0.0, dropTAnPart_ = 0.0,
       dropTAlate_ = 0.0, dropTAowedMax_ = 0.0;

if (dropOn)
{
    dropR_    = readScalar(arcDict.lookup("droplet_radius_m"));
    dropV_    = readScalar(arcDict.lookup("droplet_v_impact_m_s"));
    dropT_    = readScalar(arcDict.lookup("droplet_T_K"));
    // Injection temperature (cavity option C, 2026-12-10). droplet_T_K stays
    // T_d: it DEFINES H_d and so the arc power (Ou block above). The spheres
    // may be placed cooler, at droplet_T_inject_K, with the difference
    // rho*Vdot*int_Tinj^Td cp dT released by the cavity source instead. A
    // SEPARATE key is the only form in which the arc_Hd_W / arc_power_W
    // guards still protect the arc power: regenerating a case with a lower
    // droplet_T_K would rewrite both check values and pass silently with the
    // wrong arc (docs/analysis/cavity-source-design.md secs. 6-7). Absent:
    // dropTinj_ == dropT_ exactly, bit-identical to before.
    dropTinj_ = arcDict.lookupOrDefault<scalar>("droplet_T_inject_K", dropT_);
    dropVdot_ = readScalar(arcDict.lookup("wire_volume_rate_m3_s"));
    dropGap_  = arcDict.lookupOrDefault<scalar>("droplet_standoff_m", 5e-4);

    // A half domain receives half the wire, exactly as it receives half the
    // arc. arcSym_ is already 0.5 or 1.0 from the block above.
    dropVdot_ *= arcSym_;

    dropVdrop_ = (4.0/3.0)*M_PI*dropR_*dropR_*dropR_*arcSym_;
    dropMass_  = dropVdrop_*rho1.value();

    {
        const word mode =
            arcDict.lookupOrDefault<word>("droplet_momentum", "impulse");
        if (mode == "pressure")      { dropPressure_ = true; }
        else if (mode == "none")     { dropMomNone_ = true; }
        else if (mode != "impulse")
        {
            FatalErrorInFunction
                << "droplet_momentum must be 'impulse', 'pressure' or 'none',"
                << " got '" << mode << "'" << exit(FatalError);
        }
    }
    dropPmdot_ = (dropVdot_/arcSym_)*rho1.value();

    {
        const word mm =
            arcDict.lookupOrDefault<word>("droplet_mass", "discrete");
        if (mm == "timeAveraged") { dropTA_ = true; }
        else if (mm == "none")    { dropNone_ = true; }
        else if (mm != "discrete")
        {
            FatalErrorInFunction
                << "droplet_mass must be 'discrete', 'timeAveraged' or 'none',"
                << " got '" << mm << "'" << exit(FatalError);
        }
    }
    if (dropMomNone_ && !dropNone_)
    {
        FatalErrorInFunction
            << "droplet_momentum none is allowed only with droplet_mass none:"
            << " metal that is added must also bring its momentum."
            << exit(FatalError);
    }
    if (dropNone_)
    {
        if (!dropPressure_ && !dropMomNone_)
        {
            FatalErrorInFunction
                << "droplet_mass none needs droplet_momentum pressure or none:"
                << " the impulse force acts on discrete spheres, and there are"
                << " none." << exit(FatalError);
        }
        if
        (
            arcDict.found("droplet_T_inject_K")
         || arcDict.found("droplet_mass_radius_m")
        )
        {
            FatalErrorInFunction
                << "droplet_T_inject_K / droplet_mass_radius_m are refused with"
                << " droplet_mass none: no metal is added, and the cavity"
                << " carries all of H_d." << exit(FatalError);
        }
    }
    if (dropTA_)
    {
        if (!dropPressure_)
        {
            FatalErrorInFunction
                << "droplet_mass timeAveraged needs droplet_momentum pressure:"
                << " the impulse force acts on discrete spheres, and there are"
                << " none." << exit(FatalError);
        }
        if (arcDict.found("droplet_T_inject_K"))
        {
            FatalErrorInFunction
                << "droplet_T_inject_K is refused with droplet_mass"
                << " timeAveraged: there are no spheres to inject, and the"
                << " cavity carries all of H_d (Ou Erratum 19)."
                << exit(FatalError);
        }
        dropMassR_ = arcDict.get<scalar>("droplet_mass_radius_m");
        if (dropMassR_ <= 0.0)
        {
            FatalErrorInFunction << "droplet_mass_radius_m must be > 0"
                << exit(FatalError);
        }
    }

    // Impact duration: the time to pass one diameter at the impact speed.
    dropTau_ = (dropV_ > SMALL) ? 2.0*dropR_/dropV_ : 0.0;

    Info<< "Droplet: spheres, Zhao Eq. 30" << nl
        << "     r=" << dropR_*1e3 << "mm  v_impact=" << dropV_ << " m/s"
        << "  T=" << dropT_ << " K" << nl
        << "     volume rate " << dropVdot_ << " m3/s"
        << "  -> " << dropVdot_*rho1.value()*1e3 << " g/s"
        << "  -> " << dropVdot_/dropVdrop_ << " Hz" << nl
        << "     droplet " << dropVdrop_*1e9 << " mm^3, "
        << dropMass_*1e6 << " mg"
        << "  impact " << dropTau_*1e3 << " ms"
        << "  duty " << 100.0*dropTau_*dropVdot_/dropVdrop_ << "%" << nl
        // TWO forces, because quoting one invites the wrong comparison. The
        // time-averaged m_dot*v is what balances against gravity and the
        // Lorentz force; the peak is what acts during the 7.4% of the time a
        // droplet is actually landing, and it is 13.6x larger.
        << "     force  peak " << dropMass_*dropV_/dropTau_ << " N"
        << "   time-averaged " << dropVdot_*rho1.value()*dropV_ << " N" << nl
        << "     standoff " << dropGap_*1e3 << " mm above the free surface"
        << endl;
    if (dropTinj_ != dropT_)
    {
        Info<< "     droplet_T_K " << dropT_ << " K DEFINES Hd and the arc power;"
            << " spheres are INJECTED at droplet_T_inject_K " << dropTinj_
            << " K" << endl;
    }
    if (dropNone_)
    {
        Info<< "     MASS: NONE (droplet_mass none): no wire volume enters the"
            << " thermal domain; no spheres, no time-averaged mass. The cavity"
            << " carries ALL of H_d (Ou 2018 App. A, Erratum 19)" << endl;
    }
    if (dropTA_)
    {
        Info<< "     MASS: TIME-AVERAGED (droplet_mass timeAveraged), "
            << dropVdot_*1e9 << " mm^3/s over the disc r <= "
            << dropMassR_*1e3 << " mm at the plate-connected free surface,"
            << " ONLY into cells at T >= T_liquidus (pool gate); SCHEME C:"
            << " enters AT THE LIQUIDUS (sink = rho1*dV*[h(T_cell) -"
            << " h(T_liq)]/dt); backlog drains at <= Vdot; NO spheres" << endl;
    }
    if (dropPressure_)
    {
        Info<< "     momentum: PRESSURE, Ou 2021 Eq. 9 in momentum-flux form,"
            << " m_dot*v/(pi r^2) = "
            << dropPmdot_*dropV_/(M_PI*dropR_*dropR_) << " Pa over the disc"
            << " (printed form lacks the droplet volume); impulse OFF" << endl;
    }
    else if (dropMomNone_)
    {
        Info<< "     momentum: NONE (droplet_momentum none; Ou 2018 has P_d"
            << " only in its post-hoc surface fit, Eq. 6)" << endl;
    }
    else
    {
        Info<< "     momentum: IMPULSE body force over 2r/v (discrete)" << endl;
    }
}
else
{
    Info<< "Droplet: none (no droplet_radius_m in caseParameters)" << endl;
}

// --- Droplet state across restarts (WAAM-MHD thesis) -----------------------
// The scalars above are plain C++ and do not survive a restart. Resuming the
// M1-mushy run at t = 1.16 s discarded 4.63 mm^3 (0.82 of a droplet) from
// dropOwed_, starved the pool for 0.04 s, collapsed it by 37%, and ruined
// ~4 mm of bead. See patch_droplet_restart.py for the measurements.
//
// READ_IF_PRESENT: a case with no <time>/uniform/dropletState gets exactly the
// defaults above, so a run from t = 0 is bit-identical. Gate A and Gate B
// check that.
//
// Only the three ACCUMULATED values are stored. Everything else -- dropR_,
// dropV_, dropT_, dropVdot_, dropVdrop_, dropMass_, dropTau_, dropGap_ -- is
// re-read from caseParameters at startup and is identical on a restart.
// Persisting a value that is also read from a dictionary is how the two drift
// apart later.
IOdictionary dropletState
(
    IOobject
    (
        "dropletState",
        runTime.timeName(),
        "uniform",
        runTime,
        IOobject::READ_IF_PRESENT,
        IOobject::AUTO_WRITE
    )
);

if (dropOn)
{
    const scalar owedPrev = dropOwed_;
    dropOwed_      = dropletState.lookupOrDefault<scalar>("dropOwed", dropOwed_);
    dropImpactEnd_ = dropletState.lookupOrDefault<scalar>
                     ("dropImpactEnd", dropImpactEnd_);
    dropNum_       = dropletState.lookupOrDefault<label>("dropNum", dropNum_);

    if (dropletState.found("dropOwed"))
    {
        Info<< "Droplet state: restored from "
            << runTime.timeName() << "/uniform/dropletState" << nl
            << "     dropOwed " << dropOwed_*1e9 << " mm^3 ("
            << dropOwed_/max(dropVdrop_, VSMALL) << " droplet)"
            << "   dropNum " << dropNum_ << endl;
    }
    else if (owedPrev == 0.0)
    {
        Info<< "Droplet state: fresh start (no uniform/dropletState)" << endl;
    }
    if (dropTA_)
    {
        dropTAvol_  = dropletState.lookupOrDefault<scalar>("taVolume", 0.0);
        dropTAh_    = dropletState.lookupOrDefault<scalar>("taCarried", 0.0);
        dropTAsink_ = dropletState.lookupOrDefault<scalar>("taSink", 0.0);
        dropTAgas_  = dropletState.lookupOrDefault<scalar>("taGas", 0.0);
        dropTAcrS_  = dropletState.lookupOrDefault<scalar>("taCrustSol", 0.0);
        dropTAcrL_  = dropletState.lookupOrDefault<scalar>("taCrustLiq", 0.0);
        dropTAnStep_   = dropletState.lookupOrDefault<scalar>("taSteps", 0.0);
        dropTAnNone_   = dropletState.lookupOrDefault<scalar>("taStepsNone", 0.0);
        dropTAnPart_   = dropletState.lookupOrDefault<scalar>("taStepsPart", 0.0);
        dropTAlate_    = dropletState.lookupOrDefault<scalar>("taLate", 0.0);
        dropTAowedMax_ = dropletState.lookupOrDefault<scalar>("taOwedMax", 0.0);
        Info<< "Droplet mass TA state: placed " << dropTAvol_*1e9
            << " mm^3, carried " << dropTAh_ << " J, sink " << dropTAsink_
            << " J, owed " << dropOwed_*1e9 << " mm^3"
            << (dropletState.found("taVolume") ? " (restored)" : " (fresh)")
            << endl;
    }
}


// Momentum source, added to UEqn beside Marangoni and JcrossB. zeroGradient
// boundaries and not the default 'calculated', which Edit 8 established are
// initialised to zero and never evaluated.
volVectorField dropletForce
(
    IOobject
    (
        "dropletForce",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedVector("zero", dimForce/dimVolume, Zero),
    zeroGradientFvPatchVectorField::typeName
);


volScalarField arcSource
(
    IOobject
    (
        "arcSource",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedScalar("zero", dimPower/dimVolume, 0.0)
);


// ---------------------------------------------------------------- cavity
// K&B 1995 / Ou 2018 App. A cylindrical cavity heat source S_V, option C
// (docs/analysis/cavity-source-design.md; user, 2026-12-10). A cylinder of
// radius cavity_radius_m and height cavity_height_m (both default a = 2 r_d,
// K&B's drop DIAMETER: s >> h at globular frequencies, so h_e = a, Errata
// 14) on the arc axis, its depth measured column by column from the top of
// the PLATE-CONNECTED metal (scanned upward from the substrate bottom, so
// droplets in flight and spatter are excluded). It releases
//     P_cav = rho * Vdot * int_{droplet_T_inject_K}^{droplet_T_K} cp dT
// exactly the enthalpy the spheres no longer carry, so the budget is
//     I*U*eta = P_arc + rho*Vdot*h(T_inject) + P_cav   (to the last digit).
// Off unless cavity_source is true; then a no-op field, never written.
const bool cavOn = arcDict.lookupOrDefault<Switch>("cavity_source", false);
scalar cavR_ = 0.0, cavH_ = 0.0, cavP_ = 0.0, cavE_ = 0.0, cavLost_ = 0.0;
// cavity_anchor_z_m (optional; 2026-12-11, user: run cavC-pinned): pin the
// slab top to this z for EVERY column (z_anchor - h <= z <= z_anchor) instead
// of the local plate-connected free surface. z = 0 is the flat-plate geometry
// Ou/K&B assume. Absent: the surface-tracking slab, code path unchanged.
bool cavPin_ = false;
scalar cavPinZ_ = 0.0;
if (arcDict.found("cavity_anchor_z_m"))
{
    if (!cavOn)
    {
        FatalErrorInFunction << "cavity_anchor_z_m is set but cavity_source"
            << " is not true: the key would do nothing." << exit(FatalError);
    }
    cavPin_ = true;
    cavPinZ_ = arcDict.get<scalar>("cavity_anchor_z_m");
}
// droplet_cavity_anchor pinned | tracking (2026-12-13, user, sec. 23.22).
// pinned: z_s = cavity_anchor_z_m (default 0, the plate top) in every column;
// tracking: the local plate-connected free surface (cavity_anchor_z_m refused).
// Absent: cavity_anchor_z_m alone decides, as before.
if (arcDict.found("droplet_cavity_anchor"))
{
    if (!cavOn)
    {
        FatalErrorInFunction << "droplet_cavity_anchor is set but"
            << " cavity_source is not true" << exit(FatalError);
    }
    const word an = arcDict.get<word>("droplet_cavity_anchor");
    if (an == "pinned")
    {
        cavPin_ = true;
        cavPinZ_ = arcDict.lookupOrDefault<scalar>("cavity_anchor_z_m", 0.0);
    }
    else if (an == "tracking")
    {
        if (arcDict.found("cavity_anchor_z_m"))
        {
            FatalErrorInFunction << "droplet_cavity_anchor tracking with"
                << " cavity_anchor_z_m set: contradictory" << exit(FatalError);
        }
        cavPin_ = false;
    }
    else
    {
        FatalErrorInFunction << "droplet_cavity_anchor must be 'pinned' or"
            << " 'tracking', got '" << an << "'" << exit(FatalError);
    }
}
if
(
    (dropTA_ || dropNone_)
 && (!cavOn || !arcDict.found("droplet_cavity_anchor"))
)
{
    FatalErrorInFunction << "droplet_mass timeAveraged/none needs cavity_source true"
        << " AND an explicit droplet_cavity_anchor (pinned | tracking): the"
        << " cavity carries all of H_d, and its anchor is never defaulted."
        << exit(FatalError);
}
const scalar cavT0_ = runTime.value();
List<labelList> cavCols_;
scalarField cavColX_, cavColY_, cavColDx_, cavColDy_;
scalarField cavZmin_(mesh.nCells(), 0.0), cavZmax_(mesh.nCells(), 0.0);

if (dropOn && dropTinj_ != dropT_)
{
    if (dropTinj_ > dropT_ || dropTinj_ < Tliquidus1.value())
    {
        FatalErrorInFunction
            << "droplet_T_inject_K " << dropTinj_ << " K must lie between the"
            << " liquidus " << Tliquidus1.value() << " K and droplet_T_K "
            << dropT_ << " K (the spheres are placed fully liquid)."
            << exit(FatalError);
    }
    if
    (
        !cavOn
     && !arcDict.lookupOrDefault<Switch>
         ("droplet_T_inject_unbalanced_test", false)
    )
    {
        FatalErrorInFunction
            << "droplet_T_inject_K " << dropTinj_ << " K < droplet_T_K "
            << dropT_ << " K without cavity_source: rho*Vdot*int cp dT "
            << "between them would vanish from the energy budget (the arc"
            << " still gives up all of Hd). Set cavity_source true." << nl
            << "    (droplet_T_inject_unbalanced_test true allows it, for the"
            << " injection-temperature stage test ONLY.)" << exit(FatalError);
    }
    if (!cavOn)
    {
        Info<< "Droplet: WARNING droplet_T_inject_unbalanced_test -- the "
            << "budget is SHORT by "
            << rho1.value()*(dropVdot_/arcSym_)
              *cpMetalIntegral(dropTinj_, dropT_)
            << " W. A test configuration, never a result." << endl;
    }
}

if (cavOn)
{
    if (!dropOn || !arcOu)
    {
        FatalErrorInFunction
            << "cavity_source needs the Ou arc (arc_rb_m) and droplets"
            << " (droplet_radius_m): P_cav is derived from the droplet"
            << " enthalpy identity." << exit(FatalError);
    }
    cavR_ = arcDict.lookupOrDefault<scalar>("cavity_radius_m", 2.0*dropR_);
    cavH_ = arcDict.lookupOrDefault<scalar>("cavity_height_m", 2.0*dropR_);
    if (dropTA_)
    {
        // SCHEME C (user 2026-12-17, sec. 23.22.3): the new metal enters at
        // the liquidus carrying mdot*h(T_liq); the cylinder carries the rest.
        // h(T_liq) from the case's own cp and L (the same cpMetalIntegral as
        // H_d), never a typed number. Replaces cavP_ = arcHd_ (mass at T_a),
        // which copied Ou's S_V = H_d bookkeeping into a code that DOES add
        // mass and so had to create that mass cold (Ou Erratum 19).
        const scalar Tliq =
            readScalar(transportPropertiesMetal.lookup("Tliquidus"));
        dropHliq_ = cpMetalIntegral(TRef.value(), Tliq)
                  + LatentHeat1.value();                     // J/kg
        const scalar Pliq = rho1.value()*(dropVdot_/arcSym_)*dropHliq_;
        cavP_ = arcHd_ - Pliq;                               // full domain, W
        Info<< "Scheme C: h(T_liq = " << Tliq << " K) = " << dropHliq_
            << " J/kg (int_" << TRef.value() << "^" << Tliq << " cp dT "
            << cpMetalIntegral(TRef.value(), Tliq) << " + L "
            << LatentHeat1.value() << "); mass at the liquidus "
            << Pliq << " W; cylinder H_d - that = " << arcHd_ << " - "
            << Pliq << " = " << cavP_ << " W" << endl;
        if (cavP_ <= 0.0)
        {
            FatalErrorInFunction << "scheme C: cylinder power " << cavP_
                << " W <= 0 (H_d " << arcHd_ << " W < mdot*h(T_liq) "
                << Pliq << " W)" << exit(FatalError);
        }
    }
    else if (dropNone_)
    {
        // droplet_mass none (sec. 23.23): Ou's own S_V = H_d. No metal is
        // added, so nothing else carries any of it.
        cavP_ = arcHd_;                                      // full domain, W
        Info<< "droplet_mass none: cylinder = H_d = " << cavP_
            << " W (no mass path)" << endl;
    }
    else
    {
    cavP_ = rho1.value()*(dropVdot_/arcSym_)
           *cpMetalIntegral(dropTinj_, dropT_);              // full domain, W
    }
    if (cavR_ <= 0.0 || cavH_ <= 0.0)
    {
        FatalErrorInFunction << "cavity_radius_m and cavity_height_m must be"
            << " > 0" << exit(FatalError);
    }

    // Column map, built once. A column = all cells sharing the (x, y) of their
    // centre (rounded to 0.1 um), sorted by z. Requires every column to be
    // whole on one processor: x-only decomposition (simple (N 1 1)) does
    // that; anything else is refused, because the surface scan would
    // otherwise need cross-processor communication.
    const vectorField& Cc0 = mesh.C().primitiveField();
    const pointField& pts = mesh.points();
    const labelListList& cPts = mesh.cellPoints();
    HashTable<label, word> colIndex;
    DynamicList<scalar> cx, cy, cdx, cdy;
    labelList cellCol(mesh.nCells(), -1);
    forAll(Cc0, celli)
    {
        scalar xmn = GREAT, xmx = -GREAT, ymn = GREAT, ymx = -GREAT,
               zmn = GREAT, zmx = -GREAT;
        forAll(cPts[celli], pi)
        {
            const point& pp = pts[cPts[celli][pi]];
            xmn = min(xmn, pp.x()); xmx = max(xmx, pp.x());
            ymn = min(ymn, pp.y()); ymx = max(ymx, pp.y());
            zmn = min(zmn, pp.z()); zmx = max(zmx, pp.z());
        }
        cavZmin_[celli] = zmn;
        cavZmax_[celli] = zmx;
        const word key
        (
            Foam::name(label(std::floor(Cc0[celli].x()*1e7 + 0.5))) + "_"
          + Foam::name(label(std::floor(Cc0[celli].y()*1e7 + 0.5)))
        );
        label k = -1;
        if (colIndex.found(key))
        {
            k = colIndex[key];
        }
        else
        {
            k = cx.size();
            colIndex.insert(key, k);
            cx.append(0.5*(xmn + xmx)); cy.append(0.5*(ymn + ymx));
            cdx.append(xmx - xmn);      cdy.append(ymx - ymn);
        }
        cellCol[celli] = k;
    }
    cavColX_ = cx; cavColY_ = cy; cavColDx_ = cdx; cavColDy_ = cdy;
    labelList nPer(cx.size(), 0);
    forAll(cellCol, celli) { nPer[cellCol[celli]]++; }
    cavCols_.setSize(cx.size());
    forAll(cavCols_, k) { cavCols_[k].setSize(nPer[k]); nPer[k] = 0; }
    forAll(cellCol, celli)
    {
        const label k = cellCol[celli];
        cavCols_[k][nPer[k]++] = celli;
    }
    label nMin = labelMax, nMax = 0;
    forAll(cavCols_, k)
    {
        scalarList zs(cavCols_[k].size());
        forAll(zs, i) { zs[i] = Cc0[cavCols_[k][i]].z(); }
        const labelList ord(sortedOrder(zs));
        labelList sorted(ord.size());
        forAll(ord, i) { sorted[i] = cavCols_[k][ord[i]]; }
        cavCols_[k].transfer(sorted);
        nMin = min(nMin, cavCols_[k].size());
        nMax = max(nMax, cavCols_[k].size());
    }
    reduce(nMin, minOp<label>());
    reduce(nMax, maxOp<label>());
    if (nMin != nMax)
    {
        FatalErrorInFunction
            << "cavity_source: columns hold " << nMin << " to " << nMax
            << " cells. A column is split across processors (or the mesh is"
            << " not a structured stack): decompose x-only, method simple,"
            << " n (N 1 1)." << exit(FatalError);
    }

    const scalar Vcyl = M_PI*cavR_*cavR_*cavH_;
    Info<< "Cavity: K&B/Ou S_V cylinder (option C), r " << cavR_*1e3
        << " mm, h " << cavH_*1e3 << " mm, V " << Vcyl*1e9 << " mm^3" << nl
        << "     P_cav = "
        << (dropTA_ ? "H_d - mdot*h(T_liq) (scheme C)"
            : dropNone_ ? "H_d (droplet_mass none: all of it, no mass)"
            : "rho*Vdot*int cp dT (droplet_T_inject_K -> droplet_T_K)")
        << " = " << cavP_ << " W  (S_V " << cavP_/Vcyl << " W/m^3)" << nl
        << "     budget: I*U*eta " << arcPower_ + arcHd_ << " = arc "
        << arcPower_ << " + "
        << (dropTA_ ? "time-averaged mass (enters at T_liq) "
            : dropNone_ ? "mass (none added) " : "spheres ")
        << (dropNone_ ? 0.0
          : dropTA_ ? rho1.value()*(dropVdot_/arcSym_)*dropHliq_
          : rho1.value()*(dropVdot_/arcSym_)
          *(cpMetalIntegral(TRef.value(), dropTinj_) + LatentHeat1.value()))
        << " + cavity " << cavP_ << " W" << nl
        << "     " << cavCols_.size() << " columns of " << nMax
        << " cells on this processor" << endl;
    if (cavPin_)
    {
        Info<< "     slab PINNED: " << cavPinZ_ - cavH_ << " <= z <= "
            << cavPinZ_ << " m in every column (cavity_anchor_z_m), not the"
            << " local free surface" << endl;
    }
    else
    {
        Info<< "     slab tracks the local plate-connected free surface"
            << " (z_s - h <= z <= z_s)" << endl;
    }
}

volScalarField cavitySource
(
    IOobject
    (
        "cavitySource",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        cavOn ? IOobject::AUTO_WRITE : IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("zero", dimPower/dimVolume, 0.0)
);

// Time-averaged droplet mass, scheme C: the sink -rho1*dV*[h(T_cell) -
// h(T_liq)]/(V dt) that makes the new metal enter at the liquidus
// (updateDropletMassTA.H). Zero, and
// never written, in discrete mode; adding an exact zero to TEqn's source sum
// leaves it bit-identical.
volScalarField dropletMassSink
(
    IOobject
    (
        "dropletMassSink",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        dropTA_ ? IOobject::AUTO_WRITE : IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("zero", dimPower/dimVolume, 0.0)
);


// The METAL's own solidus/liquidus, as scalars. NOT the TSolidus/TLiquidus
// volScalarFields declared further down -- those are blended between metal and
// gas by alpha1, and they do not exist yet at the point updateKappaCp.H is
// first included (line 282, before their declarations at 285 and 299).
const scalar TsolidusMetal(readScalar(transportPropertiesMetal.lookup("Tsolidus")));
const scalar TliquidusMetal(readScalar(transportPropertiesMetal.lookup("Tliquidus")));
const bool twoBranchKappa = transportPropertiesMetal.found("poly_kappa_solid");
Info<< "Metal kappa: "
    << (transportPropertiesMetal.found("poly_kappa_solid")
        ? "two-branch (solid/liquid blended by liquid fraction)"
        : "single poly_kappa (legacy)")
    << endl;


// polycp_m (metal) is defined with the two-branch cp block near the top.
const Polynomial<8> polycp_g(transportPropertiesGas.lookup("poly_cp"));

volScalarField cp
(
    IOobject
    (
        "cp",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE//change to no write when working
    ),
    mesh,
    dimensionedScalar("cp", dimensionSet(0, 2, -2, -1, 0), 0.0),
    zeroGradientFvPatchScalarField::typeName
);

volScalarField kappa
(
    IOobject
    (
        "kappa",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE//change to no write when working
    ),
    mesh,
    dimensionedScalar("kappa",dimensionSet(1, 1, -3, -1, 0),0.0),
    zeroGradientFvPatchScalarField::typeName
);

#include "updateKappaCp.H"


volScalarField TSolidus
(
    IOobject
    (
        "TSolidus",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    Tsolidus1      // the metal's, everywhere (2026-12-10; updateProps.H)
);


volScalarField TLiquidus
(
    IOobject
    (
        "TLiquidus",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    Tliquidus1
);

volScalarField DC
(
    IOobject
    (
        "DC",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("DC", dimensionSet(1,-3,-1,0,0), 1.0e14)
);

volScalarField metalaverage
(
    IOobject
    (
        "metalaverage",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    fvc::average(alpha1)
);

volScalarField epsilon1
(
    IOobject
    (
        "epsilon1",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::AUTO_WRITE
    ),
    max(min((T - TSolidus)/(TLiquidus - TSolidus), 1.0), 0.0)
);

volVectorField n_filtered
(
    IOobject
    (
        "n_filtered",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedVector("n_filtered", dimless, vector::zero)//,
    // zeroGradientFvPatchVectorField::typeName
);

volScalarField epsilon1mask
(
    IOobject
    (
        "epsilon1mask",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("epsilon1mask",dimless,0.0)
);

volScalarField epsilon1mask2
(
    IOobject
    (
        "epsilon1mask2",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("epsilon1mask2", dimless, 0.0)
);

volVectorField gradT
(
    IOobject
    (
        "gradT",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedVector("gradT", dimensionSet(0, -1, 0, 1, 0), vector::zero)
);

volScalarField LatentHeat
(
    IOobject
    (
        "LatentHeat",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    alpha1*LatentHeat1 + (1.0 - alpha1)*LatentHeat2
);

volScalarField TRHS
(
    IOobject
    (
        "TRHS",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("TRHS", dimensionSet(1, -1, -3, 0, 0), 0.0)
);

volScalarField Tcorr
(
    IOobject
    (
        "Tcorr",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("Tcorr", dimensionSet(0, 0, 0, 1, 0), 0.0)
);

volScalarField beta
(
    IOobject
    (
        "beta",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    alpha1*beta1 + (1.0-alpha1)*beta2
);

volScalarField rhok
(
    IOobject
    (
        "rhok",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("rhok", dimless, 0.0)
);

volScalarField Num_divU
(
    IOobject
    (
        "Num_divU",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("Num_divU", dimensionSet(0,0,-1,0,0), 0.0)
);

volVectorField Marangoni
(
    IOobject
    (
        "Marangoni",
        runTime.timeName(),
        mesh,
        IOobject::READ_IF_PRESENT,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedVector("Marangoni", dimensionSet(1, -2, -2, 0, 0), vector::zero)
);

// --- Arc electromagnetic body force (WAAM-MHD thesis) ----------------------
// Zhao Eqs. 22-24 in their DERIVED form -- the printed radial and axial
// expressions are transposed and Eq. 23 carries a spurious factor 2. See
// patch_lorentz.py. OFF unless arc_lorentz is true, so every existing case is
// bit-identical; that is what Gate A and Gate B check.
//
// arc_lorentz      true;        // enable
// sigma_j_m        0.002;       // Zhao Table 4, "distribution radius of current"
// substrate_L_m    0.004;       // plate thickness. Zhao S2 says 4 mm and his
//                               // figures show 4 mm; S3's "5 mm" is a typo.
// B_applied_T      (0 0 0);     // Phase 3: external field, crossed with the
//                               // SAME arc current
const bool lorentzOn =
    arcDict.lookupOrDefault<Switch>("arc_lorentz", false);

scalar lorentzI_ = 0.0, lorentzSj_ = 1.0, lorentzL_ = 1.0;
vector lorentzBext_ = vector::zero;
bool   lorentzReported_ = false;

if (lorentzOn)
{
    lorentzI_  = readScalar(arcDict.lookup("arc_current_A"));
    lorentzSj_ = readScalar(arcDict.lookup("sigma_j_m"));
    lorentzL_  = readScalar(arcDict.lookup("substrate_L_m"));
    lorentzBext_ = arcDict.lookupOrDefault<vector>("B_applied_T", vector::zero);
}

// --- Phase 3 welding current (user 2026-12-21) -----------------------------
// All default OFF, so every existing case is bit-identical.
//
// arc_current_solve  true;   The welding current is SOLVED, not prescribed:
//        div(sigma grad phiE) = -S,   J = -sigma grad phiE   (face flux, reconstructed)
//   sigma = sigma_gas + (sigma_metal - sigma_gas)*alpha (Elec_conductivity of each phase),
//   faces HARMONIC (linear in resistivity), so current does not leak into argon.
//   S: the arc current I, Gaussian exp(-r^2/sj^2) over x-y columns (sj = sigma_j_m), each
//   column's share injected into its topmost cell that is joined to the plate by
//   contiguous metal (alpha >= 0.5 walking up from below the plate top): airborne droplets
//   and spatter receive none, and J in them is the (tiny) conduction through argon.
//   Normalised so the injected total is exactly I. Ground: fixedValue 0 on
//   arc_ground_patch (default substrateBottom); every other patch zero flux.
//   Self-field: analytic azimuthal B = -(mu0 I/2 pi r)(1-E) g(z), g = 1 above the plate
//   top, 1 - d/L in the plate (Zhao's slab), 0 below. APPROXIMATE (the enclosed-current
//   form); the APPLIED field B_applied_T is exact and is what Phase 3 varies.
//   Needs a tensor mesh (x-levels x y-levels x z-levels) above z0 - arc_scan_depth_m.
// arc_joule  true;  Joule heating |J|^2/sigma in TEqn (sigma of the cell when solved,
//   of the metal when analytic).
// arc_lorentz_bodyforce true;  arcLorentz enters UEqn as a BODY force. Without it the
//   force is multiplied by damper = 2 rho/(rho1 + rho2), the CSF interface weight, which
//   is ~2.0 in metal: the force was DOUBLED in every earlier run.
const bool arcCurrentSolve =
    lorentzOn && arcDict.lookupOrDefault<Switch>("arc_current_solve", false);
if (lorentzOn && arcDict.found("arc_current_deposit"))
{
    FatalErrorInFunction
        << "arc_current_deposit was withdrawn (prescribed axial deposit current: an axial "
        << "field gives zero force on it). Use arc_current_solve true."
        << exit(FatalError);
}
const bool arcJouleOn =
    lorentzOn && arcDict.lookupOrDefault<Switch>("arc_joule", false);
const bool lorentzBodyForce =
    arcDict.lookupOrDefault<Switch>("arc_lorentz_bodyforce", false);
const word arcGroundPatch =
    arcDict.lookupOrDefault<word>("arc_ground_patch", "substrateBottom");
const scalar arcScanDepth =
    arcDict.lookupOrDefault<scalar>("arc_scan_depth_m", 2.0e-3);
scalar arcSigmaM_ = 1.0, arcSigmaG_ = 1.0;
if (arcJouleOn || arcCurrentSolve)
{
    arcSigmaM_ = readScalar(transportPropertiesMetal.lookup("Elec_conductivity"));
    arcSigmaG_ = readScalar(transportPropertiesGas.lookup("Elec_conductivity"));
}

// Column slots for the injection walk: cells with centre above z0 - arcScanDepth form a
// tensor grid; slot g = (ix*ny + iy)*nz + iz. One global sum of alpha per step gives every
// processor every column (decomposition-independent).
labelList injCell, injSlot, injLevel;
label injNcol = 0, injNz = 0, injLevelZ0 = 0;   // first level above z0
scalarList injColArea;                            // per local cell: its column's x-y area
if (arcCurrentSolve)
{
    const vectorField& Cc = mesh.C().primitiveField();
    const scalarField& Vc = mesh.V().field();
    const scalar zLow = arc_z0_ - arcScanDepth;
    DynamicList<label> lx, ly, lz, lc;
    forAll(Cc, celli)
    {
        if (Cc[celli].z() <= zLow) continue;
        lc.append(celli);
        lx.append(label(std::lround(Cc[celli].x()*1e7)));
        ly.append(label(std::lround(Cc[celli].y()*1e7)));
        lz.append(label(std::lround(Cc[celli].z()*1e7)));
    }
    auto levels = [](const DynamicList<label>& v)
    {
        labelList u(v);
        Foam::sort(u);
        u = labelList(SubList<label>(u, std::unique(u.begin(), u.end()) - u.begin()));
        Pstream::combineReduce(u, ListOps::uniqueEqOp<label>());
        Foam::sort(u);
        return u;
    };
    const labelList gx(levels(lx)), gy(levels(ly)), gz(levels(lz));
    injNcol = gx.size()*gy.size();
    injNz = gz.size();
    label nGlob = lc.size();
    reduce(nGlob, sumOp<label>());
    if (nGlob != injNcol*injNz)
    {
        FatalErrorInFunction
            << "arc_current_solve: the mesh above z0 - arc_scan_depth_m is not a tensor grid ("
            << nGlob << " cells, " << gx.size() << " x " << gy.size() << " x "
            << gz.size() << " levels)." << exit(FatalError);
    }
    injLevelZ0 = injNz;
    forAll(gz, k) { if (gz[k]*1e-7 > arc_z0_) { injLevelZ0 = k; break; } }
    injCell = lc;
    injSlot.setSize(lc.size());
    injLevel.setSize(lc.size());
    injColArea.setSize(lc.size());
    forAll(lc, n)
    {
        const label ix = findSortedIndex(gx, lx[n]);
        const label iy = findSortedIndex(gy, ly[n]);
        const label iz = findSortedIndex(gz, lz[n]);
        injSlot[n] = (ix*gy.size() + iy)*injNz + iz;
        injLevel[n] = iz;
        // column area from the cell's x-y extent (cell bounding box)
        const boundBox bb(mesh.points(), mesh.cellPoints()[lc[n]], false);
        injColArea[n] = bb.span().x()*bb.span().y();
        (void)Vc;
    }
    if (mesh.boundaryMesh().findPatchID(arcGroundPatch) < 0)
    {
        FatalErrorInFunction
            << "arc_ground_patch " << arcGroundPatch << " is not a patch of this mesh."
            << exit(FatalError);
    }
    Info<< "Phase 3: arc current SOLVED (potential), ground '" << arcGroundPatch
        << "', sigma metal " << arcSigmaM_ << " gas " << arcSigmaG_ << " S/m; injection walk "
        << injNcol << " columns x " << injNz << " levels (" << injLevelZ0
        << " below z0)" << endl;
}
Info<< "Phase 3: arc_joule " << (arcJouleOn ? "on" : "off")
    << "; arc_lorentz_bodyforce " << (lorentzBodyForce ? "on (no damper)" : "off (x damper, legacy)")
    << "; B_applied_T " << lorentzBext_ << endl;

// electric potential: ground fixedValue 0, constraint patches keep their type, others zero flux
wordList phiETypes(mesh.boundary().size(), zeroGradientFvPatchScalarField::typeName);
forAll(mesh.boundary(), pi)
{
    const word& pt = mesh.boundaryMesh()[pi].type();
    if (polyPatch::constraintType(pt)) { phiETypes[pi] = pt; }
    else if (mesh.boundaryMesh()[pi].name() == arcGroundPatch)
    {
        phiETypes[pi] = fixedValueFvPatchScalarField::typeName;
    }
}
volScalarField phiE
(
    IOobject("phiE", runTime.timeName(), mesh, IOobject::NO_READ,
             arcCurrentSolve ? IOobject::AUTO_WRITE : IOobject::NO_WRITE),
    mesh,
    dimensionedScalar("zero", dimensionSet(1, 2, -3, 0, 0, -1, 0), Zero),
    phiETypes
);
volScalarField sigmaE
(
    IOobject("sigmaE", runTime.timeName(), mesh, IOobject::NO_READ, IOobject::NO_WRITE),
    mesh,
    dimensionedScalar("sigmaE", dimensionSet(-1, -3, 3, 0, 0, 2, 0), arcSigmaG_),
    zeroGradientFvPatchScalarField::typeName
);
volScalarField arcCurrentSrc
(
    IOobject("arcCurrentSrc", runTime.timeName(), mesh, IOobject::NO_READ,
             arcCurrentSolve ? IOobject::AUTO_WRITE : IOobject::NO_WRITE),
    mesh,
    dimensionedScalar("zero", dimensionSet(0, -3, 0, 0, 0, 1, 0), Zero),
    zeroGradientFvPatchScalarField::typeName
);

volScalarField arcJoule
(
    IOobject("arcJoule", runTime.timeName(), mesh,
             IOobject::NO_READ, IOobject::AUTO_WRITE),
    mesh,
    dimensionedScalar("zero", dimensionSet(1, -1, -3, 0, 0, 0, 0), Zero),
    zeroGradientFvPatchScalarField::typeName
);

volVectorField Jarc
(
    IOobject("Jarc", runTime.timeName(), mesh,
             IOobject::NO_READ, IOobject::AUTO_WRITE),
    mesh,
    dimensionedVector("zero", dimensionSet(0, -2, 0, 0, 0, 1, 0), Zero),
    zeroGradientFvPatchVectorField::typeName
);

volVectorField Bself
(
    IOobject("Bself", runTime.timeName(), mesh,
             IOobject::NO_READ, IOobject::AUTO_WRITE),
    mesh,
    dimensionedVector("zero", dimensionSet(1, 0, -2, 0, 0, -1, 0), Zero),
    zeroGradientFvPatchVectorField::typeName
);

volVectorField arcLorentz
(
    IOobject("arcLorentz", runTime.timeName(), mesh,
             IOobject::NO_READ, IOobject::AUTO_WRITE),
    mesh,
    dimensionedVector("zero", dimensionSet(1, -2, -2, 0, 0, 0, 0), Zero),
    zeroGradientFvPatchVectorField::typeName
);

const volVectorField zeroJcrossB
(
    IOobject
    (
        "zeroJcrossB",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedVector("zeroJcrossB", dimensionSet(1, -2, -2, 0, 0), vector::zero)
);

const volScalarField zeroJoulesource
(
    IOobject
    (
        "zeroJoulesource",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("zeroJoulesource", dimensionSet(1, -1, -3, 0, 0), 0.0)
);

// Arc pressure (Zhao Eq. 25). AUTO_WRITE deliberately, like arcSource: a force
// you cannot look at is a force you cannot verify. Expect max 227.8 Pa at
// I = 135 A, sigma_p = 2 mm.
volScalarField pArc
(
    IOobject
    (
        "pArc",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedScalar("0", dimensionSet(1,-1,-2,0,0,0,0), 0.0)
);

// Droplet impact pressure (Ou 2021 Eq. 9, momentum-flux form). Zero unless
// droplet_momentum is 'pressure'. Written for the same reason pArc is.
volScalarField pDrop
(
    IOobject
    (
        "pDrop",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        dropPressure_ ? IOobject::AUTO_WRITE : IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("0", dimensionSet(1,-1,-2,0,0,0,0), 0.0)
);

// Recoil Pressure
volScalarField pVap
(
    IOobject
    (
        "pVap",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("0", dimensionSet(1,-1,-2,0,0,0,0), 0.0)
);

// Evaporation Cooling
volScalarField Qv
(
    IOobject
    (
        "Qv",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedScalar("0", dimensionSet(1,0,-3,0,0,0,0), 0.0)
);


volScalarField damper
(
    IOobject
    (
        "damper",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("damper", dimless, 1.0),
    zeroGradientFvPatchScalarField::typeName
);

volScalarField thermalDamper
(
    IOobject
    (
        "thermalDamper",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("thermalDamper", dimless, 1.0),
    zeroGradientFvPatchScalarField::typeName
);

volScalarField alpha_filtered
(
    IOobject
    (
        "alpha_filtered",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedScalar("alpha_filtered", dimensionSet(0, 0, 0, -0, 0), 0.0)
);

volScalarField alpha_smoothed
(
    IOobject
    (
        "alpha_smoothed",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedScalar("alpha_smoothed", dimensionSet(0, 0, 0, -0, 0), 0.0)
);

volScalarField e1temp
(
    IOobject
    (
        "e1temp",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("e1temp", dimensionSet(0, 0, 0, -0, 0), 0.0)
);
e1temp = fvc::average(epsilon1);

volScalarField rhoCp
(
    IOobject
    (
        "rhoCp",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("rhoCp", dimensionSet(1, -1, -2, -1, 0), 0.0)
);
rhoCp = (rho*cp);
// volScalarField rhoCp(rho*cp);
rhoCp.oldTime();


// surfaceScalarField rhophicp(fvc::interpolate(cp)*rhoPhi);

surfaceScalarField rhophicp
(
    IOobject
    (
        "rhophicp",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedScalar("rhophicp", dimensionSet(1, 2, -3, -1, 0), 0.0)
);
rhophicp = fvc::interpolate(cp)*rhoPhi;











// --- Mushy-zone Darcy constants (WAAM-MHD thesis) --------------------------
// Zhao Eq. 7 is this same sink. He never states A, only that "values between
// 10^4 and 10^7 are commonly recommended" -- three orders of magnitude, over
// which the distance metal at epsilon1 = 0.3 travels before freezing runs
// from 0.04 mm to 3.7 mm. Against a 2.3 mm width deficit that is a free
// parameter the size of the measurement, so it belongs in the case file and
// in the per-run record, not in a header.
//
// DEFAULTS ARE THE PREVIOUS LITERALS, so with no keys present every existing
// case is bit-identical. That is what Gate A and Gate B check.
//
// Note on darcy_q: Zhao Eq. 7 uses 0.001, laserbeamFoam 1e-12. It only enters
// where epsilon1^3 is comparable to it -- below epsilon1 ~ 0.1 -- and there
// the metal travels 0.003 mm either way. The difference is immaterial; the
// default stays at the solver's value so nothing moves, and the deviation is
// recorded rather than silently harmonised.
const dimensionedScalar DarcyConstantlarge
(
    "DarcyConstantlarge", dimensionSet(1,-3,-1,0,0),
    transportProperties.lookupOrDefault<scalar>("darcy_A", 1.0e6)
);

const dimensionedScalar DarcyConstantsmall
(
    "DarcyConstantsmall", dimless,
    transportProperties.lookupOrDefault<scalar>("darcy_q", 1.0e-12)
);



// volVectorField gradAlpha(fvc::grad(alpha1));

volVectorField gradAlpha
(
    IOobject
    (
        "gradAlpha",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedVector("gradAlpha", dimensionSet(0, -1, 0, -0, 0), vector::zero)
);
gradAlpha = fvc::grad(alpha1);

// volVectorField nHatM(gradAlpha/(mag(gradAlpha) + deltaN));


volVectorField nHatM
(
    IOobject
    (
        "nHatM",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    dimensionedVector("nHatM", dimensionSet(0, 0, 0, -0, 0), vector::zero)
);
nHatM = gradAlpha/(mag(gradAlpha) + deltaN);


// This variable is 1 if (alpha.metal >= 0.5 and epsilon1 >=0.5), 0 otherwise.
// These are the cells that are liquid and metallic at the current time
volScalarField liquidMetalCells
(
    IOobject
    (
        "liquidMetalCells",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    mesh,
    dimensionedScalar("liquidMetalCells", dimensionSet(0, 0, 0, -0, 0), 0.0)
);


typedef incompressibleInterPhaseTransportModel
    <
        immiscibleIncompressibleTwoPhaseMixture
    > transportModelType;

autoPtr<transportModelType> turbulence
(
    new transportModelType
    (
        rho, U, phi, rhoPhi, mixture
    )
);

#include "readGravitationalAcceleration.H"
#include "readhRef.H"
#include "gh.H"





autoPtr<mthdModel> mthd(nullptr);

if (mthdModel::electromagneticsEnabled(mesh, "transportProperties"))
{
    mthd.reset(new mthdModel(mesh, "transportProperties"));
}

const dimensionedScalar eleccond1 =
    mthdModel::readElectricalConductivity(transportPropertiesMetal);

volScalarField electrical_resistivity
(
    IOobject
    (
        "electrical_resistivity",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::NO_WRITE
    ),
    mesh,
    1.0/eleccond1
);




// Create laser heat source
laserHeatSource laser(mesh);

#include "updateYDim.H"
#include "updateProps.H"

// volScalarField depositionTemp
// (
//     IOobject
//     (
//         "depositionTemp",
//         runTime.timeName(),
//         mesh,
//         IOobject::NO_READ,
//         IOobject::NO_WRITE
//     ),
//     mesh,
//     dimensionedScalar("depositionTemp", dimensionSet(1, -1, -2, -1, 0), 0.0),
//     zeroGradientFvPatchScalarField::typeName
// );


// depositionTemp=laser.deposition();
// depositionTemp.correctBoundaryConditions();

volScalarField p
(
    IOobject
    (
        "p",
        runTime.timeName(),
        mesh,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    ),
    p_rgh + rho*gh*rhok
);

label pRefCell = 0;
scalar pRefValue = 0.0;
setRefCell
(
    p,
    p_rgh,
    pimple.dict(),
    pRefCell,
    pRefValue
);

if (p_rgh.needReference())
{
    p += dimensionedScalar
    (
        "p",
        p.dimensions(),
        pRefValue - getRefCellValue(p, pRefCell)
    );
    p_rgh = p - rho*gh*rhok;
}

mesh.setFluxRequired(p_rgh.name());
mesh.setFluxRequired(alpha1.name());

#include "createMRF.H"
#include "createFvOptions.H"


#include "isoAdvector/createPorosity.H"
isoAdvection advector(alpha1, phi, U);
