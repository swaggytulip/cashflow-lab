"""Small Business Financial Resilience Simulator

Save beside data_analysis.py and economic_data.csv. Run the entire file with F5.
All business inputs are fictional. The FRED decline is shown for context only.
"""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import numpy as np
import pandas as pd


# %% 1. Edit the example assumptions here, then run the whole file again.
initial_cash = 5000
min_customers = 10
likely_customers = 20
max_customers = 35
price = 120           # dollars received per completed job
variable_cost = 25    # cash expenses per job before buying equipment
fixed_cost = 1500     # recurring monthly cash expenses
investment = 2000     # paid once, before month 1
savings = 15          # reduction in cash expenses per job
maintenance = 50      # additional monthly cost after purchase
acceptable_risk = 0.05
months = 12
simulations = 10_000
seed = 42             # repeatable draws for comparisons


# %% 2. Generate possible monthly job counts from three estimates.
def generate_customers(low, mode, high, runs=10000, periods=12, seed=42):
    if not (0 <= low <= mode <= high) or runs < 1 or periods < 1:
        raise ValueError("Check minimum, most likely, maximum, runs and months.")
    if low == high:
        return np.full((runs, periods), round(low), dtype=int)
    rng = np.random.default_rng(seed)
    draws = rng.triangular(low, mode, high, size=(runs, periods))
    return np.rint(draws).astype(int)


# %% 3. Convert jobs to cash. Column zero includes any upfront purchase.
def simulate_cash_flow(customers, initial_cash, price, variable_cost, fixed_cost,
                       investment=0, savings=0, maintenance=0):
    inputs = [initial_cash, price, variable_cost, fixed_cost,
              investment, savings, maintenance]
    if not np.isfinite(inputs).all() or min(inputs) < 0 or savings > variable_cost:
        raise ValueError("Use nonnegative amounts. Savings cannot exceed cost per job.")

    margin = price - variable_cost + savings
    monthly_net = customers * margin - fixed_cost - maintenance
    # Work in cents so rounding near zero does not create false shortfalls.
    opening = np.full((len(customers), 1),
                      round(initial_cash * 100) - round(investment * 100))
    flows = np.rint(monthly_net * 100).astype(np.int64)
    return np.cumsum(np.column_stack((opening, flows)), axis=1) / 100


# %% 4. Count each simulated year at most once, even with multiple shortfalls.
def calculate_risk_metrics(results, starting_cash):
    ending = results[:, -1]
    lowest = results.min(axis=1)
    return {
        "Expected Ending Cash": ending.mean(),
        "Median Ending Cash": np.median(ending),
        "Standard Deviation": ending.std(),
        "10th Percentile": np.percentile(ending, 10),
        "90th Percentile": np.percentile(ending, 90),
        "Average Minimum Cash": lowest.mean(),
        "Cash Shortfall Risk": np.mean(lowest < 0),
        "Growth Probability": np.mean(ending > starting_cash),
    }


# %% 5. Make four figures for Spyder's Plots pane.
def plot_results(customers, baseline, purchase, expected, mode):
    blue, green = "#204D83", "#087968"
    t = np.arange(baseline.shape[1])
    dollars = StrMethodFormatter("${x:,.0f}")

    def chart(title, xlabel, ylabel):
        fig, ax = plt.subplots(figsize=(9, 4.6), constrained_layout=True)
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)
        return ax

    ax = chart("Simulated monthly demand", "Completed jobs per month", "Frequency")
    edges = np.arange(customers.min() - 0.5, customers.max() + 1.5)
    ax.hist(customers.ravel(), bins=edges, color=blue, edgecolor="white")
    ax.axvline(expected, color="#C65B23", ls="--", label="Theoretical mean")
    ax.axvline(mode, color=green, ls="--", label="Most likely input")
    ax.legend()

    ax = chart("Wait | Cash over time", "Month (0 = opening balance)", "Cash")
    low, mid, high = np.percentile(baseline, [10, 50, 90], axis=0)
    ax.plot(t, baseline[:100].T, color=blue, alpha=0.045)
    ax.fill_between(t, low, high, alpha=0.17, color=blue, label="Middle 80% each month")
    ax.plot(t, mid, lw=2.5, color=blue, label="Median")
    ax.axhline(0, color="firebrick", ls="--")
    ax.yaxis.set_major_formatter(dollars)
    ax.legend()

    ax = chart("Ending cash across simulations", "Cash at end of period", "Simulations")
    bins = np.histogram_bin_edges(np.r_[baseline[:, -1], purchase[:, -1]], bins=45)
    ax.hist(baseline[:, -1], bins=bins, color=blue, alpha=0.65, label="Wait")
    ax.hist(purchase[:, -1], bins=bins, color=green, alpha=0.6, label="Buy now")
    ax.xaxis.set_major_formatter(dollars)
    ax.legend()

    ax = chart("Median cash by decision", "Month (0 = after purchase decision)", "Cash")
    ax.plot(t, mid, "o-", color=blue, label="Wait")
    ax.plot(t, np.median(purchase, axis=0), "o-", color=green, label="Buy now")
    ax.axhline(0, color="firebrick", ls="--")
    ax.yaxis.set_major_formatter(dollars)
    ax.legend()
    plt.show()


