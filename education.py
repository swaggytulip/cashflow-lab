"""Plain-language finance lessons. No Streamlit state, network access or model-generated arithmetic."""

from dataclasses import dataclass
from html import escape
from math import ceil
from uuid import uuid4
from guide import money as usd

HEADINGS = ("What it means", "How it’s calculated", "With these numbers", "Why it matters", "What to try")


@dataclass(frozen=True)
class Lesson:
    title: str
    definition: str
    calculation: str
    example: str
    impact: str
    action: str

    def sections(self):
        return tuple(
            zip(HEADINGS, (self.definition, self.calculation, self.example, self.impact, self.action))
        )


def button(card, scope="Current scenario"):
    """Use native browser popovers. No rerun, no script and no private values in attributes."""
    uid = "fin" + uuid4().hex
    title = escape(card.title)
    parts = "".join(
        f"<section><h4>{label}</h4><p>{escape(text)}</p></section>" for label, text in card.sections()
    )
    return (
        f'<button type="button" class="learnbtn" popovertarget="{uid}" title="Explain this · {title}" aria-label="Explain this · {title}"></button>'
        f'<article popover="auto" id="{uid}" class="learnpanel" role="dialog" aria-labelledby="{uid}h">'
        f'<header><div><small>{escape(scope)}</small><h3 id="{uid}h">{title}</h3></div>'
        f'<button type="button" aria-label="Close explanation" popovertarget="{uid}" popovertargetaction="hide">×</button></header>'
        f"{parts}</article>"
    )


def operating(p, unit, buy):
    rate = p["price"]
    savings = p["savings"] if buy else 0
    upkeep = p["maintenance"] if buy else 0
    per_job = round(rate - unit + savings, 2)
    bills = round(p["fixed_cost"] + upkeep, 2)
    count = (
        0 if bills == 0 else (ceil(round(bills * 100) / round(per_job * 100)) if per_job > 0 else None)
    )
    return per_job, bills, count


