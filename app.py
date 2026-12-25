"""Cashflow Lab. Run with python -m streamlit run app.py."""

from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import guide
import identity
import education as edu
from html import escape

BUILD = "v5.1"
ROOT = Path(__file__).resolve().parent


# The sibling scripts supply the math. Load by absolute path to avoid name collisions.
def load_engine():
    files = ["analysis.py", "simulation.py", "data_analysis.py", "economic_data.csv"]
    missing = [name for name in files if not (ROOT / name).is_file()]
    if missing:
        st.error("Place these files beside app.py: " + ", ".join(missing))
        st.code(str(ROOT))
        st.stop()
    version = tuple((ROOT / f).stat().st_mtime_ns for f in files)
    if st.session_state.get("_version") != version:
        spec = spec_from_file_location("cashflow_engine", ROOT / "analysis.py")
        engine = module_from_spec(spec)
        spec.loader.exec_module(engine)
        st.session_state["_engine"] = engine
        st.session_state["_version"] = version
        st.session_state.pop("_result", None)
    return st.session_state["_engine"]


TEAL, BLUE, RED = "#008778", "#4264D7", "#D2692E"
CHOICES = ["Wait", "Buy now"]
SCENARIOS = {
    "Normal": "Normal demand",
    "Demand -10%": "10% demand drop",
    "FRED stress": "Historical stress test",
    "Demand -30%": "30% demand drop",
    "Cost/job +15%": "15% higher job costs",
    "Custom": "Custom demand drop",
}
DEFAULTS = dict(
    cash=2100.0,
    minimum=10,
    mode=20,
    maximum=35,
    ticket=120.0,
    cost=25.0,
    fixed=1500.0,
    equipment=2000.0,
    saving=15.0,
    upkeep=50.0,
    window=(1, 6),
    limit=1,
    scenario="Demand -30%",
    drop=25,
)


def cash(v):
    if pd.isna(v):
        return "None"
    digits = 0 if abs(v - round(v)) < 1e-7 else 2
    return ("−" if v < 0 else "") + f"${abs(v):,.{digits}f}"


def selected_paths(engine, report, scenario, custom):
    p = report["settings"]
    start, end = report["window"]
    jobs = engine.sim.generate_customers(
        p["min_customers"],
        p["likely_customers"],
        p["max_customers"],
        p["simulations"],
        p["months"],
        p["seed"],
    )
    loss = {
        "Normal": 0,
        "Demand -10%": 0.1,
        "FRED stress": report["shock"],
        "Demand -30%": 0.3,
        "Cost/job +15%": 0,
        "Custom": custom,
    }[scenario]
    jobs = engine.reduce_demand(jobs, loss, start, end - start + 1, p["seed"] + 1)
    unit = round(p["variable_cost"] * (1.15 if scenario == "Cost/job +15%" else 1), 2)
    common = (jobs, p["initial_cash"], p["price"], unit, p["fixed_cost"])
    paths = {
        "Wait": engine.sim.simulate_cash_flow(*common),
        "Buy now": engine.sim.simulate_cash_flow(
            *common, p["investment"], p["savings"], p["maintenance"]
        ),
    }
    return paths, loss


def timing(paths):
    negative = paths < 0
    ever = negative.any(axis=1)
    first = negative.argmax(axis=1)[ever]
    gaps = np.maximum(0, -paths.min(axis=1))
    months_below = negative[:, 1:].sum(axis=1)
    count = int(ever.sum())
    detail = pd.DataFrame(
        {
            "Month": np.arange(paths.shape[1]),
            "Negative cash (%)": negative.mean(axis=0) * 100,
            "First shortfall (%)": np.bincount(first, minlength=paths.shape[1]) * 100 / len(paths),
            "Median cash": np.median(paths, axis=0),
            "P10 cash": np.percentile(paths, 10, axis=0),
            "P90 cash": np.percentile(paths, 90, axis=0),
        }
    )
    return detail, dict(
        count=count,
        ended=int(negative[:, -1].sum()),
        first=int(np.sum(first <= 3)),
        worst=gaps.max(),
        gap=np.median(gaps[ever]) if count else 0,
        duration=months_below[ever].mean() if count else 0,
    )


def learn(key, side="buy", scope=None):
    c = st.session_state._current
    if key in ("sensitivity", "pp"):
        scope = "Normal demand · one change at a time"
    return edu.button(st.session_state._books[side][key], scope or c["scenario"])


def explain_row(*pairs, side="buy"):
    html = "".join(f"<div>{escape(name)} {learn(key,side)}</div>" for name, key in pairs)
    st.html(f'<div class="gloss">{html}</div>')


def cards(items, side="buy"):
    html = "".join(
        f'<div class="cl-card"><div>{label}</div><strong>{value}</strong><span>{tip}</span><br>{learn(key,side)}</div>'
        for (label, value, tip), key in zip(items, ["risk", "gap", "worst", "duration"])
    )
    st.html(f'<div class="cl-cards">{html}</div>')


