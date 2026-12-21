# Insurance analytics | From quote to retained policy

**Would a one-point improvement in web conversion justify a sales experiment?**

In this synthetic annual book, web generates more quotes but fewer policies than phone. A one percentage point web lift at the same volume and average premium implies **348 additional policies and €156,156 in additional written premium** before cancellations and costs. Change the assumptions in [the Excel simulator](reports/Scenario.xlsx).

| 2025 channel | Valid quotes | Policies | Conversion | 30-day exits | Written premium |
|---|---:|---:|---:|---:|---:|
| Phone | 25,112 | 8,025 | 31.96% | 831 | €3,734,145 |
| Web | 34,772 | 6,333 | 18.21% | 1,011 | €2,841,768 |

**Decision.** Test an optional callback for a random half of eligible web quotes. Keep both groups attributed to web. Compare policies still active after 30 days per assigned quote, then check whether the incremental contribution covers call costs. The simulated channel gap is built into the generator and cannot establish a causal effect.

## Reproduce the analysis

Use Python 3.12. On Windows, extract the archive and double-click Run_Windows.cmd. On other platforms run the following in a fresh virtual environment from the project directory.

```bash
python -m pip install -r requirements.txt
python pipeline.py
python -m unittest -v
```

The first setup requires internet. Close Excel before rebuilding. Each run regenerates all demo inputs and overwrites reports, so save custom scenarios separately. The test suite also rebuilds twice. No account, external API or company data is needed.

| Stage | Implementation | Check |
|---|---|---|
| Bronze | Python creates two seeded CSVs in data/ and preserves quote rows in SQLite | 60,600 rows including 600 exact duplicates |
| Silver | pandas normalizes provinces, quarantines unusable prices and rejects conflicting identifiers | 59,884 valid quotes after 116 rejected prices. Unknown province stays in totals |
| Gold | [SQLite SQL](analytics.sql) joins one policy at most per quote, ranks channels and computes monthly changes | Reconcile sales and exits to source before export |
| Delivery | [Monthly performance](reports/monthly.csv), [quality counts](reports/quality.csv), Excel scenario and local data/gold.csv | Annual conversion uses total sales divided by total valid quotes |

**Definitions.** The quote key is id. Day is the quote date and simulated sale date. EUR is annual quoted premium. Policy is blank for unsold quotes. Event is active, change (technical replacement), exit (genuine early cancellation) or blank for unsold quotes. Won and lost are integer flags for sale and early exit. Change in the monthly file is the difference of two conversion fractions. Missing provinces are a subset of accepted rows.

## Can we predict early exits?

[Model comparison](reports/model.csv) uses price and channel at sale. Train January to August, skip September to allow 30-day outcomes to mature, evaluate October to December on 3,568 sales with fully simulated follow-up. Logistic regression gives AUC 0.623 and Brier 0.1074 versus 0.1098 for the training mean. Lower Brier is better. The improvement is small. This exercise recovers simulated patterns and provides no evidence for real underwriting decisions.

## Optional Microsoft deployment

1. Run locally. For Power BI Desktop import data/gold.csv as Gold. Set day to Date, eur, won and lost to whole numbers. Add [the measures](powerbi/Measures.dax) individually. Format rates as percentages and premium as euros.
2. Build cards for Quotes, Policies, Conversion and Written Premium. Plot monthly Conversion by channel and compare Early Exit Rate against Retained Conversion by province. Check totals against the table above.
3. For Fabric, attach a **dedicated demo lakehouse** to a PySpark notebook. Put quotes.csv and policies.csv in Files/insurance. Run [this notebook source](fabric/medallion.py). It replaces demo_ins_* tables. Create a Direct Lake semantic model with demo_ins_gold renamed Gold and apply the same measures.
4. To schedule, create a pipeline with a notebook activity after file arrival. Validate totals before refreshing downstream reports. This version performs full refreshes. Incremental ingestion, live APIs and monitoring remain future work.

The Microsoft code is a deployment template. No tenant deployment or PBIX is included. This is a standalone synthetic exercise with no employer or customer records.
