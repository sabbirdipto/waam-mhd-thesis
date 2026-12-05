import math
rho, rw, Ta = 7800.0, 0.6e-3, 298.0
TS, TL, dH, Cpl = 1585.0, 1725.0, 2.74e5, 823.96      # H13, Ou 2021 Table 1
def Cps(T): return 394.8 + 0.2142*T                    # 2021 solid polynomial

def h_staged(Td):   # integrate solid -> latent -> liquid
    hs = 0.5*(Cps(Ta)+Cps(TS))*(TS-Ta)                 # trapezoid, Cps is linear so exact
    return hs + dH + Cpl*(Td-TL)
def h_single(Td):   # Ou's printed single-Cp form, using liquid Cp
    return Cpl*(Td-Ta) + dH

mdot = rho*math.pi*rw**2*63e-3                          # kg/s at wf = 63 mm/s
print(f"mass rate at wf=63 mm/s: {mdot*1e3:.3f} g/s\n")
print(f"{'Td':>6} {'h staged':>10} {'h single':>10} {'Hd staged':>10} {'Hd single':>10}")
for Td in (2300,2500,2800):
    print(f"{Td:6} {h_staged(Td)/1e6:9.3f}M {h_single(Td)/1e6:9.3f}M "
          f"{mdot*h_staged(Td):9.0f}W {mdot*h_single(Td):9.0f}W")

print("\nSurface-flux numerator  I*V*eta - Hd  [W], and as % of net arc power:")
for eta in (0.67,0.77):
    print(f"\n  eta={eta}")
    for name,I,V in (("8a",100,18),("8b",150,20),("8c",200,22)):
        net=I*V*eta
        s=f"   {name}  net={net:6.0f} |"
        for lbl,f in (("staged",h_staged),("single",h_single)):
            j=net-mdot*f(2500)
            s+=f"  {lbl} {j:7.0f} ({100*j/net:5.1f}%)"
        print(s)
