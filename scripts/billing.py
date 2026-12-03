"""Electricity billing and tariff analysis for an institution (SIMULATED data).
Run: python3 scripts/billing.py
"""
import json
import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "tariff.json"
DATA = ROOT / "data" / "meter_readings_simulated.csv"
REPORTS = ROOT / "reports"
LOGS = ROOT / "logs"


def setup_logging():
    LOGS.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(LOGS / "billing.log"), logging.StreamHandler()],
    )


def load_config(path=CONFIG):
    with open(path) as f:
        cfg = json.load(f)
    for key in ["contract_demand_kva", "min_billing_demand_pct", "fixed_charge_per_kva",
                "excess_demand_penalty_per_kva", "tax_pct", "slabs"]:
        if key not in cfg:
            raise ValueError(f"Missing key in tariff.json: {key}")
    return cfg


def energy_charge(units_kwh, slabs):
    """Telescopic slab billing: each slab's rate applies only to units inside that slab."""
    charge, prev = 0.0, 0.0
    for s in slabs:
        upto = float("inf") if s["upto_kwh"] is None else s["upto_kwh"]
        if units_kwh > prev:
            charge += (min(units_kwh, upto) - prev) * s["rate"]
        prev = upto
    return charge


def demand_charges(md_kva, cfg):
    """Returns (demand_charge, penalty, billing_demand_kva, excess_kva)."""
    contract = cfg["contract_demand_kva"]
    min_bd = contract * cfg["min_billing_demand_pct"] / 100.0
    billing_demand = max(min(md_kva, contract), min_bd)
    excess = max(0.0, md_kva - contract)
    return (billing_demand * cfg["fixed_charge_per_kva"],
            excess * cfg["excess_demand_penalty_per_kva"],
            billing_demand, excess)


def compute_bill(units_kwh, md_kva, cfg):
    e = energy_charge(units_kwh, cfg["slabs"])
    d, p, bd, ex = demand_charges(md_kva, cfg)
    subtotal = e + d + p
    tax = subtotal * cfg["tax_pct"] / 100.0
    return {"energy_charge": e, "demand_charge": d, "penalty": p,
            "billing_demand_kva": bd, "excess_kva": ex,
            "tax": tax, "total": subtotal + tax}


def load_and_clean(path=DATA):
    df = pd.read_csv(path)
    for col in ["month", "meter_reading_kwh", "max_demand_kva"]:
        if col not in df.columns:
            raise ValueError(f"Missing column in dataset: {col}")
    df["meter_reading_kwh"] = pd.to_numeric(df["meter_reading_kwh"], errors="coerce")
    df["max_demand_kva"] = pd.to_numeric(df["max_demand_kva"], errors="coerce")
    df["reading_estimated"] = df["meter_reading_kwh"].isna()
    for m in df.loc[df["reading_estimated"], "month"]:
        logging.warning("Missing meter reading for %s - estimated by linear interpolation", m)
    df["meter_reading_kwh"] = df["meter_reading_kwh"].interpolate(limit_direction="both")
    bad = df.index[(df.index > 0) & ((df["max_demand_kva"] <= 0) | df["max_demand_kva"].isna())]
    for i in bad:
        logging.warning("Invalid/missing max demand in %s - filled with previous month", df.loc[i, "month"])
    df.loc[bad, "max_demand_kva"] = float("nan")
    df["max_demand_kva"] = df["max_demand_kva"].ffill()
    return df


def analyse(df, cfg):
    df = df.copy()
    df["units_kwh"] = df["meter_reading_kwh"].diff()
    df = df.iloc[1:].reset_index(drop=True)          # first row is opening reading only
    if (df["units_kwh"] < 0).any():
        logging.error("Negative consumption found - meter reading not increasing")
    bills = df.apply(lambda r: pd.Series(compute_bill(r["units_kwh"], r["max_demand_kva"], cfg)), axis=1)
    out = pd.concat([df, bills], axis=1)
    out["cost_per_kwh"] = out["total"] / out["units_kwh"]
    out["mom_change_pct"] = out["total"].pct_change() * 100
    for _, r in out[out["excess_kva"] > 0].iterrows():
        logging.warning("%s: max demand %.1f kVA exceeds contract %d kVA - penalty Rs %.0f",
                        r["month"], r["max_demand_kva"], cfg["contract_demand_kva"], r["penalty"])
    return out


