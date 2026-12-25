"""Local, scenario-aware answers. All numeric claims come from the simulator or arithmetic."""

from collections import Counter
from math import log, sqrt, ceil
import re

TOPICS = {
    "bars": "bars graph lines chart orange marker colors",
    "overview": "explain these results what do numbers mean summarize this screen should I buy or wait compare decisions recommendation",
    "start": "how begin start use site app enter inputs actual figures numbers edit set up help example records estimates without data",
    "jobs": "how many customers jobs demand minimum most likely maximum typical orders appointments bookings visits seasonal seasonality",
    "price": "revenue income per job ticket sale customer average payment charge fee",
    "fixed": "fixed costs monthly bills overhead rent insurance subscriptions ongoing expense",
    "variable": "variable direct cost materials expense supplies gas per job fuel consumables",
    "cash": "starting opening cash reserves balance account bank money available now",
    "saving": "savings save equipment maintenance upkeep time faster expenses",
    "shortfall": "cash shortfall risk percentage probability negative go below zero run out money overdraft bankruptcy",
    "limit": "risk limit tolerance acceptable percent change threshold why same unchanged",
    "median": "median meaning typical middle end year balance expected average projection",
    "paradox": "how positive end higher median still shortfall cash negative run out money recover",
    "range": "percentile p90 p10 band range distribution histogram shaded area",
    "reserve": "minimum starting reserve buffer cushion extra cash need how much more gap needed",
    "ceiling": "equipment price ceiling maximum affordable spend budget machine cap limit afford",
    "timing": "when first shortfalls timing month earliest monthly deficits first three months",
    "depth": "duration gap deepest worst deficit funding gap how long below zero recovery months",
    "shock": "shock demand drop window slowdown stress months disruption change timing recession custom",
    "fred": "fred historical history industry benchmark source decline covid pandemic coronavirus 17.1",
    "sensitivity": "sensitivity pp percentage points effect impact most influential variable change price",
    "paths": "simulation paths trials random monte carlo seed how calculated math distribution triangular 10000",
    "break": "break even breakeven minimum jobs per month cover bills costs",
    "download": "download export share save csv spreadsheet table",
    "privacy": "privacy private safety key stored information confidential data sent",
    "terms": "wait means buy now difference equipment purchase payoff buy later financing loan",
}


# Tiny TF-IDF retriever. Only curated answers, computed locally, use this path.
def tokens(text):
    raw = re.findall(r"[a-z0-9]+", text.lower())
    stop = set(
        "i why is what do the an to a this my it does and for these how in can or with of".split()
    )
    return [w.rstrip("s") for w in raw if w not in stop and len(w) > 1]


DOCS = {key: set(tokens(words)) for key, words in TOPICS.items()}
DF = Counter(word for words in DOCS.values() for word in words)
IDF = {w: 1 + log((1 + len(DOCS)) / (1 + n)) for w, n in DF.items()}


def explicit_topic(question):
    q = question.lower()
    for pattern, key in [
        (r"pay.?back|pay.*itself|recoup|investment back", "payback"),
        (r"(reduce|decrease|lower|avoid).*(risk|shortfall|going broke|running out)", "reduce"),
        (r"how (big|deep|long).*shortfall", "depth"),
        (r"what.*(bars|orange|markers|lines|graph)", "bars"),
        (r"privacy|confidential|private data|safe to|store.*data", "privacy"),
        (
            r"higher.*(risk|shortfall|negative)|positive.*(short|run out|negative|run short)|still.*(short|risk|run out)|shortfall.*(positive|end the year)",
            "paradox",
        ),
        (r"risk (limit|tolerance)|tolerance|acceptable risk|threshold", "limit"),
        (r"price ceiling|maximum price|can i (spend|afford)|equipment budget", "ceiling"),
        (r"minimum (starting )?cash|extra cash|cash buffer|need.*more cash", "reserve"),
        (r"first shortfall|when.*(cash|risk|shortfall|most vulnerable)", "timing"),
        (r"break.?even|cover.*(bill|cost)", "break"),
        (r"p10|p90|percentile|shaded", "range"),
        (r"median|middle outcome", "median"),
        (r"shortfall|run out|below zero", "shortfall"),
        (r"\b(what matters most|sensitivity|percentage points?)\b", "sensitivity"),
        (r"variable cost|direct cost", "variable"),
        (r"fixed (expense|cost)", "fixed"),
        (r"without.*(record|data)|where.*start|enter my", "start"),
        (r"\bfred\b|covid|historic", "fred"),
    ]:
        if re.search(pattern, q):
            return key
    return None


