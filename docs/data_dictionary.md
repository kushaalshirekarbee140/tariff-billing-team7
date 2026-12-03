# Data Dictionary (SIMULATED data)

| Field | Unit | Meaning | Source | Range |
|---|---|---|---|---|
| month | YYYY-MM | Billing month (first row is the opening reading only) | Simulated | 2025-03 to 2026-03 |
| meter_reading_kwh | kWh | Cumulative energy meter reading at month end | Simulated | about 120,000 to 680,000 |
| max_demand_kva | kVA | Maximum demand recorded in the month | Simulated | about 200 to 425 |

Tariff parameters (config/tariff.json) are an assumed, project-defined tariff:
contract demand 400 kVA; demand charge Rs 300/kVA on billing demand (minimum 75% of contract demand);
excess-demand penalty Rs 600/kVA above contract demand; energy slabs Rs 6.0 (0-20,000 kWh),
Rs 7.0 (20,001-50,000 kWh), Rs 8.0 (above 50,000 kWh); tax 5% of charges.

Data quality: 1 missing meter reading (estimated by interpolation) and 1 month with maximum demand above contract demand.