def metric_table(frame, keys, rows=None):
    """Explain each measure once in its header, including every column in a comparison."""
    header = ""
    for label, key in zip(frame.columns, keys, strict=True):
        if isinstance(key, tuple):
            btn = learn(*key)
        else:
            btn = learn(key) if key else ""
        header += f'<th scope="col">{escape(str(label))}' + (f"<br>{btn}" if btn else "") + "</th>"
    body = ""
    for values in frame.itertuples(index=False, name=None):
        body += "<tr>"
        for i, val in enumerate(values):
            tip = learn(rows[val]) if rows and i == 0 and val in rows else ""
            body += "<td>" + ("—" if pd.isna(val) else escape(str(val))) + tip + "</td>"
        body += "</tr>"
    st.html(
        f'<div class="fin-table" tabindex="0"><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def operating_cards(c):
    st.caption("One month at your typical job count. The price is paid separately on day one.")
    cards = ""
    for side, label in [("wait", "Wait"), ("buy", "Buy now")]:
        p = c["inputs"]
        margin, bills, jobs = edu.operating(p, c["effective_cost"], side == "buy")
        values = [
            ("Contribution per job", cash(margin), "margin"),
            ("Break-even jobs", str(jobs) if jobs is not None else "Unreachable", "break"),
            ("Cash change", cash(margin * p["likely_customers"] - bills), "net"),
        ]
        html = "".join(
            f'<div class="example-row"><div>{name}{learn(key,side)}</div><b>{amount}</b></div>'
            for name, amount, key in values
        )
        cards += f'<div class="example"><b>{label}</b>{html}</div>'
    st.html(f'<div class="operating">{cards}</div>')
    explain_row(("Simple payback", "payback"), ("Monthly job estimates", "jobs"))


def note(text):
    st.markdown(f'<div class="cl-note">{text}</div>', unsafe_allow_html=True)


def heading(title, subtitle=""):
    st.markdown(
        f'<div class="cl-head">{title}</div><div class="meta">{subtitle}</div>', unsafe_allow_html=True
    )


def chart(obj, key, height=270):
    obj = obj.properties(height=height).configure_view(stroke=None)
    # Keep series colors and legends consistent across tabs.
    dark = getattr(getattr(st.context, "theme", None), "type", "light") == "dark"
    ink = "#d5dfed" if dark else "#576781"
    obj = obj.configure(
        background="transparent",
        axis=alt.AxisConfig(
            labelFont="DM Sans",
            titleFont="DM Sans",
            labelColor=ink,
            titleColor=ink,
            labelFontSize=12,
            titleFontSize=12,
            gridOpacity=0.37,
            domain=False,
            tickSize=0,
            titlePadding=12,
            labelPadding=7,
        ),
        legend=alt.LegendConfig(
            labelColor=ink, titleColor=ink, labelFont="DM Sans", titleFont="DM Sans"
        ),
    )
    st.altair_chart(obj, width="stretch", key=key, theme=None)


def legend():
    st.markdown(
        f'<div class="meta"><i class="keydot" style="background:{BLUE}"></i>Wait &nbsp; &nbsp; '
        f'<i class="keydot" style="background:{TEAL}"></i>Buy now</div>',
        unsafe_allow_html=True,
    )


def show_table(frame):
    st.dataframe(frame, hide_index=True, width="stretch")


def display_simulation(paths, monthly, stats):
    pick = st.radio("Inspect a decision", ["Buy now", "Wait"], horizontal=True, key="decision")
    info, df = stats[pick], monthly[pick]
    cards(
        [
            ("Any shortfall", f"{info['count']:,}", "Out of 10,000 paths"),
            (
                "Median funding gap",
                cash(info["gap"]) if info["count"] else "—",
                "Among paths with a gap",
            ),
            ("Largest funding gap", cash(info["worst"]), "Worst observed path"),
            (
                "Time below zero",
                f"{info['duration']:.2f} mo" if info["count"] else "—",
                "Mean for affected paths",
            ),
        ],
        side="buy" if pick == "Buy now" else "wait",
    )
    side = "buy" if pick == "Buy now" else "wait"
    color = TEAL if side == "buy" else BLUE
    heading(
        "Range of possible balances",
        "The band spans the 10th to 90th percentiles at each month. The line is the median.",
    )
    explain_row(("P10", "p10"), ("Median", "median"), ("P90", "p90"), side=side)
    base = alt.Chart(df).encode(x=alt.X("Month:Q", axis=alt.Axis(grid=False, tickMinStep=1)))
    band = base.mark_area(color=color, opacity=0.17).encode(
        y=alt.Y("P10 cash:Q", title=None, axis=alt.Axis(format="$,.0f")), y2="P90 cash:Q"
    )
    med = base.mark_line(color=color, point=True).encode(
        y="Median cash:Q",
        tooltip=["Month"]
        + [alt.Tooltip(f"{c}:Q", format="$,.2f") for c in ("P10 cash", "Median cash", "P90 cash")],
    )
    chart(band + med, "band", 230)
    heading(
        "When shortfalls happen",
        "First shortfall counts each year once. Negative cash counts every period below zero.",
    )
    explain_row(("First shortfall", "timing"), ("Negative cash", "ended"), side=side)
    long = df.melt(
        "Month", ["First shortfall (%)", "Negative cash (%)"], var_name="Measure", value_name="Percent"
    )
    bars = (
        alt.Chart(long)
        .mark_bar()
        .encode(
            x=alt.X("Month:O", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Percent:Q", title="Share of simulations (%)"),
            xOffset="Measure:N",
            color=alt.Color(
                "Measure:N",
                scale=alt.Scale(range=[RED, BLUE]),
                legend=alt.Legend(orient="bottom", title=None),
            ),
            tooltip=["Month", "Measure", alt.Tooltip("Percent:Q", format=".2f")],
        )
    )
    chart(bars, "timing", 205)
    if info["count"]:
        note(
            f"Through month 3, <b>{info['first']:,}</b> paths had already fallen below zero "
            f"({info['first']/info['count']:.1%} of all affected paths). "
            f"<b>{info['ended']:,}</b> ended the year below zero."
        )
    else:
        st.caption(
            "No shortfalls occurred in this sample. Other demand assumptions could produce different outcomes."
        )
    heading("Ending cash distribution")
    explain_row(("Simulated years", "paths"), ("Ending cash", "median"), side=side)
    frequencies, edges = np.histogram(paths[pick][:, -1], bins=35)
    dist = pd.DataFrame({"Low": edges[:-1], "High": edges[1:], "Paths": frequencies})
    chart(
        alt.Chart(dist)
        .mark_bar(color=color)
        .encode(
            x=alt.X("Low:Q", bin="binned", title="Cash ($)"),
            x2="High:Q",
            y="Paths:Q",
            tooltip=[
                alt.Tooltip("Low:Q", format="$,.2f"),
                alt.Tooltip("High:Q", format="$,.2f"),
                "Paths",
            ],
        ),
        "dist",
        195,
    )
    st.download_button(
        "Download monthly results",
        df.to_csv(index=False),
        f"monthly_{pick.replace(' ','_')}.csv",
        "text/csv",
    )


def display_stress(scenarios, report, custom):
    start, end = report["window"]
    heading(
        "Compare all six scenarios",
        f"Demand shocks apply in months {start}–{end}. The cost increase lasts all 12 months.",
    )
    explain_row(
        ("Demand change", "shock"),
        ("Historical test", "fred"),
        ("Shortfall rate", "risk"),
        ("Limit", "limit"),
    )
    frame = scenarios.reset_index()
    frame["Scenario"] = frame["Scenario"].map({**SCENARIOS, "Custom": f"Custom · {custom:.0%} drop"})
    limit = report["settings"]["acceptable_risk"] * 100
    bars = (
        alt.Chart(frame)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            y=alt.Y("Scenario:N", title=None, sort=None, axis=alt.Axis(labelLimit=130)),
            yOffset=alt.YOffset("Decision:N", sort=CHOICES),
            x=alt.X(
                "Shortfall %:Q",
                title="Simulated shortfall risk (%)",
                axis=alt.Axis(tickCount=7),
                scale=alt.Scale(domain=[0, max(1, limit, frame["Shortfall %"].max())]),
            ),
            color=alt.Color(
                "Decision:N", scale=alt.Scale(domain=CHOICES, range=[BLUE, TEAL]), legend=None
            ),
            tooltip=["Scenario", "Decision", alt.Tooltip("Shortfall %:Q", format=".2f")],
        )
    )
    rule = (
        alt.Chart(pd.DataFrame({"limit": [limit]}))
        .mark_rule(strokeDash=[4, 4], color=RED)
        .encode(x="limit:Q")
    )
    legend()
    chart(bars + rule, "stress", 310)
    st.caption(
        f"The dashed line marks your {limit:g}% limit. Historical stress uses a {report['shock']:.2%} drop as an assumption about jobs lost."
    )
    with st.expander("View the numbers for all scenarios"):
        st.caption(
            "The explanation buttons use Buy now for your currently selected scenario. Each column uses the same calculation for all rows."
        )
        metric_table(
            frame.round(2), [None, None, "risk", "median", "p10", "p90", "minimum_cash", "extra"]
        )
    st.caption(
        "Min start includes the purchase where applicable. Extra needed is the gap from current starting cash."
    )


def display_reserves(engine, p, paths, budget, summary):
    heading(
        "Starting cash by risk limit",
        "Each value includes the initial purchase if you buy. Lower limits require at least as much cash.",
    )
    needs = {d: engine.cash_needed(v, p["initial_cash"]) for d, v in paths.items()}
    target = p["acceptable_risk"]
    amounts = sorted({0.0, 0.01, 0.05, 0.10, 0.20, target})
    table = [
        {
            "Risk limit": f"{rate:.0%}",
            **{d: cash(engine.minimum_reserve(v, rate)) for d, v in needs.items()},
        }
        for rate in amounts
    ]
    metric_table(pd.DataFrame(table), ["limit", ("minimum_cash", "wait"), "minimum_cash"])
    explain_row(("Starting cash", "cash"), ("Shortfall risk", "risk"))
    heading("How cash affects shortfall risk")
    high = max(1, p["initial_cash"], *(v.max() for v in needs.values()))
    xs = np.unique(np.r_[np.linspace(0, high, 300), summary["Min start $"].values, p["initial_cash"]])
    records = []
    for d, v in needs.items():
        rates = 1 - np.searchsorted(np.sort(v), xs, side="right") / len(v)
        records.extend({"Decision": d, "Cash": x, "Risk": r} for x, r in zip(xs, rates))
    legend()
    lines = (
        alt.Chart(pd.DataFrame(records))
        .mark_line(interpolate="step-after", strokeWidth=2.5)
        .encode(
            x=alt.X("Cash:Q", title="Starting cash", axis=alt.Axis(format="$,.0f")),
            y=alt.Y("Risk:Q", title=None, axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, 1])),
            color=alt.Color(
                "Decision:N", scale=alt.Scale(domain=CHOICES, range=[BLUE, TEAL]), legend=None
            ),
            tooltip=[
                "Decision",
                alt.Tooltip("Cash:Q", format="$,.2f"),
                alt.Tooltip("Risk:Q", format=".2%"),
            ],
        )
    )
    rule = (
        alt.Chart(pd.DataFrame({"limit": [target]}))
        .mark_rule(strokeDash=[4, 4], color=RED)
        .encode(y="limit:Q")
    )
    chart(lines + rule, "reserve")
    explain_row(("Operating reserve", "reserve"), ("Price ceiling", "ceiling"))
    op = budget["Operating reserve $"]
    ceiling = budget["Max price $"]
    if pd.isna(ceiling):
        note(
            f"Even a free machine would require {cash(op)} in operating reserves under these assumptions."
        )
    else:
        note(
            f"{cash(p['initial_cash'])} starting cash − {cash(op)} operating reserve = <b>{cash(ceiling)} maximum upfront price</b> at the {target:.0%} limit."
        )
    st.caption(
        "This ceiling assumes the same per-job savings and monthly upkeep at every purchase price. It measures liquidity, not investment value."
    )