def topic(question):
    exact = explicit_topic(question)
    if exact:
        return exact
    query = set(tokens(question)) & set(DF)
    if not query:
        return None

    def norm(words):
        return sqrt(sum(IDF[w] ** 2 for w in words))

    scores = {
        k: sum(IDF[w] ** 2 for w in query & doc) / (norm(query) * norm(doc)) for k, doc in DOCS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] >= 0.15 else None


def money(x):
    if x is None:
        return "no feasible price"
    return ("−" if x < 0 else "") + f"${abs(x):,.2f}".removesuffix(".00")


def number_topic(question, c):
    """Read only the snapshot being shown. No remote model or account is needed."""
    # Match a value someone has copied from one of the result cards.
    q = question.replace(",", "").replace("$", "").strip()
    numbers = re.findall(r"\b[0-9]+(?:\.[0-9]+)?", q)
    for value, explanation in [
        (c["buy"]["risk_pct"], "shortfall"),
        (c["wait"]["risk_pct"], "shortfall"),
        (c["buy"]["minimum"], "reserve"),
        (c["buy"]["extra"], "reserve"),
        (c["max_price"], "ceiling"),
        (c["buy"]["median"], "median"),
        (c["wait"]["median"], "median"),
    ]:
        if value is not None and any(float(n) == value for n in numbers):
            return explanation
    return None