def write_outputs(out, cfg):
    cols = ["month", "units_kwh", "max_demand_kva", "billing_demand_kva", "energy_charge",
            "demand_charge", "penalty", "tax", "total", "cost_per_kwh", "mom_change_pct",
            "reading_estimated"]
    out[cols].round(2).to_csv(REPORTS / "bill_summary.csv", index=False)

    tot = out["total"].sum()
    parts = {"Energy charge": out["energy_charge"].sum(), "Demand (fixed) charge": out["demand_charge"].sum(),
             "Excess-demand penalty": out["penalty"].sum(), "Tax": out["tax"].sum()}
    hi, lo = out.loc[out["total"].idxmax()], out.loc[out["total"].idxmin()]
    lines = ["ELECTRICITY BILLING SUMMARY (SIMULATED DATA)", "=" * 50,
             f"Period: {out['month'].iloc[0]} to {out['month'].iloc[-1]}",
             f"Total energy: {out['units_kwh'].sum():,.0f} kWh",
             f"Total annual cost: Rs {tot:,.0f}   Average: Rs {out['total'].mean():,.0f}/month",
             f"Average cost per kWh: Rs {tot / out['units_kwh'].sum():.2f}",
             f"Highest bill: {hi['month']} Rs {hi['total']:,.0f} ({hi['units_kwh']:,.0f} kWh, {hi['max_demand_kva']:.1f} kVA)",
             f"Lowest bill:  {lo['month']} Rs {lo['total']:,.0f} ({lo['units_kwh']:,.0f} kWh, {lo['max_demand_kva']:.1f} kVA)",
             "", "COST CONTRIBUTORS (share of annual bill)"]
    for k, v in sorted(parts.items(), key=lambda x: -x[1]):
        lines.append(f"  {k:<24} Rs {v:>12,.0f}  {100 * v / tot:5.1f}%")
    top_slab = cfg["slabs"][-1]
    hi_units = sum(max(0, u - cfg["slabs"][-2]["upto_kwh"]) for u in out["units_kwh"])
    lines += ["", "FINDINGS",
              f"  - {int((out['excess_kva'] > 0).sum())} month(s) exceeded contract demand; penalty paid Rs {out['penalty'].sum():,.0f}",
              f"  - {hi_units:,.0f} kWh billed in the top slab (Rs {top_slab['rate']}/kWh)",
              f"  - {int(out['reading_estimated'].sum())} month(s) use an estimated meter reading (affects 2 months' usage split)",
              f"  - Minimum billing demand ({cfg['min_billing_demand_pct']}% of contract) applied in "
              f"{int((out['max_demand_kva'] < cfg['contract_demand_kva'] * cfg['min_billing_demand_pct'] / 100).sum())} month(s): paying demand charge on unused kVA"]
    (REPORTS / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    ax = out.set_index("month")[["energy_charge", "demand_charge", "penalty", "tax"]].plot(
        kind="bar", stacked=True, figsize=(10, 5))
    ax.set_ylabel("Cost (Rs)")
    ax.set_title("Monthly bill breakdown (simulated data)")
    plt.tight_layout()
    plt.savefig(REPORTS / "monthly_cost_breakdown.png", dpi=150)
    plt.close()


def main():
    setup_logging()
    cfg = load_config()
    logging.info("Starting billing run")
    df = load_and_clean()
    out = analyse(df, cfg)
    write_outputs(out, cfg)
    logging.info("Billing run complete: %d months processed", len(out))


if __name__ == "__main__":
    main()