def display_sensitivity(report):
    heading(
        "Which assumptions matter most?",
        "This comparison uses normal demand with no stress. Each test changes one input and keeps the others fixed.",
    )
    pick = st.radio("Decision", ["Buy now", "Wait"], horizontal=True, key="sensitivity_choice")
    metric = st.radio("Measure", ["Median change $", "Risk change (pp)"], horizontal=True)
    side = "buy" if pick == "Buy now" else "wait"
    explain_row(("Median change", "sensitivity"), ("Percentage points", "pp"), side=side)
    df = report["sensitivity"].loc[pick].reset_index()
    subset = df[df["Change %"].isin([-20, 20])].copy()
    subset["Shift"] = np.where(subset["Change %"] < 0, "−20%", "+20%")
    bars = (
        alt.Chart(subset)
        .mark_bar()
        .encode(
            y=alt.Y("Input:N", title=None),
            yOffset="Shift:N",
            x=alt.X(f"{metric}:Q", title=metric, axis=alt.Axis(tickCount=5)),
            color=alt.Color(
                "Shift:N",
                scale=alt.Scale(domain=["−20%", "+20%"], range=["#9772CC", TEAL]),
                legend=alt.Legend(orient="bottom", title="Change in input"),
            ),
            tooltip=["Input", "Shift", alt.Tooltip(f"{metric}:Q", format=",.2f")],
        )
    )
    if subset[metric].fillna(0).abs().max() == 0:
        note("The displayed changes produce no difference in this measure for these simulations.")
    else:
        chart(bars, "sensitivity", 275)
    st.caption("pp means percentage points. Price and demand move independently in this model.")
    table = df.pivot(index="Input", columns="Change %", values=metric).round(2)
    table.columns = [f"{v:+d}%" if v else "0%" for v in table.columns]
    with st.expander("See all five input changes"):
        metric_table(
            table.reset_index(),
            [None]
            + [("pp" if metric.startswith("Risk") else "sensitivity", side, "Normal demand")] * 5,
            {
                "Price per job": "ticket",
                "Cost per job": "cost",
                "Starting cash": "cash",
                "Monthly fixed cost": "fixed",
                "Equipment price": "equipment",
                "Demand": "jobs",
            },
        )
    if df[metric].isna().any():
        st.caption(
            "Blank entries were skipped because the assumed savings exceed the reduced job cost."
        )
    st.download_button(
        "Download all sensitivity tests", report["sensitivity"].to_csv(), "sensitivity.csv", "text/csv"
    )


def methodology(report):
    heading("How the estimates work")
    explain_row(
        ("Simulated years", "paths"),
        ("Contribution", "margin"),
        ("Monthly cash change", "net"),
        ("Risk limit", "limit"),
        ("Historical stress", "fred"),
    )
    st.markdown("""
**1. Simulate jobs.** Each of 10,000 paths contains 12 independent monthly draws from a triangular distribution.
The inputs are the lowest, most likely and highest job counts. The model rounds each draw to a whole job.
Seed 42 makes model comparisons repeatable. Both decisions use the same jobs in each scenario.

**2. Apply a disruption.** A demand drop removes jobs with the selected probability in each affected month.
The cost scenario raises direct costs by 15% for the entire year. It keeps savings fixed in dollars.
Each scenario is tested separately.

**3. Track cash.** Buying subtracts the equipment price at month 0. Waiting means no purchase all year.
""")
    st.code(
        "Monthly net = jobs × (price − direct cost + savings)\n              − fixed expenses − maintenance\nNext balance = current balance + monthly net",
        language=None,
    )
    st.markdown("""
**4. Measure shortfalls.** Any negative opening or month-end balance counts once per path. Exactly zero is allowed.
The funding gap is the amount needed to bring the lowest balance to zero. Time below zero counts negative
month-ends, excluding month 0, and averages only across affected paths.

**5. Set a limit.** For each path the model finds the starting cash needed to avoid a shortfall.
It sorts these amounts and covers enough paths to meet your selected risk limit. Changing the limit changes
the required reserve and price ceiling. It leaves the cash paths unchanged.
""")
    heading("Source and scope")
    st.markdown(
        f"""The [U.S. Census Quarterly Services Survey via FRED](https://fred.stlouisfed.org/series/REV8111TAXABL144QNSA)
reports national automotive repair and maintenance revenue. The public dataset shows a **{report['shock']:.2%}**
decline between Q2 2019 and Q2 2020. Using it as a job loss rate is a hypothetical stress test.
The default business figures are fictional. No company records were used to validate the estimates.

The model assumes same-month receipts and payments, no seasonal pattern, and continued operation even
after a shortfall. It omits financing, taxes, owner draws, resale, within-month timing and changes in demand
caused by prices. A 0% result means no shortfall in this sample. Use for scenario planning only.
"""
    )
    with st.expander("Active settings and reproducibility"):
        st.json(
            {
                **report["settings"],
                "shock_window": list(report["window"]),
                "scenario": st.session_state.plan["scenario"],
                "custom_drop_percent": st.session_state.plan["drop"],
            }
        )