def explain(question, c, k=None):
    if k is None:
        k = explicit_topic(question) or number_topic(question, c) or topic(question)
    buy, wait, p = c["buy"], c["wait"], c["inputs"]
    a, b = buy["risk_pct"], wait["risk_pct"]
    limit = c["risk_limit_pct"]
    n = c["simulations"]
    price, cash = p["investment"], p["initial_cash"]
    monthly = p["likely_customers"] * p["savings"] - p["maintenance"]
    payback = f"At {p['likely_customers']} jobs every month, the machine saves {money(monthly)} per month after upkeep. "
    if price == 0:
        payback = "There is no upfront cost to recover. Check monthly savings against upkeep."
    elif round(monthly * 100) > 0:
        payback += f"At that steady pace it would take {ceil(round(price*100)/round(monthly*100))} whole months to recover {money(price)}. This simple example ignores booking changes and shocks."
    else:
        payback = "The usual job count produces no positive savings after upkeep, so it cannot repay the purchase at that pace."
    ceiling = c["max_price"]
    ceiling_text = (
        f"Start with {money(cash)} and keep {money(c['operating_reserve'])} for operations. That leaves {money(ceiling)} for equipment at a {limit:g}% risk limit. This assumes the same savings and upkeep at every price."
        if ceiling is not None
        else f"Even free equipment would require {money(c['operating_reserve'])} for operations at your selected limit. You have {money(cash)}."
    )
    answers = {
        "bars": f"Each line shows the middle cash balance at each month. Each bar shows the percentage of simulated years with any negative balance. The orange marker is your {limit:g}% risk limit. A line above zero can still hide individual years with a shortfall.",
        "overview": f"Buying leaves {money(cash-price)} immediately. Cash fell below zero in {a:.2f}% of purchase simulations versus {b:.2f}% when waiting. Compare those with your {limit:g}% limit before looking at year-end cash. These are simulated outcomes.",
        "start": "Open Overview → Edit numbers. Use rough estimates for starting cash, jobs and costs. Choose a quiet, typical and busy month if you have no records. Start with Normal demand, then use Change scenario to try fewer jobs.",
        "jobs": f"One job is one paid visit, order or sale. Use one unit throughout. Your low, usual and high counts are {p['min_customers']}, {p['likely_customers']} and {p['max_customers']} per month. The model treats each month independently and does not learn seasons.",
        "price": "Divide typical monthly sales by paid jobs. For example, $2,400 from 20 appointments means $120 per appointment. Put the full price in Revenue per job. Enter materials separately.",
        "fixed": f"Fixed costs are bills you owe even with no jobs, such as rent or software. Your monthly total is {money(p['fixed_cost'])}. Include new equipment upkeep separately so it is counted only if you buy.",
        "variable": f"Direct cost is what one more job costs you, such as supplies and fuel. Divide a typical month's job expenses by jobs completed. Your base estimate is {money(p['variable_cost'])} per job.",
        "cash": f"Starting cash is the money available before you buy anything. You entered {money(cash)}. Paying {money(price)} up front leaves {money(cash-price)} before the first month. Do not subtract the price twice.",
        "saving": f"You estimate {money(p['savings'])} less spending per job and {money(p['maintenance'])} more in monthly upkeep. Count actual cash saved. Faster work alone does not generate cash unless it changes payments or bookings.",
        "shortfall": f"A shortfall is a negative balance at the start or at any month-end. Buying had {buy['count']:,} such paths out of {n:,} ({a:.2f}%). Waiting had {wait['count']:,} ({b:.2f}%). It signals a funding gap, not automatic closure.",
        "limit": f"Your {limit:g}% limit allows up to {round(limit*n/100):,} of {n:,} simulated years to go below zero. Changing it adjusts the minimum starting cash and price ceiling. It does not change bookings or the measured shortfall rate.",
        "median": f"Sort the simulated year-end balances from lowest to highest. The middle is {money(buy['median'])} if you buy and {money(wait['median'])} if you wait. This is cash left at year-end, including your starting money. It is not profit.",
        "paradox": f"Buying costs {money(price)} immediately. Savings arrive later, one job at a time. Of {n:,} purchase simulations, {buy['count']:,} went below zero and {buy['ended']:,} ended below zero. The model allows a temporary gap without charging interest.",
        "range": f"With a purchase, the middle 80% of simulated ending balances run from {money(buy['p10'])} to {money(buy['p90'])}. P10 and P90 mark the low and high edges of that band. Actual results can fall outside it.",
        "reserve": f"At your {limit:g}% limit, the purchase scenario needs {money(buy['minimum'])} before paying for equipment, including the {money(price)} price. The gap from your starting cash is {money(buy['extra'])}. Waiting needs {money(wait['minimum'])}.",
        "ceiling": ceiling_text,
        "timing": (
            f"Through month 3, including the opening payment, {buy['first']:,} of {buy['count']:,} affected purchase paths had already dipped below zero. Explore → Cash over time shows first shortfalls by month."
            if buy["count"]
            else "No negative month-end or opening balances appeared in the purchase sample. This cannot guarantee zero risk."
        ),
        "depth": (
            f"The largest simulated purchase gap was {money(buy['worst'])}. Among paths with a gap, the median gap was {money(buy['gap'])} and the average time below zero was {buy['duration']:.2f} month-ends. These months need not be consecutive."
            if buy["count"]
            else "No purchase paths fell below zero in this sample, so there is no shortfall duration to average."
        ),
        "shock": f"You are viewing {c['scenario']}. Open Change scenario to adjust the expected drop in bookings and which months it affects. An early drop gives you less time to rebuild cash after paying for equipment.",
        "fred": f"FRED reports national automotive service revenue. Its {c['fred_pct']:.2f}% decline from Q2 2019 to Q2 2020 sets the hypothetical job loss rate in Historical stress test. It cannot tell you how much a particular business will lose.",
        "sensitivity": "Explore → What matters most changes one input while keeping the others fixed under normal demand. A change from 5% to 8% equals 3 percentage points. Prices and demand move independently here.",
        "paths": f"Each of the {n:,} paths is one possible year. The app draws monthly jobs between your low and high estimates, favoring your most likely count. It compares buying and waiting using the same jobs. Reusing a seed makes the comparison repeatable.",
        "break": job_answer(c),
        "payback": payback,
        "limits": "These are simulations using your estimates. The model assumes payment in the same month and independent months. It leaves out delayed receipts, seasonal patterns, taxes, loans, resale and owner withdrawals.",
        "reduce": f"This scenario needs {money(buy['extra'])} extra starting cash to meet the purchase target under these assumptions. Try a different starting balance or lower purchase price in Edit numbers. Increasing the allowed percentage only changes your target.",
        "download": "On Overview choose Export CSV. The spreadsheet includes estimates and settings for all scenarios. Review those numbers before sharing it. Explore also offers monthly and sensitivity exports.",
        "privacy": "The server processes your inputs. MiniLM runs on the app server. No outside AI service receives your chat or results. Clear removes the recent messages from this session. Keep names, accounts, passwords and private details out of the demo.",
        "terms": "Wait means no purchase for 12 months. Buy now means paying the full price today with savings and upkeep starting in month 1. Neither option includes loans, resale or a purchase later in the year.",
    }
    return answers.get(
        k,
        "I can explain this model and its results. Try “What is a shortfall?”, “How many jobs cover my bills?” or “What does the price ceiling mean?”",
    )


