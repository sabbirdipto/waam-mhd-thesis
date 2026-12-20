#!/usr/bin/env python3
"""shieldgas_open.py -- Zhao Eq. 28 shielding-gas jet with an OPEN ceiling
(AMENDMENT 4, user 2026-12-20, docs/analysis/zhao-production-transfer.md).

WHY
    tools/patch_shieldgas.py makes the WHOLE top patch a fixed-velocity inlet with
    Vz = 0 outside the nozzle (the 2026-09-22 "faithful reading",
    shielding-gas-eq28.md sec. 2): the ceiling becomes a lid. Every gas run built
    that way (G1, C1, case A, zhao-spsl-gas-rb2) carries detached metal (0.5-1.4 mm3,
    some frozen AT the ceiling); the matched no-gas runs (M2, steel production) carry
    none. In zhao-spsl-gas-rb2 the first splash (droplet 3, 0.0996 s) put molten metal
    on the ceiling by 0.112 s; a 9 m/s gas column formed at that fragment, halved the
    timestep, and a hot fragment crashed the run at 1.0435 s (negative T, sigFpe).

WHAT THIS DOES (one top patch, decided face by face, every timestep)
    U      codedMixed
           r < Rn (nozzle footprint): valueFraction 1, the Eq. 28 annular Poiseuille
                  profile (Vz = 0 inside the wire), IDENTICAL formula, keys and
                  constants to patch_shieldgas.py.
           r >= Rn, outflow (phi >= 0): valueFraction 0, zero gradient.
           r >= Rn, inflow  (phi <  0): valueFraction 1, normal component from the
                  flux, tangential 0  (= pressureInletOutletVelocity, the no-gas top).
    p_rgh  codedMixed
           r < Rn : valueFraction 0, zero gradient (fixed-velocity inlet; replaces
                  fixedFluxPressure, which a mixed patch cannot be: the difference is
                  the phig term at the ceiling, gravity on 1.6 kg/m3 argon, ~1e-4 Pa
                  per cell).
           r >= Rn: valueFraction 1, p0 - 0.5*(1 - pos0(phi))*rho*|U|^2 with p0 = 0
                  (= totalPressure p0 0, the no-gas top).
    T, alpha.metal: inletOutlet 300 K / 0, unchanged. Metal reaching the ceiling
           outside the nozzle can now LEAVE the domain; the U BC prints the metal
           volume leaving through the ceiling at every write.

    At every write time the U BC prints:  nozzle inflow (L/min), ceiling outflow and
    inflow outside the nozzle (L/min), metal out through the ceiling (mm3, cumulative).
"""

INIT = r"""
            static bool init = false;
            static scalar x0 = 0, y0 = 0, V = 0, Rn = 0, Rw = 0, Q = 0;
            static scalar K = 0, Ln = 0;
            if (!init)
            {
                IOdictionary cp
                (
                    IOobject
                    (
                        "caseParameters",
                        this->db().time().constant(),
                        this->db(),
                        IOobject::MUST_READ,
                        IOobject::NO_WRITE,
                        false
                    )
                );
                x0 = cp.get<scalar>("arc_x0_m");
                y0 = cp.getOrDefault<scalar>("arc_y0_m", 0.0);
                V  = cp.get<scalar>("travel_speed_m_s");
                Rn = cp.get<scalar>("gas_Rn_m");
                Rw = cp.get<scalar>("gas_Rw_m");
                Q  = cp.get<scalar>("gas_Q_m3_s");
                Ln = Foam::log(Rn/Rw);
                const scalar den =
                    Foam::pow4(Rn) - Foam::pow4(Rw)
                  - Foam::sqr(Foam::sqr(Rn) - Foam::sqr(Rw))/Ln;
                K = 2.0*Q/(Foam::constant::mathematical::pi*den);
                %(INITMSG)s
                init = true;
            }
            const scalar t = this->db().time().value();
            const scalar xc = x0 + V*t;
"""

U_INITMSG = r"""const scalar rpk =
                    Foam::sqrt((Foam::sqr(Rn) - Foam::sqr(Rw))/(2.0*Ln));
                const scalar upk =
                    K*( Foam::sqr(Rn) - Foam::sqr(rpk)
                      + (Foam::sqr(Rn) - Foam::sqr(Rw))
                       *Foam::log(rpk/Rn)/Ln );
                Info<< "shieldGasOpen: " << Q*6.0e4 << " L/min through Rw "
                    << Rw*1e3 << " mm to Rn " << Rn*1e3
                    << " mm, nozzle centre x = " << x0 << " + " << V
                    << "*t, peak " << upk << " m/s at r = " << rpk*1e3
                    << " mm; ceiling OPEN outside r = Rn (AMENDMENT 4)" << endl;"""

