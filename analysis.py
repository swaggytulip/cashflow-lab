"""Small Business Financial Resilience Simulator | Run this entire file with F5.

Keep analysis.py, simulation.py, data_analysis.py and economic_data.csv together.
The default business is fictional. Edit its assumptions in simulation.py.
The FRED decline sets the size of one hypothetical demand shock.
"""

from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
from decimal import Decimal
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter, PercentFormatter


# %% 1. Read the saved scripts beside this file, even if Spyder is in another folder.
def load_local(name):
    path = Path(__file__).resolve().with_name(name + ".py")
    if not path.is_file():
        raise FileNotFoundError(f"Place {name}.py beside analysis.py. Expected {path}")
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sim = load_local("simulation")
data = load_local("data_analysis")


# %% 2. Estimate the minimum starting cash for a chosen shortfall limit.
def cash_needed(paths, starting_cash):
    """Each row is a simulated path, including cash just after the purchase."""
    # Shift each path until its lowest balance is zero. Include upfront costs.
    lowest_cents = np.rint(paths.min(axis=1) * 100).astype(np.int64)
    return np.maximum(0, round(starting_cash * 100) - lowest_cents) / 100


def minimum_reserve(needs, risk_limit):
    """Smallest amount covering all but the allowed number of simulated paths."""
    if not 0 <= risk_limit <= 1:
        raise ValueError("Enter risk as a fraction, e.g. 0.05 for 5%.")
    # Example: at 5% with 10,000 paths, at most 500 paths may fall short.
    allowed = int(Decimal(str(risk_limit)) * len(needs))
    if allowed == len(needs):
        return 0.0
    return float(np.sort(needs)[len(needs) - allowed - 1])


def summarize(paths, starting_cash, limit):
    metrics = sim.calculate_risk_metrics(paths, starting_cash)
    needs = cash_needed(paths, starting_cash)
    reserve = minimum_reserve(needs, limit)
    return {
        "Shortfall %": 100 * metrics["Cash Shortfall Risk"],
        "Median end $": metrics["Median Ending Cash"],
        "P10 end $": metrics["10th Percentile"],
        "P90 end $": metrics["90th Percentile"],
        "Min start $": reserve,
        "Extra needed $": max(0, round(reserve - starting_cash, 2)),
    }


# %% 3. Model a temporary decline in demand.
def reduce_demand(jobs, loss_rate, start_month, duration, seed):
    """Randomly remove jobs in the selected months. Month 1 is the first month."""
    if not 0 <= loss_rate <= 1:
        raise ValueError("The demand loss must be between 0 and 1.")
    if start_month < 1 or duration < 1 or start_month + duration - 1 > jobs.shape[1]:
        raise ValueError("Choose a shock window inside the simulated months.")
    window = slice(start_month - 1, start_month - 1 + duration)
    reduced = jobs.copy()
    rng = np.random.default_rng(seed)
    reduced[:, window] = rng.binomial(jobs[:, window], 1 - loss_rate)
    return reduced


# %% 4. Change one input at a time while holding all other inputs fixed.
def sensitivity_analysis(jobs, terms, limit, seed):
    baseline = sim.simulate_cash_flow(jobs, **terms)
    reference = summarize(baseline, terms["initial_cash"], limit)
    rows = []
    # Use the same random rounding for all demand changes. Expected counts
    # move by the requested percentage while job counts remain whole numbers.
    rounding = np.random.default_rng(seed).random(jobs.shape)
    fields = {
        "Demand": "jobs", "Price per job": "price",
        "Cost per job": "variable_cost", "Monthly fixed cost": "fixed_cost",
        "Starting cash": "initial_cash",
    }
    if "investment" in terms:
        fields["Equipment price"] = "investment"

    for label, field in fields.items():
        for pct in (-20, -10, 0, 10, 20):
            factor = 1 + pct / 100
            changed = terms.copy()
            counts = jobs
            if field == "jobs":
                counts = np.floor(jobs * factor + rounding).astype(int)
            else:
                changed[field] = round(changed[field] * factor, 2)

            row = {"Input": label, "Change %": pct}
            if changed.get("savings", 0) > changed["variable_cost"]:
                # A direct cost cannot be reduced below zero.
                row["Note"] = "Skipped: savings exceed cost per job"
            else:
                paths = sim.simulate_cash_flow(counts, **changed)
                result = summarize(paths, changed["initial_cash"], limit)
                row.update(result)
                row["Risk change (pp)"] = result["Shortfall %"] - reference["Shortfall %"]
                row["Median change $"] = result["Median end $"] - reference["Median end $"]
            rows.append(row)
    return pd.DataFrame(rows).set_index(["Input", "Change %"])