def shortfall_at(c, key, amount):
    from bisect import bisect_right

    needs = c[key]["needs"]
    below = len(needs) - bisect_right(needs, amount)
    return f"{below/len(needs):.2%}"


def followup(question, c, prior):
    """Resolve simple pronouns and one-variable what-ifs with the original simulated years."""
    text = question.lower().strip().rstrip("?.!").replace(",", "")
    p = c["inputs"]
    if re.fullmatch(
        r"(why|why is that|can you explain that|tell me more|explain more|why is it so high)", text
    ):
        related = {
            "shortfall": "paradox",
            "overview": "shortfall",
            "paradox": "timing",
            "timing": "depth",
            "limit": "reserve",
            "ceiling": "reserve",
            "reserve": "ceiling",
            "fixed": "break",
            "variable": "break",
            "median": "paradox",
            "shock": "fred",
            "saving": "payback",
            "paths": "limits",
            "break": "variable",
        }
        if prior in related:
            key = related[prior]
            return key, explain("", c, key)
    if re.fullmatch(
        r"(and |what (about|if i) |how about )?(wait|waiting|i wait|if i wait|buy|buying|buy now|if i buy)( instead)?",
        text,
    ):
        wait = "wait" in text
        d = c["wait" if wait else "buy"]
        label = "Waiting" if wait else "Buying"
        if prior == "break":
            return "break", job_answer(c, wait)
        return (
            "overview",
            f"{label} has a {d['risk_pct']:.2f}% shortfall rate and {money(d['median'])} median year-end cash. The starting cash needed at your {c['risk_limit_pct']}% limit is {money(d['minimum'])}.",
        )
    if re.fullmatch(r"(hi|hello|hey|help|what can you do)", text):
        return (
            "start",
            "Ask about a dashboard number or try a calculation. For example, “What if I start with $3,000?” or “What if I do 14 jobs?”",
        )
    if re.search(
        r"\b(stocks?|crypto|bitcoin|lottery|sports|politics|recipe|weather)\b|who invented", text
    ):
        return "unknown", explain("", c, "unknown")
    # Only accept complete questions matching these units. Do not infer what an unlabeled number means.
    prefix = r"(?:(?:what|how) (?:if |about )?|suppose |say |and )?"
    cash_match = re.fullmatch(
        prefix
        + r"(?:(?:i |we )?(?:start(?:ed|ing)? with|had|have|only have|have only) |starting cash (?:of |is )?)\$?(\d{1,9}(?:\.\d{1,2})?)(?: in cash| available| in the bank| dollars| in starting cash)?",
        text,
    )
    if not cash_match and prior == "test_cash":
        cash_match = re.fullmatch(prefix + r"\$(\d{1,9}(?:\.\d{1,2})?)", text)
    if cash_match:
        amount = float(cash_match.group(1))
        return (
            "test_cash",
            f"With {money(amount)} starting cash under the same scenario, the shortfall rate would be {shortfall_at(c,'buy',amount)} if buying and {shortfall_at(c,'wait',amount)} if waiting. Buying would leave {money(amount-p['investment'])} on day one. Your dashboard is unchanged.",
        )
    risk = re.fullmatch(
        prefix
        + r"(?:(?:i |we )?(?:set|use|choose|accept) )?(?:(?:a |my |the )?risk limit (?:of |to |is )?)?(?:a )?(\d{1,2})\s*%(?: risk limit| limit| risk)?",
        text,
    )
    if (
        risk
        and int(risk.group(1)) <= 30
        and (
            "risk" in text or "limit" in text or prior in ("test_limit", "limit", "reserve", "ceiling")
        )
    ):
        pct = int(risk.group(1))

        def target(k):
            needs = c[k]["needs"]
            return needs[len(needs) - 1 - (len(needs) * pct // 100)]

        return (
            "test_limit",
            f"At a {pct}% limit, the same simulated years require {money(target('buy'))} to buy or {money(target('wait'))} to wait. Changing this target leaves the measured risk unchanged. Your dashboard is unchanged.",
        )
    jobs = re.fullmatch(
        prefix
        + r"(?:(?:i |we )?(?:get|book|do|serve|have|finish|complete|only get|only do) )?(\d{1,6}) (?:jobs?|clients?|orders?|appointments?|customers?|visits?|haircuts?)(?: per month| this month| a month)?",
        text,
    )
    if jobs:
        n = int(jobs.group(1))
        w = n * (p["price"] - c["effective_cost"]) - p["fixed_cost"]
        b = w + n * p["savings"] - p["maintenance"]
        return (
            "test_jobs",
            f"For {n} paid jobs in one month, cash changes by {money(b)} if buying and {money(w)} if waiting. This includes monthly bills and excludes the one-time purchase. Your dashboard is unchanged.",
        )
    return None


def job_answer(c, wait=False):
    from math import ceil

    p = c["inputs"]
    margin = p["price"] - c["effective_cost"] + (0 if wait else p["savings"])
    bills = p["fixed_cost"] + (0 if wait else p["maintenance"])
    label = "While waiting" if wait else "After buying"
    if round(margin * 100) <= 0:
        return f"{label}, each job contributes {money(margin)}. More jobs cannot generate a positive contribution at this price. Check revenue and direct cost per job."
    jobs = ceil(round(bills * 100) / round(margin * 100))
    return f"{label}, each job leaves {money(margin)} for monthly bills of {money(bills)}. It takes {jobs} jobs to cover those bills. This excludes the upfront purchase."


def answer(question, c, matcher=None, prior=None):
    """Use explicit calculations first, then a semantic match or the offline keyword fallback."""
    question = question.strip()[:500]
    direct = followup(question, c, prior)
    if direct:
        return direct
    key = explicit_topic(question)
    if not key:
        key = number_topic(question, c)
    if not key:
        if matcher is not None:
            found, score = matcher.match(question)
            if score >= 0.43:
                key = found
        else:
            key = topic(question)
    key = key or "unknown"
    if key == "break" and re.search(r"wait|without (?:buying|the machine)", question.lower()):
        return key, job_answer(c, True)
    return key, explain(question, c, key)