U_ENTRY = """    inlet
    {
        // Zhao et al. (2021) Eq. 28 shielding gas, OPEN ceiling (AMENDMENT 4,
        // tools/shieldgas_open.py). Inside the nozzle (r < Rn): the annular
        // Poiseuille jet, Vz = 0 inside the wire. Outside: open top, as the
        // no-gas cases (outflow zero gradient; inflow normal-from-flux).
        type            codedMixed;
        refValue        uniform (0 0 0);
        refGradient     uniform (0 0 0);
        valueFraction   uniform 1;
        value           uniform (0 0 0);
        name            shieldGasOpenU;

        codeInclude
        #{
            #include "IOdictionary.H"
            #include "mathematicalConstants.H"
            #include "surfaceFields.H"
            #include "volFields.H"
        #};

        code
        #{
            const fvPatch& pp = this->patch();
%(INIT)s
            const vectorField& Cf = pp.Cf();
            const scalarField& magSf = pp.magSf();
            const vectorField nf(pp.nf());
            const scalarField& phip =
                pp.lookupPatchField<surfaceScalarField, scalar>("phi");

            vectorField& rv = this->refValue();
            vectorField& rg = this->refGrad();
            scalarField& vf = this->valueFraction();

            scalar qNoz = 0, qOut = 0, qIn = 0;
            forAll(Cf, i)
            {
                const scalar dx = Cf[i].x() - xc;
                const scalar dy = Cf[i].y() - y0;
                const scalar r = Foam::sqrt(dx*dx + dy*dy);
                rg[i] = Zero;
                if (r < Rn)
                {
                    scalar u = 0.0;
                    if (r > Rw)
                    {
                        u = K*( Foam::sqr(Rn) - Foam::sqr(r)
                              + (Foam::sqr(Rn) - Foam::sqr(Rw))
                               *Foam::log(r/Rn)/Ln );
                        u = Foam::max(u, scalar(0));
                    }
                    rv[i] = vector(0, 0, -u);
                    vf[i] = 1.0;
                    qNoz -= phip[i];
                }
                else if (phip[i] < 0)
                {
                    rv[i] = nf[i]*phip[i]/magSf[i];
                    vf[i] = 1.0;
                    qIn -= phip[i];
                }
                else
                {
                    rv[i] = Zero;
                    vf[i] = 0.0;
                    qOut += phip[i];
                }
            }

            // Metal leaving through the open ceiling, cumulative, and a report
            // once per write time (all processors take the same branch).
            static scalar metalOut = 0;
            static label lastIdx = -1;
            const label idx = this->db().time().timeIndex();
            if (idx != lastIdx)
            {
                lastIdx = idx;
                const scalarField& ap =
                    pp.lookupPatchField<volScalarField, scalar>("alpha.metal");
                scalar mo = 0;
                forAll(ap, i) { if (phip[i] > 0) mo += ap[i]*phip[i]; }
                metalOut += returnReduce(mo, sumOp<scalar>())
                           *this->db().time().deltaTValue();
                if (this->db().time().writeTime())
                {
                    Info<< "shieldGasOpen t = " << t
                        << ": nozzle in " << returnReduce(qNoz, sumOp<scalar>())*6.0e4
                        << " L/min, ceiling out " << returnReduce(qOut, sumOp<scalar>())*6.0e4
                        << " L/min, ceiling in " << returnReduce(qIn, sumOp<scalar>())*6.0e4
                        << " L/min, metal out through ceiling " << metalOut*1e9
                        << " mm3 (cumulative)" << endl;
                }
            }
        #};
    }
"""

PRGH_ENTRY = """    inlet
    {
        // Open ceiling (AMENDMENT 4, tools/shieldgas_open.py). Inside the nozzle
        // (velocity prescribed): zero gradient. Outside: totalPressure p0 0, as
        // the no-gas cases (static -0.5 rho |U|^2 on inflow faces, 0 on outflow).
        type            codedMixed;
        refValue        uniform 0;
        refGradient     uniform 0;
        valueFraction   uniform 1;
        value           uniform 0;
        name            shieldGasOpenP;

        codeInclude
        #{
            #include "IOdictionary.H"
            #include "mathematicalConstants.H"
            #include "surfaceFields.H"
            #include "volFields.H"
        #};

        code
        #{
            const fvPatch& pp = this->patch();
%(INIT)s
            const vectorField& Cf = pp.Cf();
            const scalarField& phip =
                pp.lookupPatchField<surfaceScalarField, scalar>("phi");
            const vectorField& Up =
                pp.lookupPatchField<volVectorField, vector>("U");
            const scalarField& rhop =
                pp.lookupPatchField<volScalarField, scalar>("rho");

            scalarField& rv = this->refValue();
            scalarField& rg = this->refGrad();
            scalarField& vf = this->valueFraction();
            forAll(Cf, i)
            {
                const scalar dx = Cf[i].x() - xc;
                const scalar dy = Cf[i].y() - y0;
                rg[i] = 0.0;
                if (Foam::sqrt(dx*dx + dy*dy) < Rn)
                {
                    rv[i] = 0.0;
                    vf[i] = 0.0;
                }
                else
                {
                    rv[i] = (phip[i] < 0) ? -0.5*rhop[i]*Foam::magSqr(Up[i]) : 0.0;
                    vf[i] = 1.0;
                }
            }
        #};
    }
"""

U_ENTRY = U_ENTRY % {"INIT": INIT % {"INITMSG": U_INITMSG}}
PRGH_ENTRY = PRGH_ENTRY % {"INIT": INIT % {"INITMSG": ""}}