# %% 5. Compare waiting and purchasing under the same simulated conditions.
def run_analysis(start_month=4, duration=3, **overrides):
    """Example: run_analysis(initial_cash=2100, acceptable_risk=0.05)."""
    keys = ("initial_cash", "min_customers", "likely_customers", "max_customers",
            "price", "variable_cost", "fixed_cost", "investment", "savings",
            "maintenance", "months", "simulations", "seed", "acceptable_risk")
    p = {name: getattr(sim, name) for name in keys}
    unknown = set(overrides) - set(keys)
    if unknown:
        raise ValueError(f"Unknown settings: {sorted(unknown)}")
    p.update(overrides)
    cash, limit = p["initial_cash"], p["acceptable_risk"]
    if not 0 <= limit < 1:
        raise ValueError("Use a risk limit from 0 up to but excluding 1.")
    shock = data.get_covid_shock(data.load_economy())
    jobs = sim.generate_customers(p["min_customers"], p["likely_customers"],
                                  p["max_customers"], p["simulations"], p["months"], p["seed"])
    wait = {key: p[key] for key in ("initial_cash", "price", "variable_cost", "fixed_cost")}
    equipment = {key: p[key] for key in ("investment", "savings", "maintenance")}
    buy = {**wait, **equipment}

    # The 10%, 30% and 15% assumptions are illustrative. Only the FRED
    # scenario uses historical data. Inflation applies over the whole horizon.
    scenarios = [
        ("Normal", 0, 1),
        ("Demand -10%", 0.10, 1),
        ("FRED stress", shock, 1),
        ("Demand -30%", 0.30, 1),
        ("Cost/job +15%", 0, 1.15),
    ]
    rows, budgets, needs = [], [], {}
    for name, loss, multiplier in scenarios:
        counts = reduce_demand(jobs, loss, start_month, duration, p["seed"] + 1)
        for choice, terms in (("Wait", wait), ("Buy now", buy)):
            adjusted = terms.copy()
            adjusted["variable_cost"] = round(terms["variable_cost"] * multiplier, 2)
            paths = sim.simulate_cash_flow(counts, **adjusted)
            summary = summarize(paths, cash, limit)
            rows.append({"Scenario": name, "Decision": choice, **summary})
            if name == "Normal":
                needs[choice] = cash_needed(paths, cash)
            if choice == "Buy now":
                # Purchase price shifts every balance by the same amount.
                # Remove it once to isolate cash needed for post-purchase operations.
                operating = round(summary["Min start $"] - p["investment"], 2)
                maximum = round(cash - operating, 2)
                budgets.append({
                    "Scenario": name, "Operating reserve $": operating,
                    "Max price $": maximum if maximum >= 0 else np.nan,
                    "Within limit": bool(summary["Shortfall %"] / 100 <= limit + 1e-12),
                })

    scenarios_df = pd.DataFrame(rows).set_index(["Scenario", "Decision"])
    budget_df = pd.DataFrame(budgets).set_index("Scenario")
    limits = sorted({0.01, 0.05, 0.10, 0.20, limit})
    reserve_df = pd.DataFrame([
        {"Risk limit %": 100 * rate,
         **{name: minimum_reserve(v, rate) for name, v in needs.items()}}
        for rate in limits
    ]).set_index("Risk limit %")
    sensitivity = pd.concat({
        "Wait": sensitivity_analysis(jobs, wait, limit, p["seed"] + 2),
        "Buy now": sensitivity_analysis(jobs, buy, limit, p["seed"] + 2),
    }, names=["Decision"])

    return dict(settings=p, shock=shock, window=(start_month, start_month + duration - 1),
                scenarios=scenarios_df, sensitivity=sensitivity, reserves=reserve_df,
                budgets=budget_df, needs=needs)