def lessons(c, side="buy"):
    p = c["inputs"]
    d = c[side]
    buying = side == "buy"
    option = "Buy now" if buying else "Wait"
    other = c["wait" if buying else "buy"]
    cash = p["initial_cash"]
    price = p["investment"]
    jobs = p["likely_customers"]
    fee = p["price"]
    base = p["variable_cost"]
    unit = c["effective_cost"]
    save = p["savings"]
    upkeep = p["maintenance"]
    fixed = p["fixed_cost"]
    margin, bills, needed = operating(p, unit, buying)
    start = cash - (price if buying else 0)
    n = c["simulations"]
    limit = c["risk_limit_pct"]
    count = d["count"]
    target = d["minimum"]
    gap = d["extra"]
    possible = c["max_price"]
    delta = c["buy"]["median"] - c["wait"]["median"]
    diff = d["risk_pct"] - limit
    out = {}

    def add(key, title, meaning, formula, example, impact, action):
        out[key] = Lesson(title, meaning, formula, example, impact, action)

    def decision(key, title, *args):
        add(key, f"{title} · {option}", *args)

    add(
        "cash",
        "Starting cash",
        "Money you can use before buying anything.",
        "Add available business balances. Subtract funds already committed elsewhere. Leave out unpaid invoices.",
        f"Your starting estimate is {usd(cash)}. If you buy, {usd(cash-price)} remains immediately.",
        "A profitable month can still start with too little cash to pay a supplier.",
        "Check the available balance and upcoming commitments. Enter the pre-purchase amount once.",
    )
    add(
        "equipment",
        "Equipment price",
        "The full cash payment made today.",
        "Add the quoted price, delivery and setup costs that are paid up front.",
        f"The {usd(price)} purchase changes your opening balance from {usd(cash)} to {usd(cash-price)}.",
        "The price reduces cash immediately. Savings only arrive as paid jobs are completed.",
        "Try a second quote under Edit numbers. Update its savings and upkeep too.",
    )
    add(
        "fixed",
        "Monthly fixed bills",
        "Costs due even in a month without sales, such as rent or insurance.",
        "Add recurring bills for one month. For an annual cost, divide by 12 for an average.",
        f"At zero jobs, you still owe {usd(fixed)} each month while waiting or {usd(fixed+upkeep)} after buying.",
        "Every extra dollar of fixed bills reduces cash by one dollar each month. Actual payment dates can create larger gaps.",
        "Check a quiet month’s bank statement for recurring charges. Test a lower bill only if you could actually reduce it.",
    )
    for key, name, field, note in [
        (
            "minimum",
            "Quiet month",
            "min_customers",
            "This lower bound affects how often bills may exceed sales. A simulated demand drop can push bookings even lower.",
        ),
        (
            "mode",
            "Typical month",
            "likely_customers",
            "The simulator favors this count. A typical month can differ from the average.",
        ),
        (
            "maximum",
            "Busy month",
            "max_customers",
            "An unrealistic high estimate can make later balances look too optimistic.",
        ),
    ]:
        add(
            key,
            name + " jobs",
            "Paid jobs completed in one month, using one consistent unit such as a visit or order.",
            "Estimate a realistic low, most likely count and high. The simulator draws counts between the bounds and rounds to whole jobs.",
            f"You entered {p[field]:,} jobs for this month type. At {usd(fee)} each that is {usd(p[field]*fee)} in sales before a slowdown.",
            note,
            "Compare with bookings you could actually complete. Include quiet periods when the business was open.",
        )
    add(
        "jobs",
        "Customer demand",
        "How many paid jobs you finish each month.",
        "Count completed visits or orders consistently. The model draws from your low, typical and high estimates.",
        f"Your estimates are {p['min_customers']}, {jobs} and {p['max_customers']} jobs before a slowdown.",
        "A quieter month spreads fixed bills across fewer paying customers.",
        "Try a quieter typical month. Check how the shortfall rate changes.",
    )
    add(
        "ticket",
        "Revenue per job",
        "Average cash collected from a completed job, before expenses.",
        "Divide sales collected by paid jobs over the same period. With no jobs, use a quoted price as an estimate.",
        f"At {jobs} jobs × {usd(fee)}, sales would be {usd(jobs*fee)} before costs.",
        "A higher price increases cash per job if bookings hold steady. This model does not predict how customers respond.",
        "Compare a recent busy and quiet month. Test a price change and a demand drop separately.",
    )
    add(
        "cost",
        "Direct cost per job",
        "Cash spent because one more job was completed, such as supplies or fuel.",
        "Divide total job-related costs by the number of completed jobs. Keep rent and upkeep separate.",
        f"Base cost is {usd(base)}. This scenario uses {usd(unit)} before equipment savings and {usd(unit-save)} after them.",
        f"At {jobs} jobs a $1 increase in cost reduces monthly cash by {usd(jobs)}.",
        "Use receipts to estimate supplies and travel per job. Test the higher-cost scenario.",
    )
    add(
        "saving",
        "Cash saved per job",
        "Spending the new equipment eliminates each time it is used.",
        "Subtract the new direct cost per job from the old one. Count only reductions in cash spent.",
        f"{usd(save)} × {jobs} jobs saves {usd(save*jobs)} before {usd(upkeep)} upkeep.",
        "A slow month gives the machine fewer opportunities to save money.",
        "Compare actual supply use per job. Try a smaller saving if the estimate is uncertain.",
    )
    add(
        "upkeep",
        "Monthly equipment upkeep",
        "Extra recurring costs that apply only after buying.",
        "Add expected service costs, replacement parts and recurring fees for a month.",
        f"With upkeep, monthly bills are {usd(fixed)} + {usd(upkeep)} = {usd(fixed+upkeep)}.",
        "Even with no bookings the machine may still carry a cost.",
        "Check the service schedule. Test the effect of a higher monthly allowance.",
    )
    decision(
        "opening",
        "Opening balance",
        "Cash left at the moment of the decision.",
        "Subtract today’s purchase from starting cash. Waiting has no purchase payment.",
        f"{usd(cash)} − {usd(price if buying else 0)} = {usd(start)}.",
        (
            "There is an immediate gap before the first sale."
            if start < 0
            else "This balance is available until customers pay. Exactly zero counts as meeting the model’s minimum."
        ),
        "Check which bills fall due before your first receipt. The model only checks opening and month-ends.",
    )
    decision(
        "margin",
        "Contribution per job",
        "What one more paid job leaves for fixed bills.",
        "Revenue per job minus scenario direct cost plus any savings from buying.",
        f"{usd(fee)} − {usd(unit)} + {usd(save if buying else 0)} = {usd(margin)} per job.",
        f"At {jobs} jobs, {usd(margin*jobs)} is left to cover {usd(bills)} in bills.",
        "Recheck job costs. A zero or negative contribution means extra jobs cannot add money toward bills.",
    )
    example = (
        f"{usd(bills)} ÷ {usd(margin)} rounds up to {needed} jobs per month."
        if margin > 0
        else (
            "With zero bills, zero jobs cover the bills. Check whether each extra job loses money."
            if bills == 0
            else "With a nonpositive contribution, no number of jobs covers these bills."
        )
    )
    decision(
        "break",
        "Monthly break-even jobs",
        "Minimum completed jobs needed to cover a month’s operating bills.",
        "Divide monthly bills by a positive contribution per job and round up to a whole job.",
        example,
        f"At {jobs} jobs, the monthly cash change would be {usd(jobs*margin-bills)}. This excludes the purchase payment.",
        "Compare this count with a quiet month. Test whether a different job price or lower spending closes the gap.",
    )
    net = save * jobs - upkeep
    payback = (
        "No upfront payment to recover."
        if price == 0
        else (
            f"At {jobs} jobs, {usd(net)} in monthly savings recovers {usd(price)} in {ceil(round(price*100)/round(net*100))} whole months."
            if round(net * 100) > 0
            else "Monthly savings after upkeep are zero or negative at this pace. There is no finite payback."
        )
    )
    add(
        "payback",
        "Simple payback",
        "Time for the machine’s savings to recover its price at a steady pace.",
        "Divide the price by monthly cash saved after upkeep, then round up. This illustration assumes the typical job count every month.",
        payback,
        "A short payback can still leave you unable to cover bills early on. Actual bookings vary.",
        "Try fewer typical jobs and compare the timing of the first shortfall.",
    )
    decision(
        "net",
        "Monthly cash change",
        "How much one month adds to or uses from the business balance.",
        "Paid jobs × contribution per job − monthly bills. The upfront payment is separate.",
        f"At a steady {jobs} jobs, {jobs} × {usd(margin)} − {usd(bills)} = {usd(jobs*margin-bills)}.",
        "A negative month uses available cash, even when the account stays above zero.",
        "Ask the guide what happens with fewer jobs. Compare that cash change with your opening balance.",
    )
    add(
        "limit",
        "Shortfall risk limit",
        "The largest share of simulated years with a funding gap that you choose to accept.",
        "Multiply the chosen percentage by the simulation count and round down to whole years.",
        f"{limit}% of {n:,} allows up to {int(n*limit/100):,} affected years.",
        "A tighter target can require more starting cash. It leaves the actual simulated job counts and shortfalls unchanged.",
        "Try another risk limit in Change scenario and compare the starting cash required for the same slowdown.",
    )
    decision(
        "risk",
        "Shortfall risk",
        "How often cash goes below zero at opening or a month-end, even if it recovers.",
        "Count each simulated year with a gap once. Divide by all simulated years and multiply by 100.",
        f"{count:,} ÷ {n:,} × 100 = {d['risk_pct']:.2f}%. Your limit is {limit}%.",
        (
            f"This is {abs(diff):.2f} percentage points {'above' if diff>0 else 'below'} your limit. "
            if diff
            else "This matches your limit. "
        )
        + (
            "A gap could delay paying bills even when year-end cash looks healthy."
            if count
            else "No observed shortfall does not guarantee future safety."
        ),
        "Open Cash over time to see when the first gap appears. Test a different starting balance.",
    )
    decision(
        "median",
        "Median ending cash",
        "The middle cash balance after 12 months, including starting funds.",
        "Sort year-end balances from lowest to highest. For an even count, average the two middle values.",
        f"The middle balance is {usd(d['median'])}. The other option has a median of {usd(other['median'])}.",
        f"{count:,} of {n:,} simulated years had a gap along the way. A year-end balance alone can miss this.",
        "Compare both shortfall rates and the lower end of the range before focusing on this number.",
    )
    add(
        "delta",
        "Difference in median ending cash",
        "How far apart the two typical year-end balances are.",
        "Subtract the waiting median from the buying median.",
        f"{usd(c['buy']['median'])} − {usd(c['wait']['median'])} = {usd(delta)}.",
        "The medians can come from different simulated years. The difference does not tell you how often buying wins.",
        "Check whether either option falls below zero early, then compare the two P10 balances.",
    )
    for key, pct in [("p10", 10), ("p90", 90)]:
        decision(
            key,
            f"P{pct} ending cash",
            f"The {pct}th percentile of simulated year-end balances.",
            f"Sort the balances and locate the {pct}% point, interpolating between adjacent values if needed.",
            f"P{pct} is {usd(d[key])}. The middle 80% runs from {usd(d['p10'])} to {usd(d['p90'])}.",
            (
                "The lower end helps you consider a difficult year. Worse outcomes are possible."
                if pct == 10
                else "The upper end describes a favorable outcome. Regular bills still come due in quieter years."
            ),
            "Compare the range under normal demand with an early slowdown.",
        )
    decision(
        "minimum_cash",
        "Minimum starting cash",
        "The smallest opening fund that meets your chosen risk limit in this sample.",
        "Find the cash each year needs to stay nonnegative, sort those amounts and cover all but the allowed years.",
        f"At {limit}% the target is {usd(target)}. "
        + (
            f"This includes {usd(price)} for equipment."
            if buying
            else "Waiting includes no upfront payment."
        ),
        (
            f"Your starting balance of {usd(cash)} is {usd(gap)} short."
            if gap
            else f"Your starting balance covers this target by {usd(cash-target)}."
        ),
        "Test the target as starting cash. Check another demand scenario to see whether it still works.",
    )
    decision(
        "extra",
        "Extra cash needed",
        "The difference you would need to close to reach the starting target.",
        "Subtract available cash from the minimum starting cash. Set negative results to zero.",
        f"Target {usd(target)}, available {usd(cash)}, additional cash {usd(gap)}.",
        "This is a gap against your chosen risk target. It is not the amount lost in every simulated year.",
        "Compare waiting, a lower equipment quote and a larger starting balance separately.",
    )
    add(
        "reserve",
        "Operating reserve",
        "Cash left for operations after paying for the machine at the purchase target.",
        "Subtract the equipment price from the minimum starting cash for buying.",
        f"{usd(c['buy']['minimum'])} − {usd(price)} = {usd(c['operating_reserve'])}.",
        "Paying the full available balance for equipment could leave early bills uncovered.",
        "Test a slowdown beginning in month one and compare the reserve with a later slowdown.",
    )
    add(
        "ceiling",
        "Equipment price ceiling",
        "Maximum upfront price consistent with your selected shortfall limit in this model.",
        "Subtract the operating reserve from available starting cash.",
        (
            f"{usd(cash)} − {usd(c['operating_reserve'])} = {usd(possible)}."
            if possible is not None
            else f"Available cash of {usd(cash)} is below the {usd(c['operating_reserve'])} reserve. Even free equipment misses this target."
        ),
        "This tests cash availability only. Savings and upkeep stay the same at every price.",
        "Compare a real quote with the ceiling, then enter the savings and upkeep for that specific machine.",
    )
    decision(
        "gap",
        "Median funding gap",
        "Typical depth of a shortfall among years with negative cash.",
        "For each affected year find how far the lowest balance went below zero. Take the median of those depths.",
        (
            f"The middle gap is {usd(d['gap'])} across {count:,} affected years."
            if count
            else "No gaps occurred. There is no affected-year median."
        ),
        "Frequency tells you how often bills might be hard to cover. Depth shows how much cash was missing.",
        "Compare the median with the largest gap to see how severe the less common years get.",
    )
    decision(
        "worst",
        "Largest funding gap",
        "The deepest dip below zero observed in any simulated year.",
        "Find the lowest balance across all years. Its distance below zero is the largest gap, or zero if none.",
        f"The largest observed gap is {usd(d['worst'])}.",
        "A rare severe gap could interrupt operations. The sample cannot bound every future outcome.",
        "Try a longer slowdown to see whether the largest gap changes.",
    )
    decision(
        "duration",
        "Time below zero",
        "Average number of negative month-ends among years with a gap.",
        "Count negative month-ends in each affected year and average those counts. Exclude opening from the count of months.",
        (
            f"{d['duration']:.2f} month-ends on average over {count:,} affected years."
            if count
            else "No affected years, so no duration can be computed."
        ),
        "Repeated gaps can put pressure on supplier payments. The months need not be consecutive.",
        "Check whether the first gap is early and test a different upfront payment.",
    )
    decision(
        "timing",
        "First shortfall",
        "When a year first goes below zero.",
        "For each month count years going negative for the first time and divide by all simulated years. Include opening as month zero.",
        f"Through month 3, {d['first']:,} of {n:,} years had already gone negative ({d['first']/n:.2%}).",
        "An early gap leaves little time for new bookings to rebuild cash.",
        "Compare a three-month slowdown at the start with one in months 4–6.",
    )
    decision(
        "ended",
        "Negative cash at a checkpoint",
        "Share of simulated years below zero at a particular time.",
        "Count negative balances at the chosen checkpoint and divide by all years. The same year may count at multiple checkpoints.",
        f"In month 12, {d['ended']:,} of {n:,} ended negative ({d['ended']/n:.2%}). Across the entire year, {count:,} had at least one gap.",
        "Recovering by year-end does not undo earlier missed payments. The model allows continued operations through a gap.",
        "Compare the first-shortfall bars with the share below zero later in the year.",
    )
    add(
        "shock",
        "Demand slowdown",
        "A temporary chance of losing each otherwise expected job.",
        "During the chosen months each potential job is removed with the selected probability. The number removed varies.",
        f"Current setting · {c['scenario']}. Month 1 starts after the purchase.",
        "Fewer jobs reduce sales and direct costs. Monthly bills continue even when bookings slow.",
        "Compare the same drop early and late in the year, keeping the other settings fixed.",
    )
    add(
        "fred",
        "Historical stress test",
        "A national revenue decline used as a hypothetical loss of bookings.",
        "Divide Q2 2020 national automotive service revenue by Q2 2019 revenue and subtract the result from one.",
        f"The included FRED data imply a {c['fred_pct']:.2f}% drop. Your selected scenario is {c['scenario']}.",
        "National revenue combines prices and sales volume. Your business might experience a different decline.",
        "Select Historical stress test. Then compare a custom drop based on your own experience.",
    )
    add(
        "paths",
        "Simulated years",
        "Possible sequences of jobs and cash balances based on the inputs.",
        "Draw 12 independent monthly job counts for each year. Apply the scenario, then compare both choices using the same bookings.",
        f"There are {n:,} simulated years per choice, with {jobs} jobs most likely before a slowdown.",
        "More trials can stabilize the estimate but cannot validate the inputs. The model omits seasonality and late payments.",
        "Repeat the comparison with different realistic low and high job counts.",
    )
    for key, metric, unit_name in [
        ("sensitivity", "Median change $", "median ending cash"),
        ("pp", "Risk change (pp)", "shortfall rate"),
    ]:
        values = c.get("sensitivity", {}).get(side, {}).get(metric)
        illustration = (
            values or "Select What matters most for a one-input comparison under normal demand."
        )
        decision(
            key,
            "Change in " + unit_name,
            "How much the " + unit_name + " moves when one assumption changes under normal demand.",
            (
                "Subtract the original rate from the new rate in percentage points. A move from 5% to 8% adds 3 points."
                if key == "pp"
                else "Subtract the original median from the median after changing one input, in dollars."
            ),
            illustration,
            "This shows which estimates deserve a closer look. Price changes do not automatically change demand in this test.",
            "Verify the most influential input with actual receipts or bookings. Then test a second assumption separately.",
        )
    return out