# Navigation and page styles
def style():
    global TEAL, BLUE, RED
    sheet = (ROOT / "theme.css").read_text(encoding="utf-8")
    dark = getattr(getattr(st.context, "theme", None), "type", "light") == "dark"
    if dark:
        TEAL, BLUE, RED = "#52CDB8", "#90A9FF", "#FFB268"
        sheet += """
        :root{--ink:#f0f3fd;--soft:#bdc9df;--blue:#a3b8ff;--teal:#65d6c0;--orange:#ffb268;
        --warm:#ffc783;--wash:#10192a;--paper:#18253b;--edge:#32445e;--mint:#223961;
        --sea:#133e40;--muted:#33465f;--peach:#643719}
        .result{background:#122d56;border:1px solid #425777}
        .st-key-intro .shop{background:#f4f7ff;border-radius:14px;padding:8px}
        """
    st.html("<style>" + identity.fonts() + sheet + "</style>")


def go(page, view=None):
    st.session_state.page = page
    if view:
        st.session_state.detail = view


def apply(changes, source="Your estimates"):
    st.session_state.plan.update(changes)
    st.session_state.source = source
    st.session_state.history = []
    go("Overview")


def load_preset(number):
    values = DEFAULTS.copy()
    if number == 0:
        values.update(cash=5000.0, window=(4, 6), limit=5, scenario="Normal")
    elif number == 1:
        values.update(window=(1, 3), limit=5)
    elif number == 2:
        values.update(limit=5)
    apply(values, f"Example {number} · Fictional shop" if number else "Normal example")


