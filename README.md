# Cashflow Lab v5.1

Can a small business afford new equipment if bookings drop right after the purchase? Cashflow Lab compares buying now with waiting a year. It tracks whether the business runs out of cash along the way, even when the year ends with a positive balance.

## Interactive Demo

[Launch Cashflow Lab](https://cashflow-lab.streamlit.app/)

Experiment with starting capital, equipment costs, customer demand, and economic conditions to see how each affects a business's financial outlook.

> **Note:** This application is hosted on Streamlit Community Cloud and may enter sleep mode after periods of inactivity. If prompted, click “Yes, get this app back up!” to launch the simulator.

## Start in Spyder

Extract the whole ZIP into a fresh folder. Open `START_CASHFLOW_51.py` from that folder and press F5. Follow the **Open this link** message in the console. Look for the **v5.1** badge beside Cashflow Lab. A previously opened tab or a published site can still show an older version.

**About** opens first. Choose **Open simulator** to go to Overview or **Try the tutorial** for a guided example. For a direct link to the dashboard, add `?page=overview` to the public app URL. The detailing shop example on About stays the same when you edit your own numbers.

**A question worth testing** — Can an owner recognize that a purchase which improves typical year-end cash can still make it harder to pay bills next month?

In the fictional Run 3, buying improves median year-end cash by $715. It also leaves just $100 on day one. The shortfall rate rises from 3.89% to 57.38%. The model shows how a decision can look different when you check the whole year.

## Explain a number

Select the **?** button (Explain this) beside an input, result, chart label or table heading. The panel defines the term, shows the calculation, applies the current figures, explains the business impact and suggests a change to test. Close it with × or Escape. Shared table columns use one button per metric and identify the example used. In the editing forms the applied values stay active until you submit. Tutorial practice uses the fictional shop independently.

- Open **What does one job cover?** to compare contribution, monthly break-even jobs and cash changes for both options. For the general break-even formula see the [SBA calculator](https://www.sba.gov/counseling/plan-your-business/break-even-point-calculator/).
- In **Ask guide**, ask “What are fixed costs?” Then try “How is that calculated?”, “How does that affect my business?” and “What can I change?” Each supported concept links to its five-part explanation.
- Choose **Save worksheet** to download an HTML comparison with your estimates and prompts for the next decision. Open the file in a browser to print it or save a PDF. No chat history is included.

## Testing with owners

The examples use fictional business inputs. The [ten-minute pilot](PILOT.md) tests whether someone can find a cash gap and apply the idea to a new situation. The [blank log](pilot_log_template.csv) is for private use. Keep completed copies outside the repository. No user outcomes are claimed here.

## First visit

1. Open **Tutorial**. Practice with a fictional detailing shop. Change the equipment price, number of jobs and size of a slowdown. The practice sliders leave the main dashboard alone.
2. Choose **Overview → Edit numbers**. Count one paid appointment, order or sale as a job. Estimate available cash, monthly bills, three realistic monthly job counts and the price and direct cost of a job. Enter what the new machine costs, how much cash it saves per job and any monthly upkeep.
3. Use **Change scenario** to compare normal demand with a slowdown. Choose the affected months and a maximum shortfall rate. Starting in month 1 tests what happens immediately after paying for the equipment.
4. Compare both risk bars with the orange marker. Check how much cash is left immediately after buying. A healthy year-end balance can hide an earlier shortfall.
5. Use **Explore** to inspect monthly cash, compare six scenarios, find a starting cash target, check sensitivity or review the model. **Export CSV** on Overview includes all scenarios and the inputs used.
6. Choose **Ask guide** on any page. Try “What is a shortfall?”, “How many jobs cover my bills?” or “How much can I spend?” **Explain this result** opens a summary of the risk panel.

## Try the three experiments

Choose **Run 1**, **Run 2** or **Run 3** under **Overview → Change scenario → Load a sample experiment**. Each example starts with $2,100 in cash, a $2,000 equipment price and a 30% temporary drop in expected jobs. All three use the same fictional service business.

| Preset | Demand drop | Risk limit | Shortfall rate if buying | Minimum starting cash to buy | Equipment price ceiling |
| --- | --- | ---: | ---: | ---: | ---: |
| Run 1 | Months 1–3 | 5% | 51.46% | $3,010 | $1,090 |
| Run 2 | Months 1–6 | 5% | 57.38% | $3,350 | $750 |
| Run 3 | Months 1–6 | 1% | 57.38% | $3,910 | $190 |

In Run 3, buying increases median year-end cash from $5,095 to $5,810. Yet 5,738 of 10,000 simulated paths fall below zero at least once, and only two end the year below zero. The model lets businesses continue through gaps without charging borrowing costs. In practice, a gap can interrupt operations.

Runs 2 and 3 use identical cash paths. Lowering the risk limit changes how much starting cash the model requires. It leaves the cash flows unchanged. The equipment price ceiling assumes the same savings and maintenance at every price.

## How it works

1. Draw 12 independent monthly job counts for each of 10,000 simulations using a triangular distribution. Round to whole jobs. The example uses 10 minimum, 20 most likely and 35 maximum jobs per month.
2. For each demand shock, remove bookings at random during the selected months. Compare both decisions using the same bookings. The cost scenario raises direct cost per job by 15% all year.
3. Subtract the purchase price at month zero. Each month, add the number of jobs times the contribution per job and subtract fixed costs and maintenance. The example collects $120 per job, pays $25 per job and $1,500 per month, and assumes buying saves $15 per job while adding $50 monthly maintenance.
4. Count a path once if cash is negative at opening or any month-end. Sort the starting amounts needed to prevent each path's shortfall and choose the smallest amount that meets the selected risk limit.
5. In **What matters most**, vary one assumption at a time under normal demand. In **Cash over time**, inspect first shortfalls, funding gaps and months below zero.

## Data and limitations

The [U.S. Census Bureau Quarterly Services Survey, via FRED](https://fred.stlouisfed.org/series/REV8111TAXABL144QNSA), reports national automotive repair and maintenance revenue in millions of dollars, without seasonal adjustment. The [data table](https://fred.stlouisfed.org/data/REV8111TAXABL144QNSA) in the included snapshot spans Q1 2009 through Q3 2026. Missing observations remain missing.

The historical scenario uses the decline from $32,296 million in Q2 2019 to $26,774 million in Q2 2020 as a hypothetical 17.10% loss of jobs. Applying a national revenue change to one firm's customer demand is an assumption. No individual business records were used to validate these estimates.

This educational model omits within-month payment timing, seasonality, credit terms, taxes, resale value and price-driven changes in demand. A simulated shortfall is a funding gap, not a bankruptcy forecast. Use fictional or rounded inputs in the public demo. The server processes inputs, and downloaded reports include your settings.

## Run locally

Use Python 3.12 from the repository folder.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

In Spyder, open `START_CASHFLOW_51.py` and press F5 after installing the dependencies into the same environment. Keep the console running. Press Ctrl+C to stop the server.

To check the calculations and guide, run `python -m unittest -v`.

| File | Purpose |
| --- | --- |
| `assistant.py` | Local semantic search and example questions |
| `model_quantized.onnx` and `tokenizer.json` | MiniLM weights and tokenizer |
| `LICENSE-MiniLM.txt` | License for the two model assets |
| `education.py` | Five-part lessons, follow-up questions and printable comparisons |
| `test_education.py` | Explanation, edge case and worksheet checks |
| `guide.py` | Contextual explanations, follow-up questions and scenario calculations |
| `START_CASHFLOW_51.py` | Local Spyder launcher |
| `test_guide.py` | Checks for the bundled model, answer routing and calculations |
| `app.py` | Streamlit dashboard, About, Tutorial, Explore and CSV downloads |
| `identity.py` and `theme.css` | Cashflow Lab artwork, typography and responsive layouts |
| `*.woff2` and `FONT_LICENSES.txt` | Three local typefaces and their licenses |
| `.streamlit/config.toml` | Light and dark colors for Streamlit widgets |
| `analysis.py` | Stress scenarios, sensitivity tests and reserve calculations |
| `simulation.py` | Job counts and monthly cash flows |
| `data_analysis.py` | Quarterly data cleaning and historical benchmark |
| `economic_data.csv` | Public FRED observations |
| `test_model.py` | Calculation and example checks |
| `test_navigation.py` | About links and preservation of edited numbers |
| `requirements.txt` | Python dependencies |

Keep the directory structure when you upload the extracted project to GitHub, including the three font files, `theme.css`, `identity.py` and the hidden `.streamlit` folder. For Streamlit Community Cloud, select `app.py` as the entry point and choose Python 3.12. No API key is required.

## Ask guide

The assistant uses a small open-source language model to match questions with explanations. It runs on the same CPU as Streamlit. The model and tokenizer ship with the app, so opening chat makes no remote model calls, requires no API key and incurs no per-question inference fee. As with any web application, the machine hosting it uses memory and compute.

Try a few questions on the default example.

- “Where should I include the shop lease?” The guide explains fixed bills.
- “How many jobs cover my bills?” Then ask “What about waiting?” The fictional shop needs 15 jobs a month after buying and 16 while waiting. Neither figure recovers the initial purchase.
- “What if I start with $3,000?” Then try “What about $3,910?” This checks both decisions against the lowest balance in each simulated year.
- “What if I use a 5% risk limit?” The example uses the same simulated years to calculate a new minimum starting balance.
- “What if I do 14 jobs?” This estimates one month's change in cash before any upfront purchase.
- “How long until it pays for itself?” This uses the typical job count every month as a simple illustration.

### How answers work

Exact terms, scenario values and supported calculations are handled directly. For other wording the assistant encodes the question using MiniLM and compares it to example questions by cosine similarity. If the best score is below 0.43 it asks for a more specific question. Python fills in the answer with model results or calculates a one-variable example. Chat leaves the dashboard inputs unchanged.

This is a focused question-answering assistant. It can misunderstand unfamiliar wording and does not generate arbitrary text or financial advice. Check the active scenario before interpreting a result. For more involved scenarios, use **Edit numbers** or **Change scenario**. When the model fails to load, the dialog displays **Keyword mode** and retains the calculators and basic explanations.

On a hosted site, the Streamlit server processes your questions and estimates. The app keeps up to six exchanges in the current session. Press **Clear** to clear the session's visible history. Changing the simulation settings also clears it. No outside AI provider receives the messages. Use rounded estimates and omit private information.

### Setup

Extract every file together. Install the dependencies above in the Python environment used by Spyder. Open `START_CASHFLOW_51.py` and press F5. For a published version, upload the extracted files to the same GitHub folder, including `model_quantized.onnx` and `tokenizer.json`. Keep the model license with them. Deploy `app.py` with Python 3.12. Choose **Ask guide** and check that the caption mentions MiniLM.

### Model attribution

The included assets are unmodified copies from [Xenova/all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9), a quantized ONNX conversion of [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). Both files are distributed under [Apache License 2.0](LICENSE-MiniLM.txt). The ONNX file was moved from the model repository's onnx folder to the project root. The license applies to the model files.

| File | SHA-256 |
| --- | --- |
| model_quantized.onnx | afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1 |
| tokenizer.json | da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0 |


## Typography

The app loads the Latin subsets of Newsreader, DM Sans and IBM Plex Mono from local files distributed by Fontsource. See [font licenses and credits](FONT_LICENSES.txt). The charts use blue for waiting, teal for buying and orange for the selected risk limit. The names and values accompany the colors.