def practice(step, price=2000, jobs=20, decline=30):
    """Tutorial examples are independent of the current business settings."""
    if step == 0:
        return [
            Lesson(
                "Available cash",
                "The shop’s spendable balance today.",
                "Count cash available before paying for equipment.",
                "The shop starts with $2,100.",
                "Money reserved elsewhere cannot pay new bills.",
                "Move the purchase price above $2,100.",
            ),
            Lesson(
                "Equipment price",
                "An immediate payment for the machine.",
                "Add purchase, delivery and setup.",
                "The practice price is " + usd(price) + ".",
                "A higher payment leaves less for bills.",
                "Compare two machine prices.",
            ),
            Lesson(
                "Day-one balance",
                "Money left immediately after paying.",
                "Subtract the price from available cash.",
                f"$2,100 − {usd(price)} = {usd(2100-price)}.",
                "A negative amount means a gap before the first customer pays.",
                "Lower the price and check the balance again.",
            ),
        ]
    if step == 1:
        return [
            Lesson(
                "Monthly sales",
                "Money collected before costs.",
                "Multiply completed jobs by price.",
                f"{jobs} × $120 = {usd(jobs*120)}.",
                "Sales alone do not show how much is left.",
                "Try 15 jobs, then 16.",
            ),
            Lesson(
                "Monthly direct costs",
                "Costs that rise with bookings.",
                "Multiply jobs by cost per job.",
                f"{jobs} × $25 = {usd(jobs*25)}.",
                "One extra job costs $25 and brings in $120.",
                "Check what one extra job adds after supplies.",
            ),
            Lesson(
                "Fixed bills",
                "What the shop owes even when closed to bookings.",
                "Add monthly rent, insurance and recurring fees.",
                "The shop owes $1,500 each month.",
                "These bills continue at zero jobs.",
                "Set jobs to zero to see their effect.",
            ),
            Lesson(
                "Cash change",
                "What the month adds to cash while waiting.",
                "Subtract direct costs and bills from sales.",
                f"{jobs} × ($120 − $25) − $1,500 = {usd(jobs*95-1500)}.",
                "The shop needs 16 jobs to cover the month.",
                "Compare one more or one fewer job.",
            ),
        ]
    if step == 2:
        return [
            Lesson(
                "Bookings after the drop",
                "Appointments left during a slowdown.",
                "Multiply typical bookings by the share retained.",
                f"20 × {100-decline}% = {jobs} jobs.",
                "Fewer appointments leave less to pay the same bills.",
                "Set the drop to 35%.",
            ),
            Lesson(
                "Contribution per job",
                "Cash each service leaves for bills.",
                "Subtract supplies and add equipment savings.",
                "$120 − $25 + $15 = $110.",
                "Losing one booking removes $110 toward bills.",
                "Compare this with $95 before buying.",
            ),
            Lesson(
                "Bills with upkeep",
                "Monthly bills after buying.",
                "Add equipment upkeep to fixed bills.",
                "$1,500 + $50 = $1,550.",
                "Upkeep continues even if bookings fall.",
                "Compare with the bills in step two.",
            ),
            Lesson(
                "Month-end balance",
                "Cash left after one practice month.",
                "Add contributions to opening cash and subtract bills.",
                f"$100 + {jobs} × $110 − $1,550 = {usd(100+jobs*110-1550)}.",
                "A negative result means this month needs additional cash.",
                "Compare 30% and 35% drops.",
            ),
        ]
    return [
        Lesson(
            "Shortfall while waiting",
            "Years that fall below zero without buying.",
            "Count each affected year once and divide by all years.",
            "389 ÷ 10,000 = 3.89%.",
            "Waiting still exceeds the example’s 1% limit.",
            "Compare with the purchase risk.",
        ),
        Lesson(
            "Shortfall after buying",
            "Years that fall below zero after purchase.",
            "Count each affected year once and divide by all years.",
            "5,738 ÷ 10,000 = 57.38%.",
            "Only two finish negative. Earlier gaps still matter.",
            "Inspect Cash over time after loading Run 3.",
        ),
        Lesson(
            "Minimum starting cash",
            "Cash required before purchasing at the 1% limit.",
            "Find the balance covering all but 100 simulated years.",
            "$2,000 purchase + $1,910 reserve = $3,910.",
            "This covers the chosen risk target in this example.",
            "Ask the guide what happens starting with $3,910.",
        ),
        Lesson(
            "Extra cash needed",
            "Amount missing from the target.",
            "Subtract available funds from the required amount.",
            "$3,910 − $2,100 = $1,810.",
            "This is the difference from the starting target, not the purchase price.",
            "Compare the same experiment with a 5% limit.",
        ),
    ]


