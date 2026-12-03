"""Generate SIMULATED monthly meter readings for an institution (Apr 2025 - Mar 2026)."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
months = pd.period_range("2025-03", "2026-03", freq="M").astype(str)  # first row = opening reading

# Monthly consumption (kWh): summer peak, vacation dip, lower in winter
base = np.array([56000, 61000, 38000, 45000, 48000, 50000,
                 47000, 41000, 36000, 40000, 46000, 52000], dtype=float)
units = np.round(base + rng.normal(0, 1500, 12))
reading = 120000 + np.concatenate([[0], np.cumsum(units)])
md = np.concatenate([[np.nan], np.round(0.0055 * units + rng.normal(0, 8, 12), 1)])

# Inject abnormal conditions
md[2] = 425.0              # 2025-05: maximum demand above the 400 kVA contract demand
reading[6] = np.nan        # 2025-09: meter reading missing

df = pd.DataFrame({"month": months,
                   "meter_reading_kwh": np.round(reading, 0),
                   "max_demand_kva": md})
df.to_csv("data/meter_readings_simulated.csv", index=False)
print("Saved", len(df), "rows to data/meter_readings_simulated.csv")
print(df.to_string(index=False))
