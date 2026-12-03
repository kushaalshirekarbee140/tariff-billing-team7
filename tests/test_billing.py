import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import billing

cfg = billing.load_config()
cases = []

def check(name, kind, expected, obtained):
    ok = abs(expected - obtained) < 0.01
    cases.append((name, kind, expected, obtained, "PASS" if ok else "FAIL"))

check("40000 kWh, 300 kVA -> total", "Normal", 367500, billing.compute_bill(40000, 300, cfg)["total"])
check("20000 kWh -> energy (slab-1 edge)", "Boundary", 120000, billing.energy_charge(20000, cfg["slabs"]))
check("20001 kWh -> energy (slab-2 start)", "Boundary", 120007, billing.energy_charge(20001, cfg["slabs"]))
check("50000 kWh -> energy (slab-2 edge)", "Boundary", 330000, billing.energy_charge(50000, cfg["slabs"]))
check("MD = 400 kVA -> penalty", "Boundary", 0, billing.compute_bill(40000, 400, cfg)["penalty"])
check("MD = 200 kVA -> billing demand (75% min)", "Boundary", 300, billing.compute_bill(40000, 200, cfg)["billing_demand_kva"])
check("MD 425 kVA, 59440 kWh -> total", "Abnormal", 567546, billing.compute_bill(59440, 425, cfg)["total"])
df = billing.load_and_clean()
check("Missing Sep-2025 reading -> interpolated", "Abnormal", 414126.5, df.loc[df["month"] == "2025-09", "meter_reading_kwh"].iloc[0])

print(f"{'Test case':<46}{'Type':<10}{'Expected':>12}{'Obtained':>12}  Status")
for n, k, e, o, s in cases:
    print(f"{n:<46}{k:<10}{e:>12,.1f}{o:>12,.1f}  {s}")
sys.exit(0 if all(c[4] == "PASS" for c in cases) else 1)
