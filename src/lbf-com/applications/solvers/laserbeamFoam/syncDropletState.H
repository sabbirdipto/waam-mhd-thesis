// Persist the droplet accumulator so a restart does not discard it.
// Included immediately after updateDropletSource.H, so the values written are
// the ones that step just produced. See patch_droplet_restart.py.
{
    if (dropOn)
    {
        dropletState.set("dropOwed",      dropOwed_);
        dropletState.set("dropImpactEnd", dropImpactEnd_);
        dropletState.set("dropNum",       dropNum_);
        if (dropTA_)
        {
            dropletState.set("taVolume",   dropTAvol_);
            dropletState.set("taCarried",  dropTAh_);
            dropletState.set("taSink",     dropTAsink_);
            dropletState.set("taGas",      dropTAgas_);
            dropletState.set("taCrustSol", dropTAcrS_);
            dropletState.set("taCrustLiq", dropTAcrL_);
            dropletState.set("taSteps",     dropTAnStep_);
            dropletState.set("taStepsNone", dropTAnNone_);
            dropletState.set("taStepsPart", dropTAnPart_);
            dropletState.set("taLate",      dropTAlate_);
            dropletState.set("taOwedMax",   dropTAowedMax_);
        }
    }
}
