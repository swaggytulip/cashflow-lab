from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


def load_economy():
    path = Path(__file__).resolve().with_name("economic_data.csv")
    df = pd.read_csv(path, na_values=["."])

    if len(df.columns) != 2:
        raise ValueError("Expected a FRED CSV with a date and one revenue column.")

    df.columns = ["Date", "Revenue"]
    df["Date"] = pd.to_datetime(df["Date"], errors="raise")
    df["Revenue"] = pd.to_numeric(df["Revenue"], errors="raise")

    if df.empty or df["Date"].isna().any():
        raise ValueError("The CSV is empty or has missing dates.")

    df.index = df["Date"].dt.to_period("Q")
    if df.index.has_duplicates:
        raise ValueError("The CSV contains duplicate quarters.")

    # Leave gaps for missing quarters so annual comparisons stay aligned.
    quarters = pd.period_range(df.index.min(), df.index.max(), freq="Q")
    df = df.reindex(quarters)
    df["Date"] = quarters.to_timestamp()
    df["Quarterly_Change"] = df["Revenue"].pct_change(fill_method=None)
    df["Annual_Change"] = df["Revenue"].pct_change(4, fill_method=None)
    return df


def get_covid_shock(economy):
    # Compare the same quarter in both years.
    periods = pd.PeriodIndex(["2019Q2", "2020Q2"], freq="Q")
    revenue = economy["Revenue"].reindex(periods)

    if revenue.isna().any() or revenue.iloc[0] <= 0:
        raise ValueError("Check Q2 2019 and Q2 2020. Use the MAX download from FRED.")

    return 1 - revenue.iloc[1] / revenue.iloc[0]


def get_economic_statistics(economy):
    q = economy["Quarterly_Change"]
    y = economy["Annual_Change"]
    return {
        "Average Quarterly Growth": q.mean(),
        "Quarterly Volatility": q.std(),
        "Average Annual Growth": y.mean(),
        "Annual Volatility": y.std(),
        "Worst Quarterly Change": q.min(),
        "Best Quarterly Change": q.max(),
        "Worst Annual Change": y.min(),
        "Best Annual Change": y.max(),
    }


# This section runs only when you run data_analysis.py directly.
if __name__ == "__main__":
    economy = load_economy()
    covid_shock = get_covid_shock(economy)
    statistics = get_economic_statistics(economy)

    print(economy.tail())
    print("Missing revenue values:", economy["Revenue"].isna().sum())
    for name, value in statistics.items():
        print(f"{name}: {value:.2%}")
    print(f"Q2 2019 to Q2 2020 revenue decline: {covid_shock:.2%}")

    annual = economy["Annual_Change"].dropna() * 100
    fig, axes = plt.subplots(3, 1, figsize=(10, 10), constrained_layout=True)

    axes[0].plot(economy["Date"], economy["Revenue"] / 1000, color="navy")
    axes[0].set_title("U.S. automotive repair and maintenance revenue")
    axes[0].set_ylabel("Billions of dollars")

    colors = ["seagreen" if v >= 0 else "crimson" for v in annual]
    axes[1].bar(annual.index.to_timestamp(), annual, width=70, color=colors)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_ylabel("Year-over-year change (%)")

    axes[2].hist(annual, bins=15, color="steelblue", edgecolor="white")
    axes[2].axvline(-100 * covid_shock, color="red", ls="--", label="Q2 2020")
    axes[2].set_xlabel("Year-over-year change (%)")
    axes[2].set_ylabel("Quarters")
    axes[2].legend()
    plt.show()