# Map plain-language questions and follow-ups to the same lesson used by the nearby button.
def chat_lesson(question, topic, previous=None):
    import re

    q = question.lower().replace("’", "'").strip()
    if topic.startswith("test_"):
        return None
    old = previous.get("lesson") if previous else None
    side = "wait" if re.search(r"\b(wait|waiting|without buying)\b", q) else "buy"
    lookups = [
        (r"\b(maintenance|upkeep)\b", "upkeep"),
        (r"cash saved|job savings", "saving"),
        (r"break.?even|jobs.*cover", "break"),
        (r"contribution|per.job margin|margin per job", "margin"),
        (r"monthly (net|cash change)|net cash flow", "net"),
        (r"price ceiling|maximum price", "ceiling"),
        (r"operating reserve", "reserve"),
        (r"extra (money|cash)|additional (cash|funds)", "extra"),
        (r"minimum (cash|starting)", "minimum_cash"),
        (r"starting cash|available cash", "cash"),
        (r"upfront (price|cost)|equipment (price|cost)", "equipment"),
        (r"direct cost|variable cost", "cost"),
        (r"fixed (bills?|expenses?|costs?)|rent|overhead", "fixed"),
        (r"revenue per job|average ticket", "ticket"),
        (r"p90|90th percentile", "p90"),
        (r"p10|10th percentile", "p10"),
        (r"percentage points?", "pp"),
        (r"worst|largest gap", "worst"),
        (r"how long.*negative|duration|time below", "duration"),
        (r"(median|typical) (funding )?gap", "gap"),
        (r"negative (at|by) (the )?end", "ended"),
        (r"first shortfall", "timing"),
        (r"median", "median"),
        (r"risk (limit|tolerance)|acceptable risk", "limit"),
        (r"shortfall|run short", "risk"),
    ]
    for pattern, key in lookups:
        if re.search(pattern, q):
            return key, side
    if old and re.search(
        r"^(why\b|tell me more|what (can|should) i (change|try|do)|what (does|is) (that|it)|how (is|do|does|will|can|did) (it|that|this|you|i calculate)|explain (it|that))",
        q,
    ):
        return old
    aliases = {
        "overview": "risk",
        "price": "ticket",
        "variable": "cost",
        "shortfall": "risk",
        "reduce": "risk",
        "range": "p10",
        "reserve": "minimum_cash",
        "depth": "gap",
        "paradox": "ended",
        "terms": "opening",
        "bars": "risk",
        "start": "cash",
        "limits": "paths",
    }
    return aliases.get(topic, topic), side