def title(label, name, subtitle):
    st.markdown(
        f'<div class="eyebrow">{label}</div><h1 class="ctitle">{name}</h1><div class="meta">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def header():
    with st.container(key="topbar"):
        brand, *buttons = st.columns(
            [2.8, 0.84, 1.01, 0.92, 0.92, 1.16], vertical_alignment="center", gap="small"
        )
        brand.html(
            f'<div class="brand"><img src="{identity.MARK_URI}" width="38" height="38" alt="">Cashflow Lab <span class="version">{BUILD}</span></div>'
        )
        for item, col in zip(["About", "Overview", "Explore", "Tutorial"], buttons):
            col.button(
                item,
                key="nav" + item,
                type="primary" if st.session_state.page == item else "secondary",
                width="stretch",
                on_click=go,
                args=(item,),
            )
        return buttons[-1].button(
            "Ask guide", icon=":material/chat_bubble_outline:", width="stretch", key="openGuide"
        )


def about():
    """A public introduction. The story is fixed and separate from visitors' estimates."""
    with st.container(key="intro"):
        left, right = st.columns([1.08, 1], vertical_alignment="center", gap="medium")
        with left:
            st.html(
                """<div class="eyebrow">About Cashflow Lab</div>
            <h1 class="intro-title">Can your business<br>afford it <em>right now?</em></h1>
            <div class="intro-copy">Cashflow Lab helps small service businesses decide whether to buy equipment now or wait a year. Try a slow season and see if there’s enough cash to keep paying the bills.</div>"""
            )
            with st.container(horizontal=True, gap="small"):
                st.button(
                    "Open simulator",
                    type="primary",
                    on_click=go,
                    args=("Overview",),
                    icon=":material/arrow_forward:",
                    icon_position="right",
                )
                st.button("Try the tutorial", on_click=go, args=("Tutorial",))
        with right:
            st.html(
                f'<img class="shop" alt="Illustration of a neighborhood detailing shop and its blue service van." src="{identity.workshop()}">'
            )
    st.html("""<div class="story"><div><div class="folio">The detailing shop · A fictional case</div>
    <h2>A better year can still start with a cash shortage.</h2></div>
    <p>A detailer has <b>$2,100</b>. A new machine costs <b>$2,000</b> and cuts supply costs by $15 a job. That leaves just <b>$100</b> on day one. If business slows down in February, savings from a busy summer arrive too late to cover February’s bills. That’s why the simulator checks cash throughout the year.</p></div>
    <div class="how"><h2>How to use it</h2><div class="steps">
    <div><div class="chapter">01 / Set up</div><h3>Start with a typical month</h3><p>Choose <b>Edit numbers</b>. Estimate jobs, sales, costs, and the price of the equipment. An appointment, a haircut or a lawn visit can each count as one job.</p></div>
    <div><div class="chapter">02 / Compare</div><h3>Put both choices to the test</h3><p>Choose <b>Change scenario</b> to try fewer bookings or higher costs. The simulator tests buying and waiting against the same bookings across 10,000 possible years.</p></div>
    <div><div class="chapter">03 / Review</div><h3>Find the tight months</h3><p>Check how often cash dips below zero, then open <b>Explore</b> to see when. Use the question marks to explain a figure and <b>Save worksheet</b> to keep your comparison.</p></div>
    </div></div>""")
    with st.expander("What the simulator can and cannot tell you"):
        st.write(
            "A shortfall means cash falls below zero immediately or at a month-end. A shortfall can signal a need for funding even if the year ends well. The simulation allows the business to keep operating through the gap."
        )
        st.write(
            "These examples use estimates. The model assumes customers pay in the month of service and excludes loans, taxes, resale and payment timing within each month. The optional historical test uses a national revenue change as a hypothetical drop in jobs."
        )
        st.button("See methods and data", on_click=go, args=("Explore", "How it works"))
    with st.expander("How your information is used"):
        st.write(
            "You can use the fictional example without entering anything. The app server processes estimates and questions. The guide matches questions to prepared explanations with a bundled MiniLM model. It can misunderstand a question. No third-party AI service receives your questions."
        )
        st.write(
            "Use rounded figures and leave out private details. Worksheets and CSV files contain your estimates, so review them before sharing."
        )


@st.dialog("Edit your numbers", width="large")
def edit_numbers():
    v = st.session_state.plan
    st.caption(
        "Use estimates in US dollars. A job can be a visit, an order or a sale. The server processes your inputs, so keep private details out."
    )

    st.caption("Explanations use the last applied values. Select Update results to apply edits.")

    def field(name, label, step, tip, integer=False):
        st.html(f'<div class="cl-field">{escape(label)}{learn(name)}</div>')
        return st.number_input(
            label,
            value=v[name],
            min_value=0 if integer else 0.0,
            max_value=100000 if integer else 1e8,
            step=step if integer else float(step),
            key="edit_" + name,
            label_visibility="collapsed",
            help=tip,
        )

    with st.form("edit_form", border=False):
        updates = {}
        st.markdown("**1 · What do you have today?**")
        a, b = st.columns(2)
        with a:
            updates["cash"] = field(
                "cash",
                "Starting cash ($)",
                100,
                "Available business cash before paying for equipment.",
            )
        with b:
            updates["fixed"] = field(
                "fixed",
                "Fixed bills per month ($)",
                50,
                "Add rent, insurance and other bills you owe in a month with no jobs.",
            )
        st.markdown("**2 · How many jobs do you finish per month?**")
        for col, k, name in zip(
            st.columns(3),
            ["minimum", "mode", "maximum"],
            ["Quiet month", "Typical month", "Busy month"],
        ):
            with col:
                updates[k] = field(
                    k,
                    name,
                    1,
                    "Count paid jobs, using a realistic low, most likely count and high.",
                    True,
                )
        a, b = st.columns(2)
        with a:
            updates["ticket"] = field(
                "ticket", "Revenue per job ($)", 5, "Total paid sales divided by completed jobs."
            )
        with b:
            updates["cost"] = field(
                "cost",
                "Direct cost per job ($)",
                1,
                "Supplies, fuel and other cash costs that depend on jobs. Exclude fixed bills.",
            )
        st.markdown("**3 · What would the equipment change?**")
        for col, k, label, step, tip in zip(
            st.columns(3),
            ["equipment", "saving", "upkeep"],
            ["Upfront price ($)", "Cash saved per job ($)", "Monthly upkeep ($)"],
            [100, 1, 10],
            [
                "The whole price paid today.",
                "Only count a reduction in money spent. Time saved alone does not reduce expenses.",
                "New operating costs if you buy.",
            ],
        ):
            with col:
                updates[k] = field(k, label, step, tip)
        if st.form_submit_button("Update results", type="primary", width="stretch"):
            if not updates["minimum"] <= updates["mode"] <= updates["maximum"]:
                st.error("The typical job count must be between the quiet and busy counts.")
            elif updates["saving"] > updates["cost"]:
                st.error("Cash saved per job cannot exceed the direct cost per job.")
            else:
                apply(updates)
                st.rerun()


@st.dialog("Change scenario")
def change_scenario(shock):
    v = st.session_state.plan
    names = {**SCENARIOS, "FRED stress": f"Historical stress test ({shock:.2%} fewer jobs)"}
    scenario = st.selectbox(
        "What could change?",
        list(names),
        index=list(names).index(v["scenario"]),
        format_func=names.get,
    )
    drop = v["drop"]
    st.caption("Explanations reflect the applied dashboard until you select Apply scenario.")
    explain_row(("Demand change", "shock"), ("Historical test", "fred"), ("Direct cost", "cost"))
    if scenario == "Custom":
        drop = st.slider("Expected drop in jobs (%)", 0, 100, drop)
    if scenario == "FRED stress":
        st.caption(
            "The historical decline in national automotive revenue is a hypothetical decline in jobs here."
        )
    unchanged = scenario in ("Normal", "Cost/job +15%")
    window = st.slider("Affected months", 1, 12, v["window"], disabled=unchanged)
    st.caption(
        "This scenario applies all year."
        if unchanged
        else "Month 1 starts right after the purchase. Include both endpoints."
    )
    st.html(f'<div class="cl-field">Shortfall risk limit (%) {learn("limit")}</div>')
    limit = st.slider("Shortfall risk limit (%)", 0, 30, v["limit"], label_visibility="collapsed")
    st.caption(
        f"Allow at most {limit*100:,} of the 10,000 simulated years to fall below zero. This changes the cash target, not the bookings."
    )
    if st.button("Apply scenario", type="primary", width="stretch"):
        apply(
            dict(scenario=scenario, window=window, limit=limit, drop=drop),
            "Your estimates" if st.session_state.source == "Your estimates" else "Adjusted example",
        )
        st.rerun()
    with st.expander("Load a sample experiment"):
        st.caption(
            "These replace the current estimates with a fictional detailing business. Runs 1–3 assume 30% fewer jobs."
        )
        for n, desc in enumerate(
            [
                "Normal demand · $5,000 starting cash",
                "Run 1 · Months 1–3 · 5% limit",
                "Run 2 · Months 1–6 · 5% limit",
                "Run 3 · Months 1–6 · 1% limit",
            ]
        ):
            if st.button(desc, width="stretch"):
                load_preset(n)
                st.rerun()


def build_result(engine):
    v = st.session_state.plan
    start, end = v["window"]
    scenario, custom = v["scenario"], v["drop"] / 100
    args = dict(
        initial_cash=v["cash"],
        min_customers=v["minimum"],
        likely_customers=v["mode"],
        max_customers=v["maximum"],
        price=v["ticket"],
        variable_cost=v["cost"],
        fixed_cost=v["fixed"],
        investment=v["equipment"],
        savings=v["saving"],
        maintenance=v["upkeep"],
        acceptable_risk=v["limit"] / 100,
        simulations=10_000,
        months=12,
        start_month=start,
        duration=end - start + 1,
        seed=42,
    )
    if st.session_state.get("_args") != args or "_result" not in st.session_state:
        st.session_state["_result"] = engine.run_analysis(**args)
        st.session_state["_args"] = args.copy()
    report = st.session_state["_result"]
    p = report["settings"]
    custom_paths, _ = selected_paths(engine, report, "Custom", custom)
    custom_rows = pd.DataFrame(
        {
            d: engine.summarize(v, p["initial_cash"], p["acceptable_risk"])
            for d, v in custom_paths.items()
        }
    ).T
    custom_rows.index = pd.MultiIndex.from_product(
        [["Custom"], CHOICES], names=["Scenario", "Decision"]
    )
    scenarios = pd.concat([report["scenarios"], custom_rows])
    paths, loss = selected_paths(engine, report, scenario, custom)
    summary = scenarios.loc[scenario]
    operating = round(summary.loc["Buy now", "Min start $"] - p["investment"], 2)
    maximum = round(p["initial_cash"] - operating, 2)
    budget = {"Operating reserve $": operating, "Max price $": maximum if maximum >= 0 else np.nan}
    monthly, stats = {}, {}
    for d in CHOICES:
        monthly[d], stats[d] = timing(paths[d])
    label = SCENARIOS[scenario]
    if scenario in ("FRED stress", "Custom"):
        label += f" ({loss:.2%})"
    if scenario not in ("Normal", "Cost/job +15%"):
        label += f" in months {start}–{end}" if start != end else f" in month {start}"
    # The local guide uses the same scenario and simulated years as the charts.
    context = dict(
        scenario=label,
        inputs={
            k: p[k]
            for k in (
                "initial_cash",
                "investment",
                "price",
                "variable_cost",
                "fixed_cost",
                "maintenance",
                "savings",
                "min_customers",
                "likely_customers",
                "max_customers",
            )
        },
        risk_limit_pct=v["limit"],
        simulations=p["simulations"],
        fred_pct=report["shock"] * 100,
        effective_cost=round(p["variable_cost"] * (1.15 if scenario == "Cost/job +15%" else 1), 2),
        max_price=maximum if maximum >= 0 else None,
        operating_reserve=operating,
    )
    for d, key in zip(CHOICES, ["wait", "buy"]):
        row = summary.loc[d]
        context[key] = dict(
            needs=np.sort(engine.cash_needed(paths[d], p["initial_cash"])),
            **stats[d],
            risk_pct=round(row["Shortfall %"], 2),
            median=row["Median end $"],
            p10=row["P10 end $"],
            p90=row["P90 end $"],
            minimum=row["Min start $"],
            extra=row["Extra needed $"],
        )
    context["sensitivity"] = {}
    for side, decision in [("buy", "Buy now"), ("wait", "Wait")]:
        context["sensitivity"][side] = {}
        for metric in ["Risk change (pp)", "Median change $"]:
            col = report["sensitivity"].loc[decision][metric].dropna()
            if len(col):
                example = col.loc[col.index.get_level_values("Change %").isin([-20, 20])]
                name, shift = example.abs().idxmax()
                value = example.loc[(name, shift)]
                change = (
                    f"{value:+.2f} percentage points" if metric.startswith("Risk") else cash(value)
                )
                context["sensitivity"][side][
                    metric
                ] = f"Under normal demand, changing {name.lower()} by {shift:+d}% changes this measure by {change}."
    return report, paths, summary, scenarios, budget, monthly, stats, context


def overview(engine, results):
    report, paths, summary, scenarios, budget, monthly, stats, c = results
    p = report["settings"]
    v = st.session_state.plan
    buy, wait = c["buy"], c["wait"]
    limit = v["limit"]
    l, r = st.columns([1.8, 1.2], vertical_alignment="center")
    with l:
        title(
            f"{st.session_state.source} · 12 months",
            "Buy equipment or wait?",
            "",
        )
        st.html(
            f"""<div class="meta topline"><div>{cash(p["initial_cash"])} available {learn("cash")}</div><div>{cash(p["investment"])} purchase {learn("equipment")}</div><div>{c["scenario"]} {learn("fred" if v["scenario"]=="FRED stress" else "cost" if v["scenario"]=="Cost/job +15%" else "shock")}</div></div>"""
        )
    with r:
        with st.container(
            key="editOptions", horizontal=True, gap="small", horizontal_alignment="right"
        ):
            if st.button("Edit numbers", icon=":material/tune:", type="primary"):
                edit_numbers()
            if st.button("Change scenario", icon=":material/swap_horiz:"):
                change_scenario(report["shock"])
    verdict = {
        (False, False): "Both options exceed your risk limit.",
        (True, False): "Only waiting meets your risk limit.",
        (False, True): "Only buying meets your risk limit.",
        (True, True): "Both options meet your risk limit.",
    }[(wait["risk_pct"] <= limit, buy["risk_pct"] <= limit)]
    delta = buy["median"] - wait["median"]
    starting = p["initial_cash"] - p["investment"]
    trade = (
        f"Buying leaves {cash(starting)} right away."
        if starting >= 0
        else f"The purchase leaves an immediate {cash(-starting)} gap."
    )
    if delta:
        trade += f" After a year, median cash is {cash(abs(delta))} {'higher' if delta>0 else 'lower'} than if you wait."
    else:
        trade += " Both options end the year with the same median cash."
    extra = buy["extra"]
    sub = f'Includes the {cash(p["investment"])} purchase'
    if extra:
        sub = f"{cash(extra)} above your starting cash"
    before, after = trade.split(". ", 1)
    st.html(
        f"""<div class="result {'ok' if buy['risk_pct']<=limit and wait['risk_pct']<=limit else ''}"><div><div class="eyebrow">Your {limit}% shortfall limit {learn("limit")}</div>
    <div class="result-title">{verdict}</div><div class="result-copy">{before}. {learn("opening")}<br>{after} {learn("delta")}</div></div>
    <div class="result-figure"><span>Starting cash needed to buy {learn("minimum_cash")}</span><strong>{cash(buy["minimum"])}</strong><span>{sub} {learn("extra" if extra else "equipment")}</span></div></div>"""
    )
    left, right = st.columns([1.6, 1], gap="medium")
    with left, st.container(key="trajectory"):
        labels = "".join(
            f'<div class="meta"><i class="keydot" style="background:{color}"></i>{d} <b>{cash(result["median"])}</b>{learn("median",side)}</div>'
            for d, color, result, side in zip(CHOICES, [BLUE, TEAL], [wait, buy], ["wait", "buy"])
        )
        st.html(
            f'<div class="cl-head">Cash over the year</div><div class="meta">Median balances · month 0 is the day you decide</div><div class="balance">{labels}</div>',
        )
        df = pd.DataFrame({"Month": range(13), **{k: v["Median cash"] for k, v in monthly.items()}})
        lines = df.melt("Month", var_name="Decision", value_name="Cash")
        line = (
            alt.Chart(lines)
            .mark_line(
                point=alt.OverlayMarkDef(filled=True, size=37, stroke="white", strokeWidth=1.1),
                strokeWidth=2.8,
            )
            .encode(
                x=alt.X(
                    "Month:Q",
                    scale=alt.Scale(domain=[0, 12]),
                    axis=alt.Axis(values=[0, 2, 4, 6, 8, 10, 12], grid=False, title="Month"),
                ),
                y=alt.Y("Cash:Q", title=None, axis=alt.Axis(format="$,.0f", tickCount=5)),
                color=alt.Color(
                    "Decision:N", scale=alt.Scale(domain=CHOICES, range=[BLUE, TEAL]), legend=None
                ),
                tooltip=["Decision", "Month", alt.Tooltip("Cash:Q", format="$,.2f")],
            )
        )
        zero = (
            alt.Chart(pd.DataFrame({"y": [0]}))
            .mark_rule(color="#909CA4", strokeDash=[4, 4])
            .encode(y="y:Q")
        )
        chart(zero + line, "overview", 184)
    with right, st.container(key="riskbox"):
        bars = "".join(
            f'<div class="risk-row"><div><i class="keydot" style="background:{color}"></i>{d} {learn("risk","buy" if d=="Buy now" else "wait")}<strong>{risk:.2f}%</strong></div><div class="track"><span style="width:{risk}%;background:{color}"></span><i style="left:{limit}%"></i></div></div>'
            for d, color, risk in zip(CHOICES, [BLUE, TEAL], [wait["risk_pct"], buy["risk_pct"]])
        )
        st.html(
            f"""<div class="cl-head">Risk of running short</div><div class="meta">Years with a negative balance at any checkpoint.</div>
        {bars}<div class="meta"><i class="marker"></i>Your limit is {limit}%. {learn("limit")}</div>""",
        )
        if st.button(
            "Explain this result",
            icon=":material/chat_bubble_outline:",
            key="askShort",
            width="stretch",
        ):
            ask_dialog(c, "Overview", "What is a cash shortfall?")
    with st.container(key="actions"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.button(
                "See cash needed",
                icon=":material/savings:",
                on_click=go,
                args=("Explore", "Cash needed"),
            )
            st.button(
                "Compare scenarios",
                icon=":material/compare_arrows:",
                on_click=go,
                args=("Explore", "Compare scenarios"),
            )
            st.button("Start tutorial", icon=":material/school:", on_click=go, args=("Tutorial",))
            export = scenarios.reset_index().copy()
            export["Demand start"], export["Demand end"] = report["window"]
            export["Custom drop %"], export["FRED drop %"] = v["drop"], c["fred_pct"]
            for key, val in p.items():
                export[key] = val
            st.download_button(
                "Export CSV",
                export.to_csv(index=False),
                "cashflow_scenarios.csv",
                "text/csv",
                icon=":material/download:",
            )
            st.download_button(
                "Save worksheet",
                edu.worksheet(c, st.session_state.source),
                "cashflow_worksheet.html",
                "text/html",
                icon=":material/print:",
                help="Download a printable copy with these estimates. Open in your browser to print or save as PDF.",
            )
    with st.expander("What does one job cover?"):
        operating_cards(c)
    with st.expander("Check the inputs and exact results"):
        explain_row(
            ("Starting cash", "cash"),
            ("Purchase price", "equipment"),
            ("Jobs", "jobs"),
            ("Demand drop", "shock"),
        )
        st.caption("Column explanations use Buy now for the active scenario.")
        st.write(
            f"Monthly jobs range from {v['minimum']} to {v['maximum']}, with {v['mode']} most likely."
        )
        metric_table(
            pd.DataFrame(
                [
                    {
                        "Decision": d,
                        "Starting balance": cash(monthly[d]["Median cash"].iloc[0]),
                        "Ending P10": cash(summary.loc[d, "P10 end $"]),
                        "Ending P90": cash(summary.loc[d, "P90 end $"]),
                        "Any shortfall": stats[d]["count"],
                        "Negative at end": stats[d]["ended"],
                    }
                    for d in CHOICES
                ]
            ),
            [None, "opening", "p10", "p90", "risk", "ended"],
        )
        st.caption(
            "P10 and P90 span the middle 80% of ending balances. The last two columns count simulated years."
        )
        explain_row(
            ("Fixed costs", "fixed"),
            ("Revenue per job", "ticket"),
            ("Direct cost", "cost"),
            ("Savings", "saving"),
            ("Upkeep", "upkeep"),
        )
        st.json(p)


VIEWS = ["Cash over time", "Compare scenarios", "Cash needed", "What matters most", "How it works"]


def explore(engine, results):
    report, paths, summary, scenarios, budget, monthly, stats, c = results
    title(
        "Analysis",
        "Explore the results",
        f'{c["scenario"]} · {cash(c["inputs"]["initial_cash"])} starting cash · {c["risk_limit_pct"]}% limit',
    )
    left, right = st.columns([2, 1], vertical_alignment="bottom")
    view = left.selectbox(
        "Choose an analysis", VIEWS, index=VIEWS.index(st.session_state.detail), key="choose_view"
    )
    st.session_state.detail = view
    if right.button("Change scenario", width="stretch", icon=":material/tune:"):
        change_scenario(report["shock"])
    with st.container(key="details"):
        if view == VIEWS[0]:
            display_simulation(paths, monthly, stats)
        elif view == VIEWS[1]:
            display_stress(scenarios, report, st.session_state.plan["drop"] / 100)
        elif view == VIEWS[2]:
            display_reserves(engine, report["settings"], paths, budget, summary)
        elif view == VIEWS[3]:
            display_sensitivity(report)
        else:
            methodology(report)
    st.button("Back to overview", icon=":material/arrow_back:", on_click=go, args=("Overview",))


def lesson_rows(rows):
    ss = st.session_state
    examples = edu.practice(
        ss.lesson,
        ss.get("practice_price", 2000),
        ss.get("practice_jobs", 20),
        ss.get("practice_decline", 30),
    )
    html = "".join(
        f'<div class="example-row"><div>{label}{edu.button(card,"Practice shop")}</div><b>{value}</b></div>'
        for (label, value), card in zip(rows, examples, strict=True)
    )
    st.html(f'<div class="example">{html}</div>')


def tutorial():
    lesson = st.session_state.lesson
    title(
        "Guided practice",
        "Your first equipment decision",
        "Follow a fictional detailing shop through four steps. Practice here without changing your dashboard.",
    )
    with st.container(key="lesson"):
        names = [
            "Count available cash",
            "Estimate jobs and costs",
            "Try a slow season",
            "Read the tradeoff",
        ]
        st.progress((lesson + 1) / 4, text=f"Step {lesson+1} of 4  ·  {names[lesson]}")
        l, r = st.columns([1.18, 1], gap="large")
        with l:
            if lesson == 0:
                heading("What can you spend today?")
                st.write(
                    "Start with cash the business can use today. Leave out unpaid invoices and money already set aside for other commitments."
                )
                st.write(
                    "Imagine you have $2,100 and want a $2,000 machine. The price is paid today. Waiting means keeping your current equipment for a year.".replace(
                        "$", r"\$"
                    )
                )
                st.caption(
                    "For your business, use an approximate available balance. Never enter account numbers."
                )
            elif lesson == 1:
                heading("What does one job leave you?")
                st.write(
                    "Divide sales by completed jobs to estimate revenue per job. Subtract supplies, fuel and costs tied to that job. The remainder pays monthly bills such as rent."
                )
                st.write(
                    "Estimate jobs for a quiet, typical and busy month. The example uses 10, 20 and 35. Use paid appointments, orders or visits consistently."
                )
                st.caption(
                    "For equipment savings, count money you would actually stop spending. Include any new upkeep."
                )
            elif lesson == 2:
                heading("What happens if bookings slow down?")
                st.write(
                    "Imagine a slump starting the day after you buy. Move the slider to see how fewer jobs affect one typical month. Your dashboard also tests months with unusually high or low bookings."
                )
                st.write(
                    "A 1% risk limit means you accept at most 100 out of 10,000 simulated years with a negative balance at any checkpoint."
                )
                st.caption("The dashboard lets you choose the first and last months of the slowdown.")
            else:
                heading("Can a good year still have a bad month?")
                st.write(
                    "Yes. In Run 3, buying leaves more cash at year-end in the middle outcome, but cash drops below zero much more often during the year. A shortfall means you would need extra money at that point."
                )
                st.write(
                    "The example uses six months of 30% fewer jobs. Neither decision meets the 1% target. In your own comparison, check the low months before focusing on the ending balance."
                )
                st.caption(
                    "The model keeps operating after a shortfall. It does not include a loan or the cost of borrowing."
                )
        with r:
            if lesson == 0:
                price = st.slider("Try a purchase price ($)", 0, 3000, 2000, 100, key="practice_price")
                lesson_rows(
                    [
                        ("Available now", "$2,100"),
                        ("Purchase", cash(price)),
                        ("Left on day one", cash(2100 - price)),
                    ]
                )
                st.caption(
                    "There is a funding gap before the first job."
                    if price > 2100
                    else "What bills come due before the next customer pays?"
                )
            elif lesson == 1:
                jobs = st.slider("Completed jobs this month", 0, 35, 20, key="practice_jobs")
                lesson_rows(
                    [
                        ("Sales at $120 each", cash(jobs * 120)),
                        ("Direct costs at $25 each", cash(jobs * 25)),
                        ("Fixed bills", "$1,500"),
                        ("Cash change before buying", cash(jobs * 95 - 1500)),
                    ]
                )
                st.caption("Try 15 jobs, then 16. At 16 jobs the shop covers its monthly bills.")
            elif lesson == 2:
                decline = st.slider("Drop in bookings (%)", 0, 60, 30, 5, key="practice_decline")
                jobs = round(20 * (1 - decline / 100))
                lesson_rows(
                    [
                        ("Jobs left from 20", jobs),
                        ("Cash per job after buying", "$110"),
                        ("Bills with upkeep", "$1,550"),
                        ("Month-end cash from $100", cash(100 + jobs * 110 - 1550)),
                    ]
                )
                st.caption(
                    r"The machine saves \$15 per job and adds \$50 in monthly upkeep. This example uses a single month."
                )
            else:
                lesson_rows(
                    [
                        ("Shortfall if waiting", "3.89%"),
                        ("Shortfall if buying", "57.38%"),
                        ("Starting cash to buy at 1%", "$3,910"),
                        ("Extra cash needed", "$1,810"),
                    ]
                )
                st.caption(
                    "These are the example results. You can return to your current settings or load Run 3."
                )
        if lesson < 3:
            note(
                [
                    "Try it yourself. Move the price above the available cash, then back down.",
                    "For a different service, replace one detailing job with a haircut, lawn visit or cleaning appointment.",
                    "Try a 35% drop. When the shop finishes only 13 jobs, the month ends below zero.",
                ][lesson]
            )
        else:
            note(
                "<b>Apply it to your business.</b> On Overview, choose Edit numbers. Use your own estimates, then compare Normal demand with a Custom demand drop. Check Explore → Cash needed to see the minimum starting balance."
            )

        def jump(i):
            st.session_state.lesson = i

        with st.container(horizontal=True):
            if lesson:
                st.button("Back", on_click=jump, args=(lesson - 1,), icon=":material/arrow_back:")
            if lesson < 3:
                st.button(
                    "Next step",
                    type="primary",
                    on_click=jump,
                    args=(lesson + 1,),
                    icon=":material/arrow_forward:",
                    icon_position="right",
                )
                st.button("Return to overview", on_click=go, args=("Overview",))
            else:
                st.button("Use my current settings", type="primary", on_click=go, args=("Overview",))
                st.button("Replace inputs with Run 3", on_click=load_preset, args=(3,))
                st.button("Restart tutorial", on_click=jump, args=(0,))


@st.cache_resource
def local_assistant():
    from assistant import Matcher

    return Matcher()


def respond(question, page, context, matcher):
    history = st.session_state.history
    prior = history[-1]["topic"] if history and history[-1]["page"] == page else None
    try:
        topic, reply = guide.answer(question, context, matcher, prior)
    except Exception:
        if matcher is None:
            raise
        matcher = None
        topic, reply = guide.answer(question, context, None, prior)
    mode = "Cashflow guide" if matcher is not None else "Keyword guide"
    if topic.startswith("test_"):
        mode = "What-if calculation"
    prev = history[-1] if history and history[-1]["page"] == page else None
    reply, link = edu.chat_response(question, topic, reply, st.session_state._books, prev)
    st.session_state.history = (
        history
        + [dict(question=question, answer=reply, topic=topic, mode=mode, page=page, lesson=link)]
    )[-6:]


@st.dialog("Cashflow guide", icon=":material/chat_bubble_outline:")
def ask_dialog(context, page, initial=None):
    try:
        matcher = local_assistant()
    except Exception:
        matcher = None
    if matcher is not None:
        st.caption(
            "MiniLM matches questions to explanations using your dashboard numbers. It runs on this app’s server without an external AI service."
        )
    else:
        st.caption(
            "Keyword mode · MiniLM is unavailable. Check the model files and requirements. Calculations still use your dashboard numbers."
        )
    if page.startswith("Tutorial"):
        st.caption("Practice sliders are separate. Answers use the current Overview settings.")
    if initial:
        note(escape(guide.explain(initial, context)))
        explain_row(("Buying", "risk"))
        explain_row(("Waiting", "risk"), side="wait")
    suggestions = ["How much can I spend?", "What is a risk limit?"]
    if page.startswith("Tutorial"):
        suggestions = ["What are fixed costs?", "How do I start without records?"]
    elif "Cash over time" in page:
        suggestions = ["What is P10?", "When is the first shortfall?"]
    elif "What matters" in page:
        suggestions = ["What is sensitivity?", "What are percentage points?"]
    elif page == "Overview" and not initial:
        suggestions = ["What is a shortfall?", "How much can I spend?"]
    question = None
    with st.container(horizontal=True, gap="small"):
        for suggestion in suggestions:
            if st.button(suggestion):
                question = suggestion
    area = st.container(height=260, autoscroll=True, border=True)
    typed = st.chat_input("Ask about a number or term…", max_chars=500)
    left, right = st.columns([3, 1], vertical_alignment="center")
    left.caption("Use rounded examples. Keep private details out.")
    if right.button("Clear", key="clear_history"):
        st.session_state.history = []
    question = (typed or question or "").strip()
    if question:
        with st.spinner("Reading your question…"):
            respond(question, page, context, matcher)
    with area:
        if not st.session_state.history:
            st.write("What would you like to understand?")
            st.caption(
                "Ask about a term, then try “How does that affect my business?” or “What can I change?”"
            )
        for item in st.session_state.history:
            st.text("You · " + item["question"])
            st.caption(item["mode"] + "  ·  " + item["page"])
            st.text(item["answer"])
            if item.get("lesson"):
                key, side = item["lesson"]
                card = st.session_state._books[side][key]
                st.html(f'<div class="gloss"><div>{escape(card.title)} {learn(key,side)}</div></div>')


def main():
    st.set_page_config(
        page_title=f"Cashflow Lab {BUILD}", page_icon=":material/stacked_line_chart:", layout="wide"
    )
    for name, value in dict(
        page="Overview" if st.query_params.get("page", "").lower() == "overview" else "About",
        detail=VIEWS[0],
        source="Example 3 · Fictional shop",
        lesson=0,
        plan=DEFAULTS.copy(),
        history=[],
    ).items():
        st.session_state.setdefault(name, value)
    style()
    ask = header()
    engine = load_engine()
    results = build_result(engine)
    st.session_state._current = results[-1]
    st.session_state._books = {side: edu.lessons(results[-1], side) for side in ("buy", "wait")}
    page = st.session_state.page
    if page == "Overview":
        overview(engine, results)
    elif page == "About":
        about()
    elif page == "Explore":
        explore(engine, results)
        page += " · " + st.session_state.detail
    else:
        tutorial()
        page += f" · Step {st.session_state.lesson+1}"
    st.markdown(
        '<div class="cl-tail"><b>Cashflow Lab</b> &nbsp; · &nbsp; 10,000 simulated years · Use the ? buttons to explain a number. Keep sensitive information out of your estimates.</div>',
        unsafe_allow_html=True,
    )
    if ask:
        ask_dialog(results[-1], page)


if __name__ == "__main__":
    main()