# %% 6. F5 runs the example. Importing these functions from another file skips it.
if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
    from data_analysis import load_economy, get_covid_shock

    economy = load_economy()
    covid_shock = get_covid_shock(economy)
    print(f"Industry revenue decline, Q2 2019 to Q2 2020: {covid_shock:.2%}")
    print("Historical context only. Both scenarios use fictional business estimates.")

    if not 0 <= acceptable_risk <= 1:
        raise ValueError("Enter acceptable_risk as a fraction from 0 to 1.")

    simulated_customers = generate_customers(
        min_customers, likely_customers, max_customers, simulations, months, seed
    )
    a, b, c = min_customers, likely_customers, max_customers
    expected_customers = (a + b + c) / 3
    customer_variance = (a*a + b*b + c*c - a*b - a*c - b*c) / 18
    customer_std = np.sqrt(customer_variance)
    coefficient_variation = customer_std / expected_customers if expected_customers else np.nan
    simulated_mean = simulated_customers.mean()
    simulated_std = simulated_customers.std()
    contribution_margin = price - variable_cost
    break_even_customers = (np.ceil(fixed_cost / contribution_margin)
                            if contribution_margin > 0 else (0 if fixed_cost == 0 else np.inf))
    expected_revenue = expected_customers * price
    expected_variable_expenses = expected_customers * variable_cost
    expected_total_expenses = expected_variable_expenses + fixed_cost
    expected_monthly_profit = expected_revenue - expected_total_expenses
    expected_annual_profit = expected_monthly_profit * 12

    print(f"\n{simulations:,} simulations of {months} months each")
    print(f"Monthly jobs | theoretical mean {expected_customers:.2f}, simulated {simulated_mean:.2f}")
    print(f"Monthly jobs | theoretical SD {customer_std:.2f}, simulated {simulated_std:.2f}")
    print(f"Baseline contribution per job: ${contribution_margin:,.2f}")
    print(f"Baseline break-even jobs per month: {break_even_customers:.0f}")
    print(f"Expected baseline monthly net cash flow: ${expected_monthly_profit:,.2f}")

    # Compare decisions using exactly the same customer counts.
    baseline_results = simulate_cash_flow(
        simulated_customers, initial_cash, price, variable_cost, fixed_cost
    )
    investment_results = simulate_cash_flow(
        simulated_customers, initial_cash, price, variable_cost, fixed_cost,
        investment, savings, maintenance
    )
    baseline_metrics = calculate_risk_metrics(baseline_results, initial_cash)
    investment_metrics = calculate_risk_metrics(investment_results, initial_cash)
    comparison = pd.DataFrame({"Wait": baseline_metrics, "Buy now": investment_metrics})

    print(f"\n{'Metric':<25}{'Wait':>16}{'Buy now':>16}")
    for metric, row in comparison.iterrows():
        if metric in ("Cash Shortfall Risk", "Growth Probability"):
            values = [f"{v:.2%}" for v in row]
        else:
            values = [f"${v:,.2f}" for v in row]
        print(f"{metric:<25}{values[0]:>16}{values[1]:>16}")

    print(f"\nSelected shortfall limit: {acceptable_risk:.2%}")
    for choice in comparison.columns:
        risk = comparison.loc["Cash Shortfall Risk", choice]
        print(choice, "exceeds the limit" if risk > acceptable_risk else "is within the limit")
    print("Shortfall = negative cash at opening or any month-end. Within-month bills are omitted.")
    print("A zero count applies only to these simulated paths.")
    plot_results(simulated_customers, baseline_results, investment_results,
                 expected_customers, likely_customers)