def chat_response(question, topic, reply, books, previous=None):
    import re

    link = chat_lesson(question, topic, previous)
    if not link or link[0] not in books[link[1]]:
        return reply, None
    card = books[link[1]][link[0]]
    text = question.lower()
    if re.search(
        r"how (does|do|will).*affect|impact|why.*(matter|important)|what does (that|it) mean for", text
    ):
        reply = f"{card.example} {card.impact}"
    elif re.search(r"calculat|formula|how did you get|how (is|was) (it|that) worked out", text):
        reply = f"{card.calculation} {card.example}"
    elif re.search(r"what (can|should) i (do|try|change)|how (do|can) i (lower|reduce|improve)", text):
        reply = f"{card.impact} {card.action}"
    elif re.search(r"^(why\??$|tell me more|explain (that|it))", text.strip()):
        reply = f"{card.impact} {card.action}"
    elif topic in ("unknown", "fixed", "price", "variable", "saving", "depth", "range") or link[0] in (
        "margin",
        "upkeep",
        "net",
        "equipment",
        "pp",
        "p90",
        "p10",
        "duration",
        "worst",
    ):
        reply = f"{card.definition} {card.example} {card.impact}"
    return reply, link


def worksheet(c, source):
    """Self-contained comparison for printing. No scripts, identifiers, chat history or remote resources."""
    p = c["inputs"]

    def column(key, label):
        d = c[key]
        margin, bills, count = operating(p, c["effective_cost"], key == "buy")
        opening = p["initial_cash"] - (p["investment"] if key == "buy" else 0)
        return label, [
            usd(opening),
            usd(margin),
            usd(bills),
            str(count) if count is not None else "Unreachable",
            f"{d['risk_pct']:.2f}%",
            usd(d["minimum"]),
            usd(d["extra"]),
            usd(d["median"]),
        ]

    labels = [
        "Day-one balance",
        "Cash per job toward bills",
        "Monthly bills",
        "Jobs to cover one month",
        "Any shortfall",
        "Required starting cash",
        "Additional cash needed",
        "Median ending balance",
    ]
    wait, buy = column("wait", "Wait"), column("buy", "Buy now")
    rows = "".join(
        f"<tr><th>{name}</th><td>{w}</td><td>{b}</td></tr>" for name, w, b in zip(labels, wait[1], buy[1])
    )
    result = [
        label
        for key, label in (("wait", "Waiting"), ("buy", "Buying"))
        if c[key]["risk_pct"] <= c["risk_limit_pct"]
    ]
    line = (
        "Both options meet"
        if len(result) == 2
        else result[0] + " meets" if result else "Neither option meets"
    ) + f" the {c['risk_limit_pct']}% risk limit in this scenario."
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cashflow Lab | Decision worksheet</title>
    <style>*{{box-sizing:border-box}}body{{max-width:740px;margin:24px auto;padding:0 12px;color:#162641;font:15px/1.42 Arial,sans-serif}}
    h1,h2{{letter-spacing:-.6px;margin:12px 0}}h2{{font-size:18px}}strong,small{{color:#3557ce}}header{{border-top:5px solid #008578;padding-top:12px}}
    table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}td,th{{padding:6px 5px;border-bottom:1px solid #ccd9da;text-align:right}}th:first-child{{text-align:left;font-weight:500}}thead{{color:#3557ce}}p{{margin:10px 0}}.line{{padding:4px 0 18px;border-bottom:1px solid #90a4aa}}footer{{margin-top:16px;color:#4f6570;font-size:12px}}@page{{margin:16mm}}@media print{{body{{margin:0;padding:0;font-size:11pt}}}}@media(max-width:500px){{body{{font-size:13px}}}}</style>
    <header><small>CASHFLOW LAB &nbsp; / &nbsp; {escape(source.upper())} &nbsp; / &nbsp; 12 MONTHS</small></header>
    <h1>Buy equipment or wait?</h1>
    <p>{escape(c["scenario"])} · {usd(p["initial_cash"])} starting cash · {usd(p["investment"])} purchase</p>
    <p>Monthly jobs before a slowdown range from {p["min_customers"]} to {p["max_customers"]}, with {p["likely_customers"]} most likely. Each job brings in {usd(p["price"])} and costs {usd(c["effective_cost"])} before savings. Buying saves {usd(p["savings"])} per job and adds {usd(p["maintenance"])} monthly upkeep.</p>
    <h2>{line}</h2>
    <table><thead><tr><th>Measure</th><th>Wait</th><th>Buy now</th></tr></thead><tbody>{rows}</tbody></table>
    <p><strong>Check the timing.</strong> Buying produced a negative balance at least once in {c['buy']['count']:,} of {c["simulations"]:,} simulated years. Of those, {c['buy']['ended']:,} ended below zero. A positive ending balance can hide an earlier gap.</p>
    <h2>Before deciding</h2>
    <p class="line">Which bill comes due before the next customer pays?</p><p class="line">Which assumption could I verify with a receipt, booking or quote?</p><p class="line">What would I test next, and what result would change my thinking?</p>
    <footer>Shortfall means cash below zero at opening or a month-end. Required cash includes the purchase when buying. Break-even jobs exclude the purchase. Results depend on the inputs. The model excludes financing, taxes and within-month timing. This worksheet contains your estimates. Review it before sharing.</footer></html>"""
    return html.encode("utf-8")