# %% 6. Three figures for Spyder. Each function returns figures for future app use.
def make_plots(report):
    blue, orange = "#18578B", "#B85123"
    dollars = StrMethodFormatter("${x:,.0f}")
    p = report["settings"]
    limit = p["acceptable_risk"]
    scenarios = report["scenarios"]
    figures = []

    # The reserve amounts can differ even when both decisions show zero shortfalls.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    for ax, metric, title in zip(axes, ["Shortfall %", "Min start $"],
                                 ["Simulated shortfalls", "Starting cash"]):
        table = scenarios[metric].unstack("Decision")[["Wait", "Buy now"]]
        table = table.reindex(scenarios.index.get_level_values(0).unique())
        table.plot.barh(ax=ax, color=[blue, orange], width=0.76)
        ax.invert_yaxis()
        ax.set_ylabel("")
        ax.set_title(title)
        ax.grid(axis="x", alpha=0.16)
        ax.set_axisbelow(True)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.23), ncol=2, frameon=False)
    axes[0].axvline(100 * limit, ls="--", color="gray")
    if scenarios["Shortfall %"].max() == 0:
        axes[0].text(0.45, 0.5, "0 shortfalls in every scenario",
                     transform=axes[0].transAxes, ha="center", va="center")
    axes[0].set_xlim(0, max(1, 110 * limit, 1.1 * scenarios["Shortfall %"].max()))
    axes[0].xaxis.set_major_formatter(PercentFormatter(100))
    axes[1].set_title(f"Minimum starting cash at {limit:.1%} risk limit")
    axes[1].xaxis.set_major_formatter(dollars)
    figures.append(fig)

    # Effect on ending cash and shortfall risk, relative to buying at default inputs.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), constrained_layout=True)
    sensitivity = report["sensitivity"].loc["Buy now"]
    for ax, metric, title in zip(axes, ["Median change $", "Risk change (pp)"],
                                ["Median ending cash change", "Risk change (percentage points)"]):
        table = sensitivity[metric].unstack("Change %")[[-20, 20]]
        table.columns = ["Input -20%", "Input +20%"]
        table.plot.barh(ax=ax, color=[orange, blue], width=0.75)
        ax.axvline(0, lw=0.8, color="gray")
        ax.set_title(title)
        ax.set_ylabel("")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.23), ncol=2, frameon=False)
        if table.abs().max().max() == 0:
            ax.set_xlim(-1, 1)
            ax.text(0.5, 0.5, "No change in these runs", ha="center", transform=ax.transAxes,
                    bbox=dict(facecolor="white", edgecolor="none"))
    axes[0].xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v/1000:g}k" if abs(v) >= 1000 else f"${v:g}"))
    axes[0].locator_params(axis="x", nbins=5)
    fig.suptitle("Buy now | Changing one assumption at a time")
    figures.append(fig)

    # Exact empirical step curves. With enough cash for a path, it no longer fails.
    fig, ax = plt.subplots(figsize=(9, 4.6), constrained_layout=True)
    maximum = max(1, p["initial_cash"], *(v.max() for v in report["needs"].values()))
    for choice, color in (("Wait", blue), ("Buy now", orange)):
        needs = np.sort(report["needs"][choice])
        amounts = np.unique(np.r_[0, needs, maximum * 1.05])
        risk = 1 - np.searchsorted(needs, amounts, side="right") / len(needs)
        ax.step(amounts, risk, where="post", label=choice, color=color, lw=2)
        reserve = minimum_reserve(needs, limit)
        ax.scatter(reserve, np.mean(needs > reserve), color=color, zorder=5)
    ax.axhline(limit, color="gray", ls="--", label=f"Limit {limit:.1%}")
    ax.set(title="Normal conditions | Cash needed before the decision",
           xlabel="Starting cash ($)", ylabel="Share with a shortfall", ylim=(-0.025, 1.04))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.xaxis.set_major_formatter(dollars)
    ax.legend()
    ax.grid(alpha=0.15)
    figures.append(fig)
    return figures


# %% 7. Run with F5. These tables remain available in Spyder's Variable Explorer.
if __name__ == "__main__":
    report = run_analysis()  # Try run_analysis(initial_cash=2100) for a lower-cash example.
    scenario_results = report["scenarios"]
    sensitivity_results = report["sensitivity"]
    reserve_table = report["reserves"]
    equipment_limits = report["budgets"]
    covid_shock = report["shock"]
    start, end = report["window"]
    settings = report["settings"]

    print(f"\n{settings['simulations']:,} paths | {settings['months']} months | "
          f"Starting cash ${settings['initial_cash']:,.2f} | Risk limit {settings['acceptable_risk']:.1%}")
    print(f"Demand shocks apply in months {start}-{end}. FRED stress uses {covid_shock:.2%} job loss.")
    print("This is a hypothetical use of the national Q2 2019 to Q2 2020 revenue decline.")
    print("Shortfall = negative cash at opening or a month-end. A zero count is sample-specific.")
    print("\nSCENARIOS | Min start includes the equipment price for Buy now")
    print(scenario_results.round(3).to_string())
    print("\nNORMAL CONDITIONS | Minimum starting cash ($) at each risk limit")
    print(reserve_table.round(2).to_string())
    print("\nEQUIPMENT | Price ceiling with savings and maintenance held fixed")
    print(equipment_limits.to_string(na_rep="No feasible price"))
    print("Within limit refers to the entered equipment price. Financing and resale are excluded.")
    print("\nBUY NOW | Change in median ending cash ($) from changing one input")
    print(sensitivity_results.loc["Buy now"]["Median change $"].unstack().round(2).to_string())
    print("See sensitivity_results for both decisions. pp = percentage points.")
    if "Note" in sensitivity_results:
        print("Skipped changes where savings would exceed job costs. See the Note column.")
    print("These are scenario estimates for a fictional business, not validated forecasts.")
    figures = make_plots(report)
    plt.show()
